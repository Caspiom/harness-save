# ruff: noqa: E501
"""Plano da janela completa: W1r, W1 e W2 nas 31 tarefas (contexto à direita de 8.000 caracteres).

Uso: HF_HOME=... uv run python -m scripts.janela_jusante
"""

import json
from pathlib import Path

from save.backends.transformers_ import TransformersBackend
from save.corpus.construir import carregar_docs
from save.experimentos.melhoria import executar_fim_recuperado, executar_variante
from save.tarefas.libevolution import carregar_tarefas_libevolution
from scripts.rag_exemplos_jusante import ADAPTADORES

R = Path("resultados/recuperador_proprio_2026-10")
DIREITA = 8000


def main() -> None:
    tarefas = carregar_tarefas_libevolution(versao="2_0_0", baixar=False, limite_observacao=500)
    exatas = carregar_tarefas_libevolution(versao="2_0_0", baixar=False, limite_observacao=1000)
    docs350 = carregar_docs(Path("dados/tarefas"), "2.0.0")
    docs1000 = carregar_docs(Path("dados/tarefas"), "2.0.0", limite=1000)
    top3 = {k: v[:3] for k, v in json.loads((R / "v2_top10_final.json").read_text()).items()}
    w1r = [[docs350[a][:350] for a in top3[t.id_tarefa]] for t in tarefas]
    w1 = [[docs1000[a] for a in top3[t.id_tarefa]] for t in tarefas]
    d = Path("resultados/melhoria_2026-10")
    for nome, modelo_id, adaptador in ADAPTADORES:
        backend = TransformersBackend(modelo_id, semente=0, adaptador=str(adaptador))
        for w in ("W1r", "W1", "W2"):
            exec_ = f"final-jan-{w}-{nome}"
            if w == "W2":
                caminho_t = executar_variante(
                    exatas, backend, "A4", diretorio=d, execucao=exec_, limite_direita=DIREITA
                )
            else:
                caminho_t = executar_fim_recuperado(
                    tarefas,
                    w1r if w == "W1r" else w1,
                    backend,
                    diretorio=d,
                    execucao=exec_,
                    limite=1000,
                    limite_direita=DIREITA,
                )
            ok: dict[str, bool] = {}
            maior = 0
            truncadas = 0
            for linha in caminho_t.read_text().splitlines():
                x = json.loads(linha)
                ok[x["id_tarefa"]] = ok.get(x["id_tarefa"], False) or x["ok"]
                maior = max(maior, x.get("tokens_entrada") or 0)
                truncadas += bool(x.get("truncada"))
            print(
                f"RESULTADO final-jan-{w}-{nome}: final {sum(ok.values())}/{len(ok)} | maior_prompt {maior} tokens | truncadas {truncadas} | {caminho_t}",
                flush=True,
            )
        backend.descarregar()
    print("PRONTO", flush=True)


if __name__ == "__main__":
    main()
