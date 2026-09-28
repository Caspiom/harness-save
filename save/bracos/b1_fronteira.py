"""Braço B1 — modelo de fronteira, sem contexto de versão.

É o piso: mostra o problema existindo. O prompt leva só o enunciado da tarefa,
sem nenhuma informação sobre a versão-alvo.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING

from save.backends.base import Resposta, assistente, usuario

if TYPE_CHECKING:
    from save.backends.base import Backend
    from save.experimentos.passo_zero_versao import Tarefa


def b1(
    tarefa: Tarefa,
    backend: Backend,
    *,
    max_tokens: int = 512,
    historico: Sequence[tuple[str, str]] = (),
) -> Resposta:
    """Gera a resposta de B1: só o enunciado, sem contexto de versão.

    ``historico`` é a sequência de (código_gerado, motivo_da_falha) das
    tentativas anteriores, mais antiga primeiro. Quando não vazia, cada par
    vira um par de mensagens ``assistente``/``usuario`` reapresentando o erro,
    antes da mensagem final.
    """
    mensagens = [
        usuario(
            "Escreva código Python que resolva a tarefa a seguir.\n\n"
            f"Tarefa: {tarefa.enunciado}"
        )
    ]
    for codigo, motivo in historico:
        mensagens.append(assistente(codigo))
        mensagens.append(usuario(f"Isso falhou: {motivo}. Corrija e tente de novo."))
    return backend.gerar(mensagens, max_tokens=max_tokens)
