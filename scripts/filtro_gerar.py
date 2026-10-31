"""Parte B do plano de fixação: gera K=8 respostas amostradas por tarefa e as pontua (sem gabarito).

Uso: HF_HOME=... uv run python scripts/filtro_gerar.py <dev|final>
Para cada adaptador do conjunto, grava resultados/fixacao_2026-10/filtro_<conjunto>_<nome>.json
com a resposta gulosa já arquivada e as amostradas, cada uma com autopontuação; o verificador é
guardado só para a medição posterior (nunca entra na escolha).
"""

import json
import os
import re
import sys
from pathlib import Path

from save.backends.transformers_ import TransformersBackend
from save.bracos.variantes import prompt_fim
from save.especializacao.dados import _excluido
from save.experimentos.passo_zero_versao import extrair_codigo
from save.roteamento.roteadores import normalizar
from save.tarefas.libevolution import carregar_tarefas_libevolution
from save.verificadores.correspondencia import verificar_correspondencia

K = 8
conjunto = sys.argv[1]
LOGS = Path.home() / "Projetos/TRM-Experimentos/logs"
ADAPT = Path.home() / "models/adaptadores"
log = "".join(
    (LOGS / f).read_text(errors="ignore")
    for f in (
        "pequenos_avalia.log",
        "melhoria_fase2.log",
        "melhoria_fase3.log",
        "fixacao_avalia.log",
    )
    if (LOGS / f).exists()
)
arq = dict(re.findall(r"RESULTADO (\S+): final \d+/\d+ \| (\S+)", log))
baixar = (LOGS / "baixar_pequenos.log").read_text(errors="ignore")
mid = {t: re.search(rf"PRONTO {t} (\S+)", baixar).group(1) for t in ("0.5B", "1.5B", "3B")}
mid["7B"] = re.search(
    r"PRONTO (\S+)", (LOGS / "download_qwen_coder.log").read_text(errors="ignore")
).group(1)
sufixo = "dev" if conjunto == "dev" else "final"
configs = []  # (nome, modelo_id, adaptador, telemetria_gulosa)
for t, tag in (("0.5B", "0_5b"), ("1.5B", "1_5b"), ("3B", "3b")):
    configs.append(
        (f"peq-{tag}", mid[t], ADAPT / f"peq-{tag}-{sufixo}", arq[f"{sufixo}-peq-{tag}-ft"])
    )
if conjunto == "dev":
    configs.append(("7b", mid["7B"], ADAPT / "melhoria-t1", arq["dev-fase2-t1"]))
else:
    configs.append(("7b", mid["7B"], ADAPT / "melhoria-final-fim", arq["final-c2-adaptador-fim"]))
for arm in ("fix", "ctl"):
    chave = f"{sufixo}-fixacao-{arm}-1_5b"
    if chave in arq:
        configs.append((f"{arm}-1_5b", mid["1.5B"], ADAPT / f"{arm}-1_5b-{sufixo}", arq[chave]))
if conjunto == "dev":
    tarefas = carregar_tarefas_libevolution(
        versao="1_10_0", baixar=False, limite_observacao=500, excluir_api=_excluido
    )
else:
    tarefas = carregar_tarefas_libevolution(versao="2_0_0", baixar=False, limite_observacao=500)
saida = Path("resultados/fixacao_2026-10")
saida.mkdir(parents=True, exist_ok=True)

for nome, modelo_id, adaptador, telemetria in configs:
    destino = saida / f"filtro_{conjunto}_{nome}.json"
    try:  # retomável: pula o que já foi gerado e está íntegro (queda de energia de 27/10 e 31/10)
        if len(json.loads(destino.read_text())) == len(tarefas):
            print("JA_EXISTE", conjunto, nome, flush=True)
            continue
    except (OSError, json.JSONDecodeError):
        pass
    gulosa = {}
    for linha in Path(telemetria).read_text().splitlines():
        r = json.loads(linha)
        if r["tentativa"] == 1:
            gulosa[r["id_tarefa"]] = (r["texto_gerado"], bool(r["ok"]))
    backend = TransformersBackend(modelo_id, semente=0, adaptador=str(adaptador))
    resultado = {}
    for i, t in enumerate(tarefas):
        prompt = prompt_fim(t)
        texto_g, ok_g = gulosa[t.id_tarefa]
        resp_g = normalizar(extrair_codigo(texto_g))
        cands = []
        for texto in backend.amostrar(prompt, K, semente=1000 + i):
            ok = verificar_correspondencia(extrair_codigo(texto), t.target).aprovado
            cands.append({"resp": normalizar(extrair_codigo(texto)), "ok": bool(ok)})
        cache = {}
        for c in [{"resp": resp_g}, *cands]:
            if c["resp"] not in cache:
                cache[c["resp"]] = backend.pontuar_resposta(prompt, c["resp"])
        resultado[t.id_tarefa] = {
            "observacao": t.observacao,
            "gulosa": {"resp": resp_g, "ok": ok_g, "score": cache[resp_g]},
            "amostras": [{**c, "score": cache[c["resp"]]} for c in cands],
        }
    backend.descarregar()
    destino.write_text(json.dumps(resultado))
    os.sync()
    print("GERADO", conjunto, nome, flush=True)
print("PRONTO", conjunto, flush=True)
