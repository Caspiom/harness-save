"""Testes do módulo de análise (docs/04, A8).

As métricas são conferidas à mão num conjunto pequeno de registros:
tarefas aprovadas na 1a tentativa, só na 2a e nunca (teto atingido).
É daí que sai a medida de retrabalho do laço de A6 — errar o
desfecho final de cada (id_tarefa, braco) erra as três métricas.
"""

import json

from save.analise import relatorio


def registro(
    id_tarefa: str,
    braco: str,
    tentativa: int,
    ok: bool,
    tokens_entrada: int = 10,
    tokens_saida: int = 20,
) -> dict:
    """Um registro no formato que ``save.telemetria.jsonl.ler`` devolve."""
    return {
        "id_tarefa": id_tarefa,
        "braco": braco,
        "tentativa": tentativa,
        "ok": ok,
        "tokens_entrada": tokens_entrada,
        "tokens_saida": tokens_saida,
    }


def registros_exemplo() -> list[dict]:
    # b1: t1 aprova na 1a; t2 só na 2a; t3 nunca (teto atingido).
    # b2: t1 nunca; t4 aprova na 1a.
    # b3: nenhuma tarefa concluída.
    return [
        registro("t1", "b1", 1, True, 10, 20),
        registro("t2", "b1", 1, False, 10, 10),
        registro("t2", "b1", 2, True, 10, 20),
        registro("t3", "b1", 1, False, 5, 5),
        registro("t3", "b1", 2, False, 5, 5),
        registro("t1", "b2", 1, False, 100, 100),
        registro("t1", "b2", 2, False, 100, 100),
        registro("t4", "b2", 1, True, 50, 50),
        registro("t1", "b3", 1, False, 7, 3),
    ]


def test_compatibilidade_por_braco():
    # b1: 2 de 3 tarefas terminaram aprovadas; b2: 1 de 2; b3: 0 de 1.
    assert relatorio.compatibilidade_por_braco(registros_exemplo()) == {
        "b1": 2 / 3,
        "b2": 0.5,
        "b3": 0.0,
    }


def test_custo_por_tarefa_concluida():
    # b1: (30 + 20 + 30 + 10 + 10) / 2 = 50.0 — o retrabalho de t2 e a
    #       falha de t3 contam como custo.
    # b2: (200 + 200 + 100) / 1 = 500.0.
    # b3: sem tarefa concluída -> None, não division by zero.
    assert relatorio.custo_por_tarefa_concluida(registros_exemplo()) == {
        "b1": 50.0,
        "b2": 500.0,
        "b3": None,
    }


def test_braco_sem_tarefa_concluida_nao_erro():
    registros = [registro("t1", "b1", 1, False), registro("t1", "b1", 2, False)]
    assert relatorio.custo_por_tarefa_concluida(registros) == {"b1": None}


def test_distribuicao_tentativas():
    # b1: uma tarefa em 1 tentativa, duas em 2; b2: uma em cada; b3: uma em 1.
    assert relatorio.distribuicao_tentativas(registros_exemplo()) == {
        "b1": {1: 1, 2: 2},
        "b2": {1: 1, 2: 1},
        "b3": {1: 1},
    }


def test_carregar_junta_dois_arquivos(tmp_path):
    primeiro = tmp_path / "a.jsonl"
    segundo = tmp_path / "b.jsonl"
    linhas_a = [registro("t1", "b1", 1, True), registro("t2", "b1", 1, False)]
    linhas_b = [registro("t2", "b1", 2, True)]
    for caminho, linhas in ((primeiro, linhas_a), (segundo, linhas_b)):
        with caminho.open("w", encoding="utf-8") as f:
            for linha in linhas:
                f.write(json.dumps(linha, ensure_ascii=False) + "\n")

    registros = relatorio.carregar([str(primeiro), segundo])
    assert len(registros) == 3
    assert [r["id_tarefa"] for r in registros] == ["t1", "t2", "t2"]
    # As métricas funcionam sobre o dado concatenado: t2 só aprovou na 2a.
    assert relatorio.compatibilidade_por_braco(registros) == {"b1": 1.0}
    assert relatorio.distribuicao_tentativas(registros) == {"b1": {1: 1, 2: 1}}


def test_entrada_vazia():
    assert relatorio.carregar([]) == []
    assert relatorio.compatibilidade_por_braco([]) == {}
    assert relatorio.custo_por_tarefa_concluida([]) == {}
    assert relatorio.distribuicao_tentativas([]) == {}
