"""Variantes de prompt do braço local (plano de melhoria de 29/10/2026).

A0 é exatamente o prompt de E0/B2 (referência). As demais testam, uma a uma, os fatores do plano
(docs/PLANO-melhoria-qualidade-2026-10-29.md): contexto à direita do cursor (A1), documentação maior
(A2, via ``limite_observacao`` ao carregar as tarefas), ambos (A3) e o formato FIM nativo do
Qwen2.5-Coder (A4). O prompt de B1/B2/E0/E não é alterado: as variantes vivem aqui.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING

from save.backends.base import Mensagem, assistente, usuario
from save.bracos._prompt import INSTRUCAO_COMPLETACAO, apresentacao

if TYPE_CHECKING:
    from save.experimentos.passo_zero_versao import Tarefa

VARIANTES = ("A0", "A1", "A2", "A3", "A4")
LIMITE_DIREITA = 1500  # caracteres do contexto à direita do cursor
FIM_PREFIXO, FIM_SUFIXO, FIM_MEIO = "<|fim_prefix|>", "<|fim_suffix|>", "<|fim_middle|>"
_USA_DIREITA = {"A1", "A3"}


def _documentacao(tarefa: Tarefa) -> str:
    return f"Documentação da versão-alvo ({tarefa.versao_alvo}):\n{tarefa.observacao}"


def mensagens_variante(
    tarefa: Tarefa, variante: str, historico: Sequence[tuple[str, str]] = ()
) -> list[Mensagem]:
    """Conversa de uma variante de chat (A0 a A3). A2 só difere de A0 no tamanho da documentação."""
    if variante not in VARIANTES or variante == "A4":
        raise ValueError(f"variante de chat inválida: {variante}.")
    if variante in _USA_DIREITA:
        direita = tarefa.right_context[:LIMITE_DIREITA]
        abertura = (
            f"{tarefa.enunciado}\n\nContexto posterior ao <CURSOR> (o que vem logo depois):\n"
            f"{direita}\n\n{INSTRUCAO_COMPLETACAO}"
        )
    else:
        abertura = apresentacao(tarefa)
    mensagens = [usuario(f"{abertura}\n\n{_documentacao(tarefa)}")]
    for codigo, motivo in historico:
        mensagens.append(assistente(codigo))
        mensagens.append(usuario(f"Isso falhou: {motivo}. Corrija e tente de novo."))
    return mensagens


def prompt_fim(
    tarefa: Tarefa, limite_direita: int = LIMITE_DIREITA, notas: str | None = None
) -> str:
    """Prompt FIM bruto (A4): documentação como comentário no início do prefixo.

    ``notas`` (plano das *skills*): texto aprendido das falhas, comentado antes da documentação."""
    texto = _documentacao(tarefa)
    if notas:
        texto = f"Notas aprendidas de erros anteriores:\n{notas}\n\n{texto}"
    comentario = "\n".join(f"# {linha}" for linha in texto.splitlines())
    prefixo = f"{comentario}\n{tarefa.left_context}"
    return f"{FIM_PREFIXO}{prefixo}{FIM_SUFIXO}{tarefa.right_context[:limite_direita]}{FIM_MEIO}"


def prompt_fim_com_documentos(
    tarefa: Tarefa,
    documentos: list[str],
    limite: int = 350,
    limite_direita: int = LIMITE_DIREITA,
) -> str:
    """Prompt FIM com documentação recuperada (``limite`` caracteres por documento), sem a exata."""
    corpo = "\n".join(d[:limite] for d in documentos)
    texto = f"Documentação recuperada da versão-alvo ({tarefa.versao_alvo}):\n{corpo}"
    comentario = "\n".join(f"# {linha}" for linha in texto.splitlines())
    prefixo = f"{comentario}\n{tarefa.left_context}"
    return f"{FIM_PREFIXO}{prefixo}{FIM_SUFIXO}{tarefa.right_context[:limite_direita]}{FIM_MEIO}"
