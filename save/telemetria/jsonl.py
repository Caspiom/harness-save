"""Uma linha JSONL por tentativa.

Não depende de torch nem de nada pesado: quem escreve telemetria não precisa
de GPU. Também não calcula nada — média, taxa de acerto e retrabalho saem do
notebook de análise, lendo estes arquivos.

Regras, de docs/03-convencoes.md:

* grava sempre, inclusive em falha. Linha ausente é dado perdido, linha com
  ``ok: false`` é dado;
* nunca sobrescreve um arquivo de saída. Execução nova, arquivo novo;
* nenhum campo agregado;
* ``tentativa`` é o que permite medir retrabalho, e não é opcional.
"""

from __future__ import annotations

import json
import os
from collections.abc import Iterator
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path
from typing import Literal
from uuid import uuid4

MotivoFalha = Literal[
    "erro_execucao",
    "teste_falhou",
    "timeout",
    "sem_codigo",
    "api_erro",
    "correspondencia_falhou",
]

DIRETORIO_PADRAO = Path("dados/saida")


@dataclass(frozen=True, slots=True)
class Registro:
    """Uma tentativa de uma tarefa por um braço.

    Não confundir com uma tarefa: uma tarefa que só passa na terceira
    tentativa produz três registros. É daí que sai a medida de retrabalho.
    """

    experimento: str
    id_tarefa: str
    braco: str
    modelo: str
    biblioteca: str
    versao_alvo: str
    tentativa: int
    tokens_entrada: int
    tokens_saida: int
    ms: int
    ok: bool
    temperatura: float | None
    """``None`` quando o backend não controla a amostragem (ex.: API sem ``temperature``)."""
    truncada: bool = False
    motivo_falha: MotivoFalha | None = None
    adaptador: str | None = None
    semente: int | None = None
    f1_api: float | None = None
    """Pontuação de correspondência de API (F1), só para tarefas verificadas por
    correspondência (A7 em diante, docs/03). Não decide ``ok`` — métrica de apoio,
    comparável aos números publicados do LibEvolutionEval. ``None`` para tarefas
    verificadas por execução (A3-A6)."""
    texto_gerado: str | None = None
    """Texto bruto devolvido pelo backend, antes da extração do código. Sem ele uma
    falha não é auditável: o verificador só diz "reprovado", não o que o modelo
    escreveu (foi preciso regenerar as respostas para descobrir os falsos negativos
    das tarefas 20 e 25, em 21/10/2026). Nas execuções anteriores a essa data o
    campo não existe."""

    def __post_init__(self) -> None:
        if self.tentativa < 1:
            raise ValueError("tentativa começa em 1.")
        if self.ok and self.motivo_falha is not None:
            raise ValueError("registro aprovado não pode ter motivo_falha.")
        if not self.ok and self.motivo_falha is None:
            raise ValueError(
                "registro reprovado exige motivo_falha; sem ele a falha não é analisável."
            )


class Telemetria:
    """Escreve os registros de uma execução em um arquivo próprio.

        with Telemetria("passo_zero_versao") as t:
            t.registrar(registro)

    O arquivo é descarregado a cada linha: uma execução longa que morra no
    meio preserva tudo que já foi medido.
    """

    def __init__(
        self,
        experimento: str,
        *,
        diretorio: Path | str = DIRETORIO_PADRAO,
        execucao: str | None = None,
    ) -> None:
        self.experimento = experimento
        self.execucao = execucao or uuid4().hex[:12]
        self.caminho = _proximo_caminho(Path(diretorio), experimento)
        self.caminho.parent.mkdir(parents=True, exist_ok=True)
        self._arquivo = self.caminho.open("x", encoding="utf-8")
        self.linhas = 0

    def registrar(self, registro: Registro) -> None:
        linha = {
            "ts": datetime.now().astimezone().isoformat(timespec="milliseconds"),
            "execucao": self.execucao,
            **asdict(registro),
        }
        self._arquivo.write(json.dumps(linha, ensure_ascii=False) + "\n")
        self._arquivo.flush()
        os.fsync(self._arquivo.fileno())
        self.linhas += 1

    def fechar(self) -> None:
        if not self._arquivo.closed:
            self._arquivo.close()

    def __enter__(self) -> Telemetria:
        return self

    def __exit__(self, *_: object) -> None:
        self.fechar()


def ler(caminho: Path | str) -> Iterator[dict]:
    """Percorre um arquivo de telemetria. Para o notebook de análise."""
    with Path(caminho).open(encoding="utf-8") as f:
        for linha in f:
            if linha.strip():
                yield json.loads(linha)


def _proximo_caminho(diretorio: Path, experimento: str) -> Path:
    """Primeiro nome livre do dia. Nunca devolve um arquivo que já existe."""
    hoje = datetime.now().strftime("%Y-%m-%d")
    for n in range(1, 1000):
        caminho = diretorio / f"{hoje}_{experimento}_{n:02d}.jsonl"
        if not caminho.exists():
            return caminho
    raise RuntimeError(f"Mil execuções de {experimento} hoje? Confira {diretorio}.")
