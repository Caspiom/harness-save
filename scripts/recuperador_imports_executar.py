# ruff: noqa: E501
"""Plano do contexto longo, Fase B: recuperador com os imports do arquivo na consulta (V1@4, 4 épocas, dev e final). Base: V1 (5 épocas), V2 (negativo irmão) no dev; escolhe; treina a escolhida no final.

Uso: HF_HOME=... uv run python scripts/recuperador_proprio_v2_executar.py
Saída em resultados/recuperador_proprio_2026-10/v2_*.json (retomável por etapa).
"""

import json
import re

import save.recuperador.densa as densa
from save.corpus.construir import carregar_docs
from save.especializacao.dados import carregar_exemplos_treino
from save.recuperador.densa import Codificador, docs_completos, ranking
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


def consulta_imports(left: str, right: str) -> str:
    """Consulta com o bloco de imports do arquivo (até 600 caracteres) antes dos 800 + 400 de sempre."""
    linhas = [ln.strip() for ln in left.splitlines() if ln.strip().startswith(("import ", "from "))]
    bloco = "\n".join(dict.fromkeys(linhas))[:600]
    base = densa.consulta(left, right)
    return f"{bloco}\n{base}" if bloco else base


def main() -> None:
    densa.MAX_TOKENS = 768  # plano: o limite sobe de 512 para 768 por causa dos imports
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
            "consultas": [consulta_imports(t.left_context, t.right_context) for t in tarefas],
        }

    def montar(linhas: list[dict]) -> list[dict]:
        return [
            {
                "consulta": consulta_imports(e["left_context"], e["right_context"]),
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

    for c in ("dev", "final"):
        arq = SAIDA / f"imp_{c}.json"
        if not arq.exists():
            arq.write_text(json.dumps(treinar_e_avaliar(c, 4, False, {4}, "IMP")))
        r = json.loads(arq.read_text())
        print("IMP", c, r["4"], flush=True)
    fin = json.loads((SAIDA / "imp_final.json").read_text())
    (SAIDA / "imp_top10_final.json").write_text(json.dumps(fin["4_top10"]))
    print("PRONTO", flush=True)


if __name__ == "__main__":
    main()
