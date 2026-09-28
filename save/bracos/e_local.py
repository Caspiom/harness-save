"""Braço E — modelo local pequeno, fixado na versão-alvo.

A fixação por versão é declarada na mensagem de papel ``sistema``: é a
identidade do especialista versionado. Em uso real o backend é um
``TransformersBackend`` com o modelo de fumaça; em teste, qualquer backend que
cumpra o contrato.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from save.backends.base import Resposta, sistema, usuario

if TYPE_CHECKING:
    from save.backends.base import Backend
    from save.experimentos.passo_zero_versao import Tarefa


def e(tarefa: Tarefa, backend: Backend, *, max_tokens: int = 512) -> Resposta:
    """Gera a resposta de E: versão-alvo fixada no papel sistema."""
    mensagens = [
        sistema(
            f"Você é um especialista em {tarefa.biblioteca} "
            f"{tarefa.versao_alvo}. Responda apenas com código compatível "
            "com essa versão."
        ),
        usuario(
            "Escreva código Python que resolva a tarefa a seguir.\n\n"
            f"Tarefa: {tarefa.enunciado}"
        ),
    ]
    return backend.gerar(mensagens, max_tokens=max_tokens)
