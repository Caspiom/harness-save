"""Backends de geração.

As implementações não são importadas aqui de propósito: importar este pacote
não deve arrastar ``torch`` para dentro de quem só precisa dos tipos.
"""

from save.backends.base import (
    Backend,
    Mensagem,
    Papel,
    Resposta,
    assistente,
    sistema,
    usuario,
)

__all__ = [
    "Backend",
    "Mensagem",
    "Papel",
    "Resposta",
    "assistente",
    "sistema",
    "usuario",
]
