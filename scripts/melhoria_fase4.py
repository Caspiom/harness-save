"""Fase 4 da melhoria: Qwen3.8-27B (servidor SGLang local) com a variante de chat A1.

Uso: uv run python scripts/melhoria_fase4.py <conjunto: dev|final> <execucao>
Raciocínio desligado via ``chat_template_kwargs`` (modelo de raciocínio; ver o desvio no plano).
"""

import json
import sys
from pathlib import Path

from save.backends.qwen_local import QwenLocalBackend
from save.especializacao.dados import _excluido
from save.experimentos.melhoria import executar_variante
from save.tarefas.libevolution import carregar_tarefas_libevolution

conjunto, execucao = sys.argv[1], sys.argv[2]
backend = QwenLocalBackend(
    semente=0,
    tempo_limite=900.0,
    corpo_extra={"chat_template_kwargs": {"enable_thinking": False}},
)
if conjunto == "dev":
    tarefas = carregar_tarefas_libevolution(
        versao="1_10_0", baixar=False, limite_observacao=500, excluir_api=_excluido
    )
else:
    tarefas = carregar_tarefas_libevolution(versao="2_0_0", baixar=False, limite_observacao=500)
caminho = executar_variante(
    tarefas, backend, "A1", diretorio=Path("resultados/melhoria_2026-10"), execucao=execucao
)
por_tarefa: dict[str, list[dict]] = {}
for linha in caminho.read_text().splitlines():
    r = json.loads(linha)
    por_tarefa.setdefault(r["id_tarefa"], []).append(r)
final = sum(any(r["ok"] for r in rs) for rs in por_tarefa.values())
tempo = sum(r["ms"] for rs in por_tarefa.values() for r in rs) / 1000
print(
    f"RESULTADO {execucao}: final {final}/{len(por_tarefa)} | {tempo:.0f} s | {caminho}", flush=True
)
