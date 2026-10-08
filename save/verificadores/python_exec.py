"""Verificador por execução, via subprocesso.

Executa o código gerado num ambiente virtual próprio (por versão-alvo),
isolado do processo do harness, com tempo-limite obrigatório. O código é
gerado por um modelo de linguagem e é tratado como não confiável: nunca roda
dentro do processo principal.

Contrato do código verificado: o trecho deve terminar definindo a variável
``resultado`` com o valor a conferir. O verificador serializa ``resultado``
em JSON e compara com o resultado esperado. Aprovado exige as duas coisas:
o código rodou sem exceção E o valor confere.

Ver docs/02-arquitetura-do-harness.md e docs/04-plano-de-construcao.md (A4).
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

from save.verificadores.base import ResultadoVerificacao

# Diretório dos ambientes virtuais de verificação. Não versionado
# (docs/03-convencoes.md: ambientes virtuais não entram no repositório).
_RAIZ_PROJETO = Path(__file__).resolve().parents[2]
DIRETORIO_AMBIENTES = _RAIZ_PROJETO / "ambientes-verificacao"

# Python usado para criar os ambientes. Fixo para determinismo.
PYTHON_AMBIENTE = "3.12"

# Tempo-limite por execução, em segundos. Estourar é reprovação, não erro
# do harness.
TEMPO_LIMITE_PADRAO = 30.0

# Dependências (travadas) por versão-alvo. Hoje só existe um ambiente; o
# desenho por versão deixa a porta aberta a outras versões-alvo sem
# reescrever o verificador.
DEPENDENCIAS_POR_VERSAO: dict[str, list[str]] = {
    "2.14.0": ["torch==2.14.0"],
}

# Índice CPU do PyTorch: o verificador só roda álgebra linear, não treina
# nada — o build CPU-only evita baixar o build CUDA (e as dependências
# nvidia) num ambiente de verificação.
INDICE_PIP = "https://download.pytorch.org/whl/cpu"

# Marca a linha de stdout que carrega o resultado. O código verificado pode
# imprimir outras coisas; só a última linha marcada conta.
MARCADOR = "SAVE_RESULTADO "

_PREFIXO = "import json as _json\n"
_SUFIXO = "\nprint('SAVE_RESULTADO ' + _json.dumps(resultado, default=str))\n"

def _python_do_ambiente(raiz: Path) -> Path:
    """Caminho do Python dentro de um venv: ``Scripts\\python.exe`` no Windows,
    ``bin/python`` nos demais sistemas."""
    if sys.platform == "win32":
        return raiz / "Scripts" / "python.exe"
    return raiz / "bin" / "python"


def resolver_ambiente(versao_alvo: str, diretorio: Path | None = None) -> Path:
    """Devolve o caminho do Python do ambiente da versão-alvo.

    Cria o ambiente virtual (com as dependências travadas) na primeira vez.
    Idempotente: se o ambiente já existe, só devolve o caminho.

    Levanta ``RuntimeError`` se a versão-alvo não tiver ambiente configurado
    ou se a criação falhar — falha de infraestrutura, não do código.
    """
    dependencias = DEPENDENCIAS_POR_VERSAO.get(versao_alvo)
    if dependencias is None:
        raise RuntimeError(
            f"versao_alvo {versao_alvo!r} não tem ambiente configurado em "
            "DEPENDENCIAS_POR_VERSAO."
        )
    raiz = (diretorio or DIRETORIO_AMBIENTES) / versao_alvo
    python = _python_do_ambiente(raiz)
    if python.exists():
        return python
    if raiz.exists():
        raise RuntimeError(
            f"ambiente {raiz} existe mas está incompleto (sem o executável do Python); "
            "remova-o e rode de novo."
        )
    _criar_ambiente(raiz, dependencias)
    return python


def verificar(
    codigo: str,
    resultado_esperado: str,
    versao_alvo: str,
    *,
    tempo_limite: float = TEMPO_LIMITE_PADRAO,
    diretorio_ambientes: Path | None = None,
) -> ResultadoVerificacao:
    """Executa ``codigo`` no ambiente da ``versao_alvo`` e confere o resultado.

    Aprovado só se (a) o código rodou sem exceção e (b) o valor de
    ``resultado`` confere com ``resultado_esperado`` (JSON). Reprovação tem
    sempre um motivo: ``sem_codigo``, ``erro_execucao``, ``timeout`` ou
    ``teste_falhou``.
    """
    if not codigo or not codigo.strip():
        return ResultadoVerificacao(aprovado=False, motivo="sem_codigo")

    python = resolver_ambiente(versao_alvo, diretorio_ambientes)
    wrapper = _PREFIXO + codigo + _SUFIXO
    try:
        processo = subprocess.run(
            [str(python), "-c", wrapper],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=tempo_limite,
        )
    except subprocess.TimeoutExpired:
        return ResultadoVerificacao(
            aprovado=False,
            motivo="timeout",
            detalhe=f"execução excedeu {tempo_limite:.0f}s.",
        )

    if processo.returncode != 0:
        return ResultadoVerificacao(
            aprovado=False,
            motivo="erro_execucao",
            detalhe=_resumo_erro(processo.stderr),
        )

    obtido = _extrair_resultado(processo.stdout)
    if obtido is None:
        return ResultadoVerificacao(
            aprovado=False,
            motivo="erro_execucao",
            detalhe="código terminou sem definir 'resultado'.",
        )

    esperado = _parsear_json(resultado_esperado)
    if obtido == esperado:
        return ResultadoVerificacao(aprovado=True)
    return ResultadoVerificacao(
        aprovado=False,
        motivo="teste_falhou",
        detalhe=f"esperado {esperado!r}, obtido {obtido!r}.",
    )


def _criar_ambiente(raiz: Path, dependencias: list[str]) -> None:
    """Cria o venv e instala as dependências travadas, via uv."""
    if shutil.which("uv") is None:
        raise RuntimeError("uv não encontrado no PATH; é necessário para criar o ambiente.")
    raiz.parent.mkdir(parents=True, exist_ok=True)
    _executar(["uv", "venv", str(raiz), "--python", PYTHON_AMBIENTE])
    python = _python_do_ambiente(raiz)
    for dependencia in dependencias:
        _executar(
            [
                "uv",
                "pip",
                "install",
                "--python",
                str(python),
                "--default-index",
                INDICE_PIP,
                dependencia,
            ]
        )


def _executar(args: list[str]) -> subprocess.CompletedProcess[str]:
    """Roda um comando e levanta RuntimeError se ele falhar."""
    processo = subprocess.run(
        args, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=600
    )
    if processo.returncode != 0:
        raise RuntimeError(f"comando {' '.join(args)} falhou:\n{processo.stderr.strip()}")
    return processo


def _extrair_resultado(stdout: str) -> object | None:
    """Última linha marcada de stdout, já parseada. None se não houver."""
    for linha in reversed(stdout.splitlines()):
        if linha.startswith(MARCADOR):
            try:
                return json.loads(linha[len(MARCADOR) :].strip())
            except json.JSONDecodeError:
                return None
    return None


def _parsear_json(texto: str) -> object:
    """Parseia o resultado esperado. Se não for JSON, trata como string."""
    try:
        return json.loads(texto)
    except json.JSONDecodeError:
        return texto


def _resumo_erro(stderr: str, limite: int = 300) -> str:
    """Última linha não vazia do stderr (a exceção), truncada."""
    linhas = [linha for linha in stderr.splitlines() if linha.strip()]
    if not linhas:
        return "sem saída de erro."
    return linhas[-1].strip()[:limite]
