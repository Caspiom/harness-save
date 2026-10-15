"""Braço E0 — modelo local pequeno COM a documentação da versão, SEM treino.

É o degrau zero de E (docs/01: "E se desdobra em degraus"): mesmo prompt de B2,
mas atendido por um backend local pequeno e sem adaptador. Existe para separar
duas contribuições que E (LoRA) mistura:

* o que vem de **dar a documentação ao modelo pequeno** (E0 contra E e contra B2);
* o que vem do **ajuste fino** (E contra E0).

O prompt é idêntico ao de B2 de propósito: a única diferença entre E0 e B2 é o
backend (porte do modelo), e a única diferença entre E0 e E é o treino/papel de
sistema. O braço não instancia backend: quem decide o modelo é a configuração.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING

from save.backends.base import Resposta
from save.bracos.b2_fronteira_rag import b2

if TYPE_CHECKING:
    from save.backends.base import Backend
    from save.experimentos.passo_zero_versao import Tarefa


def e0(
    tarefa: Tarefa,
    backend: Backend,
    *,
    max_tokens: int = 512,
    historico: Sequence[tuple[str, str]] = (),
) -> Resposta:
    """Gera a resposta de E0: enunciado + documentação da versão-alvo (como B2)."""
    return b2(tarefa, backend, max_tokens=max_tokens, historico=historico)
