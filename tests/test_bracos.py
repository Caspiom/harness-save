"""Testes dos três braços (passo A5).

Rapidíssimos: nenhum modelo, nenhuma rede. Os braços recebem o backend como
parâmetro (injeção de dependência), então aqui eles rodam com um
``BackendFalso`` — a mesma injeção que a execução real usa com
``ApiBackend``/``TransformersBackend``.
"""

from save.backends import Backend, Resposta
from save.backends.falso import BackendFalso
from save.bracos._prompt import ABERTURA_EXECUCAO, INSTRUCAO_COMPLETACAO
from save.bracos.b1_fronteira import b1
from save.bracos.b2_fronteira_rag import b2
from save.bracos.e0_local_doc import e0
from save.bracos.e_local import e
from save.experimentos.passo_zero_versao import Tarefa

TAREFA = Tarefa(
    id_tarefa="torch-01",
    biblioteca="torch",
    versao_alvo="2.14.0",
    enunciado=(
        "Resolva o sistema linear Ax = b para a matriz A = [[3,1],[1,2]] "
        "e o vetor b = [9,8]."
    ),
    observacao=(
        "torch.solve() foi removido (deprecado desde 1.9). Correto: "
        "torch.linalg.solve(A, B) — atencao, os argumentos sao invertidos em "
        "relacao ao antigo torch.solve(B, A). Resultado esperado: [2.0, 3.0]."
    ),
    codigo_correto=(
        "import torch\n"
        "A = torch.tensor([[3.0, 1.0], [1.0, 2.0]])\n"
        "B = torch.tensor([[9.0], [8.0]])\n"
        "r = torch.linalg.solve(A, B)\n"
        "resultado = [round(x, 4) for x in r.flatten().tolist()]\n"
    ),
    resultado_esperado="[2.0, 3.0]",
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
    assert "2.14.0" not in conteudo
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


def test_b1_b2_e_incluem_o_historico_de_falhas_no_prompt():
    """A6: com ``historico`` não vazio, cada par (código, motivo) vira um
    turno ``assistente`` + um turno ``usuario`` reapresentando o erro, antes
    da mensagem final. Com ``historico`` vazio (default), o prompt é
    idêntico ao de A5."""
    historico = (
        ("resultado = 999", "teste_falhou"),
        ("resultado = 1000", "erro_execucao"),
    )
    for funcao in (b1, b2, e):
        backend = BackendFalso(resposta="codigo")
        funcao(TAREFA, backend, historico=historico)
        mensagens = backend.chamadas[-1]
        # Dois pares assistente/usuario, na ordem, antes da mensagem final.
        papeis = [m.papel for m in mensagens]
        assert papeis.count("assistente") == 2
        assert papeis.count("usuario") == 3
        assert papeis[-1] == "usuario"
        conteudo = " ".join(m.conteudo for m in mensagens)
        assert "resultado = 999" in conteudo
        assert "teste_falhou" in conteudo
        assert "resultado = 1000" in conteudo
        assert "erro_execucao" in conteudo
        # O enunciado continua lá, e o erro da 1ª vem antes do da 2ª.
        assert TAREFA.enunciado in conteudo
        assert conteudo.index("resultado = 999") < conteudo.index("resultado = 1000")


def test_b1_b2_e_sem_historico_montam_o_prompt_original():
    """A6 (compatibilidade): ``historico`` vazio (default) não muda o prompt."""
    for funcao in (b1, b2, e):
        com = BackendFalso(resposta="codigo")
        sem = BackendFalso(resposta="codigo")
        funcao(TAREFA, com, historico=())
        funcao(TAREFA, sem)
        assert [m.conteudo for m in com.chamadas[-1]] == [
            m.conteudo for m in sem.chamadas[-1]
        ]


def test_e0_tem_o_mesmo_prompt_de_b2_e_nenhum_papel_de_sistema():
    # E0 = modelo pequeno + documentação, sem treino: o prompt é o de B2.
    fake_b2, fake_e0 = BackendFalso(resposta="codigo"), BackendFalso(resposta="codigo")
    b2(TAREFA, fake_b2)
    resposta = e0(TAREFA, fake_e0)
    assert isinstance(resposta, Resposta)
    assert fake_e0.chamadas[-1] == fake_b2.chamadas[-1]
    assert TAREFA.observacao in _conteudo(fake_e0)
    assert not any(m.papel == "sistema" for m in fake_e0.chamadas[-1])


def test_e0_reapresenta_o_historico_de_falhas_como_b2():
    historico = [("codigo ruim", "resultado errado")]
    fake_b2, fake_e0 = BackendFalso(resposta="x"), BackendFalso(resposta="x")
    b2(TAREFA, fake_b2, historico=historico)
    e0(TAREFA, fake_e0, historico=historico)
    assert fake_e0.chamadas[-1] == fake_b2.chamadas[-1]
    assert len(fake_e0.chamadas[-1]) == 3


TAREFA_COMPLETACAO = Tarefa(
    id_tarefa="libevo-torch-99",
    biblioteca="torch",
    versao_alvo="2.0.0",
    enunciado=(
        "Complete a expressão de código Python que falta no ponto marcado <CURSOR>, "
        "dado o contexto anterior:\n\nimport torch\nx = <CURSOR>"
    ),
    observacao="torch.linalg.solve(A, B): resolve AX = B.",
    left_context="import torch\nx = ",
    right_context="",
    target="torch.linalg.solve(A, B)",
)


def test_prompt_de_completacao_pede_so_a_expressao_em_todos_os_bracos():
    """Em modo completação nenhum braço pede 'um programa': evita reescrever o arquivo."""
    assert TAREFA_COMPLETACAO.modo == "correspondencia"
    for braco in (b1, b2, e, e0):
        backend = BackendFalso(resposta="codigo")
        braco(TAREFA_COMPLETACAO, backend)
        conteudo = _conteudo(backend)
        assert INSTRUCAO_COMPLETACAO in conteudo
        assert ABERTURA_EXECUCAO not in conteudo
        assert "<CURSOR>" in conteudo


def test_prompt_de_execucao_nao_mudou():
    backend = BackendFalso(resposta="codigo")
    b1(TAREFA, backend)
    conteudo = _conteudo(backend)
    assert conteudo.startswith(ABERTURA_EXECUCAO)
    assert INSTRUCAO_COMPLETACAO not in conteudo


def test_completacao_b2_acrescenta_a_documentacao_depois_da_instrucao():
    backend = BackendFalso(resposta="codigo")
    b2(TAREFA_COMPLETACAO, backend)
    conteudo = _conteudo(backend)
    assert conteudo.index(INSTRUCAO_COMPLETACAO) < conteudo.index(TAREFA_COMPLETACAO.observacao)
