# ruff: noqa: E501
"""Plano da variação entre sementes: avalia o adaptador de semente S nos cenários A, B e C (31 tarefas), retomável.

Uso (HF_HOME=...):
  uv run python -m scripts.sementes caminho <1_5b|7b-base>          # imprime o caminho do modelo base
  uv run python -m scripts.sementes avaliar <1_5b|7b-base> <semente>
"""

import json
import sys
from pathlib import Path

from save.backends.transformers_ import TransformersBackend
from save.corpus.construir import carregar_docs
from save.experimentos.melhoria import executar_fim_recuperado, executar_variante
from save.tarefas.libevolution import carregar_tarefas_libevolution
from scripts.rag_exemplos_jusante import ADAPTADORES

SAIDA = Path("resultados/sementes_2026-11")
TEL = SAIDA / "telemetria"
R = Path("resultados/recuperador_proprio_2026-10")
ADAPT = Path.home() / "models/adaptadores"


def modelo_de(nome: str) -> str:
    return next(m for n, m, _ in ADAPTADORES if n == nome)


def resumo(caminho: Path) -> dict:
    ok: dict[str, bool] = {}
    for linha in caminho.read_text().splitlines():
        x = json.loads(linha)
        ok[x["id_tarefa"]] = ok.get(x["id_tarefa"], False) or x["ok"]
    return {"acertos": sum(ok.values()), "n": len(ok), "por_tarefa": ok, "telemetria": str(caminho)}


def avaliar(nome: str, semente: str) -> None:
    SAIDA.mkdir(parents=True, exist_ok=True)
    TEL.mkdir(parents=True, exist_ok=True)
    adaptador = ADAPT / f"sem{semente}-{nome}-final"
    tarefas = carregar_tarefas_libevolution(versao="2_0_0", baixar=False, limite_observacao=500)
    exatas = carregar_tarefas_libevolution(versao="2_0_0", baixar=False, limite_observacao=1000)
    docs = carregar_docs(Path("dados/tarefas"), "2.0.0")
    top3 = {k: v[:3] for k, v in json.loads((R / "v2_top10_final.json").read_text()).items()}
    docs_c = [[docs[a][:350] for a in top3[t.id_tarefa]] for t in tarefas]
    backend = None
    for cen in ("A", "B", "C"):
        arq = SAIDA / f"{nome}_s{semente}_{cen}.json"
        if arq.exists():
            print("JA_EXISTE", arq, flush=True)
            continue
        if backend is None:
            backend = TransformersBackend(modelo_de(nome), semente=0, adaptador=str(adaptador))
        ex = f"sem-{nome}-s{semente}-{cen}"
        if cen == "A":
            c = executar_variante(tarefas, backend, "A4", diretorio=TEL, execucao=ex)
        elif cen == "B":
            c = executar_variante(
                exatas, backend, "A4", diretorio=TEL, execucao=ex, limite_direita=8000
            )
        else:
            c = executar_fim_recuperado(
                tarefas,
                docs_c,
                backend,
                diretorio=TEL,
                execucao=ex,
                limite=1000,
                limite_direita=8000,
            )
        r = resumo(c)
        arq.write_text(json.dumps(r))
        print(f"RESULTADO {nome} s{semente} {cen}: {r['acertos']}/{r['n']}", flush=True)
    if backend is not None:
        backend.descarregar()


if __name__ == "__main__":
    if sys.argv[1] == "caminho":
        print(modelo_de(sys.argv[2]))
    else:
        avaliar(sys.argv[2], sys.argv[3])
