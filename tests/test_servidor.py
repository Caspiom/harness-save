"""Testes do servidor de geração (Etapa C).

Tudo roda com ``BackendFalso`` — sem GPU, sem rede, sem modelo real. O que
se protege aqui: o contrato das rotas (status, corpo, erros), a telemetria
por requisição (inclusive a que falha) e a integridade das linhas sob
requisições concorrentes.
"""

from __future__ import annotations

import json
import threading
import urllib.error
import urllib.request
from collections.abc import Sequence
from typing import Any

import pytest

from save.backends.base import Mensagem, Resposta
from save.backends.falso import BackendFalso
from save.servidor.api import Servidor
from save.telemetria import Telemetria, ler


class BackendBruto:
    """BackendFalso com ``gerar_bruto`` (formato FIM), para a rota bruta."""

    def __init__(self, **ajustes: Any) -> None:
        self._falso = BackendFalso(**ajustes)

    @property
    def nome(self) -> str:
        return self._falso.nome

    def gerar(self, mensagens: Sequence[Mensagem], max_tokens: int = 512) -> Resposta:
        return self._falso.gerar(mensagens, max_tokens)

    def gerar_bruto(self, prompt: str, max_tokens: int = 128) -> Resposta:
        return Resposta(
            texto=f"bruto:{prompt}",
            tokens_entrada=len(prompt.split()),
            tokens_saida=2,
            ms=0,
            modelo=self.nome,
            truncada=False,
        )

    def descarregar(self) -> None:
        pass


def _post(url: str, corpo: object) -> tuple[int, dict]:
    """POST de JSON; devolve (status, corpo decodificado) sem levantar em erro."""
    dados = (
        json.dumps(corpo).encode("utf-8")
        if isinstance(corpo, (dict, list))
        else str(corpo).encode("utf-8")
    )
    requisicao = urllib.request.Request(
        url, data=dados, headers={"Content-Type": "application/json"}, method="POST"
    )
    try:
        with urllib.request.urlopen(requisicao) as resposta:
            return resposta.status, json.loads(resposta.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode("utf-8"))


@pytest.fixture
def servidor(tmp_path):
    telemetria = Telemetria("servidor", diretorio=tmp_path)
    servidor = Servidor(BackendFalso(resposta="olá mundo", nome="falso"), telemetria=telemetria)
    porta = servidor.iniciar()
    yield servidor, telemetria, porta
    servidor.parar()
    telemetria.fechar()


def test_saude(servidor):
    _, telemetria, porta = servidor
    url = f"http://127.0.0.1:{porta}/saude"
    with urllib.request.urlopen(url) as resposta:
        corpo = json.loads(resposta.read().decode("utf-8"))
    assert resposta.status == 200
    assert corpo == {"status": "ok", "modelo": "falso"}
    assert telemetria.linhas == 0  # saúde não gera telemetria


def test_gerar_com_mensagens(servidor):
    _, telemetria, porta = servidor
    status, corpo = _post(
        f"http://127.0.0.1:{porta}/v1/gerar",
        {"mensagens": [{"papel": "usuario", "conteudo": "oi"}], "id": "t1"},
    )
    assert status == 200
    assert corpo == {
        "texto": "olá mundo",
        "tokens_entrada": 1,
        "tokens_saida": 2,
        "ms": 0,
        "modelo": "falso",
        "truncada": False,
    }
    assert telemetria.linhas == 1


def test_gerar_bruto_e_501_sem_metodo(servidor, tmp_path):
    _, _, porta = servidor
    # Backend com gerar_bruto:
    telemetria = Telemetria("servidor", diretorio=tmp_path)
    bruto = Servidor(BackendBruto(resposta="x"), telemetria=telemetria)
    porta_bruto = bruto.iniciar()
    try:
        status, corpo = _post(
            f"http://127.0.0.1:{porta_bruto}/v1/gerar_bruto", {"prompt": "def f():"}
        )
        assert status == 200
        assert corpo["texto"] == "bruto:def f():"
        assert telemetria.linhas == 1
    finally:
        bruto.parar()
        telemetria.fechar()
    # Backend sem gerar_bruto:
    status, corpo = _post(f"http://127.0.0.1:{porta}/v1/gerar_bruto", {"prompt": "x"})
    assert status == 501
    assert "gerar_bruto" in corpo["erro"]


def test_400_json_invalido_e_campo_faltando(servidor):
    _, telemetria, porta = servidor
    status, corpo = _post(f"http://127.0.0.1:{porta}/v1/gerar", "{isso nao e json")
    assert status == 400
    assert "erro" in corpo
    status, corpo = _post(f"http://127.0.0.1:{porta}/v1/gerar", {"max_tokens": 8})
    assert status == 400
    assert "mensagens" in corpo["erro"]
    status, corpo = _post(f"http://127.0.0.1:{porta}/v1/gerar_bruto", {"max_tokens": 8})
    assert status == 400
    assert "prompt" in corpo["erro"]
    assert telemetria.linhas == 0  # erro de corpo não gera telemetria


def test_404_rota_inexistente(servidor):
    _, _, porta = servidor
    with pytest.raises(urllib.error.HTTPError) as erro:
        urllib.request.urlopen(f"http://127.0.0.1:{porta}/nao-existe")
    assert erro.value.code == 404
    corpo = json.loads(erro.value.read().decode("utf-8"))
    assert "erro" in corpo


def test_excecao_do_backend_vira_500_e_grava_falha(tmp_path):
    class BackendQuebra(BackendFalso):
        def gerar(self, mensagens, max_tokens: int = 512) -> Resposta:
            raise RuntimeError("o modelo quebrou")

    telemetria = Telemetria("servidor", diretorio=tmp_path)
    servidor = Servidor(BackendQuebra(), telemetria=telemetria)
    porta = servidor.iniciar()
    try:
        status, corpo = _post(
            f"http://127.0.0.1:{porta}/v1/gerar",
            {"mensagens": [{"papel": "usuario", "conteudo": "oi"}], "id": "t-falha"},
        )
        assert status == 500
        assert "o modelo quebrou" in corpo["erro"]
    finally:
        servidor.parar()
        telemetria.fechar()

    linhas = list(ler(telemetria.caminho))
    assert len(linhas) == 1
    linha = linhas[0]
    assert linha["ok"] is False
    assert linha["motivo_falha"] == "erro_execucao"
    assert linha["id_tarefa"] == "t-falha"
    assert linha["texto_gerado"] is None


def test_telemetria_grava_uma_linha_por_requisicao(servidor):
    _, telemetria, porta = servidor
    _post(
        f"http://127.0.0.1:{porta}/v1/gerar",
        {"mensagens": [{"papel": "sistema", "conteudo": "você é útil"},
                       {"papel": "usuario", "conteudo": "oi"}], "id": "t1"},
    )
    linhas = list(ler(telemetria.caminho))
    assert len(linhas) == 1
    linha = linhas[0]
    assert linha["experimento"] == "servidor"
    assert linha["id_tarefa"] == "t1"
    assert linha["braco"] == "servidor"
    assert linha["modelo"] == "falso"
    assert linha["biblioteca"] == "n/a"
    assert linha["versao_alvo"] == "n/a"
    assert linha["tentativa"] == 1
    assert linha["tokens_entrada"] == 4  # "você é útil" (3) + "oi" (1)
    assert linha["tokens_saida"] == 2
    assert linha["ms"] == 0
    assert linha["ok"] is True
    assert linha["temperatura"] is None
    assert linha["truncada"] is False
    assert linha["texto_gerado"] == "olá mundo"
    assert linha["motivo_falha"] is None


def test_requisicoes_concorrentes_gravam_linhas_integras(tmp_path):
    telemetria = Telemetria("servidor", diretorio=tmp_path)
    servidor = Servidor(BackendFalso(resposta="resposta longa o bastante"), telemetria=telemetria)
    porta = servidor.iniciar()
    erros: list[Exception] = []

    def gera(i: int) -> None:
        try:
            status, _ = _post(
                f"http://127.0.0.1:{porta}/v1/gerar",
                {"mensagens": [{"papel": "usuario", "conteudo": f"oi {i}"}], "id": f"t{i}"},
            )
            assert status == 200
        except Exception as e:
            erros.append(e)

    threads = [threading.Thread(target=gera, args=(i,)) for i in range(8)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    servidor.parar()
    telemetria.fechar()

    assert not erros
    linhas = list(ler(telemetria.caminho))
    assert len(linhas) == 8
    assert {linha["id_tarefa"] for linha in linhas} == {f"t{i}" for i in range(8)}
    assert all(linha["texto_gerado"] == "resposta longa o bastante" for linha in linhas)
