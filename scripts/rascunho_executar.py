# ruff: noqa: E501
"""Plano reranker/rascunho, estratégia 2: rascunho do 14B sem documentação -> API -> D1 (recuperador) e D2 (reranker).

Uso: HF_HOME=... uv run python -m scripts.rascunho_executar   (depois de scripts.reranker_executar)
"""

import ast
import json
import re

from save.backends.transformers_ import TransformersBackend
from save.bracos.variantes import FIM_MEIO, FIM_PREFIXO, FIM_SUFIXO, LIMITE_DIREITA
from save.recuperador.densa import docs_completos
from scripts.recuperador_proprio_executar import (
    CACHE,
    SAIDA,
    VERSAO,
    caminho_modelo_14b,
    tarefas_e_apis,
)
from scripts.reranker_executar import metricas_lista
from scripts.sintetico_gerar import _equivale

CHAMADA = re.compile(r"([A-Za-z_][\w]*(?:\.[A-Za-z_]\w*)*)\s*\(")


def aliases(contexto: str) -> dict[str, str]:
    mapa: dict[str, str] = {}
    for linha in contexto.splitlines():
        s = linha.strip()
        if not s.startswith(("import ", "from ")):
            continue
        try:
            arv = ast.parse(s)
        except SyntaxError:
            continue
        for n in ast.walk(arv):
            if isinstance(n, ast.Import):
                for a in n.names:
                    mapa[a.asname or a.name.split(".")[0]] = (
                        a.name if a.asname else a.name.split(".")[0]
                    )
            elif isinstance(n, ast.ImportFrom) and n.module and n.level == 0:
                for a in n.names:
                    mapa[a.asname or a.name] = f"{n.module}.{a.name}"
    return mapa


def api_do_rascunho(rascunho: str, esquerda: str, indice: set[str]) -> str | None:
    mapa = {**aliases(esquerda), **aliases(rascunho)}
    for m in CHAMADA.finditer(rascunho):
        partes = m.group(1).split(".")
        if partes[0] not in mapa:
            continue
        nome = ".".join([mapa[partes[0]], *partes[1:]])
        if nome in indice:
            return nome
        achado = [k for k in indice if _equivale(nome, k)]
        if achado:
            return sorted(achado)[0]
    return None


def montar(api: str | None, lista: list[str]) -> list[str]:
    if api is None:
        return lista[:3]
    return [api, *[a for a in lista if a != api][:2]]


def main() -> None:
    backend = TransformersBackend(caminho_modelo_14b(), semente=0)
    rr = {c: json.loads((SAIDA / f"rr_top10_{c}.json").read_text()) for c in ("dev", "final")}
    base = {
        "dev": json.loads((SAIDA / "v2_dev.json").read_text())["V1"]["4_top10"],
        "final": json.loads((SAIDA / "v2_top10_final.json").read_text()),
    }
    metr: dict = {}
    for c in ("dev", "final"):
        tarefas, apis = tarefas_e_apis(c)
        indice = set(docs_completos(CACHE, VERSAO[c]))
        arq = SAIDA / f"rascunhos_{c}.json"
        rasc = json.loads(arq.read_text()) if arq.exists() else {}
        for t in tarefas:
            if t.id_tarefa in rasc:
                continue
            prompt = f"{FIM_PREFIXO}{t.left_context}{FIM_SUFIXO}{t.right_context[:LIMITE_DIREITA]}{FIM_MEIO}"
            rasc[t.id_tarefa] = backend.gerar_bruto(prompt, max_tokens=128).texto
            arq.write_text(json.dumps(rasc))
        achadas = {
            t.id_tarefa: api_do_rascunho(rasc[t.id_tarefa], t.left_context, indice) for t in tarefas
        }
        d1 = {t.id_tarefa: montar(achadas[t.id_tarefa], base[c][t.id_tarefa]) for t in tarefas}
        d2 = {t.id_tarefa: montar(achadas[t.id_tarefa], rr[c][t.id_tarefa]) for t in tarefas}
        metr[c] = {
            "rascunho_acha_api": sum(v is not None for v in achadas.values()),
            "rascunho_api_correta": sum(
                achadas[t.id_tarefa] == a for t, a in zip(tarefas, apis, strict=True)
            ),
            "n": len(tarefas),
            "D1": metricas_lista([d1[t.id_tarefa] for t in tarefas], apis),
            "D2": metricas_lista([d2[t.id_tarefa] for t in tarefas], apis),
        }
        print("RASCUNHO", c, metr[c], flush=True)
        for nome, d in (("D1", d1), ("D2", d2)):
            (SAIDA / f"rd_top3_{c}_{nome}.json").write_text(
                json.dumps({k: v[:3] for k, v in d.items()})
            )
        (SAIDA / f"rr_top3_{c}_R.json").write_text(json.dumps({k: v[:3] for k, v in rr[c].items()}))
    (SAIDA / "rd_metricas.json").write_text(json.dumps(metr, indent=1))
    print("PRONTO", flush=True)


if __name__ == "__main__":
    main()
