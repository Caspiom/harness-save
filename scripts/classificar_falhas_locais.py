"""Classifica as tarefas dos braços locais (telemetria arquivada) em: resolvida, API certa com
argumento/caminho diferente, API diferente. Heurística: compara o nome final da primeira chamada do
texto gerado na 1ª tentativa com o do alvo.
Grava resultados/passo_zero_2026-10/classificacao_falhas_locais.json.
Uso: uv run python scripts/classificar_falhas_locais.py
"""

import collections
import json
import re
from pathlib import Path

from save.tarefas.libevolution import carregar_tarefas_libevolution

RES = Path("resultados/passo_zero_2026-10")
TAREFAS = {t.id_tarefa: t for t in carregar_tarefas_libevolution(versao="2_0_0")}
BRACOS = {
    "E 7B": ("2026-10-27_passo_zero_versao_01.jsonl", "e", None),
    "E0 7B": ("2026-10-27_passo_zero_versao_01.jsonl", "e0", None),
    "E 7B + LoRA (3 ép.)": ("2026-10-29_passo_zero_versao_01.jsonl", "e", "torch-lora-v1"),
    "E0 7B + LoRA (3 ép.)": ("2026-10-29_passo_zero_versao_02.jsonl", "e0", "torch-lora-v1"),
}


def nome_api(codigo: str) -> str | None:
    m = re.search(r"([A-Za-z_][\w\.]*)\s*\(", codigo or "")
    return m.group(1) if m else None


def classificar(tentativas: list[dict], alvo: str) -> str:
    if any(t["ok"] for t in tentativas):
        return "resolvida"
    gerado = (tentativas[0].get("texto_gerado") or "").replace("```python", "").replace("```", "")
    if not gerado.strip():
        return "vazia"
    a, g = nome_api(alvo), nome_api(gerado)
    if a and g and g.split(".")[-1] == a.split(".")[-1]:
        return "API certa, argumento ou caminho diferente"
    return "API diferente"


saida = {}
for nome, (arquivo, braco, adaptador) in BRACOS.items():
    por_tarefa: dict[str, list[dict]] = {}
    for linha in (RES / arquivo).read_text().splitlines():
        r = json.loads(linha)
        if r["braco"] == braco and r.get("adaptador") == adaptador:
            por_tarefa.setdefault(r["id_tarefa"], []).append(r)
    classes = {t: classificar(rs, TAREFAS[t].target) for t, rs in por_tarefa.items()}
    contagem = dict(collections.Counter(classes.values()))
    saida[nome] = {"contagem": contagem, "por_tarefa": classes}
(RES / "classificacao_falhas_locais.json").write_text(
    json.dumps(saida, ensure_ascii=False, indent=1)
)
for nome, v in saida.items():
    print(nome, v["contagem"])
