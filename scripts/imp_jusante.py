# ruff: noqa: E501
"""Plano do contexto longo, Fase B: jusante dos 4 adaptadores ANTIGOS com o recuperador de consulta com imports (direita 8.000)."""

import json
import sys
from pathlib import Path

from save.backends.transformers_ import TransformersBackend
from save.corpus.construir import carregar_docs
from save.experimentos.melhoria import executar_fim_recuperado
from save.tarefas.libevolution import carregar_tarefas_libevolution
from scripts.rag_exemplos_jusante import ADAPTADORES

R = Path("resultados/recuperador_proprio_2026-10")


def main() -> None:
    tarefas = carregar_tarefas_libevolution(versao="2_0_0", baixar=False, limite_observacao=500)
    docs = carregar_docs(Path("dados/tarefas"), "2.0.0")
    arq = sys.argv[1] if len(sys.argv) > 1 else "imp_top10_final.json"
    pre = sys.argv[2] if len(sys.argv) > 2 else "imp"
    top3 = {k: v[:3] for k, v in json.loads((R / arq).read_text()).items()}
    docs_i = [[docs[a][:350] for a in top3[t.id_tarefa]] for t in tarefas]
    for nome, modelo_id, adaptador in ADAPTADORES:
        backend = TransformersBackend(modelo_id, semente=0, adaptador=str(adaptador))
        caminho_t = executar_fim_recuperado(
            tarefas,
            docs_i,
            backend,
            diretorio=Path("resultados/melhoria_2026-10"),
            execucao=f"final-{pre}-{nome}",
            limite=1000,
            limite_direita=8000,
        )
        ok: dict[str, bool] = {}
        for linha in caminho_t.read_text().splitlines():
            x = json.loads(linha)
            ok[x["id_tarefa"]] = ok.get(x["id_tarefa"], False) or x["ok"]
        print(
            f"RESULTADO final-imp-{nome}: final {sum(ok.values())}/{len(ok)} | {caminho_t}",
            flush=True,
        )
        backend.descarregar()
    print("PRONTO", flush=True)


if __name__ == "__main__":
    main()
