"""Constrói os corpora fixados (1.10.0 e 2.0.0) e os controles de mesmo tamanho; mede a cobertura.

Uso: uv run python scripts/construir_corpus_fixado.py
"""

import json
import random
import tarfile
from pathlib import Path

from save.corpus.construir import construir_fixado

SAIDA = Path("resultados/fixacao_2026-10")
CACHE, BRUTOS = Path("dados/tarefas"), Path("dados/corpus/raw")
NAO_FIXADO = Path("resultados/corpus_2026-10/corpus.jsonl")


def apis_da_versao(versao: str) -> set[str]:
    with tarfile.open(CACHE / "pytorch_eval_examples.tar.gz") as tar:
        membro = tar.extractfile(f"torch_hard_introduced_or_deprecated/v_{versao}.jsonl")
        assert membro is not None
        return {json.loads(x)["api"] for x in membro.read().decode().splitlines() if x.strip()}


nao_fixado = [json.loads(x) for x in NAO_FIXADO.read_text().splitlines() if x.strip()]
resumo = {}
for versao, alvo in (("1.10.0", "1_10_0"), ("2.0.0", "2_0_0")):
    m = construir_fixado(CACHE, BRUTOS, versao, SAIDA)
    corpus = [
        json.loads(x) for x in (SAIDA / f"corpus_fixado_{alvo}.jsonl").read_text().splitlines() if x
    ]
    apis_alvo = apis_da_versao(alvo)
    cobertas = {c["api"] for c in corpus} & apis_alvo
    m["apis_da_avaliacao_da_versao"] = len(apis_alvo)
    m["apis_cobertas"] = len(cobertas)
    # controle: subconjunto aleatório (semente fixa) do corpus não fixado, do mesmo tamanho
    rng = random.Random(f"controle-{versao}")
    controle = rng.sample(nao_fixado, min(len(corpus), len(nao_fixado)))
    (SAIDA / f"controle_{alvo}.jsonl").write_text(
        "\n".join(json.dumps(c, ensure_ascii=False) for c in controle) + "\n"
    )
    m["controle_exemplos"] = len(controle)
    (SAIDA / f"corpus_fixado_{alvo}_manifesto.json").write_text(
        json.dumps(m, ensure_ascii=False, indent=1)
    )
    resumo[versao] = m
    print(versao, json.dumps(m, ensure_ascii=False))
