# ruff: noqa: E501
"""Plano do RAG com exemplos de uso: U1 (descrição+trecho), U2 (só trecho) e U3 (exata+trecho) nas 31 tarefas.

Uso: HF_HOME=... uv run python -m scripts.rag_exemplos_jusante
"""

import json
import re
from dataclasses import replace
from pathlib import Path

from save.backends.transformers_ import TransformersBackend
from save.corpus.construir import carregar_docs
from save.experimentos.melhoria import executar_fim_recuperado, executar_variante
from scripts.recuperador_proprio_executar import tarefas_e_apis

LOGS = Path.home() / "Projetos/TRM-Experimentos/logs"
ADAPT = Path.home() / "models/adaptadores"
R = Path("resultados/recuperador_proprio_2026-10")
LIM = 250


def caminho(log: str, rotulo: str) -> str:
    return re.search(
        rf"PRONTO {re.escape(rotulo)} (\S+)", (LOGS / log).read_text(errors="ignore")
    ).group(1)  # type: ignore[union-attr]


def trecho(r: dict) -> str:
    """Imports do código gerado + linha da chamada + a seguinte, até 250 caracteres."""
    codigo = r["left_context"] + r["target"] + r["right_context"]
    linhas = codigo.splitlines()
    primeira = r["target"].splitlines()[0]
    idx = next((i for i, ln in enumerate(linhas) if primeira in ln), None)
    if idx is None:
        return r["target"][:LIM]
    imports = [ln for ln in linhas[:idx] if ln.strip().startswith(("import ", "from "))]
    corpo = linhas[idx : idx + 2]
    while imports and len("\n".join([*imports, *corpo])) > LIM:
        imports.pop(0)
    return "\n".join([*imports, *corpo])[:LIM]


def banco() -> dict[str, str]:
    saida: dict[str, str] = {}
    for suf in ("", "p2_", "p3_"):
        for linha in (R / f"sintetico_{suf}2_0_0.jsonl").read_text().splitlines():
            r = json.loads(linha)
            if r["api"] not in saida:
                saida[r["api"]] = trecho(r)
    return saida


ADAPTADORES = [
    ("1_5b", caminho("baixar_pequenos.log", "1.5B"), ADAPT / "peq-1_5b-final"),
    (
        "7b-instruct",
        re.search(
            r"PRONTO (\S+)", (LOGS / "download_qwen_coder.log").read_text(errors="ignore")
        ).group(1),
        ADAPT / "melhoria-final-fim",
    ),  # type: ignore[union-attr]
    ("7b-base", caminho("baixar_novos.log", "7B-base"), ADAPT / "base-7b-final"),
    ("14b", caminho("baixar_novos.log", "14B"), ADAPT / "g14b-final"),
]


def main() -> None:
    tarefas, apis_alvo = tarefas_e_apis("final")
    docs = carregar_docs(Path("dados/tarefas"), "2.0.0")
    ex = banco()
    top3 = {k: v[:3] for k, v in json.loads((R / "v2_top10_final.json").read_text()).items()}
    print(
        "BANCO",
        len(ex),
        "APIs com trecho; APIs-alvo sem trecho:",
        sum(1 for t in tarefas if False),
        flush=True,
    )
    u1 = [
        [docs[a][:350] + ("\nExemplo:\n" + ex[a] if a in ex else "") for a in top3[t.id_tarefa]]
        for t in tarefas
    ]
    u2 = [[ex[a] if a in ex else docs[a][:350] for a in top3[t.id_tarefa]] for t in tarefas]
    # U3: documento exato + trecho da API-alvo, pelo caminho A4 (mesmo formato da referência 82)
    t3 = [
        replace(t, observacao=t.observacao + ("\nExemplo:\n" + ex[a] if a in ex else ""))
        for t, a in zip(tarefas, apis_alvo, strict=True)
    ]
    for nome, modelo_id, adaptador in ADAPTADORES:
        backend = TransformersBackend(modelo_id, semente=0, adaptador=str(adaptador))
        d = Path("resultados/melhoria_2026-10")
        for u in ("U1", "U2", "U3"):
            exec_ = f"final-ex-{u}-{nome}"
            if u == "U3":
                caminho_t = executar_variante(t3, backend, "A4", diretorio=d, execucao=exec_)
            else:
                caminho_t = executar_fim_recuperado(
                    tarefas,
                    u1 if u == "U1" else u2,
                    backend,
                    diretorio=d,
                    execucao=exec_,
                    limite=1000,
                )
            ok: dict[str, bool] = {}
            for linha in caminho_t.read_text().splitlines():
                x = json.loads(linha)
                ok[x["id_tarefa"]] = ok.get(x["id_tarefa"], False) or x["ok"]
            print(
                f"RESULTADO final-ex-{u}-{nome}: final {sum(ok.values())}/{len(ok)} | {caminho_t}",
                flush=True,
            )
        backend.descarregar()
    print("PRONTO", flush=True)


if __name__ == "__main__":
    main()
