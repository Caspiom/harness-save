"""Painel de terminal (C7): comandos, exibição do resultado e métricas da sessão."""

import asyncio

import pytest

pytest.importorskip("textual")

from textual.widgets import Input, RichLog, Static  # noqa: E402

from save.interface.tui import PainelSAVE  # noqa: E402
from save.servidor.conversador import Resultado  # noqa: E402


def resultado(origem="local", motivo=None, conf=-0.01):
    return Resultado("torch.relu(x)", origem, motivo, conf, 12.0, 7.0, 3.0, 2.0, 100, 50)


def texto_log(app) -> str:
    return "\n".join(str(linha.text) for linha in app.query_one("#conversa", RichLog).lines)


def texto_painel(app) -> str:
    return str(app.query_one("#painel", Static).render())


async def digitar(pilot, texto: str) -> None:
    pilot.app.query_one(Input).value = texto
    await pilot.press("enter")
    await pilot.pause(0.3)


def test_pedido_local_e_escalado_atualizam_log_e_painel():
    respostas = iter([resultado("local"), resultado("fronteira", "confianca", -0.9)])
    app = PainelSAVE(lambda t, v: next(respostas), versoes=["2.0.0", "1.10.0"])

    async def roda():
        async with app.run_test() as pilot:
            await digitar(pilot, "preciso do relu")
            await digitar(pilot, "outro pedido")
            return texto_log(app), texto_painel(app)

    log, painel = asyncio.run(roda())
    assert "preciso do relu" in log and "torch.relu(x)" in log
    assert "local" in log and "fronteira" in log and "escalada por confianca" in log
    assert "Pedidos: 2" in painel and "Atendidos localmente: 1 (50%)" in painel
    assert "por confianca: 1" in painel and "Orquestração" in painel


def test_comando_de_versao_e_chamada_com_a_versao_ativa():
    vistas = []

    def atender(texto, versao):
        vistas.append(versao)
        return resultado()

    app = PainelSAVE(atender, versoes=["2.0.0", "1.10.0"])

    async def roda():
        async with app.run_test() as pilot:
            await digitar(pilot, "/v 1.10.0")
            await digitar(pilot, "pedido")
            return texto_painel(app)

    painel = asyncio.run(roda())
    assert vistas == ["1.10.0"] and "Versão ativa: 1.10.0" in painel


def test_entrada_vazia_nao_chama_o_conversador():
    chamadas = []
    app = PainelSAVE(lambda t, v: chamadas.append(t) or resultado())

    async def roda():
        async with app.run_test() as pilot:
            await digitar(pilot, "   ")

    asyncio.run(roda())
    assert chamadas == []


def test_colchetes_do_texto_nao_viram_marcacao():
    r = Resultado("[fronteira] x[0]", "fronteira", "confianca", -0.9, 5.0, 0.0, 0.0, 0.0, 10, 10)
    app = PainelSAVE(lambda t, v: r)

    async def roda():
        async with app.run_test() as pilot:
            await digitar(pilot, "[b]pedido[/b]")
            return texto_log(app)

    log = asyncio.run(roda())
    assert "[fronteira] x[0]" in log and "[b]pedido[/b]" in log
