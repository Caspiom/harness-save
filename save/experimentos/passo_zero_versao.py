"""Passo zero de versão: os três braços contra as 7 tarefas de pandas.

Para cada tarefa e cada braço (B1, B2, E): o braço monta o prompt e chama o
backend injetado; o experimento extrai o código da resposta, verifica com o
verificador por execução e grava uma linha de telemetria — sempre, inclusive
em falha. Uma linha por tentativa (docs/02, docs/03).

Laço de retrabalho (docs/04, A6): uma tarefa reprovada é reapresentada ao
mesmo braço com o histórico de falhas (código gerado + motivo), até um teto
configurável (``teto_tentativas``). Cada tentativa gera sua própria linha —
é daí que sai a medida de retrabalho (docs/01).

As tarefas vêm de ``docs/07-tarefas-a3-rascunho.md`` (as 7 válidas; 05, 08 e
10 ficam de fora, marcadas [VERIFICAR]). O gabarito de cada uma — o código
correto e o resultado que ele produz — é a base contra o que o verificador
confere.

Contar acertos por braço é trabalho de análise, não do harness: o JSONL sai
com ``braco`` e ``ok`` por linha, e um one-liner basta, por exemplo::

    jq -r 'select(.ok) | .braco' dados/saida/*.jsonl | sort | uniq -c
"""

from __future__ import annotations

import json
import re
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

from save.backends.base import Resposta
from save.bracos.b1_fronteira import b1
from save.bracos.b2_fronteira_rag import b2
from save.bracos.e_local import e
from save.telemetria.jsonl import DIRETORIO_PADRAO, Registro, Telemetria
from save.verificadores.python_exec import verificar

if TYPE_CHECKING:
    from save.backends.base import Backend

EXPERIMENTO = "passo_zero_versao"

# As 7 tarefas válidas de docs/07 (05, 08 e 10 estão marcadas [VERIFICAR]).
IDS_VALIDOS = (
    "pandas-01",
    "pandas-02",
    "pandas-03",
    "pandas-04",
    "pandas-06",
    "pandas-07",
    "pandas-09",
)

# Gabarito: o código "correto" de cada tarefa — a implementação de referência
# que usa a API certa da versão-alvo e termina definindo ``resultado``. É o
# que o BackendFalso devolve nos testes para simular um modelo que acerta.
# Mantido idêntico ao gabarito de A4 (tests/test_verificadores.py::TAREFAS),
# fonte única de verdade: se um mudar, o outro muda junto.
CODIGO_CORRETO: dict[str, str] = {
    "pandas-01": (
        "import pandas as pd\n"
        "df = pd.DataFrame({'a': [1, 2], 'b': [3, 4]})\n"
        "nova_linha = pd.DataFrame({'a': [5], 'b': [6]})\n"
        "r = pd.concat([df, nova_linha], ignore_index=True)\n"
        "resultado = [len(r), r['a'].tolist(), r['b'].tolist()]\n"
    ),
    "pandas-02": (
        "import pandas as pd\n"
        "s = pd.Series([1, 2, 3])\n"
        "r = pd.concat([s, pd.Series([4])])\n"
        "resultado = [len(r), r.tolist()]\n"
    ),
    "pandas-03": (
        "import pandas as pd\n"
        "df = pd.DataFrame({'a': [1, 2], 'b': [3, 4]})\n"
        "resultado = [[nome, coluna.tolist()] for nome, coluna in df.items()]\n"
    ),
    "pandas-04": (
        "import pandas as pd\n"
        "s = pd.Series([10, 20, 30], index=['x', 'y', 'z'])\n"
        "resultado = [[indice, valor] for indice, valor in s.items()]\n"
    ),
    "pandas-06": (
        "import pandas as pd\n"
        "r = pd.Index([1.0, 2.0], dtype='float64')\n"
        "resultado = [str(r.dtype), r.tolist()]\n"
    ),
    "pandas-07": (
        "import pandas as pd\n"
        "s = pd.Series([1, 2, 3, 4])\n"
        "resultado = float((s - s.mean()).abs().mean())\n"
    ),
    "pandas-09": (
        "import numpy as np\n"
        "import pandas as pd\n"
        "df = pd.DataFrame({'a': [10, 20], 'b': [30, 40]})\n"
        "rotulos = ['a', 'b']\n"
        "colunas = [df.columns.get_loc(r) for r in rotulos]\n"
        "resultado = [int(v) for v in df.to_numpy()[np.arange(len(df)), colunas]]\n"
    ),
}

# Gabarito: o valor de ``resultado`` que o código correto produz (JSON). É a
# base do que o verificador confere. Idêntico ao campo ``esperado`` de A4.
RESULTADO_ESPERADO: dict[str, str] = {
    "pandas-01": "[3, [1, 2, 5], [3, 4, 6]]",
    "pandas-02": "[4, [1, 2, 3, 4]]",
    "pandas-03": '[["a", [1, 2]], ["b", [3, 4]]]',
    "pandas-04": '[["x", 10], ["y", 20], ["z", 30]]',
    "pandas-06": '["float64", [1.0, 2.0]]',
    "pandas-07": "1.0",
    "pandas-09": "[10, 40]",
}

_CAMINHO_DOC = Path(__file__).resolve().parents[2] / "docs" / "07-tarefas-a3-rascunho.md"


@dataclass(frozen=True, slots=True)
class Tarefa:
    """Uma tarefa de versão: enunciado, versão-alvo e gabarito de conferência."""

    id_tarefa: str
    biblioteca: str
    versao_alvo: str
    enunciado: str
    observacao: str
    codigo_correto: str
    resultado_esperado: str


# Um braço recebe (tarefa, backend) e devolve a resposta do backend. O backend
# é injetado — o braço nunca o instancia.
Braco = Callable[[Tarefa, "Backend"], Resposta]

# Os três braços, por nome.
BRAÇOS: Mapping[str, Braco] = {"b1": b1, "b2": b2, "e": e}


def ler_tarefas(caminho_doc: Path | str = _CAMINHO_DOC) -> list[Tarefa]:
    """Lê as 7 tarefas válidas do rascunho de docs/07.

    Extrai o bloco JSON do markdown, filtra pelos ids válidos e junta o
    gabarito (código correto e resultado esperado) de cada uma.
    """
    texto = Path(caminho_doc).read_text(encoding="utf-8")
    bloco = re.search(r"```json\n(.*?)```", texto, re.DOTALL)
    if bloco is None:
        raise ValueError(f"não achei o bloco ```json em {caminho_doc}.")
    tarefas_doc = json.loads(bloco.group(1))
    por_id = {t["id_tarefa"]: t for t in tarefas_doc}

    tarefas: list[Tarefa] = []
    for id_tarefa in IDS_VALIDOS:
        if id_tarefa not in por_id:
            raise ValueError(f"tarefa {id_tarefa} não está em {caminho_doc}.")
        t = por_id[id_tarefa]
        tarefas.append(
            Tarefa(
                id_tarefa=id_tarefa,
                biblioteca=t["biblioteca"],
                versao_alvo=t["versao_alvo"],
                enunciado=t["enunciado"],
                observacao=t["observacao"],
                codigo_correto=CODIGO_CORRETO[id_tarefa],
                resultado_esperado=RESULTADO_ESPERADO[id_tarefa],
            )
        )
    return tarefas


def extrair_codigo(texto: str) -> str:
    """Extrai o código de uma resposta do modelo.

    Se houver um bloco cercado por crases (```` ``` ````), pega o conteúdo do
    primeiro bloco. Senão, trata o texto inteiro como código.
    """
    bloco = re.search(r"```[a-zA-Z]*\n(.*?)```", texto, re.DOTALL)
    if bloco:
        return bloco.group(1).strip()
    return texto.strip()


def executar(
    tarefas: Sequence[Tarefa],
    backends: Mapping[str, Backend],
    *,
    diretorio: Path | str = DIRETORIO_PADRAO,
    execucao: str | None = None,
    max_tokens: int = 512,
    temperatura: float = 0.0,
    semente: int | None = None,
    teto_tentativas: int = 3,
) -> Path:
    """Roda os braços fornecidos em todas as tarefas e grava a telemetria.

    ``backends`` mapeia o nome do braço (``b1``, ``b2``, ``e``) para o backend
    que o atende; só os braços com backend são executados (a execução real
    fornece os três; um teste pode fornecer só ``e``). Nomes fora de
    ``BRAÇOS`` são erro. Devolve o caminho do JSONL escrito.

    Laço de retrabalho (docs/04, A6): se uma tentativa é reprovada e ainda
    não atingiu ``teto_tentativas``, a tarefa é reapresentada ao mesmo braço
    com o histórico de falhas (código gerado + motivo) e uma nova linha de
    telemetria é gravada para a nova tentativa. Cada tentativa gera sua
    própria linha — nunca se sobrescreve nem agrega.
    """
    desconhecidos = set(backends) - set(BRAÇOS)
    if desconhecidos:
        raise ValueError(f"braços desconhecidos: {sorted(desconhecidos)}.")
    if not backends:
        raise ValueError("informe ao menos um backend.")
    if teto_tentativas < 1:
        raise ValueError("teto_tentativas deve ser ao menos 1.")

    with Telemetria(EXPERIMENTO, diretorio=diretorio, execucao=execucao) as telemetria:
        for tarefa in tarefas:
            for braco_nome, funcao_braco in BRAÇOS.items():
                if braco_nome not in backends:
                    continue
                backend = backends[braco_nome]
                historico: list[tuple[str, str]] = []
                for tentativa in range(1, teto_tentativas + 1):
                    resposta = funcao_braco(
                        tarefa,
                        backend,
                        max_tokens=max_tokens,
                        historico=historico,
                    )
                    codigo = extrair_codigo(resposta.texto)
                    resultado = verificar(
                        codigo, tarefa.resultado_esperado, tarefa.versao_alvo
                    )
                    telemetria.registrar(
                        Registro(
                            experimento=EXPERIMENTO,
                            id_tarefa=tarefa.id_tarefa,
                            braco=braco_nome,
                            modelo=backend.nome,
                            adaptador=None,
                            biblioteca=tarefa.biblioteca,
                            versao_alvo=tarefa.versao_alvo,
                            tentativa=tentativa,
                            tokens_entrada=resposta.tokens_entrada,
                            tokens_saida=resposta.tokens_saida,
                            ms=resposta.ms,
                            ok=resultado.aprovado,
                            temperatura=temperatura,
                            truncada=resposta.truncada,
                            motivo_falha=None
                            if resultado.aprovado
                            else resultado.motivo,
                            semente=semente,
                        )
                    )
                    if resultado.aprovado:
                        break
                    historico.append((codigo, resultado.motivo or ""))
    return telemetria.caminho


if __name__ == "__main__":
    # Execução real: B1 e B2 na API da Anthropic, E no modelo de fumaça local.
    # Exige ANTHROPIC_API_KEY; sem ela o ApiBackend falha rápido na construção.
    from save.backends.api import ApiBackend
    from save.backends.transformers_ import MODELO_FUMACA, TransformersBackend

    tarefas = ler_tarefas()
    backends = {
        "b1": ApiBackend(),
        "b2": ApiBackend(),
        "e": TransformersBackend(MODELO_FUMACA, semente=0),
    }
    caminho = executar(tarefas, backends)
    print(f"telemetria em {caminho}")
