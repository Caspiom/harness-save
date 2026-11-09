# ruff: noqa: E501
"""C3 e C4 (Etapa C): varredura da razão de memória e políticas de residência, com tempos medidos no C2.

Usa o ``Pool`` real com relógio simulado (as cargas avançam o relógio pelo tempo medido); nenhum modelo é carregado.
Pré-registro: docs/PLANO-etapa-c-2026-11-08.md, seção 8.

Uso: uv run python -m scripts.c3_c4_simular
Saída: resultados/etapa_c_2026-11/c3_c4_resultados.json e .csv
"""

import csv
import json
import random
import statistics as st
from pathlib import Path

from save.servidor.pool import LRU, Especialista, Pool

SAIDA = Path("resultados/etapa_c_2026-11")
TAM = {"1_5b": 3.1, "7b": 15.28, "14b": 29.69}
CARGA_MS = {"1_5b": 16229, "7b": 85154, "14b": 165386}
DESC_MS = {"1_5b": 162, "7b": 310, "14b": 710}
GER_MS = {("1_5b", "final"): 320, ("1_5b", "dev"): 382, ("7b", "final"): 1102, ("7b", "dev"): 1392, ("14b", "final"): 2125, ("14b", "dev"): 3012}
QUAL = {("1_5b", "final"): 0.61, ("7b", "final"): 0.71, ("14b", "final"): 0.71, ("1_5b", "dev"): 0.44, ("7b", "dev"): 0.53, ("14b", "dev"): 0.65}
PESOS = {"W1": {"1_5b": 0.5, "7b": 0.35, "14b": 0.15}, "W2": {"1_5b": 1 / 3, "7b": 1 / 3, "14b": 1 / 3}}
N, SEMENTES = 2000, 20
RAZOES = [0.31, 0.35, 0.40, 0.50, 0.60, 0.70, 0.80, 0.90, 1.00]
TOTAL = 2 * sum(TAM.values())


class Relogio:
    def __init__(self) -> None:
        self.t = 0.0

    def __call__(self) -> float:
        return self.t


class BackendSim:
    def __init__(self, rel: Relogio, modelo: str) -> None:
        self.nome, self._r, self._m = modelo, rel, modelo

    def carregar(self) -> None:
        self._r.t += CARGA_MS[self._m] / 1000

    def descarregar(self) -> None:
        self._r.t += DESC_MS[self._m] / 1000


def fluxo(carga: str, semente: int) -> list[tuple[str, str]]:
    rng = random.Random(semente)
    versao = rng.choice(["dev", "final"])
    modelos, pesos = zip(*PESOS[carga].items(), strict=True)
    saida = []
    for _ in range(N):
        if rng.random() < 0.1:
            versao = "dev" if versao == "final" else "final"
        saida.append((rng.choices(modelos, pesos)[0], versao))
    return saida


class LFU:
    def escolher_vitima(self, residentes, necessario_gb):
        return min(residentes, key=lambda n: (residentes[n].usos, residentes[n].ultimo_uso, n))


class Qualidade:
    def escolher_vitima(self, residentes, necessario_gb):
        def q(n):
            m, v = n.rsplit("-", 1)
            return (QUAL[(m, v)], residentes[n].ultimo_uso, n)

        return min(residentes, key=q)


class Custo:
    def escolher_vitima(self, residentes, necessario_gb):
        return min(residentes, key=lambda n: (residentes[n].usos * residentes[n].custo_carga_ms, residentes[n].ultimo_uso, n))


class Oraculo:
    """Belady aproximado: remove o residente cujo próximo uso é o mais distante (referência, não implementável)."""

    def __init__(self, nomes: list[str]) -> None:
        self.nomes, self.i = nomes, 0

    def escolher_vitima(self, residentes, necessario_gb):
        def prox(n):
            for j in range(self.i + 1, len(self.nomes)):
                if self.nomes[j] == n:
                    return j
            return len(self.nomes) + 1

        return max(residentes, key=lambda n: (prox(n), n))


def simular(carga: str, razao: float, politica: str, semente: int) -> dict:
    fl = fluxo(carga, semente)
    nomes = [f"{m}-{v}" for m, v in fl]
    rel = Relogio()
    esps = [
        Especialista(f"{m}-{v}", TAM[m], lambda m=m: BackendSim(rel, m))
        for m in TAM
        for v in ("dev", "final")
    ]
    orc = max(razao * TOTAL, TAM["14b"] + 1e-6)
    orac = Oraculo(nomes)
    pol = {"LRU": LRU(), "LFU": LFU(), "qualidade": Qualidade(), "custo": Custo(), "oraculo": orac}[politica]
    pool = Pool(esps, orcamento_gb=orc, politica=pol, relogio=rel)
    ger = 0.0
    for i, ((m, v), nome) in enumerate(zip(fl, nomes, strict=True)):
        orac.i = i
        pool.obter(nome)
        ger += GER_MS[(m, v)] / 1000
    e = pool.estatisticas()
    carga_s = rel.t
    return {
        "carga": carga, "M": razao, "politica": politica, "semente": semente,
        "falhas_pct": 100 * e["misses"] / N, "carga_s_por_pedido": carga_s / N,
        "latencia_s_por_pedido": (carga_s + ger) / N,
    }


def main() -> None:
    SAIDA.mkdir(parents=True, exist_ok=True)
    linhas = []
    for carga in PESOS:
        for r in RAZOES:
            for pol in ("LRU", "LFU", "qualidade", "custo", "oraculo"):
                for s in range(SEMENTES):
                    linhas.append(simular(carga, r, pol, s))
    with open(SAIDA / "c3_c4_resultados.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(linhas[0]))
        w.writeheader()
        w.writerows(linhas)

    def agg(carga, r, pol, campo):
        v = [x[campo] for x in linhas if x["carga"] == carga and x["M"] == r and x["politica"] == pol]
        return st.mean(v), st.stdev(v) / len(v) ** 0.5

    resumo = {}
    for carga in PESOS:
        for r in RAZOES:
            for pol in ("LRU", "LFU", "qualidade", "custo", "oraculo"):
                f, _ = agg(carga, r, pol, "falhas_pct")
                c, ec = agg(carga, r, pol, "carga_s_por_pedido")
                lat, _ = agg(carga, r, pol, "latencia_s_por_pedido")
                resumo[f"{carga}|{r}|{pol}"] = {"falhas_pct": round(f, 2), "carga_s": round(c, 3), "ep": round(ec, 3), "latencia_s": round(lat, 3)}
    # regra de melhora sobre o LRU
    veredito = {}
    for pol in ("LFU", "qualidade", "custo"):
        ok_cargas = 0
        for carga in PESOS:
            bons = 0
            for r in [x for x in RAZOES if x <= 0.85]:
                base = {x["semente"]: x["carga_s_por_pedido"] for x in linhas if x["carga"] == carga and x["M"] == r and x["politica"] == "LRU"}
                alvo = {x["semente"]: x["carga_s_por_pedido"] for x in linhas if x["carga"] == carga and x["M"] == r and x["politica"] == pol}
                dif = [base[s] - alvo[s] for s in base]
                md, ep = st.mean(dif), st.stdev(dif) / len(dif) ** 0.5
                if st.mean(base.values()) > 0 and md / st.mean(base.values()) >= 0.10 and md > 2 * ep:
                    bons += 1
            ok_cargas += bons >= 2
        veredito[pol] = "melhora" if ok_cargas == len(PESOS) else "sem melhora"
    joelho = {}
    for carga in PESOS:
        cand = [r for r in RAZOES if resumo[f"{carga}|{r}|LRU"]["falhas_pct"] <= 10]
        joelho[carga] = min(cand) if cand else None
    (SAIDA / "c3_c4_resultados.json").write_text(json.dumps({"total_gb": round(TOTAL, 2), "resumo": resumo, "veredito_c4": veredito, "joelho_lru": joelho}, ensure_ascii=False, indent=1))
    print("TOTAL_GB", round(TOTAL, 2), "JOELHO", joelho, "VEREDITO", veredito, flush=True)


if __name__ == "__main__":
    main()
