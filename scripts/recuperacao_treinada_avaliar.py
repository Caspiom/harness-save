"""Avalia um adaptador com documentos recuperados (consulta escolhida no dev), tentativa única.

Uso: HF_HOME=... uv run python scripts/recuperacao_treinada_avaliar.py <dev|final> <modelo_id>
         <adaptador_dir|none> <nome_execucao>
"""

import json
import sys
from pathlib import Path

from save.backends.transformers_ import TransformersBackend
from save.especializacao.dados import _excluido
from save.experimentos.melhoria import executar_fim_recuperado
from save.roteamento.recuperacao import documentos_recuperados
from save.tarefas.libevolution import carregar_tarefas_libevolution

conjunto, modelo_id, adaptador, execucao = sys.argv[1:5]
backend = TransformersBackend(
    modelo_id, semente=0, adaptador=None if adaptador == "none" else adaptador
)
if conjunto == "dev":
    tarefas = carregar_tarefas_libevolution(
        versao="1_10_0", baixar=False, limite_observacao=500, excluir_api=_excluido
    )
else:
    tarefas = carregar_tarefas_libevolution(versao="2_0_0", baixar=False, limite_observacao=500)
docs = documentos_recuperados(tarefas, Path("dados/tarefas"))
caminho = executar_fim_recuperado(
    tarefas, docs, backend, diretorio=Path("resultados/melhoria_2026-10"), execucao=execucao
)
ok = {}
for linha in caminho.read_text().splitlines():
    r = json.loads(linha)
    ok[r["id_tarefa"]] = ok.get(r["id_tarefa"], False) or r["ok"]
print(f"RESULTADO {execucao}: final {sum(ok.values())}/{len(ok)} | {caminho}", flush=True)
