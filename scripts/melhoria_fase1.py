"""Fase 1 do plano de melhoria: variantes de prompt (A0 a A4) no dev (v1.10.0).

Uso: HF_HOME=... uv run python scripts/melhoria_fase1.py <modelo_id> [variantes ...]
Grava a telemetria em resultados/melhoria_2026-10/ e imprime o resumo por variante.
"""

import json
import sys
from pathlib import Path

from save.backends.transformers_ import TransformersBackend
from save.especializacao.dados import _excluido
from save.experimentos.melhoria import executar_variante
from save.tarefas.libevolution import carregar_tarefas_libevolution

SAIDA = Path("resultados/melhoria_2026-10")
LIMITE_DOC = {"A0": 500, "A1": 500, "A2": 1500, "A3": 1500, "A4": 500}

modelo_id = sys.argv[1]
variantes = sys.argv[2:] or list(LIMITE_DOC)
backend = TransformersBackend(modelo_id, semente=0)
for v in variantes:
    tarefas = carregar_tarefas_libevolution(
        versao="1_10_0", baixar=False, limite_observacao=LIMITE_DOC[v], excluir_api=_excluido
    )
    caminho = executar_variante(
        tarefas, backend, v, diretorio=SAIDA, execucao=f"dev-fase1-{v.lower()}"
    )
    linhas = [json.loads(x) for x in caminho.read_text().splitlines()]
    por_tarefa: dict[str, list[dict]] = {}
    for r in linhas:
        por_tarefa.setdefault(r["id_tarefa"], []).append(r)
    final = sum(any(r["ok"] for r in rs) for rs in por_tarefa.values())
    primeira = sum(rs[0]["ok"] for rs in por_tarefa.values())
    print(
        f"RESULTADO {v}: final {final}/{len(por_tarefa)} | 1ª tentativa {primeira} | {caminho}",
        flush=True,
    )
print("PRONTO", flush=True)
