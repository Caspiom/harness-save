# ruff: noqa: E501
"""Plano do recuperador próprio: gera trechos sintéticos (S3) a partir só da documentação.

Uso: HF_HOME=... uv run python scripts/sintetico_gerar.py [--amostra N]
Saída retomável: resultados/recuperador_proprio_2026-10/sintetico_<versao>.jsonl (uma linha por trecho aceito)
e rejeicoes_<versao>.jsonl (contagem por motivo). Nenhuma tarefa entra no prompt.
"""

import argparse
import ast
import json
import time
from pathlib import Path

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

from save.corpus.construir import (  # noqa: PLC2701
    _deslocamentos,
    _offset,
    carregar_docs,
    conjunto_de_contaminacao,
    contaminado,
    mapa_imports,
    nome_pontilhado,
)

CACHE = Path("dados/tarefas")
SAIDA = Path("resultados/recuperador_proprio_2026-10")
MODELO = "Qwen/Qwen2.5-Coder-7B-Instruct"
VERSOES = ("1.10.0", "2.0.0")
POR_DOC, LOTE, MAX_NOVOS = 2, 24, 220

PROMPT = (
    "Write a short, realistic Python snippet (5 to 15 lines) that uses the PyTorch API `{api}`.\n"
    "Start with the needed imports, call `{api}` (or its imported name) in context, and add one or two lines "
    "after the call. Reply with the code only, in a single ```python block.\n\n"
    "Documentation:\n{doc}"
)


PROMPT_METODO = (
    "Write a short, realistic Python snippet (5 to 15 lines) that uses `{nome}` of the PyTorch class `{classe}` "
    "(API `{api}`). Create or obtain a `{classe}` instance in the usual way, then use `.{nome}` on it "
    "(call it if it is a method; just read it if it is an attribute), and add one or two lines after. "
    "Reply with the code only, in a single ```python block.\n\nDocumentation:\n{doc}"
)


def candidato_metodo(codigo: str, api: str) -> dict | None:
    """Passada 2: método/atributo de instância. Casa o nome na AST e exige a classe no trecho."""
    partes = api.split(".")
    nome, classe = partes[-1], partes[-2]
    if classe != "Tensor" and classe.lower() not in codigo.lower():
        return None
    try:
        arvore = ast.parse(codigo)
    except (SyntaxError, ValueError, RecursionError):
        return None
    desloc = _deslocamentos(codigo)
    for no in ast.walk(arvore):
        alvo_no = no.func if isinstance(no, ast.Call) else no
        if not isinstance(alvo_no, ast.Attribute) or alvo_no.attr != nome:
            continue
        if isinstance(no, ast.Call) and no.end_lineno is not None and no.end_col_offset is not None:
            ini = _offset(codigo, desloc, no.lineno, no.col_offset)
            fim = _offset(codigo, desloc, no.end_lineno, no.end_col_offset)
        elif (
            not isinstance(no, ast.Call)
            and no.end_lineno is not None
            and no.end_col_offset is not None
        ):
            ini = _offset(codigo, desloc, no.lineno, no.col_offset)
            fim = _offset(codigo, desloc, no.end_lineno, no.end_col_offset)
        else:
            continue
        alvo = codigo[ini:fim]
        if not 4 <= len(alvo) <= 200 or alvo.count("\n") > 2:
            return None
        return {
            "left_context": codigo[:ini],
            "target": alvo,
            "right_context": codigo[fim:],
            "api": api,
        }
    return None


def _equivale(resolvido: str, api: str) -> bool:
    """Mesmo nome final e mesmo pacote-raiz (dois primeiros segmentos): caminho público x canônico."""
    r, a = resolvido.split("."), api.split(".")
    return resolvido == api or (r[-1] == a[-1] and r[:2] == a[:2] and len(r) >= 2)


def candidato_flex(codigo: str, api: str) -> dict | None:
    """Passada 3: chamada ou atributo de módulo cujo caminho público equivale ao canônico da chave."""
    try:
        arvore = ast.parse(codigo)
    except (SyntaxError, ValueError, RecursionError):
        return None
    mapa = mapa_imports(arvore)
    desloc = _deslocamentos(codigo)
    for no in ast.walk(arvore):
        if not isinstance(no, ast.Call | ast.Attribute | ast.Name):
            continue
        base = no.func if isinstance(no, ast.Call) else no
        nome = (
            nome_pontilhado(base, mapa)
            if isinstance(base, ast.Attribute)
            else mapa.get(getattr(base, "id", ""))
        )
        if (
            not nome
            or not _equivale(nome, api)
            or no.end_lineno is None
            or no.end_col_offset is None
        ):
            continue
        ini = _offset(codigo, desloc, no.lineno, no.col_offset)
        fim = _offset(codigo, desloc, no.end_lineno, no.end_col_offset)
        alvo = codigo[ini:fim]
        if not 4 <= len(alvo) <= 200 or alvo.count("\n") > 2:
            continue
        return {
            "left_context": codigo[:ini],
            "target": alvo,
            "right_context": codigo[fim:],
            "api": api,
        }
    return None


def eh_metodo(api: str) -> bool:
    p = api.split(".")
    return len(p) >= 3 and (p[1] == "Tensor" or p[-2][:1].isupper())


def prompt_de(api: str, doc: str) -> str:
    if eh_metodo(api):
        p = api.split(".")
        return PROMPT_METODO.format(nome=p[-1], classe=p[-2], api=api, doc=doc[:500])
    return PROMPT.format(api=api, doc=doc[:500])


def extrair_codigo(texto: str) -> str:
    if "```" not in texto:
        return texto.strip()
    parte = texto.split("```", 2)[1]
    return parte.removeprefix("python").strip("\n")


def candidato(codigo: str, api: str) -> dict | None:
    try:
        arvore = ast.parse(codigo)
    except (SyntaxError, ValueError, RecursionError):
        return None
    mapa = mapa_imports(arvore)
    desloc = _deslocamentos(codigo)
    for no in ast.walk(arvore):
        if not isinstance(no, ast.Call) or no.end_lineno is None or no.end_col_offset is None:
            continue
        if nome_pontilhado(no.func, mapa) != api:
            continue
        ini = _offset(codigo, desloc, no.lineno, no.col_offset)
        fim = _offset(codigo, desloc, no.end_lineno, no.end_col_offset)
        alvo = codigo[ini:fim]
        if not 8 <= len(alvo) <= 200 or alvo.count("\n") > 2:
            return None
        return {
            "left_context": codigo[:ini],
            "target": alvo,
            "right_context": codigo[fim:],
            "api": api,
        }
    return None


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--amostra", type=int, default=0)
    ap.add_argument("--passe", type=int, default=1)
    args = ap.parse_args()
    SAIDA.mkdir(parents=True, exist_ok=True)
    g30, g15, alvos = conjunto_de_contaminacao(CACHE)
    tok = AutoTokenizer.from_pretrained(MODELO)
    tok.padding_side = "left"
    modelo = AutoModelForCausalLM.from_pretrained(MODELO, dtype=torch.bfloat16, device_map="cuda")
    for versao in VERSOES:
        docs = carregar_docs(CACHE, versao)
        nome = versao.replace(".", "_")
        pre = {1: "", 2: "p2_", 3: "p3_"}[args.passe]
        saida, rej = SAIDA / f"sintetico_{pre}{nome}.jsonl", SAIDA / f"rejeicoes_{pre}{nome}.json"
        feitos: set[tuple[str, int]] = set()
        if saida.exists():
            for linha in saida.read_text().splitlines():
                d = json.loads(linha)
                feitos.add((d["api"], d["amostra"]))
        tentados_path = SAIDA / f"tentados_{pre}{nome}.jsonl"
        tentados: set[tuple[str, int]] = set()
        if tentados_path.exists():
            tentados = {tuple(json.loads(x)) for x in tentados_path.read_text().splitlines()}
        motivos: dict[str, int] = json.loads(rej.read_text()) if rej.exists() else {}
        if args.passe == 1:
            trabalho = [(a, i) for a in docs for i in range(POR_DOC) if (a, i) not in tentados]
        else:  # passadas 2 e 3: só documentos sem trecho aceito nas anteriores, até 3 tentativas
            anteriores = [f"sintetico_{nome}.jsonl"] + (
                [f"sintetico_p2_{nome}.jsonl"] if args.passe == 3 else []
            )
            aceitos1 = {
                json.loads(x)["api"]
                for f in anteriores
                for x in (SAIDA / f).read_text().splitlines()
            }
            trabalho = [
                (a, i)
                for a in docs
                if a not in aceitos1
                for i in range(3)
                if (a, i) not in tentados
            ]
        if args.amostra:
            trabalho = trabalho[: args.amostra]
        t0, n_ok = time.time(), 0
        for ini in range(0, len(trabalho), LOTE):
            lote = trabalho[ini : ini + LOTE]
            prompts = [
                tok.apply_chat_template(
                    [{"role": "user", "content": prompt_de(a, docs[a])}],
                    tokenize=False,
                    add_generation_prompt=True,
                )
                for a, _ in lote
            ]
            torch.manual_seed(hash((versao, ini, args.passe)) % (2**31))
            ent = tok(prompts, return_tensors="pt", padding=True).to("cuda")
            with torch.inference_mode():
                out = modelo.generate(
                    **ent,
                    max_new_tokens=MAX_NOVOS,
                    do_sample=True,
                    temperature=0.7,
                    top_p=0.95,
                    pad_token_id=tok.eos_token_id,
                )
            textos = tok.batch_decode(
                out[:, ent["input_ids"].shape[-1] :], skip_special_tokens=True
            )
            with saida.open("a") as f, tentados_path.open("a") as ft:
                for (a, i), t in zip(lote, textos, strict=True):
                    ft.write(json.dumps([a, i]) + "\n")
                    codigo = extrair_codigo(t)
                    c = (candidato_metodo if eh_metodo(a) else candidato)(codigo, a)
                    if c is None and args.passe == 3:
                        c = candidato_flex(codigo, a)
                    motivo = "sem_chamada_valida" if c is None else contaminado(c, g30, g15, alvos)
                    if motivo:
                        motivos[motivo] = motivos.get(motivo, 0) + 1
                        continue
                    assert c is not None
                    f.write(json.dumps({**c, "amostra": i, "versao": versao}) + "\n")
                    n_ok += 1
                f.flush()
            rej.write_text(json.dumps(motivos))
            fim_lote = ini + len(lote)
            print(
                f"{versao} {fim_lote}/{len(trabalho)} aceitos={n_ok} {(time.time() - t0) / fim_lote:.2f}s/trecho",
                flush=True,
            )
        print("FIM", versao, motivos, flush=True)
        if args.amostra:
            break


if __name__ == "__main__":
    main()
