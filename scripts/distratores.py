# ruff: noqa: E501
"""Plano dos distratores: avalia o adaptador treinado com listas simuladas de documentos (cenários A e C), retomável.

Uso (HF_HOME=...):
  uv run python -m scripts.distratores avaliar <1_5b|7b-base> <semente>
Adaptador: ~/models/adaptadores/dis<semente>-<nome>-final. Resultados em resultados/distratores_2026-11/.
"""

import json
import sys
from pathlib import Path

from save.backends.transformers_ import TransformersBackend
from save.corpus.construir import carregar_docs
from save.experimentos.melhoria import executar_fim_recuperado, executar_variante
from save.tarefas.libevolution import carregar_tarefas_libevolution
from scripts.sementes import modelo_de, resumo

SAIDA = Path("resultados/distratores_2026-11")
TEL = SAIDA / "telemetria"
R = Path("resultados/recuperador_proprio_2026-10")
ADAPT = Path.home() / "models/adaptadores"


def avaliar(nome: str, semente: str) -> None:
    SAIDA.mkdir(parents=True, exist_ok=True)
    TEL.mkdir(parents=True, exist_ok=True)
    tarefas = carregar_tarefas_libevolution(versao="2_0_0", baixar=False, limite_observacao=500)
    docs = carregar_docs(Path("dados/tarefas"), "2.0.0")
    top3 = {k: v[:3] for k, v in json.loads((R / "v2_top10_final.json").read_text()).items()}
    docs_c = [[docs[a][:350] for a in top3[t.id_tarefa]] for t in tarefas]
    backend = None
    for cen in ("A", "C"):
        arq = SAIDA / f"{nome}_s{semente}_{cen}.json"
        if arq.exists():
            print("JA_EXISTE", arq, flush=True)
            continue
        if backend is None:
            backend = TransformersBackend(
                modelo_de(nome), semente=0, adaptador=str(ADAPT / f"dis{semente}-{nome}-final")
            )
        ex = f"dis-{nome}-s{semente}-{cen}"
        if cen == "A":
            c = executar_variante(tarefas, backend, "A4", diretorio=TEL, execucao=ex)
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
    avaliar(sys.argv[2], sys.argv[3])
