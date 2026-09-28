"""Verificadores por execução.

O verificador executa o código gerado num ambiente isolado e devolve certo
ou errado — nunca julga qualidade subjetiva. Ver
docs/02-arquitetura-do-harness.md.
"""

from save.verificadores.base import (
    MotivoReprovacao,
    ResultadoVerificacao,
    Verificador,
)
from save.verificadores.python_exec import (
    TEMPO_LIMITE_PADRAO,
    resolver_ambiente,
    verificar,
)

__all__ = [
    "MotivoReprovacao",
    "ResultadoVerificacao",
    "TEMPO_LIMITE_PADRAO",
    "Verificador",
    "resolver_ambiente",
    "verificar",
]
