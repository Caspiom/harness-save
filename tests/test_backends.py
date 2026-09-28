"""Testes do contrato de backend.

Os testes rápidos não carregam modelo nenhum: usam um backend falso, o que
já é a prova de que o contrato é pequeno o bastante para ser cumprido por
qualquer coisa. O teste que realmente gera texto está marcado como
``integracao`` e não roda por padrão.
"""

from collections.abc import Sequence

import pytest

from save.backends import Backend, Mensagem, Resposta, sistema, usuario
from save.backends.api import ApiBackend
from save.backends.falso import BackendFalso as BackendFalsoModulo
from save.backends.transformers_ import PAPEL_PARA_CHAT, TransformersBackend

MODELO_FUMACA = "Qwen/Qwen2.5-0.5B-Instruct"


class BackendFalso:
    """Cumpre o contrato sem herdar de nada e sem carregar modelo."""

    nome = "falso"

    def __init__(self) -> None:
        self.chamadas: list[Sequence[Mensagem]] = []
        self.descarregado = False

    def gerar(self, mensagens: Sequence[Mensagem], max_tokens: int = 512) -> Resposta:
        self.chamadas.append(mensagens)
        return Resposta(
            texto="resposta",
            tokens_entrada=sum(len(m.conteudo.split()) for m in mensagens),
            tokens_saida=1,
            ms=0,
            modelo=self.nome,
            truncada=False,
        )

    def descarregar(self) -> None:
        self.descarregado = True


def test_backend_falso_cumpre_o_contrato():
    assert isinstance(BackendFalso(), Backend)


def test_resposta_e_imutavel():
    r = Resposta("oi", 1, 1, 0, "m", False)
    with pytest.raises(AttributeError):
        r.texto = "outro"


def test_atalhos_de_papel():
    assert sistema("s").papel == "sistema"
    assert usuario("u").papel == "usuario"


def test_todo_papel_tem_traducao_para_o_gabarito_de_conversa():
    # Se alguém acrescentar um papel em base.py e esquecer daqui, quebra.
    from typing import get_args

    from save.backends.base import Papel

    assert set(get_args(Papel)) == set(PAPEL_PARA_CHAT)


def test_gerar_recebe_a_conversa_inteira():
    b = BackendFalso()
    b.gerar([sistema("Responda para a versão 2.9."), usuario("Como faço X?")])
    assert len(b.chamadas[0]) == 2
    assert b.chamadas[0][0].papel == "sistema"


def test_nome_inclui_a_revisao_quando_houver():
    assert TransformersBackend("org/m").nome == "org/m"
    assert TransformersBackend("org/m", revisao="abc123").nome == "org/m@abc123"


def test_conversa_vazia_e_erro():
    with pytest.raises(ValueError):
        TransformersBackend(MODELO_FUMACA).gerar([])


def test_construir_nao_carrega_o_modelo():
    # Construir precisa ser barato: nada de baixar peso no import.
    b = TransformersBackend(MODELO_FUMACA)
    assert b._modelo is None


@pytest.mark.integracao
def test_gera_texto_de_verdade():
    b = TransformersBackend(MODELO_FUMACA, semente=0)
    try:
        r = b.gerar([usuario("Responda apenas: ok")], max_tokens=16)
        assert r.texto.strip()
        assert r.tokens_entrada > 0
        assert r.tokens_saida > 0
        assert r.ms > 0
        assert r.modelo == MODELO_FUMACA
    finally:
        b.descarregar()


# --- BackendFalso (save/backends/falso.py) ---------------------------------


def test_backend_falso_modulo_cumpre_o_contrato():
    assert isinstance(BackendFalsoModulo(), Backend)


def test_backend_falso_devolve_texto_fixo_e_conta_tokens():
    b = BackendFalsoModulo(resposta="olá mundo", ms=3)
    r = b.gerar([usuario("oi")])
    assert r.texto == "olá mundo"
    assert r.tokens_entrada == 1  # "oi"
    assert r.tokens_saida == 2  # "olá mundo"
    assert r.ms == 3
    assert r.modelo == "falso"
    assert r.truncada is False


def test_backend_falso_com_funcao_mapeia_a_conversa():
    b = BackendFalsoModulo(funcao=lambda msgs: f"vi {len(msgs)} mensagens")
    r = b.gerar([sistema("s"), usuario("u")])
    assert r.texto == "vi 2 mensagens"


def test_backend_falso_guarda_as_chamadas():
    b = BackendFalsoModulo(resposta="x")
    b.gerar([usuario("a")])
    b.gerar([usuario("b")])
    assert len(b.chamadas) == 2
    assert b.chamadas[0][0].conteudo == "a"
    assert b.chamadas[1][0].conteudo == "b"


def test_backend_falso_descarregar_e_idempotente():
    b = BackendFalsoModulo()
    b.descarregar()
    b.descarregar()  # não levanta


# --- ApiBackend (save/backends/api.py) --------------------------------------


def test_api_backend_sem_chave_levanta_runtime_error(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    with pytest.raises(RuntimeError, match="ANTHROPIC_API_KEY"):
        ApiBackend()


def test_api_backend_com_chave_explicita_construi(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    b = ApiBackend(chave="sk-ant-teste")
    assert b.nome == "claude-sonnet-5"
    b.descarregar()


def test_api_backend_modelo_configuravel(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    b = ApiBackend(modelo="claude-haiku-1", chave="sk-ant-teste")
    assert b.nome == "claude-haiku-1"
    b.descarregar()


def test_api_backend_aceita_chave_do_ambiente(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-ant-ambiente")
    b = ApiBackend()
    assert b.nome == "claude-sonnet-5"
    b.descarregar()
