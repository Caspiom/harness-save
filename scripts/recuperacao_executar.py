"""Parte C do plano de fixação: documentação recuperada (BM25) no lugar da documentação exata.

Uso: HF_HOME=... uv run python scripts/recuperacao_executar.py
Inferência apenas, com os adaptadores finais (31 tarefas); grava
resultados/fixacao_2026-10/recuperacao_final_<nome>.json e imprime recall@3 e o resumo.
"""

import json
import re
import tarfile
from pathlib import Path

from save.backends.transformers_ import TransformersBackend
from save.bracos.variantes import prompt_fim_com_documentos
from save.corpus.construir import carregar_docs
from save.experimentos.passo_zero_versao import extrair_codigo
from save.roteamento.recuperacao import BM25, consulta_da_tarefa
from save.tarefas.libevolution import carregar_tarefas_libevolution
from save.verificadores.correspondencia import verificar_correspondencia

LOGS = Path.home() / "Projetos/TRM-Experimentos/logs"
ADAPT = Path.home() / "models/adaptadores"
CACHE = Path("dados/tarefas")
baixar = (LOGS / "baixar_pequenos.log").read_text(errors="ignore")
mid = {t: re.search(rf"PRONTO {t} (\S+)", baixar).group(1) for t in ("0.5B", "1.5B", "3B")}
mid["7B"] = re.search(
    r"PRONTO (\S+)", (LOGS / "download_qwen_coder.log").read_text(errors="ignore")
).group(1)
configs = [
    ("peq-0_5b", mid["0.5B"], ADAPT / "peq-0_5b-final"),
    ("peq-1_5b", mid["1.5B"], ADAPT / "peq-1_5b-final"),
    ("peq-3b", mid["3B"], ADAPT / "peq-3b-final"),
    ("7b", mid["7B"], ADAPT / "melhoria-final-fim"),
    ("fix-1_5b", mid["1.5B"], ADAPT / "fix-1_5b-final"),
    ("ctl-1_5b", mid["1.5B"], ADAPT / "ctl-1_5b-final"),
]
tarefas = carregar_tarefas_libevolution(versao="2_0_0", baixar=False, limite_observacao=500)

# API de cada tarefa (mesma ordem e filtro do carregador: só exemplos com documentação)
docs = carregar_docs(CACHE, "2.0.0")
with tarfile.open(CACHE / "pytorch_eval_examples.tar.gz") as tar:
    membro = tar.extractfile("torch_hard_introduced_or_deprecated/v_2_0_0.jsonl")
    assert membro is not None
    exemplos = [json.loads(x) for x in membro.read().decode().splitlines() if x.strip()]
apis = [e["api"] for e in exemplos if e.get("api") in docs]
assert len(apis) == len(tarefas), (len(apis), len(tarefas))

indice = BM25({api: f"{api} {texto}" for api, texto in docs.items()})
recuperados = {}
for t, api in zip(tarefas, apis, strict=True):
    top = indice.melhores(consulta_da_tarefa(t.left_context), 3)
    recuperados[t.id_tarefa] = {"api": api, "top3": top, "acertou_recall": api in top}
recall = sum(v["acertou_recall"] for v in recuperados.values()) / len(tarefas)
print(
    f"RECALL@3 {recall:.3f} ({sum(v['acertou_recall'] for v in recuperados.values())}/31)",
    flush=True,
)

saida = Path("resultados/fixacao_2026-10")
for nome, modelo_id, adaptador in configs:
    backend = TransformersBackend(modelo_id, semente=0, adaptador=str(adaptador))
    res = {}
    for t in tarefas:
        r = recuperados[t.id_tarefa]
        prompt = prompt_fim_com_documentos(t, [docs[a] for a in r["top3"]])
        texto = backend.gerar_bruto(prompt, max_tokens=128).texto
        ok = verificar_correspondencia(extrair_codigo(texto), t.target).aprovado
        res[t.id_tarefa] = {"ok": bool(ok), "texto": texto, **r}
    backend.descarregar()
    (saida / f"recuperacao_final_{nome}.json").write_text(json.dumps(res))
    print("RECUPERACAO", nome, sum(v["ok"] for v in res.values()), "/", len(res), flush=True)
print("PRONTO", flush=True)
