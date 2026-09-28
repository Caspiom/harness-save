"""Braço B2 — modelo de fronteira COM a documentação da versão no contexto.

É o baseline obrigatório: é contra ele que a proposta precisa ganhar. Injeta o
campo ``observacao`` da tarefa como se fosse a documentação da versão-alvo.

Nota: a ``observacao`` é o "documento" provisório deste estágio. No passo A7
ela é substituída pela recuperação real de contexto do LibEvolutionEval, sem
mudar o braço.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING

from save.backends.base import Resposta, assistente, usuario

if TYPE_CHECKING:
    from save.backends.base import Backend
    from save.experimentos.passo_zero_versao import Tarefa


def b2(
    tarefa: Tarefa,
    backend: Backend,
    *,
    max_tokens: int = 512,
    historico: Sequence[tuple[str, str]] = (),
) -> Resposta:
    """Gera a resposta de B2: enunciado + documentação da versão-alvo.

    ``historico`` é a sequência de (código_gerado, motivo_da_falha) das
    tentativas anteriores, mais antiga primeiro. Quando não vazia, cada par
    vira um par de mensagens ``assistente``/``usuario`` reapresentando o erro,
    antes da mensagem final.
    """
    mensagens = [
        usuario(
            "Escreva código Python que resolva a tarefa a seguir.\n\n"
            f"Tarefa: {tarefa.enunciado}\n\n"
            f"Documentação da versão-alvo ({tarefa.versao_alvo}):\n"
            f"{tarefa.observacao}"
        )
    ]
    for codigo, motivo in historico:
        mensagens.append(assistente(codigo))
        mensagens.append(usuario(f"Isso falhou: {motivo}. Corrija e tente de novo."))
    return backend.gerar(mensagens, max_tokens=max_tokens)
