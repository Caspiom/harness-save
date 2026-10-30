"""Fase 2 da melhoria: avalia um adaptador no dev (v1.10.0) com a variante A4 (FIM).

Uso: HF_HOME=... uv run python scripts/melhoria_fase2.py <modelo_id> <adaptador_dir> <nome_execucao>
"""

import json
import sys
from pathlib import Path

from save.backends.transformers_ import TransformersBackend
from save.especializacao.dados import _excluido
from save.experimentos.melhoria import executar_variante
from save.tarefas.libevolution import carregar_tarefas_libevolution

modelo_id, adaptador, execucao = sys.argv[1], sys.argv[2], sys.argv[3]
backend = TransformersBackend(
    modelo_id, semente=0, adaptador=None if adaptador == "none" else adaptador
)
tarefas = carregar_tarefas_libevolution(
    versao="1_10_0", baixar=False, limite_observacao=500, excluir_api=_excluido
)
caminho = executar_variante(
    tarefas, backend, "A4", diretorio=Path("resultados/melhoria_2026-10"), execucao=execucao
)
por_tarefa: dict[str, list[dict]] = {}
for linha in caminho.read_text().splitlines():
    r = json.loads(linha)
    por_tarefa.setdefault(r["id_tarefa"], []).append(r)
final = sum(any(r["ok"] for r in rs) for rs in por_tarefa.values())
print(f"RESULTADO {execucao}: final {final}/{len(por_tarefa)} | {caminho}", flush=True)
