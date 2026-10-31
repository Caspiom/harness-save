# ruff: noqa: E501
"""Plano do recuperador treinado: recuperadores R0 a R3, treino de R2 e R2p, métricas e top-3.

Uso: HF_HOME=... uv run python scripts/recuperador_executar.py
Saída em resultados/recuperador_2026-10/.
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
SAIDA = Path("resultados/recuperador_2026-10")
SAIDA.mkdir(parents=True, exist_ok=True)
LOGS = Path.home() / "Projetos/TRM-Experimentos/logs"
baixados = (LOGS / "baixar_encoders.log").read_text(errors="ignore")
BASES = {
    "R1a": re.search(r"PRONTO BAAI/bge-small-en-v1.5 (\S+)", baixados).group(1),
    "R1b": re.search(r"PRONTO BAAI/bge-base-en-v1.5 (\S+)", baixados).group(1),
}
CORPUS_NAO_FIXADO = Path("resultados/corpus_2026-10/corpus.jsonl")
CORPUS_FIXADO = {
    "dev": Path("resultados/fixacao_2026-10/corpus_fixado_1_10_0.jsonl"),
    "final": Path("resultados/fixacao_2026-10/corpus_fixado_2_0_0.jsonl"),
}
VERSAO = {"dev": "1.10.0", "final": "2.0.0"}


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


# --- dados de cada conjunto
dados = {}
for c in ("dev", "final"):
    tarefas, apis = tarefas_e_apis(c)
    docs_c = docs_completos(CACHE, VERSAO[c])
    chaves = list(docs_c)
    textos = [docs_c[k] for k in chaves]
    consultas = [consulta(t.left_context, t.right_context) for t in tarefas]
    dados[c] = {
        "tarefas": tarefas,
        "apis": apis,
        "chaves": chaves,
        "textos": textos,
        "consultas": consultas,
    }


# --- R0: BM25 (consulta b) com ranking completo
def ranking_bm25(c: str) -> list[list[str]]:
    docs500 = carregar_docs(CACHE, VERSAO[c])
    indice = BM25({a: f"{a} {t}" for a, t in docs500.items()})
    cfg = CONFIGURACOES["b"]
    return [
        indice.melhores(
            consulta_da_configuracao(t.left_context, t.right_context, cfg), len(docs500)
        )
        for t in dados[c]["tarefas"]
    ]


resultado: dict = {"metricas": {}, "cobertura": {}}
rank: dict = {}  # (id, conjunto) -> ranking completo
for c in ("dev", "final"):
    rank[("R0", c)] = ranking_bm25(c)
    resultado["metricas"][f"R0/{c}"] = metricas(rank[("R0", c)], dados[c]["apis"])
    print("R0", c, resultado["metricas"][f"R0/{c}"], flush=True)

# --- R1: densos sem treino
for r in ("R1a", "R1b"):
    cod = Codificador(BASES[r])
    for c in ("dev", "final"):
        d = dados[c]
        rank[(r, c)] = ranking(cod, d["consultas"], d["chaves"], d["textos"])
        resultado["metricas"][f"{r}/{c}"] = metricas(rank[(r, c)], d["apis"])
        print(r, c, resultado["metricas"][f"{r}/{c}"], flush=True)
    del cod
base_escolhida = max(
    ("R1a", "R1b"), key=lambda r: (resultado["metricas"][f"{r}/dev"]["recall@3"], r == "R1a")
)
resultado["base_escolhida"] = base_escolhida
print("BASE_ESCOLHIDA", base_escolhida, flush=True)

# --- pares de treino
reais = carregar_exemplos_treino()
nao_fixado = [json.loads(x) for x in CORPUS_NAO_FIXADO.read_text().splitlines() if x.strip()]
fixado = {
    c: [json.loads(x) for x in CORPUS_FIXADO[c].read_text().splitlines() if x.strip()]
    for c in CORPUS_FIXADO
}
versoes = sorted(
    {e["versao"] for e in reais} | {e["versao"] for e in nao_fixado} | {"1.10.0", "2.0.0"}
)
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


def pares(conjunto: str, fixo: bool) -> list[dict]:
    r = [e for e in reais if conjunto == "final" or e["versao"] != "1.10.0"]
    return montar(r) + montar(fixado[conjunto] if fixo else nao_fixado)


apis_avaliacao = {c: set(dados[c]["apis"]) for c in dados}
for nome, fixo in (("R2", False), ("R2p", True)):
    for c in ("dev", "final"):
        p = pares(c, fixo)
        resultado["cobertura"][f"{nome}/{c}"] = {
            "pares": len(p),
            "apis_do_conjunto_cobertas": len(
                {x["api"] for x in p if x["versao"] == VERSAO[c]} & apis_avaliacao[c]
            ),
            "apis_do_conjunto": len(apis_avaliacao[c]),
        }
        print("PARES", nome, c, resultado["cobertura"][f"{nome}/{c}"], flush=True)
        cod = Codificador(BASES[base_escolhida])
        perdas = cod.treinar(p, docs_v, bm25_v)
        d = dados[c]
        rank[(nome, c)] = ranking(cod, d["consultas"], d["chaves"], d["textos"])
        resultado["metricas"][f"{nome}/{c}"] = metricas(rank[(nome, c)], d["apis"])
        resultado["metricas"][f"{nome}/{c}"]["perdas_por_epoca"] = perdas
        print(nome, c, resultado["metricas"][f"{nome}/{c}"], flush=True)
        del cod

# --- R3: RRF(BM25, R2)
for c in ("dev", "final"):
    rank[("R3", c)] = [
        rrf([a, b], topo=len(a)) for a, b in zip(rank[("R0", c)], rank[("R2", c)], strict=True)
    ]
    resultado["metricas"][f"R3/{c}"] = metricas(rank[("R3", c)], dados[c]["apis"])
    print("R3", c, resultado["metricas"][f"R3/{c}"], flush=True)

# --- top-3 por tarefa, para a inferência a jusante
for (r, c), listas in rank.items():
    ids = [t.id_tarefa for t in dados[c]["tarefas"]]
    (SAIDA / f"top3_{c}_{r}.json").write_text(
        json.dumps({i: lst[:3] for i, lst in zip(ids, listas, strict=True)})
    )
(SAIDA / "metricas.json").write_text(json.dumps(resultado, indent=1, ensure_ascii=False))
print("PRONTO", flush=True)
