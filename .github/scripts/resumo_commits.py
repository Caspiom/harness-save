"""Resume os commits recentes do repositorio e envia o resumo por email.

Roda dentro do GitHub Actions (ver .github/workflows/resumo-commits.yml), mas
tambem funciona localmente se as variaveis de ambiente estiverem definidas.

Variaveis de ambiente:
    DIAS               janela de commits, em dias (padrao 7)
    ANTHROPIC_API_KEY  opcional; sem ela o email leva so a lista de commits
    CLAUDE_MODEL       modelo usado no resumo (padrao claude-sonnet-5-5)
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
import urllib.request
from datetime import UTC, datetime, timedelta
from email.message import EmailMessage

# Limita o diff enviado ao modelo para nao estourar contexto nem custo.
LIMITE_DIFF = 60_000


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], check=True, capture_output=True, text=True, encoding="utf-8"
    ).stdout


def coletar_commits(dias: int) -> tuple[str, str]:
    desde = f"{dias} days ago"
    log = git("log", f"--since={desde}", "--no-merges", "--stat",
              "--format=%n### %h - %s%nAutor: %an | Data: %ad%n%b", "--date=short")
    shas = git("log", f"--since={desde}", "--no-merges", "--format=%H").split()
    if not shas:
        return "", ""
    diff = git("show", "--format=%n=== %h %s", "--patch", *shas)
    if len(diff) > LIMITE_DIFF:
        diff = diff[:LIMITE_DIFF] + "\n\n[diff truncado]"
    return log.strip(), diff


def resumir_com_claude(log: str, diff: str, dias: int) -> str:
    prompt = (
        f"Abaixo estao os commits dos ultimos {dias} dias do repositorio "
        f"{os.environ.get('GITHUB_REPOSITORY', '')}. Escreva, em portugues, um resumo "
        "para a equipe do que foi implementado no projeto nesse periodo: agrupe por "
        "tema, destaque funcionalidades novas, correcoes e mudancas de infraestrutura, "
        "e termine com pontos de atencao se houver. Texto simples, sem markdown pesado.\n\n"
        f"<commits>\n{log}\n</commits>\n\n<diff>\n{diff}\n</diff>"
    )
    corpo = json.dumps({
        "model": os.environ.get("CLAUDE_MODEL") or "claude-sonnet-5-5",
        "max_tokens": 2000,
        "messages": [{"role": "user", "content": prompt}],
    }).encode()
    req = urllib.request.Request(
        "https://api.anthropic.com/v1/messages",
        data=corpo,
        headers={
            "x-api-key": os.environ["ANTHROPIC_API_KEY"],
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
        },
    )
    with urllib.request.urlopen(req, timeout=120) as resp:
        dados = json.load(resp)
    return "".join(b["text"] for b in dados["content"] if b["type"] == "text").strip()


def montar_corpo(dias: int) -> str:
    log, diff = coletar_commits(dias)
    if not log:
        return f"Nenhum commit nos ultimos {dias} dias."

    resumo = None
    if os.environ.get("ANTHROPIC_API_KEY"):
        try:
            resumo = resumir_com_claude(log, diff, dias)
        except Exception as erro:  # cai para a lista crua se a API falhar
            print(f"Falha ao gerar resumo com o Claude: {erro}", file=sys.stderr)

    partes = []
    if resumo:
        partes += ["RESUMO", "======", resumo, ""]
    partes += ["COMMITS DO PERIODO", "==================", log]
    return "\n".join(partes)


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
