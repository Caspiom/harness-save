# ruff: noqa: E501
"""Inferência a jusante do plano do recuperador: adaptadores finais com os documentos de cada recuperador.

Uso: HF_HOME=... uv run python scripts/recuperador_jusante.py
Telemetria em resultados/melhoria_2026-10/ (execução final-recup-<recuperador>-<adaptador>).
"""

import json
import re
from pathlib import Path

from save.backends.transformers_ import TransformersBackend
from save.corpus.construir import carregar_docs
from save.experimentos.melhoria import executar_fim_recuperado
from save.tarefas.libevolution import carregar_tarefas_libevolution

LOGS = Path.home() / "Projetos/TRM-Experimentos/logs"
ADAPT = Path.home() / "models/adaptadores"
R = Path("resultados/recuperador_proprio_2026-10")
RECUPERADORES = (
    "R",
    "D1",
    "D2",
)  # R = reordenação escolhida no dev; D1/D2 = rascunho + recuperador / + reranker


def caminho(log: str, rotulo: str) -> str:
    texto = (LOGS / log).read_text(errors="ignore")
    return re.search(rf"PRONTO {re.escape(rotulo)} (\S+)", texto).group(1)


m15 = caminho("baixar_pequenos.log", "1.5B")
m7 = re.search(
    r"PRONTO (\S+)", (LOGS / "download_qwen_coder.log").read_text(errors="ignore")
).group(1)
m7b = caminho("baixar_novos.log", "7B-base")
m14 = caminho("baixar_novos.log", "14B")
ADAPTADORES = [
    ("1_5b", m15, ADAPT / "peq-1_5b-final"),
    ("7b-instruct", m7, ADAPT / "melhoria-final-fim"),
    ("7b-base", m7b, ADAPT / "base-7b-final"),
    ("14b", m14, ADAPT / "g14b-final"),
]
tarefas = carregar_tarefas_libevolution(versao="2_0_0", baixar=False, limite_observacao=500)
docs = carregar_docs(Path("dados/tarefas"), "2.0.0")
ARQ = {"R": "rr_top3_final_R.json", "D1": "rd_top3_final_D1.json", "D2": "rd_top3_final_D2.json"}
tops = {r: json.loads((R / ARQ[r]).read_text()) for r in RECUPERADORES}
for nome, modelo_id, adaptador in ADAPTADORES:
    backend = TransformersBackend(modelo_id, semente=0, adaptador=str(adaptador))
    for r in RECUPERADORES:
        documentos = [[docs[a][:350] for a in tops[r][t.id_tarefa]] for t in tarefas]
        caminho_t = executar_fim_recuperado(
            tarefas,
            documentos,
            backend,
            diretorio=Path("resultados/melhoria_2026-10"),
            execucao=f"final-rr-{r}-{nome}",
        )
        ok = {}
        for linha in caminho_t.read_text().splitlines():
            x = json.loads(linha)
            ok[x["id_tarefa"]] = ok.get(x["id_tarefa"], False) or x["ok"]
        print(
            f"RESULTADO final-rr-{r}-{nome}: final {sum(ok.values())}/{len(ok)} | {caminho_t}",
            flush=True,
        )
    backend.descarregar()
print("PRONTO", flush=True)
