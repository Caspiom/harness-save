"""Backend que chama a API da Anthropic (modelo de fronteira).

É o motor dos braços B1 e B2. Lê a chave de API do ambiente e falha rápido na
construção se ela não existir — nunca gera em silêncio sem credencial.

A versão instalada da biblioteca não expõe ``temperature``/``seed`` como
parâmetros nomeados de ``messages.create``; por isso eles vão no ``extra_body``,
o escape-hatch documentado para parâmetros que a assinatura não lista. Isso
funciona tanto aqui quanto na versão canônica da SDK.
"""

from __future__ import annotations

import os
import time
from collections.abc import Sequence

import anthropic

from save.backends.base import Mensagem, Resposta

MODELO_PADRAO = "claude-sonnet-5"
# O claude-sonnet-5 raciocina por padrão e os tokens de raciocínio contam no
# ``max_tokens`` da API. Com teto de 512, o raciocínio consumia o orçamento todo,
# nenhum bloco de texto era emitido e o harness registrava ``sem_codigo``
# (medido em 21/10/2026: stop_reason=max_tokens com um único bloco ``thinking``).
# A margem é somada ao ``max_tokens`` pedido pelo braço; a resposta visível
# continua tendo o orçamento original. ``tokens_saida`` inclui o raciocínio
# (é o custo real cobrado).
MARGEM_RACIOCINIO_PADRAO = 4096
VARIÁVEL_CHAVE = "ANTHROPIC_API_KEY"

# O papel ``sistema`` não é um turno da conversa na API da Anthropic: ele vai
# no parâmetro ``system``. Só ``usuario`` e ``assistente`` viram mensagens.
PAPEL_PARA_API = {
    "usuario": "user",
    "assistente": "assistant",
}


class ApiBackend:
    """Chama a API de mensagens da Anthropic.

    ``temperatura`` e ``semente`` só são enviados quando informados. O padrão é
    ``None`` (não enviar) porque o ``claude-sonnet-5`` rejeita ``temperature``,
    ``top_p`` e ``seed`` com HTTP 400 (verificado em 21/10/2026): com esse modelo
    a amostragem não é controlável pelo cliente e a telemetria registra
    ``temperatura = null``.

    A chave vem do ambiente (``ANTHROPIC_API_KEY``), salvo se passada
    explicitamente. Sem ela, a construção levanta ``RuntimeError``: falha
    rápida, não silenciosa.
    """

    def __init__(
        self,
        modelo: str = MODELO_PADRAO,
        *,
        temperatura: float | None = None,
        semente: int | None = None,
        chave: str | None = None,
        margem_raciocinio: int = MARGEM_RACIOCINIO_PADRAO,
    ) -> None:
        self.modelo = modelo
        self.margem_raciocinio = margem_raciocinio
        self.temperatura = temperatura
        self.semente = semente
        chave = chave or os.environ.get(VARIÁVEL_CHAVE)
        if not chave:
            raise RuntimeError(
                f"variável de ambiente {VARIÁVEL_CHAVE} não está definida; "
                "o ApiBackend não gera sem credencial."
            )
        self._cliente = anthropic.Anthropic(api_key=chave)

    @property
    def nome(self) -> str:
        return self.modelo

    def descarregar(self) -> None:
        # O cliente não precisa de liberação explícita; mantém o contrato
        # idempotente do Backend e permite reuso seguro do nome.
        self._cliente = None  # type: ignore[assignment]

    def gerar(self, mensagens: Sequence[Mensagem], max_tokens: int = 512) -> Resposta:
        if not mensagens:
            raise ValueError("A conversa não pode estar vazia.")
        sistema, conversa = self._separar_papeis(mensagens)
        corpo: dict = {
            "model": self.modelo,
            "max_tokens": max_tokens + self.margem_raciocinio,
            "messages": conversa,
        }
        if sistema:
            corpo["system"] = sistema
        extra: dict = {}
        if self.temperatura is not None:
            extra["temperature"] = self.temperatura
        if self.semente is not None:
            extra["seed"] = self.semente

        inicio = time.perf_counter()
        resposta = self._cliente.messages.create(**corpo, extra_body=extra or None)
        ms = round((time.perf_counter() - inicio) * 1000)

        return Resposta(
            texto=self._texto(resposta),
            tokens_entrada=resposta.usage.input_tokens,
            tokens_saida=resposta.usage.output_tokens,
            ms=ms,
            modelo=self.nome,
            truncada=resposta.stop_reason == "max_tokens",
        )

    def _separar_papeis(self, mensagens: Sequence[Mensagem]) -> tuple[str | None, list[dict]]:
        """Separa o papel sistema (para o parâmetro ``system``) da conversa."""
        partes_sistema: list[str] = []
        conversa: list[dict] = []
        for m in mensagens:
            if m.papel == "sistema":
                partes_sistema.append(m.conteudo)
            else:
                conversa.append({"role": PAPEL_PARA_API[m.papel], "content": m.conteudo})
        sistema = "\n\n".join(partes_sistema) if partes_sistema else None
        return sistema, conversa

    def _texto(self, resposta: object) -> str:
        """Concatena os blocos de texto do conteúdo da resposta."""
        return "".join(
            bloco.text for bloco in resposta.content if getattr(bloco, "type", None) == "text"
        )
