"""Testes dos três braços (passo A5).

Rapidíssimos: nenhum modelo, nenhuma rede. Os braços recebem o backend como
parâmetro (injeção de dependência), então aqui eles rodam com um
``BackendFalso`` — a mesma injeção que a execução real usa com
``ApiBackend``/``TransformersBackend``.
"""

from save.backends import Backend, Resposta
from save.backends.falso import BackendFalso
from save.bracos.b1_fronteira import b1
from save.bracos.b2_fronteira_rag import b2
from save.bracos.e_local import e
from save.experimentos.passo_zero_versao import Tarefa

TAREFA = Tarefa(
    id_tarefa="pandas-01",
    biblioteca="pandas",
    versao_alvo="2.2.3",
    enunciado="Concatene uma nova linha ao final de um DataFrame existente chamado df.",
    observacao="DataFrame.append() foi removido em pandas 2.0.",
    codigo_correto="import pandas as pd\nresultado = 1\n",
    resultado_esperado="[3, [1, 2, 5], [3, 4, 6]]",
)


def _conteudo(backend: BackendFalso) -> str:
    """O texto do único turno não-sistema da última chamada do backend."""
    ultima = backend.chamadas[-1]
    nao_sistema = [m for m in ultima if m.papel != "sistema"]
    assert len(nao_sistema) == 1
    return nao_sistema[0].conteudo


def test_b1_envia_so_o_enunciado_sem_contexto_de_versao():
    backend = BackendFalso(resposta="codigo")
    resposta = b1(TAREFA, backend)
    assert isinstance(resposta, Resposta)
    conteudo = _conteudo(backend)
    assert TAREFA.enunciado in conteudo
    # B1 é o piso: nenhuma informação sobre a versão-alvo no prompt.
    assert "2.2.3" not in conteudo
    assert TAREFA.observacao not in conteudo
    assert not any(m.papel == "sistema" for m in backend.chamadas[-1])


def test_b2_injeta_a_observacao_como_documentacao_da_versao():
    backend = BackendFalso(resposta="codigo")
    resposta = b2(TAREFA, backend)
    assert isinstance(resposta, Resposta)
    conteudo = _conteudo(backend)
    assert TAREFA.enunciado in conteudo
    # A observacao entra no contexto como se fosse a documentação da versão.
    assert TAREFA.observacao in conteudo
    assert TAREFA.versao_alvo in conteudo


def test_e_fixa_a_versao_no_papel_sistema():
    backend = BackendFalso(resposta="codigo")
    resposta = e(TAREFA, backend)
    assert isinstance(resposta, Resposta)
    mensagens = backend.chamadas[-1]
    sistema_msgs = [m for m in mensagens if m.papel == "sistema"]
    assert len(sistema_msgs) == 1
    # A fixação por versão é a identidade do especialista, declarada no sistema.
    assert TAREFA.versao_alvo in sistema_msgs[0].conteudo
    assert TAREFA.biblioteca in sistema_msgs[0].conteudo
    assert TAREFA.enunciado in _conteudo(backend)


def test_b1_b2_e_sao_funcoes_que_recebem_o_backend():
    # O braço não instancia backend: recebe. Se alguém trocar por classe,
    # quebra aqui.
    for funcao in (b1, b2, e):
        assert callable(funcao)
        assert not isinstance(funcao, type)


def test_b1_b2_e_cumprem_o_contrato_de_backend_por_injecao():
    # Qualquer coisa que cumpra Backend serve de motor para os três braços.
    for funcao in (b1, b2, e):
        assert isinstance(BackendFalso(), Backend)
        resposta = funcao(TAREFA, BackendFalso(resposta="x"))
        assert resposta.modelo == "falso"


def test_b2_e_b1_montam_prompts_diferentes():
    b1_backend = BackendFalso()
    b2_backend = BackendFalso()
    b1(TAREFA, b1_backend)
    b2(TAREFA, b2_backend)
    assert _conteudo(b1_backend) != _conteudo(b2_backend)
