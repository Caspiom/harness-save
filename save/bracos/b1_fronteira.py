"""Braço B1 — modelo de fronteira, sem contexto de versão.

É o piso: mostra o problema existindo. O prompt leva só o enunciado da tarefa,
sem nenhuma informação sobre a versão-alvo.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from save.backends.base import Resposta, usuario

if TYPE_CHECKING:
    from save.backends.base import Backend
    from save.experimentos.passo_zero_versao import Tarefa


def b1(tarefa: Tarefa, backend: Backend, *, max_tokens: int = 512) -> Resposta:
    """Gera a resposta de B1: só o enunciado, sem contexto de versão."""
    mensagens = [
        usuario(
            "Escreva código Python que resolva a tarefa a seguir.\n\n"
            f"Tarefa: {tarefa.enunciado}"
        )
    ]
    return backend.gerar(mensagens, max_tokens=max_tokens)
