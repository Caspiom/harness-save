"""Fase 3 da melhoria: avaliação final nas 31 tarefas (v2.0.0) com a variante A4, uma execução.

Uso: HF_HOME=... uv run python scripts/melhoria_fase3.py <modelo_id> <adaptador_dir|none> <execucao>
"""

import json
import sys
from pathlib import Path

from save.backends.transformers_ import TransformersBackend
from save.experimentos.melhoria import executar_variante
from save.tarefas.libevolution import carregar_tarefas_libevolution

modelo_id, adaptador, execucao = sys.argv[1], sys.argv[2], sys.argv[3]
backend = TransformersBackend(
    modelo_id, semente=0, adaptador=None if adaptador == "none" else adaptador
)
tarefas = carregar_tarefas_libevolution(versao="2_0_0", baixar=False, limite_observacao=500)
caminho = executar_variante(
    tarefas, backend, "A4", diretorio=Path("resultados/melhoria_2026-10"), execucao=execucao
)
por_tarefa: dict[str, list[dict]] = {}
for linha in caminho.read_text().splitlines():
    r = json.loads(linha)
    por_tarefa.setdefault(r["id_tarefa"], []).append(r)
final = sum(any(r["ok"] for r in rs) for rs in por_tarefa.values())
print(f"RESULTADO {execucao}: final {final}/{len(por_tarefa)} | {caminho}", flush=True)
