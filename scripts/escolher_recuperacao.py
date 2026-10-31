"""Escolhe a consulta de recuperação por recall@k da API-alvo no dev.

Plano: docs/PLANO-recuperacao-treinada-14b-base-2026-10-31.md.

Uso: uv run python scripts/escolher_recuperacao.py
"""

import json
import tarfile
from pathlib import Path

from save.corpus.construir import carregar_docs
from save.especializacao.dados import _excluido
from save.roteamento.recuperacao import BM25, CONFIGURACOES, consulta_da_configuracao
from save.tarefas.libevolution import carregar_tarefas_libevolution

CACHE = Path("dados/tarefas")
VERSAO = "1.10.0"
docs = carregar_docs(CACHE, VERSAO)
with tarfile.open(CACHE / "pytorch_eval_examples.tar.gz") as tar:
    membro = tar.extractfile("torch_hard_introduced_or_deprecated/v_1_10_0.jsonl")
    assert membro is not None
    exemplos = [json.loads(x) for x in membro.read().decode().splitlines() if x.strip()]
apis = [e["api"] for e in exemplos if not _excluido(e.get("api") or "") and e.get("api") in docs]
tarefas = carregar_tarefas_libevolution(
    versao="1_10_0", baixar=False, limite_observacao=500, excluir_api=_excluido
)
assert len(apis) == len(tarefas), (len(apis), len(tarefas))
indice = BM25({a: f"{a} {t}" for a, t in docs.items()})
saida = {}
for nome, cfg in CONFIGURACOES.items():
    acertos = 0
    for t, api in zip(tarefas, apis, strict=True):
        top = indice.melhores(
            consulta_da_configuracao(t.left_context, t.right_context, cfg), cfg["k"]
        )
        acertos += api in top
    saida[nome] = {**cfg, "recall": round(acertos / len(tarefas), 3), "acertos": acertos}
    print(nome, saida[nome], flush=True)
melhor = max(saida, key=lambda n: (saida[n]["recall"], -ord(n)))  # empate: a < b < c < d
saida["escolhida"] = melhor
Path("resultados/recuperacao_treinada_2026-10").mkdir(parents=True, exist_ok=True)
Path("resultados/recuperacao_treinada_2026-10/escolha_recuperacao_dev.json").write_text(
    json.dumps(saida, indent=1)
)
print("ESCOLHIDA", melhor)
