"""Testes do verificador por execução (passo A4).

Os dois números que importam (docs/04-plano-de-construcao.md): o gabarito
correto das 10 tarefas deve dar 10 de 10 aprovados contra torch==2.14.0, e o
gabarito incorreto deve dar 0 de 10. Verificador que nunca reprova não é
verificador.

O código das tarefas roda em subprocesso, num ambiente virtual próprio com
torch travado na versão-alvo — nunca dentro do processo do teste.
"""

import pytest

from save.verificadores import resolver_ambiente, verificar

VERSAO_ALVO = "2.14.0"

# As 10 tarefas de docs/07-tarefas-a3-rascunho.md (todas confirmadas por
# execução real contra torch==2.14.0 — nenhuma fica de fora, diferente da
# versão em pandas, em que 3 ficaram marcadas [VERIFICAR]).
# Cada trecho termina definindo ``resultado`` com um valor serializável em
# JSON; ``esperado`` é o JSON com que o verificador confere.
TAREFAS = [
    {
        "id": "torch-01",
        "correto": (
            "import torch\n"
            "A = torch.tensor([[3.0, 1.0], [1.0, 2.0]])\n"
            "B = torch.tensor([[9.0], [8.0]])\n"
            "r = torch.linalg.solve(A, B)\n"
            "resultado = [round(x, 4) for x in r.flatten().tolist()]\n"
        ),
        "esperado": "[2.0, 3.0]",
        "incorreto": (
            "import torch\n"
            "A = torch.tensor([[3.0, 1.0], [1.0, 2.0]])\n"
            "B = torch.tensor([[9.0], [8.0]])\n"
            "r = torch.solve(B, A)\n"
            "resultado = [round(x, 4) for x in r.solution.flatten().tolist()]\n"
        ),
    },
    {
        "id": "torch-02",
        "correto": (
            "import torch\n"
            "sym = torch.tensor([[2.0, 1.0], [1.0, 2.0]])\n"
            "r = torch.linalg.eigvalsh(sym)\n"
            "resultado = [round(x, 4) for x in r.tolist()]\n"
        ),
        "esperado": "[1.0, 3.0]",
        "incorreto": (
            "import torch\n"
            "sym = torch.tensor([[2.0, 1.0], [1.0, 2.0]])\n"
            "r, _ = torch.symeig(sym, eigenvectors=True)\n"
            "resultado = [round(x, 4) for x in r.tolist()]\n"
        ),
    },
    {
        "id": "torch-03",
        "correto": (
            "import torch\n"
            "A = torch.tensor([[1.0, 0.0], [0.0, 1.0], [1.0, 1.0]])\n"
            "Q, R = torch.linalg.qr(A, mode='reduced')\n"
            "resultado = [list(Q.shape), list(R.shape)]\n"
        ),
        "esperado": "[[3, 2], [2, 2]]",
        "incorreto": (
            "import torch\n"
            "A = torch.tensor([[1.0, 0.0], [0.0, 1.0], [1.0, 1.0]])\n"
            "Q, R = torch.qr(A)\n"
            "resultado = [list(Q.shape), list(R.shape)]\n"
        ),
    },
    {
        "id": "torch-04",
        "correto": (
            "import torch\n"
            "A = torch.tensor([[4.0, 2.0], [2.0, 3.0]])\n"
            "r = torch.linalg.cholesky(A)\n"
            "resultado = [round(x, 4) for x in r.flatten().tolist()]\n"
        ),
        "esperado": "[2.0, 0.0, 1.0, 1.4142]",
        "incorreto": (
            "import torch\n"
            "A = torch.tensor([[4.0, 2.0], [2.0, 3.0]])\n"
            "r = torch.cholesky(A)\n"
            "resultado = [round(x, 4) for x in r.flatten().tolist()]\n"
        ),
    },
    {
        "id": "torch-05",
        "correto": (
            "import torch\n"
            "A = torch.tensor([[2.0, 0.0], [0.0, 3.0]])\n"
            "r = torch.linalg.eigvals(A)\n"
            "resultado = [round(x, 4) for x in r.real.tolist()]\n"
        ),
        "esperado": "[2.0, 3.0]",
        "incorreto": (
            "import torch\n"
            "A = torch.tensor([[2.0, 0.0], [0.0, 3.0]])\n"
            "r, _ = torch.eig(A)\n"
            "resultado = [round(x, 4) for x in r[:, 0].tolist()]\n"
        ),
    },
    {
        "id": "torch-06",
        "correto": (
            "import torch\n"
            "A = torch.tensor([[1.0, 2.0], [2.0, 4.0]])\n"
            "r = torch.linalg.matrix_rank(A)\n"
            "resultado = int(r.item())\n"
        ),
        "esperado": "1",
        "incorreto": (
            "import torch\n"
            "A = torch.tensor([[1.0, 2.0], [2.0, 4.0]])\n"
            "r = torch.matrix_rank(A)\n"
            "resultado = int(r.item())\n"
        ),
    },
    {
        "id": "torch-07",
        "correto": (
            "import torch\n"
            "A = torch.tensor([[1.0, 1.0], [1.0, 2.0], [1.0, 3.0]])\n"
            "B = torch.tensor([[6.0], [0.0], [0.0]])\n"
            "r = torch.linalg.lstsq(A, B)\n"
            "resultado = [round(x, 4) for x in r.solution.flatten().tolist()]\n"
        ),
        "esperado": "[8.0, -3.0]",
        "incorreto": (
            "import torch\n"
            "A = torch.tensor([[1.0, 1.0], [1.0, 2.0], [1.0, 3.0]])\n"
            "B = torch.tensor([[6.0], [0.0], [0.0]])\n"
            "r = torch.lstsq(B, A)\n"
            "resultado = [round(x, 4) for x in r.solution.flatten().tolist()]\n"
        ),
    },
    {
        "id": "torch-08",
        "correto": (
            "import torch\n"
            "torch.use_deterministic_algorithms(True)\n"
            "resultado = torch.are_deterministic_algorithms_enabled()\n"
            "torch.use_deterministic_algorithms(False)\n"
        ),
        "esperado": "true",
        "incorreto": (
            "import torch\n"
            "torch.set_deterministic(True)\n"
            "resultado = torch.are_deterministic_algorithms_enabled()\n"
        ),
    },
    {
        "id": "torch-09",
        "correto": (
            "import torch\n"
            "A = torch.tensor([[4.0, 3.0], [6.0, 3.0]])\n"
            "LU, piv = torch.linalg.lu_factor(A)\n"
            "resultado = [list(LU.shape), list(piv.shape)]\n"
        ),
        "esperado": "[[2, 2], [2]]",
        "incorreto": (
            "import torch\n"
            "A = torch.tensor([[4.0, 3.0], [6.0, 3.0]])\n"
            "LU, piv = torch.btrifact(A)\n"
            "resultado = [list(LU.shape), list(piv.shape)]\n"
        ),
    },
    {
        "id": "torch-10",
        "correto": (
            "import torch\n"
            "x = torch.arange(16, dtype=torch.float32)\n"
            "r = torch.stft(x, n_fft=8, return_complex=True)\n"
            "resultado = list(r.shape)\n"
        ),
        "esperado": "[5, 9]",
        "incorreto": (
            "import torch\n"
            "x = torch.arange(16, dtype=torch.float32)\n"
            "r = torch.stft(x, n_fft=8)\n"
            "resultado = list(r.shape)\n"
        ),
    },
]


@pytest.fixture(scope="module")
def ambiente() -> str:
    """Garante que o ambiente da versão-alvo existe antes de verificar."""
    resolver_ambiente(VERSAO_ALVO)
    return VERSAO_ALVO


def test_gabarito_correto_aprova_dez_de_dez(ambiente: str):
    # O critério de pronto de A4: 10 de 10 aprovados contra torch==2.14.0.
    aprovados = 0
    for tarefa in TAREFAS:
        resultado = verificar(tarefa["correto"], tarefa["esperado"], ambiente)
        assert resultado.aprovado, f"{tarefa['id']}: {resultado.motivo} — {resultado.detalhe}"
        aprovados += 1
    assert aprovados == 10


def test_gabarito_incorreto_reprova_dez_de_dez(ambiente: str):
    # O segundo teste importa tanto quanto o primeiro: API antiga removida
    # deve reprovar na versão-alvo. Ao contrário do pandas, nem toda quebra
    # lança AttributeError — a maioria lança RuntimeError deliberado (o
    # PyTorch intercepta a chamada e explica a migração); só set_deterministic
    # e btrifact sumiram do módulo e dão AttributeError (docs/07). Por isso o
    # critério é o motivo, não o nome da exceção.
    reprovados = 0
    for tarefa in TAREFAS:
        resultado = verificar(tarefa["incorreto"], tarefa["esperado"], ambiente)
        assert not resultado.aprovado, f"{tarefa['id']} passou com código incorreto!"
        assert resultado.motivo == "erro_execucao", (
            f"{tarefa['id']}: motivo inesperado {resultado.motivo!r} — {resultado.detalhe}"
        )
        reprovados += 1
    assert reprovados == 10


def test_codigo_sem_resultado_reprova(ambiente: str):
    resultado = verificar("import torch\n", "1", ambiente)
    assert not resultado.aprovado
    assert resultado.motivo == "erro_execucao"


def test_resultado_diferente_do_esperado_reprova(ambiente: str):
    resultado = verificar("resultado = 1\n", "2", ambiente)
    assert not resultado.aprovado
    assert resultado.motivo == "teste_falhou"


def test_codigo_vazio_reprova_com_sem_codigo(ambiente: str):
    resultado = verificar("   ", "1", ambiente)
    assert not resultado.aprovado
    assert resultado.motivo == "sem_codigo"


def test_timeout_e_reprovacao_nao_erro(ambiente: str):
    # Estourar o tempo-limite é reprovação do código, não falha do harness.
    resultado = verificar(
        "import time\ntime.sleep(30)\nresultado = 1\n",
        "1",
        ambiente,
        tempo_limite=2,
    )
    assert not resultado.aprovado
    assert resultado.motivo == "timeout"


def test_ambiente_inexistente_levanta_erro_de_infraestrutura():
    # Versão-alvo sem ambiente configurado é falha de infraestrutura:
    # o verificador não finge que o código falhou.
    with pytest.raises(RuntimeError, match="não tem ambiente configurado"):
        verificar("resultado = 1\n", "1", "99.99.99")
