"""O contrato que todo backend de geração cumpre.

Existe para que o resto do harness — tarefas, verificadores, braços e
telemetria — nunca saiba se do outro lado está um modelo carregado
localmente, um servidor vLLM ou uma API paga. Trocar de motor não deve
tocar em nada além da implementação escolhida.

Ver docs/02-arquitetura-do-harness.md.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal, Protocol, runtime_checkable

Papel = Literal["sistema", "usuario", "assistente"]


@dataclass(frozen=True, slots=True)
class Mensagem:
    """Um turno da conversa enviada ao modelo.

    O papel ``sistema`` é onde a fixação de versão é declarada — por exemplo,
    "você responde para a versão 2.9 desta biblioteca". É a identidade do
    especialista versionado, e por isso a interface recebe conversa e não
    texto solto.
    """

    papel: Papel
    conteudo: str


@dataclass(frozen=True, slots=True)
class Resposta:
    """O que uma geração devolve. Tudo aqui vai direto para a telemetria."""

    texto: str
    tokens_entrada: int
    tokens_saida: int
    ms: int
    modelo: str
    truncada: bool
    """Atingiu o limite de tokens sem o modelo encerrar por conta própria.

    Medido porque truncamento é um artefato de avaliação conhecido: parte do
    que parece incapacidade do modelo é resposta cortada. Ver o risco em
    docs/05-decisoes-e-riscos.md.
    """


@runtime_checkable
class Backend(Protocol):
    """Qualquer coisa capaz de responder a uma conversa."""

    nome: str
    """Identificador do modelo, gravado na telemetria. Inclui a revisão
    quando houver, no formato ``modelo@revisao``."""

    def gerar(self, mensagens: Sequence[Mensagem], max_tokens: int = 512) -> Resposta:
        """Gera uma resposta. Não levanta exceção por resposta ruim, só por
        falha de infraestrutura — julgar a resposta é trabalho do verificador."""
        ...

    def descarregar(self) -> None:
        """Libera os recursos ocupados. Idempotente."""
        ...


def sistema(conteudo: str) -> Mensagem:
    return Mensagem("sistema", conteudo)


def usuario(conteudo: str) -> Mensagem:
    return Mensagem("usuario", conteudo)


def assistente(conteudo: str) -> Mensagem:
    return Mensagem("assistente", conteudo)
