"""Passo zero de versão: os três braços contra as 10 tarefas de PyTorch.

Para cada tarefa e cada braço (B1, B2, E): o braço monta o prompt e chama o
backend injetado; o experimento extrai o código da resposta, verifica com o
verificador por execução e grava uma linha de telemetria — sempre, inclusive
em falha. Uma linha por tentativa (docs/02, docs/03).

Laço de retrabalho (docs/04, A6): uma tarefa reprovada é reapresentada ao
mesmo braço com o histórico de falhas (código gerado + motivo), até um teto
configurável (``teto_tentativas``). Cada tentativa gera sua própria linha —
é daí que sai a medida de retrabalho (docs/01).

As tarefas vêm de ``docs/07-tarefas-a3-rascunho.md`` (as 10 de PyTorch, todas
confirmadas por execução real contra ``torch==2.14.0``). O gabarito de cada
uma — o código correto e o resultado que ele produz — é a base contra o que o
verificador confere.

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
from save.bracos.e0_local_doc import e0
from save.bracos.e_local import e
from save.telemetria.jsonl import DIRETORIO_PADRAO, Registro, Telemetria
from save.verificadores.correspondencia import pontuar_f1_api, verificar_correspondencia
from save.verificadores.python_exec import verificar

if TYPE_CHECKING:
    from save.backends.base import Backend

EXPERIMENTO = "passo_zero_versao"

# As 10 tarefas de docs/07 (todas confirmadas por execução real contra
# torch==2.14.0 — nenhuma fica de fora, diferente da versão em pandas).
IDS_VALIDOS = (
    "torch-01",
    "torch-02",
    "torch-03",
    "torch-04",
    "torch-05",
    "torch-06",
    "torch-07",
    "torch-08",
    "torch-09",
    "torch-10",
)

# Gabarito: o código "correto" de cada tarefa — a implementação de referência
# que usa a API certa da versão-alvo e termina definindo ``resultado``. É o
# que o BackendFalso devolve nos testes para simular um modelo que acerta.
# Mantido idêntico ao gabarito de A4 (tests/test_verificadores.py::TAREFAS),
# fonte única de verdade: se um mudar, o outro muda junto.
CODIGO_CORRETO: dict[str, str] = {
    "torch-01": (
        "import torch\n"
        "A = torch.tensor([[3.0, 1.0], [1.0, 2.0]])\n"
        "B = torch.tensor([[9.0], [8.0]])\n"
        "r = torch.linalg.solve(A, B)\n"
        "resultado = [round(x, 4) for x in r.flatten().tolist()]\n"
    ),
    "torch-02": (
        "import torch\n"
        "sym = torch.tensor([[2.0, 1.0], [1.0, 2.0]])\n"
        "r = torch.linalg.eigvalsh(sym)\n"
        "resultado = [round(x, 4) for x in r.tolist()]\n"
    ),
    "torch-03": (
        "import torch\n"
        "A = torch.tensor([[1.0, 0.0], [0.0, 1.0], [1.0, 1.0]])\n"
        "Q, R = torch.linalg.qr(A, mode='reduced')\n"
        "resultado = [list(Q.shape), list(R.shape)]\n"
    ),
    "torch-04": (
        "import torch\n"
        "A = torch.tensor([[4.0, 2.0], [2.0, 3.0]])\n"
        "r = torch.linalg.cholesky(A)\n"
        "resultado = [round(x, 4) for x in r.flatten().tolist()]\n"
    ),
    "torch-05": (
        "import torch\n"
        "A = torch.tensor([[2.0, 0.0], [0.0, 3.0]])\n"
        "r = torch.linalg.eigvals(A)\n"
        "resultado = [round(x, 4) for x in r.real.tolist()]\n"
    ),
    "torch-06": (
        "import torch\n"
        "A = torch.tensor([[1.0, 2.0], [2.0, 4.0]])\n"
        "r = torch.linalg.matrix_rank(A)\n"
        "resultado = int(r.item())\n"
    ),
    "torch-07": (
        "import torch\n"
        "A = torch.tensor([[1.0, 1.0], [1.0, 2.0], [1.0, 3.0]])\n"
        "B = torch.tensor([[6.0], [0.0], [0.0]])\n"
        "r = torch.linalg.lstsq(A, B)\n"
        "resultado = [round(x, 4) for x in r.solution.flatten().tolist()]\n"
    ),
    "torch-08": (
        "import torch\n"
        "torch.use_deterministic_algorithms(True)\n"
        "resultado = torch.are_deterministic_algorithms_enabled()\n"
        "torch.use_deterministic_algorithms(False)\n"
    ),
    "torch-09": (
        "import torch\n"
        "A = torch.tensor([[4.0, 3.0], [6.0, 3.0]])\n"
        "LU, piv = torch.linalg.lu_factor(A)\n"
        "resultado = [list(LU.shape), list(piv.shape)]\n"
    ),
    "torch-10": (
        "import torch\n"
        "x = torch.arange(16, dtype=torch.float32)\n"
        "r = torch.stft(x, n_fft=8, return_complex=True)\n"
        "resultado = list(r.shape)\n"
    ),
}

# Gabarito: o valor de ``resultado`` que o código correto produz (JSON). É a
# base do que o verificador confere. Idêntico ao campo ``esperado`` de A4.
RESULTADO_ESPERADO: dict[str, str] = {
    "torch-01": "[2.0, 3.0]",
    "torch-02": "[1.0, 3.0]",
    "torch-03": "[[3, 2], [2, 2]]",
    "torch-04": "[2.0, 0.0, 1.0, 1.4142]",
    "torch-05": "[2.0, 3.0]",
    "torch-06": "1",
    "torch-07": "[8.0, -3.0]",
    "torch-08": "true",
    "torch-09": "[[2, 2], [2]]",
    "torch-10": "[5, 9]",
}

_CAMINHO_DOC = Path(__file__).resolve().parents[2] / "docs" / "07-tarefas-a3-rascunho.md"


@dataclass(frozen=True, slots=True)
class Tarefa:
    """Uma tarefa de versão: enunciado, versão-alvo e gabarito de conferência.

    Duas modalidades, conforme o método de verificação (docs/03 — "Dois métodos
    de verificação"). Uma tarefa preenche um par de campos e deixa o outro vazio:

    - **execução** (A3-A6, tarefas manuais): ``codigo_correto`` + ``resultado_esperado``.
      O braço pede um programa completo; o verificador roda o código e confere o
      resultado (``save/verificadores/python_exec.py``).
    - **correspondência** (A7 em diante, LibEvolutionEval real): ``left_context`` +
      ``right_context`` + ``target``. O braço pede uma completação de código; o
      verificador compara a estrutura (AST) do que foi gerado contra ``target``
      (``save/verificadores/correspondencia.py``).

    ``modo`` deriva de qual par está preenchido — nunca se define os dois nem
    nenhum dos dois.
    """

    id_tarefa: str
    biblioteca: str
    versao_alvo: str
    enunciado: str
    observacao: str
    codigo_correto: str = ""
    resultado_esperado: str = ""
    left_context: str = ""
    right_context: str = ""
    target: str = ""

    def __post_init__(self) -> None:
        modo_execucao = bool(self.codigo_correto or self.resultado_esperado)
        modo_correspondencia = bool(self.target)
        if modo_execucao == modo_correspondencia:
            raise ValueError(
                f"{self.id_tarefa}: preencha codigo_correto+resultado_esperado (execução) "
                "OU left_context/right_context+target (correspondência) — não os dois, "
                "não nenhum dos dois."
            )

    @property
    def modo(self) -> str:
        """``\"execucao\"`` ou ``\"correspondencia\"`` — deriva dos campos preenchidos."""
        return "execucao" if self.codigo_correto else "correspondencia"


# Um braço recebe (tarefa, backend) e devolve a resposta do backend. O backend
# é injetado — o braço nunca o instancia.
Braco = Callable[[Tarefa, "Backend"], Resposta]

# Os braços, por nome. ``e0`` = modelo local pequeno com a documentação no
# contexto e sem treino (degrau zero de E; mesmo prompt de B2).
BRAÇOS: Mapping[str, Braco] = {"b1": b1, "b2": b2, "e0": e0, "e": e}


def ler_tarefas(caminho_doc: Path | str = _CAMINHO_DOC) -> list[Tarefa]:
    """Lê as 10 tarefas de PyTorch do rascunho de docs/07.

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

    ``backends`` mapeia o nome do braço (``b1``, ``b2``, ``e0``, ``e``) para o backend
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
                    # Roteia pro verificador certo conforme o modo da tarefa
                    # (docs/03, "Dois métodos de verificação"): execução para
                    # as tarefas manuais de A3-A6, correspondência estrutural
                    # para as tarefas reais do LibEvolutionEval (A7 em diante).
                    f1_api: float | None = None
                    if tarefa.modo == "execucao":
                        resultado = verificar(codigo, tarefa.resultado_esperado, tarefa.versao_alvo)
                    else:
                        resultado = verificar_correspondencia(codigo, tarefa.target)
                        f1_api = pontuar_f1_api(codigo, tarefa.target)
                    telemetria.registrar(
                        Registro(
                            experimento=EXPERIMENTO,
                            id_tarefa=tarefa.id_tarefa,
                            braco=braco_nome,
                            modelo=backend.nome,
                            # Identificador do manifesto quando o backend usa um adaptador LoRA.
                            adaptador=getattr(backend, "adaptador_id", None),
                            biblioteca=tarefa.biblioteca,
                            versao_alvo=tarefa.versao_alvo,
                            tentativa=tentativa,
                            tokens_entrada=resposta.tokens_entrada,
                            tokens_saida=resposta.tokens_saida,
                            ms=resposta.ms,
                            ok=resultado.aprovado,
                            # O que o backend realmente usou; o parâmetro só vale
                            # para backends sem o atributo.
                            temperatura=getattr(backend, "temperatura", temperatura),
                            truncada=resposta.truncada,
                            motivo_falha=None if resultado.aprovado else resultado.motivo,
                            semente=semente,
                            f1_api=f1_api,
                            texto_gerado=resposta.texto,
                        )
                    )
                    if resultado.aprovado:
                        break
                    historico.append((codigo, resultado.motivo or ""))
    return telemetria.caminho


if __name__ == "__main__":
    # Execução real: B1 e B2 na API da Anthropic (docs/01, revisado em
    # 30/09/2026 — a equipe decidiu bancar um modelo de fronteira maior em
    # vez do Qwen3.8-27B local), E no modelo de fumaça local. Exige
    # ANTHROPIC_API_KEY; sem ela o ApiBackend falha rápido na construção.
    #
    # As tarefas são as 31 reais do LibEvolutionEval (A7, docs/04: "o
    # conjunto real substitui as 10 tarefas manuais") — as 10 manuais de
    # ``ler_tarefas()`` só destravaram o verificador antes de A7 e não
    # entram no resultado reportado no TCC.
    from save.backends.api import ApiBackend
    from save.backends.transformers_ import MODELO_FUMACA, TransformersBackend
    from save.tarefas.libevolution import carregar_tarefas_libevolution

    tarefas = carregar_tarefas_libevolution(versao="2_0_0")
    # E e E0 usam o mesmo modelo local (sem adaptador): E0 recebe a documentação
    # no contexto como B2; E só o papel de sistema. Backend sem estado entre
    # chamadas, então uma instância atende os dois braços.
    local = TransformersBackend(MODELO_FUMACA, semente=0)
    backends = {
        "b1": ApiBackend(),
        "b2": ApiBackend(),
        "e0": local,
        "e": local,
    }
    caminho = executar(tarefas, backends)
    print(f"telemetria em {caminho}")
