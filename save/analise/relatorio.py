"""Métricas do experimento a partir dos JSONL de telemetria (docs/04, A8).

Três medidas, todas derivadas do que a telemetria gravou — nada é
recalculado em outro lugar: compatibilidade por braço, custo por tarefa
concluída e distribuição de tentativas. As funções de métrica operam só
sobre a lista de dicts que ``carregar`` devolve; testam sem tocar disco.
"""

from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path

from save.telemetria.jsonl import ler


def carregar(caminhos: Iterable[Path | str]) -> list[dict]:
    """Concatena os registros de um ou mais arquivos JSONL de telemetria."""
    registros: list[dict] = []
    for caminho in caminhos:
        registros.extend(ler(caminho))
    return registros


def _desfechos_finais(registros: list[dict]) -> dict[tuple[str, str], dict]:
    """Um registro por (id_tarefa, braco): o de maior ``tentativa``.

    O laço de retrabalho (docs/04, A6) para na primeira tentativa aprovada;
    se nunca aprovar, a última tentativa é o desfecho final do par.
    """
    desfechos: dict[tuple[str, str], dict] = {}
    for registro in registros:
        chave = (registro["id_tarefa"], registro["braco"])
        atual = desfechos.get(chave)
        if atual is None or registro["tentativa"] > atual["tentativa"]:
            desfechos[chave] = registro
    return desfechos


def compatibilidade_por_braco(registros: list[dict]) -> dict[str, float]:
    """Fração de tarefas terminadas aprovadas, por braço.

    Conta só o desfecho final de cada (id_tarefa, braco); tentativas
    anteriores de retrabalho não contam. Braço sem nenhuma tarefa não
    aparece no resultado.
    """
    por_braco: dict[str, list[bool]] = {}
    for (_id_tarefa, braco), desfecho in _desfechos_finais(registros).items():
        por_braco.setdefault(braco, []).append(desfecho["ok"])
    return {
        braco: sum(oks) / len(oks)
        for braco, oks in por_braco.items()
    }


def custo_por_tarefa_concluida(registros: list[dict]) -> dict[str, float | None]:
    """Tokens de todas as tentativas divididos pelas tarefas concluídas, por braço.

    O retrabalho conta como custo: somam-se ``tokens_entrada + tokens_saida``
    de TODAS as tentativas do braço, inclusive as que falharam, e dividem pelo
    número de tarefas cujo desfecho final foi aprovado. Braço sem nenhuma
    tarefa concluída devolve ``None``.
    """
    tokens: dict[str, int] = {}
    for registro in registros:
        braco = registro["braco"]
        tokens[braco] = tokens.get(braco, 0) + registro["tokens_entrada"] + registro["tokens_saida"]

    concluidas: dict[str, int] = {}
    for (_id_tarefa, braco), desfecho in _desfechos_finais(registros).items():
        if desfecho["ok"]:
            concluidas[braco] = concluidas.get(braco, 0) + 1

    return {
        braco: (total / concluidas[braco] if braco in concluidas else None)
        for braco, total in tokens.items()
    }


def distribuicao_tentativas(registros: list[dict]) -> dict[str, dict[int, int]]:
    """Quantas tarefas levaram N tentativas até o desfecho final, por braço.

    N é o maior ``tentativa`` de cada (id_tarefa, braco), independentemente
    de a tarefa ter passado ou não.
    """
    distribuicao: dict[str, dict[int, int]] = {}
    for (_id_tarefa, braco), desfecho in _desfechos_finais(registros).items():
        por_braco = distribuicao.setdefault(braco, {})
        n = desfecho["tentativa"]
        por_braco[n] = por_braco.get(n, 0) + 1
    return distribuicao
