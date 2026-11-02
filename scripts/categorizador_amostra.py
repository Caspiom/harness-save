# ruff: noqa: E501
"""Plano do categorizador: amostra de 800 exemplos do corpus para rotular com S1 e S2.

Estratificada por versão (100 por versão, ≤ 3 por API), semente 0; remove exemplos que
compartilhem 30 tokens com os exemplos reais de treino dos adaptadores; divisão 70/30 por API.
"""

import json
import random
from collections import defaultdict
from pathlib import Path

from save.corpus.construir import tokens
from save.especializacao.dados import carregar_exemplos_treino

SAIDA = Path("resultados/categorizador_2026-11")


def janelas(e: dict) -> set[int]:
    tk = tokens(e["left_context"] + e["target"] + e["right_context"])
    return {hash(tuple(tk[i : i + 30])) for i in range(len(tk) - 29)}


def main() -> None:
    SAIDA.mkdir(parents=True, exist_ok=True)
    treino: set[int] = set()
    for e in carregar_exemplos_treino():
        treino |= janelas(e)
    corpus = [
        json.loads(x)
        for x in Path("resultados/corpus_2026-10/corpus.jsonl").read_text().splitlines()
        if x.strip()
    ]
    limpos = [e for e in corpus if not (janelas(e) & treino)]
    print("corpus", len(corpus), "sem sobreposição com o treino real", len(limpos), flush=True)
    rnd = random.Random(0)
    por_versao: dict[str, list[dict]] = defaultdict(list)
    for e in limpos:
        por_versao[e["versao"]].append(e)
    amostra: list[dict] = []
    for v in sorted(por_versao):
        rnd.shuffle(por_versao[v])
        usados: dict[str, int] = defaultdict(int)
        escolhidos = []
        for e in por_versao[v]:
            if usados[e["api"]] >= 3:
                continue
            usados[e["api"]] += 1
            escolhidos.append(e)
            if len(escolhidos) == 100:
                break
        print(v, len(escolhidos), flush=True)
        amostra += escolhidos
    apis = sorted({e["api"] for e in amostra})
    rnd.shuffle(apis)
    teste = set(apis[int(0.7 * len(apis)) :])
    for e in amostra:
        e["split"] = "val" if e["api"] in teste else "treino"
    (SAIDA / "amostra.jsonl").write_text("\n".join(json.dumps(e) for e in amostra) + "\n")
    print(
        "TOTAL",
        len(amostra),
        {s: sum(e["split"] == s for e in amostra) for s in ("treino", "val")},
        flush=True,
    )


if __name__ == "__main__":
    main()
