"""Backend falso, para testes automatizados.

Cumpre o contrato ``Backend`` sem rede nem modelo: devolve uma resposta
determinística e configurável — um texto fixo ou o resultado de uma função que
mapeia a conversa para texto. Serve para exercitar braços e experimento sem
chave de API nem custo. Não entra na execução real do experimento.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence

from save.backends.base import Mensagem, Resposta

# Mapeia a conversa recebida para o texto da resposta.
RespostaFuncao = Callable[[Sequence[Mensagem]], str]


class BackendFalso:
    """Devolve texto fixo (ou o resultado de uma função) sem gerar nada."""

    def __init__(
        self,
        resposta: str | None = None,
        *,
        funcao: RespostaFuncao | None = None,
        nome: str = "falso",
        temperatura: float = 0.0,
        semente: int | None = None,
        ms: int = 0,
    ) -> None:
        if resposta is None and funcao is None:
            resposta = "resposta"
        self._resposta = resposta
        self._funcao = funcao
        self.nome = nome
        self.temperatura = temperatura
        self.semente = semente
        self._ms = ms
        # Guarda cada conversa recebida, para os testes inspecionarem o prompt.
        self.chamadas: list[Sequence[Mensagem]] = []

    def gerar(self, mensagens: Sequence[Mensagem], max_tokens: int = 512) -> Resposta:
        self.chamadas.append(mensagens)
        if self._funcao is not None:
            texto = self._funcao(mensagens)
        else:
            texto = self._resposta or ""
        return Resposta(
            texto=texto,
            tokens_entrada=sum(len(m.conteudo.split()) for m in mensagens),
            tokens_saida=len(texto.split()),
            ms=self._ms,
            modelo=self.nome,
            truncada=False,
        )

    def descarregar(self) -> None:
        # Nada a liberar; mantém o contrato idempotente do Backend.
        pass
