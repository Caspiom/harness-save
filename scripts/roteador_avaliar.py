"""Aplica os roteadores R1 a R4 (plano do roteador) às pontuações e mede nas 31 tarefas.

Uso: uv run python scripts/roteador_avaliar.py
τ de R3 é escolhido no dev; as demais regras não têm parâmetros livres.
"""

import json
from math import comb
from pathlib import Path

from save.roteamento.roteadores import (
    PRIORIDADE,
    auroc,
    escolher_tau,
    r1_voto,
    r2_confianca,
    r3_cascata,
    r4_cruzada,
)

R = Path("resultados/roteador_2026-10")
TAMANHO = {"0_5b": 0.5, "1_5b": 1.5, "3b": 3.0, "7b": 7.0}


def carregar(c: str):
    d = json.loads((R / f"pontuacoes_{c}.json").read_text())
    auto = {m: {t: d["cruz"][m][t][m] for t in d["cruz"][m]} for m in PRIORIDADE}
    return d["cand"], d["ok"], auto, d["cruz"]


def sinais(a: set, b: set) -> tuple[int, int, float]:
    x, y = len(a - b), len(b - a)
    n = x + y
    p = min(1.0, 2 * sum(comb(n, i) for i in range(min(x, y) + 1)) / 2**n) if n else 1.0
    return x, y, round(p, 3)


def rotear(cand, ok, auto, cruz, tau):
    tarefas = sorted(cand["7b"])
    escolhas = {"R1": {}, "R2": {}, "R3": {}, "R4": {}}
    custo = {"R3": []}
    for t in tarefas:
        escolhas["R1"][t] = r1_voto(t, cand)
        escolhas["R2"][t] = r2_confianca(t, auto)
        m3, rodaram = r3_cascata(t, auto, tau)
        escolhas["R3"][t] = m3
        custo["R3"].append(sum(TAMANHO[m] for m in rodaram))
        escolhas["R4"][t] = r4_cruzada(t, cand, cruz)
    resolvidas = {r: {t for t, m in e.items() if ok[m][t]} for r, e in escolhas.items()}
    return tarefas, resolvidas, custo


cand_d, ok_d, auto_d, cruz_d = carregar("dev")
cand_f, ok_f, auto_f, cruz_f = carregar("final")
tarefas_d = sorted(cand_d["7b"])
tau = escolher_tau(tarefas_d, auto_d, ok_d)
saida: dict = {"tau_dev": tau}

for nome, (cand, ok, auto, cruz) in {
    "dev": (cand_d, ok_d, auto_d, cruz_d),
    "final": (cand_f, ok_f, auto_f, cruz_f),
}.items():
    tarefas, resolvidas, custo = rotear(cand, ok, auto, cruz, tau)
    unico = {m: {t for t in tarefas if ok[m][t]} for m in PRIORIDADE}
    oraculo = set().union(*unico.values())
    aleatorio = sum(len(v) for v in unico.values()) / 4
    res: dict = {
        "n_tarefas": len(tarefas),
        "isolados": {m: len(v) for m, v in unico.items()},
        "oraculo": len(oraculo),
        "aleatorio_esperado": aleatorio,
        "roteadores": {},
    }
    for r, v in resolvidas.items():
        custo_r = sum(custo["R3"]) / len(tarefas) if r == "R3" else 12.0
        res["roteadores"][r] = {
            "resolvidas": len(v),
            "custo_bilhoes_parametros": round(custo_r, 2),
            "contra_7b_ganhas_perdidas_p": sinais(v, unico["7b"]),
            "contra_1_5b_ganhas_perdidas_p": sinais(v, unico["1_5b"]),
        }
    res["auroc_autopontuacao"] = {
        m: auroc([auto[m][t] for t in tarefas], [ok[m][t] for t in tarefas]) for m in PRIORIDADE
    }
    saida[nome] = res
    print(nome, json.dumps(res, indent=1, ensure_ascii=False))

(R / "resultado.json").write_text(json.dumps(saida, indent=1, ensure_ascii=False))
