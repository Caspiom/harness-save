"""Constrói o corpus piloto (S1 e S2), decontamina e grava em resultados/corpus_2026-10/.

Uso: uv run python scripts/construir_corpus.py
"""

import json
from pathlib import Path

from save.corpus.construir import construir

m = construir(Path("dados/tarefas"), Path("dados/corpus/raw"), Path("resultados/corpus_2026-10"))
print(json.dumps({k: v for k, v in m.items() if k != "por_versao_fonte"}, indent=1))
for k, v in m["por_versao_fonte"].items():
    print(k, v)
