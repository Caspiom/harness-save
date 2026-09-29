"""Verificadores: por execução e por correspondência estrutural.

O verificador de execução roda o código gerado num ambiente isolado e
devolve certo ou errado; o de correspondência compara a estrutura (AST)
da completação gerada com o target de referência, sem executar nada.
Nenhum julga qualidade subjetiva. Ver docs/02-arquitetura-do-harness.md.
"""

from save.verificadores.base import (
    MotivoReprovacao,
    ResultadoVerificacao,
    Verificador,
)
from save.verificadores.correspondencia import (
    pontuar_f1_api,
    verificar_correspondencia,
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
    "pontuar_f1_api",
    "resolver_ambiente",
    "verificar",
    "verificar_correspondencia",
]
