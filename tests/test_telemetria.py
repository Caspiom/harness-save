"""Testes da telemetria.

O que se protege aqui é a integridade do dado, não o formato: falha sem
motivo, arquivo sobrescrito e linha perdida por buffer são os três jeitos
de terminar uma execução longa sem poder analisá-la.
"""

import json

import pytest

from save.telemetria import Registro, Telemetria, ler


def registro(**ajustes) -> Registro:
    base = dict(
        experimento="teste",
        id_tarefa="t1",
        braco="e",
        modelo="modelo/fumaca",
        biblioteca="pydantic",
        versao_alvo="2.9.2",
        tentativa=1,
        tokens_entrada=10,
        tokens_saida=20,
        ms=100,
        ok=True,
        temperatura=0.0,
    )
    return Registro(**{**base, **ajustes})


def test_falha_exige_motivo():
    # Sem isto, uma execução termina com reprovações que ninguém sabe explicar.
    with pytest.raises(ValueError, match="motivo_falha"):
        registro(ok=False)


def test_aprovado_nao_tem_motivo():
    with pytest.raises(ValueError, match="motivo_falha"):
        registro(ok=True, motivo_falha="timeout")


def test_tentativa_comeca_em_um():
    with pytest.raises(ValueError, match="tentativa"):
        registro(tentativa=0)


def test_registro_e_imutavel():
    r = registro()
    with pytest.raises(AttributeError):
        r.ok = False


def test_grava_uma_linha_por_tentativa(tmp_path):
    with Telemetria("exp", diretorio=tmp_path) as t:
        t.registrar(registro(tentativa=1, ok=False, motivo_falha="teste_falhou"))
        t.registrar(registro(tentativa=2, ok=True))
        caminho = t.caminho

    linhas = list(ler(caminho))
    assert [x["tentativa"] for x in linhas] == [1, 2]
    assert [x["ok"] for x in linhas] == [False, True]


def test_acrescenta_ts_e_execucao_constante(tmp_path):
    with Telemetria("exp", diretorio=tmp_path) as t:
        t.registrar(registro())
        t.registrar(registro(tentativa=2))
        caminho, execucao = t.caminho, t.execucao

    linhas = list(ler(caminho))
    assert {x["execucao"] for x in linhas} == {execucao}
    assert all(x["ts"] for x in linhas)


def test_nunca_sobrescreve(tmp_path):
    primeiro = Telemetria("exp", diretorio=tmp_path)
    primeiro.registrar(registro())
    primeiro.fechar()

    segundo = Telemetria("exp", diretorio=tmp_path)
    segundo.fechar()

    assert primeiro.caminho != segundo.caminho
    assert len(list(ler(primeiro.caminho))) == 1


def test_descarrega_a_cada_linha(tmp_path):
    # Execução longa que morre no meio precisa preservar o que já mediu.
    t = Telemetria("exp", diretorio=tmp_path)
    t.registrar(registro())
    assert len(t.caminho.read_text(encoding="utf-8").splitlines()) == 1
    t.fechar()


def test_nao_grava_campo_agregado(tmp_path):
    # Média e taxa saem do notebook. Se vazarem para cá, viram número
    # calculado duas vezes de jeitos diferentes.
    with Telemetria("exp", diretorio=tmp_path) as t:
        t.registrar(registro())
        caminho = t.caminho

    campos = set(json.loads(caminho.read_text(encoding="utf-8")).keys())
    assert not campos & {"acuracia", "media_ms", "total", "taxa_acerto"}


def test_acentuacao_sobrevive(tmp_path):
    with Telemetria("exp", diretorio=tmp_path) as t:
        t.registrar(registro(motivo_falha="erro_execucao", ok=False, id_tarefa="validação"))
        caminho = t.caminho

    assert next(ler(caminho))["id_tarefa"] == "validação"
