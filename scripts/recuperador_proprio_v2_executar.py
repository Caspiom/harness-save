# ruff: noqa: E501
"""Plano v2 do recuperador próprio: V1 (5 épocas), V2 (negativo irmão) no dev; escolhe; treina a escolhida no final.

Uso: HF_HOME=... uv run python scripts/recuperador_proprio_v2_executar.py
Saída em resultados/recuperador_proprio_2026-10/v2_*.json (retomável por etapa).
"""

import json
import re

from save.corpus.construir import carregar_docs
from save.especializacao.dados import carregar_exemplos_treino
from save.recuperador.densa import Codificador, consulta, docs_completos, ranking
from save.roteamento.recuperacao import BM25
from scripts.recuperador_proprio_executar import (  # type: ignore[import-not-found]
    CACHE,
    CORPUS_FIXADO,
    INSTRUCAO,
    LOGS,
    QWEN3,
    SAIDA,
    VERSAO,
    lerjsonl,
    metricas,
    tarefas_e_apis,
)

_ = (LOGS, re)


def main() -> None:
    reais = carregar_exemplos_treino()
    versoes = sorted({e["versao"] for e in reais} | {"1.10.0", "2.0.0"})
    docs_v = {v: docs_completos(CACHE, v) for v in versoes}
    bm25_v = {v: BM25({a: f"{a} {t}" for a, t in carregar_docs(CACHE, v).items()}) for v in versoes}
    dados = {}
    for c in ("dev", "final"):
        tarefas, apis = tarefas_e_apis(c)
        d = docs_v[VERSAO[c]]
        dados[c] = {
            "apis": apis,
            "chaves": list(d),
            "textos": list(d.values()),
            "ids": [t.id_tarefa for t in tarefas],
            "consultas": [consulta(t.left_context, t.right_context) for t in tarefas],
        }

    def montar(linhas: list[dict]) -> list[dict]:
        return [
            {
                "consulta": consulta(e["left_context"], e["right_context"]),
                "api": e["api"],
                "versao": e["versao"],
            }
            for e in linhas
            if e.get("api") in docs_v.get(e["versao"], {})
        ]

    def pares(c: str) -> list[dict]:
        v = VERSAO[c]
        r = [e for e in reais if c == "final" or e["versao"] != "1.10.0"]
        n = v.replace(".", "_")
        s3 = [
            {**e, "versao": v}
            for suf in ("", "p2_", "p3_")
            for e in lerjsonl(SAIDA / f"sintetico_{suf}{n}.jsonl")
        ]
        return montar(r) + montar(lerjsonl(CORPUS_FIXADO[c])) + montar(s3)

    def treinar_e_avaliar(
        c: str, epocas: int, irmaos: bool, avaliar_em: set[int], rotulo: str
    ) -> dict:
        cod = Codificador(QWEN3, ultimo_token=True, prefixo_consulta=INSTRUCAO, lora=True)
        d = dados[c]
        saida: dict = {}

        def avalia(ep: int) -> None:
            if ep not in avaliar_em:
                return
            r = ranking(cod, d["consultas"], d["chaves"], d["textos"])
            saida[ep] = metricas(r, d["apis"])
            saida[f"{ep}_top10"] = {i: lst[:10] for i, lst in zip(d["ids"], r, strict=True)}
            print(rotulo, c, "epoca", ep, {k: v for k, v in saida[ep].items()}, flush=True)

        perdas = cod.treinar(
            pares(c),
            docs_v,
            bm25_v,
            lote=16,
            lr=1e-4,
            epocas=epocas,
            irmaos=irmaos,
            apos_epoca=avalia,
        )
        saida["perdas"] = perdas
        return saida

    ARQ = SAIDA / "v2_dev.json"
    dev = json.loads(ARQ.read_text()) if ARQ.exists() else {}
    if "V1" not in dev:
        dev["V1"] = treinar_e_avaliar("dev", 5, False, {3, 4, 5}, "V1")
        ARQ.write_text(json.dumps(dev))
    if "V2" not in dev:
        dev["V2"] = treinar_e_avaliar("dev", 3, True, {3}, "V2")
        ARQ.write_text(json.dumps(dev))
    v0 = dev["V1"]["3"]["acertos@3"]
    cand = {
        "V2": (dev["V2"]["3"]["acertos@3"], 3, True),
        "V1@4": (dev["V1"]["4"]["acertos@3"], 4, False),
        "V1@5": (dev["V1"]["5"]["acertos@3"], 5, False),
    }
    melhor_nome = max(
        cand, key=lambda k: (cand[k][0], -cand[k][1])
    )  # empate: menos épocas; V2 antes de V1 (ordem de inserção)
    acertos, epocas, irmaos = cand[melhor_nome]
    if acertos < v0 + 2:
        melhor_nome, epocas, irmaos = "V0", 3, False
    print(
        "ESCOLHIDA",
        melhor_nome,
        "dev V0",
        v0,
        "candidatas",
        {k: v[0] for k, v in cand.items()},
        flush=True,
    )
    (SAIDA / "v2_escolha.json").write_text(
        json.dumps(
            {
                "escolhida": melhor_nome,
                "epocas": epocas,
                "irmaos": irmaos,
                "v0_acertos_dev": v0,
                "candidatas": {k: v[0] for k, v in cand.items()},
            }
        )
    )
    if not (SAIDA / "v2_final.json").exists():
        fin = treinar_e_avaliar("final", epocas, irmaos, {epocas}, melhor_nome)
        (SAIDA / "v2_final.json").write_text(json.dumps(fin))
    fin = json.loads((SAIDA / "v2_final.json").read_text())
    top10 = fin[f"{epocas}_top10"]
    (SAIDA / "v2_top10_final.json").write_text(json.dumps(top10))
    print("FINAL", melhor_nome, fin[str(epocas)], flush=True)
    print("PRONTO", flush=True)


if __name__ == "__main__":
    main()
