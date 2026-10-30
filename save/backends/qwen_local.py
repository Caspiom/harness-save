"""Backend que chama o servidor SGLang local do Qwen3.8-27B.

Fala com a API compatível com OpenAI (``/v1/chat/completions``) do servidor
SGLang rodando localmente. Lê a chave de API de um arquivo e falha rápido na
construção se ela não existir — nunca gera em silêncio sem credencial.

Usa só a biblioteca padrão (``urllib``), sem dependência nova — mesma
convenção de ``save/tarefas/libevolution.py``.
"""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from collections.abc import Sequence
from pathlib import Path

from save.backends.base import Mensagem, Resposta

# O papel ``sistema`` é uma mensagem ``system`` normal na API compatível com
# OpenAI — não precisa de tratamento especial como na API da Anthropic.
PAPEL_PARA_CHAT = {
    "sistema": "system",
    "usuario": "user",
    "assistente": "assistant",
}

# Onde a chave mora por padrão (arquivo texto, uma linha). Constante de
# módulo para não chamar ``Path.home()`` em argumento padrão (ruff B008).
ARQUIVO_CHAVE_PADRAO = Path.home() / ".config" / "qwen38" / "api-key"


class QwenLocalBackend:
    """Chama a API compatível com OpenAI do servidor SGLang local.

    A chave vem de um arquivo (``~/.config/qwen38/api-key`` por padrão), salvo
    se passada explicitamente. Sem ela, a construção levanta ``RuntimeError``:
    falha rápida, não silenciosa.
    """

    def __init__(
        self,
        modelo: str = "qwen3.8-27b",
        *,
        url: str = "http://127.0.0.1:30000/v1/chat/completions",
        temperatura: float = 0.0,
        semente: int | None = None,
        chave: str | None = None,
        arquivo_chave: Path | str = ARQUIVO_CHAVE_PADRAO,
        tempo_limite: float = 300.0,
        corpo_extra: dict | None = None,
    ) -> None:
        self.modelo = modelo
        self.url = url
        self.temperatura = temperatura
        self.semente = semente
        self.tempo_limite = tempo_limite
        # Campos extras do corpo da requisição (por exemplo, ``chat_template_kwargs`` para
        # desligar o raciocínio do Qwen3.8); ficam registrados no manifesto da execução.
        self.corpo_extra = dict(corpo_extra or {})
        caminho_chave = Path(arquivo_chave)
        if chave is None and caminho_chave.is_file():
            chave = caminho_chave.read_text(encoding="utf-8").strip()
        if not chave:
            raise RuntimeError(
                f"chave de API não encontrada: passe ``chave`` explicitamente "
                f"ou crie o arquivo {caminho_chave}; se o servidor não estiver "
                "de pé, rode ``qwen38-up``."
            )
        self._chave = chave

    @property
    def nome(self) -> str:
        return self.modelo

    def descarregar(self) -> None:
        # Nada a liberar: é uma chamada HTTP, não um modelo carregado em
        # processo. Mantém o contrato idempotente do Backend.
        pass

    def gerar(self, mensagens: Sequence[Mensagem], max_tokens: int = 512) -> Resposta:
        if not mensagens:
            raise ValueError("A conversa não pode estar vazia.")
        corpo: dict = {
            "model": self.modelo,
            "messages": [
                {"role": PAPEL_PARA_CHAT[m.papel], "content": m.conteudo} for m in mensagens
            ],
            "max_tokens": max_tokens,
        }
        if self.temperatura is not None:
            corpo["temperature"] = self.temperatura
        if self.semente is not None:
            corpo["seed"] = self.semente
        corpo.update(self.corpo_extra)

        requisicao = urllib.request.Request(
            self.url,
            data=json.dumps(corpo).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self._chave}",
            },
            method="POST",
        )
        inicio = time.perf_counter()
        try:
            with urllib.request.urlopen(requisicao, timeout=self.tempo_limite) as resposta:
                corpo_resposta = json.loads(resposta.read().decode("utf-8"))
        except (urllib.error.URLError, OSError, json.JSONDecodeError) as erro:
            # HTTPError é subclasse de URLError; OSError cobre queda de conexão
            # no meio do corpo (RemoteDisconnected/ConnectionReset) e timeout de
            # leitura; JSONDecodeError cobre corpo não-JSON (ex.: HTML de proxy).
            # Nunca deixa a exceção crua vazar — embrulha preservando a causa.
            raise RuntimeError(f"falha ao chamar o servidor SGLang em {self.url}: {erro}") from erro
        ms = round((time.perf_counter() - inicio) * 1000)

        escolha = corpo_resposta["choices"][0]
        return Resposta(
            texto=escolha["message"]["content"],
            tokens_entrada=corpo_resposta["usage"]["prompt_tokens"],
            tokens_saida=corpo_resposta["usage"]["completion_tokens"],
            ms=ms,
            modelo=self.nome,
            truncada=escolha.get("finish_reason") == "length",
        )
