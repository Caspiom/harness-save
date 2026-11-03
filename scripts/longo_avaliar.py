# ruff: noqa: E501
"""Plano do contexto longo, Fase A: avalia o adaptador novo (long-<nome>) nos cenários (a) exata e (b) recuperador V1@4.

Uso: HF_HOME=... uv run python -m scripts.longo_avaliar <nome>   (nome: 1_5b | 7b-instruct | 7b-base | 14b)
"""

import json
import sys
from pathlib import Path

from save.backends.transformers_ import TransformersBackend
from save.corpus.construir import carregar_docs
from save.experimentos.melhoria import executar_fim_recuperado, executar_variante
from save.tarefas.libevolution import carregar_tarefas_libevolution
from scripts.rag_exemplos_jusante import ADAPT, ADAPTADORES

R = Path("resultados/recuperador_proprio_2026-10")
DIREITA = 8000


def main() -> None:
    alvo = sys.argv[1]
    nome, modelo_id, _ = next(a for a in ADAPTADORES if a[0] == alvo)
    tarefas = carregar_tarefas_libevolution(versao="2_0_0", baixar=False, limite_observacao=500)
    exatas = carregar_tarefas_libevolution(versao="2_0_0", baixar=False, limite_observacao=1000)
    docs350 = carregar_docs(Path("dados/tarefas"), "2.0.0")
    top3 = {k: v[:3] for k, v in json.loads((R / "v2_top10_final.json").read_text()).items()}
    docs_b = [[docs350[a][:350] for a in top3[t.id_tarefa]] for t in tarefas]
    d = Path("resultados/melhoria_2026-10")
    backend = TransformersBackend(modelo_id, semente=0, adaptador=str(ADAPT / f"long-{nome}-final"))
    for cen in ("a", "b"):
        exec_ = f"final-lng-{cen}-{nome}"
        if cen == "a":
            caminho_t = executar_variante(
                exatas, backend, "A4", diretorio=d, execucao=exec_, limite_direita=DIREITA
            )
        else:
            caminho_t = executar_fim_recuperado(
                tarefas,
                docs_b,
                backend,
                diretorio=d,
                execucao=exec_,
                limite=1000,
                limite_direita=DIREITA,
            )
        ok: dict[str, bool] = {}
        maior = truncadas = 0
        for linha in caminho_t.read_text().splitlines():
            x = json.loads(linha)
            ok[x["id_tarefa"]] = ok.get(x["id_tarefa"], False) or x["ok"]
            maior = max(maior, x.get("tokens_entrada") or 0)
            truncadas += bool(x.get("truncada"))
        print(
            f"RESULTADO final-lng-{cen}-{nome}: final {sum(ok.values())}/{len(ok)} | maior_prompt {maior} tokens | truncadas {truncadas} | {caminho_t}",
            flush=True,
        )
    backend.descarregar()
    print("PRONTO", nome, flush=True)


if __name__ == "__main__":
    main()
