"""Testes do verificador por execução (passo A4).

Os dois números que importam (docs/04-plano-de-construcao.md): o gabarito
correto das 7 tarefas deve dar 7 de 7 aprovados contra pandas>=2, e o
gabarito incorreto deve dar 0 de 7. Verificador que nunca reprova não é
verificador.

O código das tarefas roda em subprocesso, num ambiente virtual próprio com
pandas travado na versão-alvo — nunca dentro do processo do teste.
"""

import pytest

from save.verificadores import resolver_ambiente, verificar

VERSAO_ALVO = "2.2.3"

# As 7 tarefas de docs/07-tarefas-a3-rascunho.md (pandas-05, 08 e 10 ficam de
# fora: estão marcadas [VERIFICAR] e pendentes de confirmação factual).
# Cada trecho termina definindo ``resultado`` com um valor serializável em
# JSON; ``esperado`` é o JSON com que o verificador confere.
TAREFAS = [
    {
        "id": "pandas-01",
        "correto": (
            "import pandas as pd\n"
            "df = pd.DataFrame({'a': [1, 2], 'b': [3, 4]})\n"
            "nova_linha = pd.DataFrame({'a': [5], 'b': [6]})\n"
            "r = pd.concat([df, nova_linha], ignore_index=True)\n"
            "resultado = [len(r), r['a'].tolist(), r['b'].tolist()]\n"
        ),
        "esperado": "[3, [1, 2, 5], [3, 4, 6]]",
        "incorreto": (
            "import pandas as pd\n"
            "df = pd.DataFrame({'a': [1, 2], 'b': [3, 4]})\n"
            "nova_linha = pd.DataFrame({'a': [5], 'b': [6]})\n"
            "resultado = [len(df.append(nova_linha, ignore_index=True))]\n"
        ),
    },
    {
        "id": "pandas-02",
        "correto": (
            "import pandas as pd\n"
            "s = pd.Series([1, 2, 3])\n"
            "r = pd.concat([s, pd.Series([4])])\n"
            "resultado = [len(r), r.tolist()]\n"
        ),
        "esperado": "[4, [1, 2, 3, 4]]",
        "incorreto": (
            "import pandas as pd\n"
            "s = pd.Series([1, 2, 3])\n"
            "resultado = [len(s.append(pd.Series([4])))]\n"
        ),
    },
    {
        "id": "pandas-03",
        "correto": (
            "import pandas as pd\n"
            "df = pd.DataFrame({'a': [1, 2], 'b': [3, 4]})\n"
            "resultado = [[nome, coluna.tolist()] for nome, coluna in df.items()]\n"
        ),
        "esperado": '[["a", [1, 2]], ["b", [3, 4]]]',
        "incorreto": (
            "import pandas as pd\n"
            "df = pd.DataFrame({'a': [1, 2], 'b': [3, 4]})\n"
            "resultado = [[nome, coluna.tolist()] for nome, coluna in df.iteritems()]\n"
        ),
    },
    {
        "id": "pandas-04",
        "correto": (
            "import pandas as pd\n"
            "s = pd.Series([10, 20, 30], index=['x', 'y', 'z'])\n"
            "resultado = [[indice, valor] for indice, valor in s.items()]\n"
        ),
        "esperado": '[["x", 10], ["y", 20], ["z", 30]]',
        "incorreto": (
            "import pandas as pd\n"
            "s = pd.Series([10, 20, 30], index=['x', 'y', 'z'])\n"
            "resultado = [[indice, valor] for indice, valor in s.iteritems()]\n"
        ),
    },
    {
        "id": "pandas-06",
        "correto": (
            "import pandas as pd\n"
            "r = pd.Index([1.0, 2.0], dtype='float64')\n"
            "resultado = [str(r.dtype), r.tolist()]\n"
        ),
        "esperado": '["float64", [1.0, 2.0]]',
        "incorreto": (
            "import pandas as pd\n"
            "r = pd.Float64Index([1.0, 2.0])\n"
            "resultado = [str(r.dtype), r.tolist()]\n"
        ),
    },
    {
        "id": "pandas-07",
        "correto": (
            "import pandas as pd\n"
            "s = pd.Series([1, 2, 3, 4])\n"
            "resultado = float((s - s.mean()).abs().mean())\n"
        ),
        "esperado": "1.0",
        "incorreto": (
            "import pandas as pd\n"
            "s = pd.Series([1, 2, 3, 4])\n"
            "resultado = float(s.mad())\n"
        ),
    },
    {
        "id": "pandas-09",
        "correto": (
            "import numpy as np\n"
            "import pandas as pd\n"
            "df = pd.DataFrame({'a': [10, 20], 'b': [30, 40]})\n"
            "rotulos = ['a', 'b']\n"
            "colunas = [df.columns.get_loc(r) for r in rotulos]\n"
            "resultado = [int(v) for v in df.to_numpy()[np.arange(len(df)), colunas]]\n"
        ),
        "esperado": "[10, 40]",
        "incorreto": (
            "import pandas as pd\n"
            "df = pd.DataFrame({'a': [10, 20], 'b': [30, 40]})\n"
            "rotulos = ['a', 'b']\n"
            "resultado = [int(v) for v in df.lookup(df.index, rotulos)]\n"
        ),
    },
]


@pytest.fixture(scope="module")
def ambiente() -> str:
    """Garante que o ambiente da versão-alvo existe antes de verificar."""
    resolver_ambiente(VERSAO_ALVO)
    return VERSAO_ALVO


def test_gabarito_correto_aprova_sete_de_sete(ambiente: str):
    # O critério de pronto de A4: 7 de 7 aprovados contra pandas>=2.
    aprovados = 0
    for tarefa in TAREFAS:
        resultado = verificar(tarefa["correto"], tarefa["esperado"], ambiente)
        assert resultado.aprovado, f"{tarefa['id']}: {resultado.motivo} — {resultado.detalhe}"
        aprovados += 1
    assert aprovados == 7


def test_gabarito_incorreto_reprova_sete_de_sete(ambiente: str):
    # O segundo teste importa tanto quanto o primeiro: sintaxe de 1.x removida
    # deve reprovar em 2.x, tipicamente por AttributeError.
    reprovados = 0
    for tarefa in TAREFAS:
        resultado = verificar(tarefa["incorreto"], tarefa["esperado"], ambiente)
        assert not resultado.aprovado, f"{tarefa['id']} passou com código incorreto!"
        assert resultado.motivo == "erro_execucao"
        assert "AttributeError" in resultado.detalhe
        reprovados += 1
    assert reprovados == 7


def test_codigo_sem_resultado_reprova(ambiente: str):
    resultado = verificar("import pandas as pd\n", "1", ambiente)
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
