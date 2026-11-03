# ruff: noqa: E501
"""Plano do recuperador próprio: P0 (BM25), P1 (bge-small treinado), P2 (Qwen3-Embedding zero-shot),
P3 (Qwen3-Embedding + LoRA) e P4 (RRF); métricas e top-3. Retomável por etapa (arquivos em SAIDA).

Uso: HF_HOME=... uv run python scripts/recuperador_proprio_executar.py
"""

import json
import re
import tarfile
from pathlib import Path

from save.corpus.construir import carregar_docs
from save.especializacao.dados import _excluido, carregar_exemplos_treino
from save.recuperador.densa import Codificador, consulta, docs_completos, ranking, rrf
from save.roteamento.recuperacao import BM25, CONFIGURACOES, consulta_da_configuracao
from save.tarefas.libevolution import carregar_tarefas_libevolution

CACHE = Path("dados/tarefas")
SAIDA = Path("resultados/recuperador_proprio_2026-10")
LOGS = Path.home() / "Projetos/TRM-Experimentos/logs"
QWEN3 = "/home/mavigo/models/hf_cache/hub/models--Qwen--Qwen3-Embedding-0.6B/snapshots/97b0c614be4d77ee51c0cef4e5f07c00f9eb65b3"
INSTRUCAO = "Instruct: Given the code around a cursor, retrieve the documentation of the PyTorch API called at the cursor\nQuery:"
CORPUS_FIXADO = {
    "dev": Path("resultados/fixacao_2026-10/corpus_fixado_1_10_0.jsonl"),
    "final": Path("resultados/fixacao_2026-10/corpus_fixado_2_0_0.jsonl"),
}
VERSAO = {"dev": "1.10.0", "final": "2.0.0"}


def caminho_modelo_14b() -> str:
    return re.search(
        r"PRONTO 14B (\S+)", (LOGS / "baixar_novos.log").read_text(errors="ignore")
    ).group(1)  # type: ignore[union-attr]


def tarefas_e_apis(conjunto: str):
    v = VERSAO[conjunto]
    docs = carregar_docs(CACHE, v)
    with tarfile.open(CACHE / "pytorch_eval_examples.tar.gz") as tar:
        membro = tar.extractfile(
            f"torch_hard_introduced_or_deprecated/v_{v.replace('.', '_')}.jsonl"
        )
        assert membro is not None
        exemplos = [json.loads(x) for x in membro.read().decode().splitlines() if x.strip()]
    if conjunto == "dev":
        apis = [
            e["api"] for e in exemplos if not _excluido(e.get("api") or "") and e.get("api") in docs
        ]
        tarefas = carregar_tarefas_libevolution(
            versao="1_10_0", baixar=False, limite_observacao=500, excluir_api=_excluido
        )
    else:
        apis = [e["api"] for e in exemplos if e.get("api") in docs]
        tarefas = carregar_tarefas_libevolution(versao="2_0_0", baixar=False, limite_observacao=500)
    assert len(apis) == len(tarefas)
    return tarefas, apis


def metricas(rankings: list[list[str]], apis: list[str]) -> dict:
    n = len(apis)
    pos = [(r.index(a) + 1) if a in r else None for r, a in zip(rankings, apis, strict=True)]
    return {
        "recall@3": round(sum(1 for p in pos if p and p <= 3) / n, 3),
        "recall@5": round(sum(1 for p in pos if p and p <= 5) / n, 3),
        "mrr": round(sum(1 / p for p in pos if p) / n, 3),
        "acertos@3": sum(1 for p in pos if p and p <= 3),
        "n": n,
    }


def lerjsonl(c: Path) -> list[dict]:
    return [json.loads(x) for x in c.read_text().splitlines() if x.strip()]


def main() -> None:
    SAIDA.mkdir(parents=True, exist_ok=True)
    bge = re.search(
        r"PRONTO BAAI/bge-small-en-v1.5 (\S+)",
        (LOGS / "baixar_encoders.log").read_text(errors="ignore"),
    ).group(1)  # type: ignore[union-attr]
    dados = {}
    for c in ("dev", "final"):
        tarefas, apis = tarefas_e_apis(c)
        docs_c = docs_completos(CACHE, VERSAO[c])
        dados[c] = {
            "tarefas": tarefas,
            "apis": apis,
            "chaves": list(docs_c),
            "textos": list(docs_c.values()),
            "consultas": [consulta(t.left_context, t.right_context) for t in tarefas],
        }
    reais = carregar_exemplos_treino()
    versoes = sorted({e["versao"] for e in reais} | {"1.10.0", "2.0.0"})
    docs_v = {v: docs_completos(CACHE, v) for v in versoes}
    docs500_v = {v: carregar_docs(CACHE, v) for v in versoes}
    bm25_v = {v: BM25({a: f"{a} {t}" for a, t in docs500_v[v].items()}) for v in versoes}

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
        s3 = [
            {**e, "versao": v}
            for f in (
                f"sintetico_{v.replace('.', '_')}.jsonl",
                f"sintetico_p2_{v.replace('.', '_')}.jsonl",
                f"sintetico_p3_{v.replace('.', '_')}.jsonl",
            )
            for e in lerjsonl(SAIDA / f)
        ]
        return montar(r) + montar(lerjsonl(CORPUS_FIXADO[c])) + montar(s3)

    resultado: dict = {"metricas": {}, "cobertura": {}}
    rank: dict = {}

    def registrar(idp: str, c: str, extra: dict | None = None) -> None:
        resultado["metricas"][f"{idp}/{c}"] = {
            **metricas(rank[(idp, c)], dados[c]["apis"]),
            **(extra or {}),
        }
        print(idp, c, resultado["metricas"][f"{idp}/{c}"], flush=True)

    def rank_de(cod: Codificador, c: str):
        d = dados[c]
        return ranking(cod, d["consultas"], d["chaves"], d["textos"])

    for c in ("dev", "final"):
        docs500 = docs500_v[VERSAO[c]]
        indice = BM25({a: f"{a} {t}" for a, t in docs500.items()})
        cfg = CONFIGURACOES["b"]
        rank[("P0", c)] = [
            indice.melhores(
                consulta_da_configuracao(t.left_context, t.right_context, cfg), len(docs500)
            )
            for t in dados[c]["tarefas"]
        ]
        registrar("P0", c)
    cod = Codificador(QWEN3, ultimo_token=True, prefixo_consulta=INSTRUCAO)
    for c in ("dev", "final"):
        rank[("P2", c)] = rank_de(cod, c)
        registrar("P2", c)
    del cod
    for c in ("dev", "final"):
        p = pares(c)
        alvo = set(dados[c]["apis"])
        resultado["cobertura"][c] = {
            "pares": len(p),
            "apis_distintas": len({x["api"] for x in p if x["versao"] == VERSAO[c]}),
            "apis_do_conjunto_cobertas": len(
                {x["api"] for x in p if x["versao"] == VERSAO[c]} & alvo
            ),
            "apis_do_conjunto": len(alvo),
        }
        print("PARES", c, resultado["cobertura"][c], flush=True)
        cod = Codificador(bge)
        perdas = cod.treinar(list(p), docs_v, bm25_v)
        rank[("P1", c)] = rank_de(cod, c)
        registrar("P1", c, {"perdas_por_epoca": perdas})
        del cod
        cod = Codificador(QWEN3, ultimo_token=True, prefixo_consulta=INSTRUCAO, lora=True)
        perdas = cod.treinar(list(p), docs_v, bm25_v, lote=16, lr=1e-4)
        rank[("P3", c)] = rank_de(cod, c)
        registrar("P3", c, {"perdas_por_epoca": perdas})
        del cod
    melhor = max(
        ("P1", "P3"), key=lambda r: (resultado["metricas"][f"{r}/dev"]["recall@3"], r == "P1")
    )
    resultado["melhor_treinado_no_dev"] = melhor
    for c in ("dev", "final"):
        rank[("P4", c)] = [
            rrf([a, b], topo=len(a))
            for a, b in zip(rank[("P0", c)], rank[(melhor, c)], strict=True)
        ]
        registrar("P4", c)
    for (r, c), listas in rank.items():
        ids = [t.id_tarefa for t in dados[c]["tarefas"]]
        (SAIDA / f"top3_{c}_{r}.json").write_text(
            json.dumps({i: lst[:3] for i, lst in zip(ids, listas, strict=True)})
        )
    (SAIDA / "metricas.json").write_text(json.dumps(resultado, indent=1, ensure_ascii=False))
    print("PRONTO", flush=True)


if __name__ == "__main__":
    main()
