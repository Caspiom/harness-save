# ruff: noqa: E501
"""Plano do fechamento, recuperador-2: V1@4 com negativos difíceis minerados pelo Qwen3-Embedding sem treino (dev e final). Base: V1 (5 épocas), V2 (negativo irmão) no dev; escolhe; treina a escolhida no final.

Uso: HF_HOME=... uv run python scripts/recuperador_proprio_v2_executar.py
Saída em resultados/recuperador_proprio_2026-10/v2_*.json (retomável por etapa).
"""

import json
import re

import torch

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
        return minerar(montar(r) + montar(lerjsonl(CORPUS_FIXADO[c])) + montar(s3), c)

    def minerar(ps: list[dict], c: str) -> list[dict]:
        """Três negativos difíceis por par, minerados pelo Qwen3-Embedding SEM treino (sem vazar o dev)."""
        arq = SAIDA / f"rn_minerados_{c}.json"
        if arq.exists():
            minerados = json.loads(arq.read_text())
        else:
            cod = Codificador(QWEN3, ultimo_token=True, prefixo_consulta=INSTRUCAO)
            minerados = [[] for _ in ps]
            for v in sorted({p["versao"] for p in ps}):
                idx = [i for i, p in enumerate(ps) if p["versao"] == v]
                chaves = list(docs_v[v])
                dcod = cod.codificar([docs_v[v][a] for a in chaves])
                qcod = cod.codificar([ps[i]["consulta"] for i in idx], consulta=True)
                topo = (qcod @ dcod.T).topk(min(13, len(chaves)), dim=1).indices.cpu().tolist()
                for i, linha in zip(idx, topo, strict=True):
                    negs = [chaves[j] for j in linha if chaves[j] != ps[i]["api"]]
                    minerados[i] = negs[:3]
                print("MINERADO", c, v, len(idx), flush=True)
            del cod
            torch.cuda.empty_cache()
            arq.write_text(json.dumps(minerados))
        for p, m in zip(ps, minerados, strict=True):
            p["neg_minerados"] = m
        return ps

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

    for c in ("dev", "final"):
        arq = SAIDA / f"rn_{c}.json"
        if not arq.exists():
            arq.write_text(json.dumps(treinar_e_avaliar(c, 4, False, {4}, "RN")))
        r = json.loads(arq.read_text())
        print("RN", c, r["4"], flush=True)
    fin = json.loads((SAIDA / "rn_final.json").read_text())
    (SAIDA / "rn_top10_final.json").write_text(json.dumps(fin["4_top10"]))
    print("PRONTO", flush=True)


if __name__ == "__main__":
    main()
