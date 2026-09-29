"""O contrato que todo verificador cumpre.

O verificador executa o código gerado e devolve certo ou errado. Ele nunca
julga qualidade subjetiva, estilo ou elegância — só roda o código num
ambiente isolado e confere o resultado esperado. Ver
docs/02-arquitetura-do-harness.md.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Literal

# Códigos de reprovação. São os mesmos que a telemetria grava em
# ``motivo_falha`` (docs/03-convencoes.md), para o resultado do verificador
# passar direto para a linha de telemetria sem tradução.
MotivoReprovacao = Literal[
    "erro_execucao",
    "teste_falhou",
    "timeout",
    "sem_codigo",
    "correspondencia_falhou",
]


@dataclass(frozen=True, slots=True)
class ResultadoVerificacao:
    """O que um verificador devolve: aprovado ou reprovado, e por quê.

    ``motivo`` é None quando aprovado. Quando reprovado, é um dos códigos de
    ``MotivoReprovacao``. ``detalhe`` carrega o trecho do erro (nome da
    exceção, mensagem) para depuração — vazio quando aprovado.
    """

    aprovado: bool
    motivo: MotivoReprovacao | None = None
    detalhe: str = ""

    def __post_init__(self) -> None:
        if self.aprovado and self.motivo is not None:
            raise ValueError("resultado aprovado não pode ter motivo.")
        if not self.aprovado and self.motivo is None:
            raise ValueError(
                "resultado reprovado exige motivo; sem ele a falha não é analisável."
            )


# Um verificador recebe (codigo, resultado_esperado, versao_alvo) e devolve o
# resultado da verificação. É uma função, não uma classe: o verificador não
# guarda estado — o ambiente é resolvido por chamada a partir de versao_alvo.
Verificador = Callable[[str, str, str], ResultadoVerificacao]
