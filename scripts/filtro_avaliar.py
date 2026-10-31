"""Avalia o filtro por assinatura (Parte B): escolhida contra gulosa, por adaptador.

Uso: uv run python scripts/filtro_avaliar.py
"""

import json
from math import comb
from pathlib import Path

from save.roteamento.assinatura import escolher, valida

R = Path("resultados/fixacao_2026-10")


def sinais(g: set, c: set) -> tuple[int, int, float]:
    x, y = len(c - g), len(g - c)
    n = x + y
    p = min(1.0, 2 * sum(comb(n, i) for i in range(min(x, y) + 1)) / 2**n) if n else 1.0
    return x, y, round(p, 3)


saida = {}
for arq in sorted(R.glob("filtro_*.json")):
    conjunto, nome = arq.stem.split("_", 2)[1], arq.stem.split("_", 2)[2]
    d = json.loads(arq.read_text())
    gulosa, escolhida, teto, invalidas, aplicaveis = set(), set(), set(), 0, 0
    for t, e in d.items():
        g = e["gulosa"]
        cands = [
            (g["resp"], g["score"], g["ok"]),
            *[(a["resp"], a["score"], a["ok"]) for a in e["amostras"]],
        ]
        ok_de = {}
        for r, _, ok in cands:
            ok_de[r] = ok_de.get(r, False) or ok
        escolha = escolher(g["resp"], [(r, s) for r, s, _ in cands], e["observacao"])
        v = valida(g["resp"], e["observacao"])
        aplicaveis += v is not None
        invalidas += v is False
        if g["ok"]:
            gulosa.add(t)
        if ok_de[escolha]:
            escolhida.add(t)
        if any(ok for _, _, ok in cands):
            teto.add(t)
    saida[f"{conjunto}/{nome}"] = {
        "tarefas": len(d),
        "gulosa": len(gulosa),
        "filtro": len(escolhida),
        "teto_K_mais_1": len(teto),
        "ganhas_perdidas_p": sinais(gulosa, escolhida),
        "gulosas_invalidas": invalidas,
        "filtro_aplicavel": aplicaveis,
    }
    print(conjunto, nome, json.dumps(saida[f"{conjunto}/{nome}"], ensure_ascii=False))
(R / "filtro_resultado.json").write_text(json.dumps(saida, indent=1, ensure_ascii=False))
