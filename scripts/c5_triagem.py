# ruff: noqa: E501
"""C5 (Etapa C): triagem local ou fronteira com sinais da própria resposta local (sem GPU, sem geração nova).

Pré-registro: docs/PLANO-etapa-c-2026-11-08.md, seção 10. Uso: uv run python -m scripts.c5_triagem
Saída: resultados/etapa_c_2026-11/c5_triagem.json
"""

import json
from pathlib import Path

R = Path("resultados/roteador_2026-10")
SAIDA = Path("resultados/etapa_c_2026-11")
PASSO_ZERO = Path("resultados/passo_zero_2026-10/2026-10-22_passo_zero_versao_01.jsonl")
MODELOS = ["7b", "3b", "1_5b", "0_5b"]


def carregar(conj: str) -> dict:
    d = json.loads((R / f"pontuacoes_{conj}.json").read_text())
    ids = list(d["ok"]["7b"])
    sinais = {}
    for t in ids:
        s1 = d["cruz"]["7b"][t]["7b"]
        resp7 = d["cand"]["7b"][t]
        s2 = sum(d["cand"][m][t] == resp7 for m in MODELOS) / len(MODELOS)
        sinais[t] = {"S1": s1, "S2": s2, "ok": bool(d["ok"]["7b"][t])}
    return sinais


def b2_final() -> tuple[dict[str, bool], dict[str, int]]:
    ok: dict[str, bool] = {}
    tok: dict[str, int] = {}
    for linha in PASSO_ZERO.read_text().splitlines():
        r = json.loads(linha)
        if r["braco"] != "b2" or r["versao_alvo"] != "2.0.0":
            continue
        ok[r["id_tarefa"]] = ok.get(r["id_tarefa"], False) or bool(r["ok"])
        tok[r["id_tarefa"]] = tok.get(r["id_tarefa"], 0) + r["tokens_entrada"]
    return ok, tok


def auroc(pos: list[float], neg: list[float]) -> float:
    if not pos or not neg:
        return float("nan")
    s = sum((p > n) + 0.5 * (p == n) for p in pos for n in neg)
    return s / (len(pos) * len(neg))


def escolher_tau(dev: dict, sinal: str, alvo: float = 0.90):
    """Menor tau com precisão >= alvo entre as respostas aceitas (maior cobertura)."""
    for tau in sorted({v[sinal] for v in dev.values()}):
        aceitos = [v for v in dev.values() if v[sinal] >= tau]
        if aceitos and sum(v["ok"] for v in aceitos) / len(aceitos) >= alvo:
            return tau
    return None


def avaliar(final: dict, b2: dict, tok: dict, sinal: str, tau: float) -> dict:
    ids = list(final)
    aceitos = [t for t in ids if final[t][sinal] >= tau]
    acertos = sum(final[t]["ok"] if t in aceitos else b2[t] for t in ids)
    tokens_b2 = sum(tok[t] for t in ids if t not in aceitos)
    return {
        "tau": tau, "atendidas_localmente": len(aceitos), "cobertura_pct": round(100 * len(aceitos) / len(ids), 1),
        "acertos_sistema": acertos, "acertos_locais_entre_aceitos": sum(final[t]["ok"] for t in aceitos),
        "tokens_b2_gastos_pct": round(100 * tokens_b2 / sum(tok[t] for t in ids), 1),
    }


def main() -> None:
    SAIDA.mkdir(parents=True, exist_ok=True)
    dev, final = carregar("dev"), carregar("final")
    b2, tok = b2_final()
    ids = list(final)
    ref = {
        "b2_sozinho": sum(b2[t] for t in ids),
        "local_7b_sozinho": sum(final[t]["ok"] for t in ids),
        "oraculo_triagem": sum(final[t]["ok"] or b2[t] for t in ids),
        "oraculo_cobertura_pct": round(100 * sum(final[t]["ok"] for t in ids) / len(ids), 1),
    }
    saida: dict = {"referencias_31": ref, "sinais": {}}
    for sinal in ("S1", "S2"):
        au = {
            "dev": round(auroc([v[sinal] for v in dev.values() if v["ok"]], [v[sinal] for v in dev.values() if not v["ok"]]), 3),
            "final": round(auroc([v[sinal] for v in final.values() if v["ok"]], [v[sinal] for v in final.values() if not v["ok"]]), 3),
        }
        tau = escolher_tau(dev, sinal)
        res = {"auroc": au, "tau_dev": tau}
        if tau is not None:
            res["resultado_31"] = avaliar(final, b2, tok, sinal, tau)
            r31 = res["resultado_31"]
            res["funciona"] = r31["acertos_sistema"] >= ref["b2_sozinho"] - 1 and r31["cobertura_pct"] >= 30
        else:
            res["funciona"] = False
        curva = []
        for t in sorted({v[sinal] for v in final.values()}):
            a = avaliar(final, b2, tok, sinal, t)
            curva.append({k: a[k] for k in ("tau", "cobertura_pct", "acertos_sistema", "tokens_b2_gastos_pct")})
        res["curva_exploratoria_31"] = curva
        saida["sinais"][sinal] = res
    (SAIDA / "c5_triagem.json").write_text(json.dumps(saida, ensure_ascii=False, indent=1))
    print(json.dumps({"ref": ref, **{s: {k: v for k, v in r.items() if k != "curva_exploratoria_31"} for s, r in saida["sinais"].items()}}, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
