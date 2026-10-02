"""Resume os commits recentes do repositorio e envia o resumo por email.

Roda dentro do GitHub Actions (ver .github/workflows/resumo-commits.yml), mas
tambem funciona localmente se as variaveis de ambiente estiverem definidas.

Variaveis de ambiente:
    DIAS               janela de commits, em dias (padrao 7)
    GEMINI_API_KEY     chave gratuita do Google AI Studio (provedor preferido)
    ANTHROPIC_API_KEY  alternativa paga; usada so se nao houver GEMINI_API_KEY.
                       Sem nenhuma das duas, o email usa a descricao original dos commits.
    IA_MODELO          sobrescreve o modelo (no Gemini, entra na frente de MODELOS_GEMINI;
                       no Claude, o padrao e claude-sonnet-5-5)
    SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASSWORD
    EMAIL_FROM         remetente (padrao SMTP_USER)
    EMAIL_TO           destinatarios separados por virgula
    DRY_RUN            "true" imprime o email em vez de enviar
"""

from __future__ import annotations

import json
import os
import smtplib
import subprocess
import sys
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from email.message import EmailMessage

# Orcamento total de diff enviado ao modelo, repartido entre os commits.
LIMITE_DIFF_TOTAL = 80_000
LIMITE_DIFF_MIN = 1_500

# Sobrecarga e limite de taxa sao passageiros: repete a chamada com espera crescente.
ERROS_TEMPORARIOS = {429, 500, 502, 503, 504}
ESPERAS_RETENTATIVA = [15, 45, 90]

# Modelos do Gemini tentados em ordem (todos Flash, cobertos pelo plano gratuito).
MODELOS_GEMINI = ["gemini-3.5-flash-lite", "gemini-3.5-flash", "gemini-3.8-flash"]

# Separadores de registro e de campo usados no --format do git log.
SEP_REGISTRO = "\x1e"
SEP_CAMPO = "\x1f"

FORMATO_EXEMPLO = """\
{abertura}, foi implementado X, Y e Z no projeto, contemplando a tarefa T e garantindo a \
melhoria M, o que possibilita progredir com os topicos P e Q.

1o commit -> Commit 4a0ca03 de Fulano (Titulo do commit) - 29/09

Nesse commit foi implementado X e Y, o que impacta Z e resolve W.

2o commit -> Commit 7ec28c2 de Ciclano (Titulo do commit) - 30/09

Nesse commit foi implementada a funcao F, que ajuda a avancar na tarefa T do escopo."""


@dataclass
class Commit:
    sha: str
    autor: str
    data: str
    titulo: str
    corpo: str
    arquivos: str = ""
    diff: str = ""

    @property
    def cabecalho(self) -> str:
        return f"Commit {self.sha} de {self.autor} ({self.titulo}) - {self.data}"


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], check=True, capture_output=True, text=True, encoding="utf-8"
    ).stdout


def coletar_commits(dias: int) -> list[Commit]:
    """Commits da janela, do mais antigo para o mais recente."""
    saida = git("log", f"--since={dias} days ago", "--no-merges", "--reverse",
                "--date=format:%d/%m", "--format=%h%x1f%an%x1f%ad%x1f%s%x1f%b%x1e")
    commits = []
    for registro in saida.split(SEP_REGISTRO):
        if registro.strip():
            sha, autor, data, titulo, corpo = registro.strip("\n").split(SEP_CAMPO)
            commits.append(Commit(sha, autor, data, titulo, _sem_coautoria(corpo)))
    if not commits:
        return []

    limite = max(LIMITE_DIFF_MIN, LIMITE_DIFF_TOTAL // len(commits))
    for c in commits:
        c.arquivos = git("show", "--format=", "--stat", c.sha).strip()
        diff = git("show", "--format=", "--patch", c.sha)
        c.diff = diff if len(diff) <= limite else diff[:limite] + "\n[diff truncado]"
    return commits


def _sem_coautoria(corpo: str) -> str:
    linhas = [li for li in corpo.splitlines() if not li.startswith("Co-Authored-By:")]
    return "\n".join(linhas).strip()


def montar_prompt(commits: list[Commit], dias: int) -> str:
    blocos = "\n\n".join(
        f'<commit n="{i}" cabecalho="{c.cabecalho}">\n'
        f"Descricao:\n{c.corpo or '(sem descricao)'}\n"
        f"Arquivos:\n{c.arquivos}\n"
        f"Diff:\n{c.diff}\n"
        "</commit>"
        for i, c in enumerate(commits, 1)
    )
    abertura = "Nessa semana" if dias == 7 else f"Nos ultimos {dias} dias"
    return (
        f"Abaixo estao os {len(commits)} commits dos ultimos {dias} dias do repositorio "
        f"{os.environ.get('GITHUB_REPOSITORY', '')}, em ordem cronologica. Escreva, em "
        "portugues, um resumo para a equipe em duas partes.\n\n"
        f"Primeiro, um paragrafo de visao geral (3 a 5 frases) comecando com '{abertura},' "
        "que sintetize o periodo como um todo: as principais entregas, que tarefas ou "
        "etapas do projeto elas contemplam, que melhorias garantem e em que frentes do "
        "projeto permitem avancar. Agrupe por tema, sem citar commits um a um nem SHAs, "
        "e de mais peso as mudancas relevantes do que a registros no diario ou ajustes "
        "de texto.\n\n"
        "Depois, UM topico por commit, na mesma ordem, "
        "sem pular nenhum. Cada topico comeca com a linha '<n>o commit -> <cabecalho>' "
        "usando o cabecalho fornecido e, abaixo, um paragrafo curto (2 a 4 frases) "
        "explicando o que foi implementado, o que isso impacta no projeto e qual "
        "problema resolve ou em que tarefa ajuda a avancar. Use o diff para entender a "
        "mudanca, mas escreva para quem nao vai ler o codigo. Commits triviais (ex.: so "
        "registrar algo no diario, corrigir acentuacao) podem ter uma frase so. Texto "
        "simples, sem markdown (sem **, #, listas com -). Responda apenas com o "
        "paragrafo de visao geral e os topicos, sem titulos nem conclusao. Siga este "
        f"formato:\n\n{FORMATO_EXEMPLO.format(abertura=abertura)}\n\n{blocos}"
    )


class ErroAPI(RuntimeError):
    def __init__(self, codigo: int, detalhe: str):
        super().__init__(f"HTTP {codigo}: {detalhe}")
        self.codigo = codigo


def _post_json(url: str, corpo: dict, headers: dict) -> dict:
    req = urllib.request.Request(
        url,
        data=json.dumps(corpo).encode(),
        headers={"content-type": "application/json", **headers},
    )
    for tentativa, espera in enumerate([*ESPERAS_RETENTATIVA, None], 1):
        try:
            with urllib.request.urlopen(req, timeout=300) as resp:
                return json.load(resp)
        except urllib.error.HTTPError as erro:
            # O corpo da resposta diz o motivo real (chave invalida, sem credito etc.).
            detalhe = erro.read().decode(errors="replace")
            if erro.code not in ERROS_TEMPORARIOS or espera is None:
                raise ErroAPI(erro.code, detalhe) from erro
            print(f"HTTP {erro.code} na tentativa {tentativa}; nova tentativa em {espera}s.",
                  file=sys.stderr)
            time.sleep(espera)


def resumir_com_gemini(prompt: str, chave: str) -> str:
    # O Google aposenta modelos com frequencia (404) e os mais novos saturam (503), entao
    # tenta uma lista em ordem. IA_MODELO entra na frente da lista.
    modelos = list(dict.fromkeys(m for m in [os.environ.get("IA_MODELO"), *MODELOS_GEMINI] if m))
    for modelo in modelos:
        try:
            # Endpoint compativel com a API da OpenAI; o plano gratuito cobre os Flash.
            dados = _post_json(
                "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions",
                {
                    "model": modelo,
                    "reasoning_effort": "low",
                    "messages": [{"role": "user", "content": prompt}],
                },
                {"Authorization": f"Bearer {chave}"},
            )
        except ErroAPI as erro:
            if erro.codigo not in {404, *ERROS_TEMPORARIOS} or modelo == modelos[-1]:
                raise
            print(f"Modelo {modelo} indisponivel ({erro.codigo}); tentando o proximo.",
                  file=sys.stderr)
            continue
        escolha = dados["choices"][0]
        texto = (escolha["message"].get("content") or "").strip()
        if not texto:
            raise RuntimeError(f"{modelo} devolveu resposta vazia ({escolha.get('finish_reason')})")
        print(f"Modelo usado: {modelo}", file=sys.stderr)
        if escolha.get("finish_reason") == "length":
            texto += "\n\n[Resumo cortado: o modelo atingiu o limite de tamanho da resposta.]"
        return texto
    raise RuntimeError("nenhum modelo do Gemini configurado")


def resumir_com_claude(prompt: str, chave: str) -> str:
    dados = _post_json(
        "https://api.anthropic.com/v1/messages",
        {
            "model": os.environ.get("IA_MODELO") or "claude-sonnet-5-5",
            "max_tokens": 8000,
            "messages": [{"role": "user", "content": prompt}],
        },
        {"x-api-key": chave, "anthropic-version": "2023-06-01"},
    )
    return "".join(b["text"] for b in dados["content"] if b["type"] == "text").strip()


# Em ordem de preferencia: usa o primeiro provedor cuja chave estiver configurada.
PROVEDORES = [
    ("Gemini", "GEMINI_API_KEY", resumir_com_gemini),
    ("Claude", "ANTHROPIC_API_KEY", resumir_com_claude),
]


def resumo_sem_modelo(commits: list[Commit]) -> str:
    """Mesmo formato por topicos, usando a descricao escrita no proprio commit."""
    topicos = []
    for i, c in enumerate(commits, 1):
        estatistica = c.arquivos.splitlines()[-1].strip() if c.arquivos else ""
        texto = c.corpo or "Commit sem descricao."
        topicos.append(f"{i}o commit -> {c.cabecalho}\n\n{texto}\n({estatistica})")
    return "\n\n\n".join(topicos)


def montar_corpo(dias: int) -> str:
    commits = coletar_commits(dias)
    if not commits:
        return f"Nenhum commit nos ultimos {dias} dias."

    cabecalho = f"{len(commits)} commits nos ultimos {dias} dias, do mais antigo ao mais recente."
    for nome, var_chave, resumir in PROVEDORES:
        chave = os.environ.get(var_chave, "").strip()
        if not chave:
            continue
        try:
            resumo = resumir(montar_prompt(commits, dias), chave)
            print(f"Resumo gerado com o {nome}.", file=sys.stderr)
            return f"{cabecalho}\n\n\n{resumo}"
        except Exception as erro:  # cai para o resumo sem IA se a API falhar
            print(f"Falha ao gerar resumo com o {nome}: {erro}", file=sys.stderr)
            aviso = f"(Resumo gerado sem IA: a chamada a API do {nome} falhou: {erro})"
            return f"{cabecalho}\n{aviso}\n\n\n{resumo_sem_modelo(commits)}"

    print("Nenhuma chave de IA configurada; enviando resumo sem IA.", file=sys.stderr)
    aviso = ("(Resumo gerado sem IA: nenhum dos secrets GEMINI_API_KEY ou ANTHROPIC_API_KEY "
             "esta configurado. Os textos abaixo sao as descricoes originais dos commits.)")
    return f"{cabecalho}\n{aviso}\n\n\n{resumo_sem_modelo(commits)}"


def enviar(assunto: str, corpo: str) -> None:
    destinatarios = [e.strip() for e in os.environ["EMAIL_TO"].split(",") if e.strip()]
    usuario = os.environ.get("SMTP_USER", "")
    msg = EmailMessage()
    msg["Subject"] = assunto
    msg["From"] = os.environ.get("EMAIL_FROM") or usuario
    msg["To"] = ", ".join(destinatarios)
    msg.set_content(corpo)

    porta = int(os.environ.get("SMTP_PORT") or 587)
    host = os.environ["SMTP_HOST"]
    if porta == 465:
        smtp = smtplib.SMTP_SSL(host, porta, timeout=60)
    else:
        smtp = smtplib.SMTP(host, porta, timeout=60)
        smtp.starttls()
    with smtp:
        if usuario:
            smtp.login(usuario, os.environ["SMTP_PASSWORD"])
        smtp.send_message(msg)


def main() -> None:
    dias = int(os.environ.get("DIAS") or 7)
    fim = datetime.now(UTC).date()
    inicio = fim - timedelta(days=dias)
    repo = os.environ.get("GITHUB_REPOSITORY", "repositorio")
    assunto = f"[{repo}] Resumo dos commits de {inicio:%d/%m} a {fim:%d/%m/%Y}"

    corpo = montar_corpo(dias)
    if os.environ.get("DRY_RUN", "").lower() == "true":
        print(f"Assunto: {assunto}\n\n{corpo}")
        return
    enviar(assunto, corpo)
    print(f"Email enviado: {assunto}")


if __name__ == "__main__":
    main()
