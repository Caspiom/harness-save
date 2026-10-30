"""Pontua, por cada modelo ajustado, as respostas normalizadas de todos os modelos (roteador).

Uso: HF_HOME=... uv run python scripts/roteador_pontuar.py <dev|final>
Entrada: telemetria já arquivada das gerações (tentativa única, FIM com documentação).
Saída: resultados/roteador_2026-10/pontuacoes_<conjunto>.json
"""

import json
import re
import sys
from pathlib import Path

from save.backends.transformers_ import TransformersBackend
from save.bracos.variantes import prompt_fim
from save.especializacao.dados import _excluido
from save.experimentos.passo_zero_versao import extrair_codigo
from save.roteamento.roteadores import PRIORIDADE, normalizar
from save.tarefas.libevolution import carregar_tarefas_libevolution

conjunto = sys.argv[1]
LOGS = Path.home() / "Projetos/TRM-Experimentos/logs"
ADAPT = Path.home() / "models/adaptadores"
log_peq = (LOGS / "pequenos_avalia.log").read_text(errors="ignore")
log_fase = (LOGS / "melhoria_fase2.log").read_text(errors="ignore") + (
    LOGS / "melhoria_fase3.log"
).read_text(errors="ignore")
arq = dict(re.findall(r"RESULTADO (\S+): final \d+/\d+ \| (\S+)", log_peq + log_fase))
baixar = (LOGS / "baixar_pequenos.log").read_text(errors="ignore")
modelo_id = {
    "0_5b": re.search(r"PRONTO 0.5B (\S+)", baixar).group(1),
    "1_5b": re.search(r"PRONTO 1.5B (\S+)", baixar).group(1),
    "3b": re.search(r"PRONTO 3B (\S+)", baixar).group(1),
    "7b": re.search(
        r"PRONTO (\S+)", (LOGS / "download_qwen_coder.log").read_text(errors="ignore")
    ).group(1),
}
if conjunto == "dev":
    adapt = {m: str(ADAPT / f"peq-{m}-dev") for m in ("0_5b", "1_5b", "3b")}
    adapt["7b"] = str(ADAPT / "melhoria-t1")
    tel = {m: arq[f"dev-peq-{m}-ft"] for m in ("0_5b", "1_5b", "3b")}
    tel["7b"] = arq["dev-fase2-t1"]
    tarefas = carregar_tarefas_libevolution(
        versao="1_10_0", baixar=False, limite_observacao=500, excluir_api=_excluido
    )
else:
    adapt = {m: str(ADAPT / f"peq-{m}-final") for m in ("0_5b", "1_5b", "3b")}
    adapt["7b"] = str(ADAPT / "melhoria-final-fim")
    tel = {m: arq[f"final-peq-{m}-ft"] for m in ("0_5b", "1_5b", "3b")}
    tel["7b"] = arq["final-c2-adaptador-fim"]
    tarefas = carregar_tarefas_libevolution(versao="2_0_0", baixar=False, limite_observacao=500)

por_id = {t.id_tarefa: t for t in tarefas}
cand: dict[str, dict[str, str]] = {}
ok: dict[str, dict[str, bool]] = {}
for m in PRIORIDADE:
    cand[m], ok[m] = {}, {}
    for linha in Path(tel[m]).read_text().splitlines():
        r = json.loads(linha)
        if r["tentativa"] == 1:
            cand[m][r["id_tarefa"]] = normalizar(extrair_codigo(r["texto_gerado"]))
            ok[m][r["id_tarefa"]] = bool(r["ok"])
    assert set(cand[m]) == set(por_id), (m, len(cand[m]), len(por_id))

cruz: dict[str, dict[str, dict[str, float]]] = {}
for mp in PRIORIDADE:
    backend = TransformersBackend(modelo_id[mp], semente=0, adaptador=adapt[mp])
    cruz[mp] = {}
    for tid, tarefa in por_id.items():
        prompt = prompt_fim(tarefa)
        cache: dict[str, float] = {}
        cruz[mp][tid] = {}
        for ma in PRIORIDADE:
            resp = cand[ma][tid]
            if resp not in cache:
                cache[resp] = backend.pontuar_resposta(prompt, resp)
            cruz[mp][tid][ma] = cache[resp]
    backend.descarregar()
    print("PONTUADO", conjunto, mp, flush=True)

saida = Path("resultados/roteador_2026-10")
saida.mkdir(parents=True, exist_ok=True)
(saida / f"pontuacoes_{conjunto}.json").write_text(
    json.dumps({"cand": cand, "ok": ok, "cruz": cruz, "telemetria": tel, "adaptadores": adapt})
)
print("PRONTO", conjunto, flush=True)
