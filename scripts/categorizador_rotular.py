# ruff: noqa: E501
"""Plano do categorizador: rotula a amostra com S1 (1,5B) ou S2 (14B), em blocos de 100, retomável.

Uso: HF_HOME=... uv run python -m scripts.categorizador_rotular S1|S2
Saída: resultados/categorizador_2026-11/rotulos_<S>.json ({id: ok}); telemetria em resultados/melhoria_2026-10/.
"""

import json
import re
import sys
from pathlib import Path

from save.backends.transformers_ import TransformersBackend
from save.corpus.construir import tarefas_do_corpus
from save.experimentos.melhoria import executar_variante

SAIDA = Path("resultados/categorizador_2026-11")
LOGS = Path.home() / "Projetos/TRM-Experimentos/logs"
ADAPT = Path.home() / "models/adaptadores"


def caminho_modelo(log: str, rotulo: str) -> str:
    return re.search(
        rf"PRONTO {re.escape(rotulo)} (\S+)", (LOGS / log).read_text(errors="ignore")
    ).group(1)  # type: ignore[union-attr]


def main() -> None:
    s = sys.argv[1]
    modelo, adaptador = (
        (caminho_modelo("baixar_pequenos.log", "1.5B"), ADAPT / "peq-1_5b-final")
        if s == "S1"
        else (caminho_modelo("baixar_novos.log", "14B"), ADAPT / "g14b-final")
    )
    tarefas = tarefas_do_corpus(SAIDA / "amostra.jsonl")
    arq = SAIDA / f"rotulos_{s}.json"
    rotulos: dict[str, bool] = json.loads(arq.read_text()) if arq.exists() else {}
    backend = TransformersBackend(modelo, semente=0, adaptador=str(adaptador))
    for ini in range(0, len(tarefas), 100):
        bloco = [t for t in tarefas[ini : ini + 100] if t.id_tarefa not in rotulos]
        if not bloco:
            continue
        caminho = executar_variante(
            bloco,
            backend,
            "A4",
            diretorio=Path("resultados/melhoria_2026-10"),
            execucao=f"cat-{s}-{ini // 100:02d}",
        )
        por: dict[str, bool] = {}
        for linha in caminho.read_text().splitlines():
            r = json.loads(linha)
            por[r["id_tarefa"]] = por.get(r["id_tarefa"], False) or r["ok"]
        rotulos.update(por)
        arq.write_text(json.dumps(rotulos))
        print(f"{s} {len(rotulos)}/{len(tarefas)} acertos={sum(rotulos.values())}", flush=True)
    print("PRONTO", s, flush=True)


if __name__ == "__main__":
    main()
