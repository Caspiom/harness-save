# ruff: noqa: E501
"""Plano do Qwen3.5-9B: P1 (sem treino, recuperação) e avaliações do ajuste fino (P2), retomável por arquivo.

Uso (HF_HOME=...):
  uv run python -m scripts.qwen35 rag <dev|final>                  # P1: 9B sem treino, documentos recuperados
  uv run python -m scripts.qwen35 avaliar <dev|final> <exata|rag>  # P2: adaptador q35-chat-<conj>
"""

import json
import sys
from dataclasses import replace
from pathlib import Path

from huggingface_hub import snapshot_download

from save.backends.transformers_ import TransformersBackend
from save.corpus.construir import carregar_docs
from save.especializacao.dados import _excluido
from save.experimentos.melhoria import executar_variante
from save.tarefas.libevolution import carregar_tarefas_libevolution

SAIDA = Path("resultados/qwen35_2026-11")
TEL = SAIDA / "telemetria"
R = Path("resultados/recuperador_proprio_2026-10")
ADAPT = Path.home() / "models/adaptadores"
VERSAO = {"dev": "1.10.0", "final": "2.0.0"}


def tarefas_de(conj: str, recuperadas: bool):
    if conj == "dev":
        t = carregar_tarefas_libevolution(
            versao="1_10_0", baixar=False, limite_observacao=500, excluir_api=_excluido
        )
        top = json.loads((R / "v2_dev.json").read_text())["V1"]["4_top10"]
    else:
        t = carregar_tarefas_libevolution(versao="2_0_0", baixar=False, limite_observacao=500)
        top = json.loads((R / "v2_top10_final.json").read_text())
    if not recuperadas:
        return t
    docs = carregar_docs(Path("dados/tarefas"), VERSAO[conj])
    return [
        replace(x, observacao="\n".join(docs[a][:350] for a in top[x.id_tarefa][:3])) for x in t
    ]


def executar(chave: str, conj: str, recuperadas: bool, adaptador: str | None) -> None:
    arq = SAIDA / f"{chave}.json"
    if arq.exists():
        print("JA_EXISTE", arq, flush=True)
        return
    SAIDA.mkdir(parents=True, exist_ok=True)
    TEL.mkdir(parents=True, exist_ok=True)
    modelo = snapshot_download("Qwen/Qwen3.5-9B")
    backend = TransformersBackend(
        modelo,
        semente=0,
        chat_kwargs={"enable_thinking": False},
        classe_modelo="image_text",
        adaptador=adaptador,
    )
    caminho = executar_variante(
        tarefas_de(conj, recuperadas), backend, "A1", diretorio=TEL, execucao=chave, max_tokens=512
    )
    por: dict[str, list[dict]] = {}
    for linha in caminho.read_text().splitlines():
        r = json.loads(linha)
        por.setdefault(r["id_tarefa"], []).append(r)
    ok = {i: any(x["ok"] for x in v) for i, v in por.items()}
    res = {
        "acertos": sum(ok.values()),
        "n": len(ok),
        "primeira_tentativa": sum(v[0]["ok"] for v in por.values()),
        "truncadas": sum(bool(x.get("truncada")) for v in por.values() for x in v),
        "maior_prompt": max(x.get("tokens_entrada") or 0 for v in por.values() for x in v),
        "por_tarefa": ok,
        "telemetria": str(caminho),
    }
    arq.write_text(json.dumps(res))
    print(
        f"RESULTADO {chave}: {res['acertos']}/{res['n']} | 1ª tentativa {res['primeira_tentativa']} | truncadas {res['truncadas']} | maior_prompt {res['maior_prompt']}",
        flush=True,
    )
    backend.descarregar()


if __name__ == "__main__":
    if sys.argv[1] == "rag":
        executar(f"p1_{sys.argv[2]}", sys.argv[2], True, None)
    else:
        conj, cen = sys.argv[2], sys.argv[3]
        executar(f"p2_{conj}_{cen}", conj, cen == "rag", str(ADAPT / f"q35-chat-{conj}"))
