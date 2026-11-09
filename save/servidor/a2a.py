"""Agente A2A para um especialista (Etapa C, C6): subconjunto do protocolo Agent2Agent.

Implementa o cartão do agente (``GET /.well-known/agent.json``) e o método JSON-RPC 2.0
``message/send`` (texto, resposta única). Não implementa *streaming*, tarefas de longa duração
nem autenticação. Só biblioteca padrão. A resposta traz, em ``metadata``, os tempos e, se o
backend souber pontuar, a ``confianca`` (média do log-probabilidade por *token* da resposta).
"""

from __future__ import annotations

import json
import threading
import time
import urllib.request
import uuid
from collections.abc import Callable
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from save.backends.base import Backend

PROTOCOLO = "0.3.0"
ERRO_JSON, ERRO_REQUISICAO, ERRO_METODO, ERRO_PARAMS, ERRO_INTERNO = (
    -32700,
    -32600,
    -32601,
    -32602,
    -32603,
)


def _texto_da_mensagem(mensagem: object) -> str | None:
    if not isinstance(mensagem, dict) or not isinstance(mensagem.get("parts"), list):
        return None
    textos = [
        p.get("text")
        for p in mensagem["parts"]
        if isinstance(p, dict) and p.get("kind", "text") == "text"
    ]
    return (
        "\n".join(t for t in textos if isinstance(t, str))
        if textos and all(isinstance(t, str) for t in textos)
        else None
    )


class AgenteA2A:
    """Serve um especialista por A2A; ``preparar`` monta o prompt do texto e dos metadados."""

    def __init__(
        self,
        backend: Backend,
        *,
        nome: str,
        descricao: str,
        versao: str,
        preparar: Callable[[str, dict], str] | None = None,
        normalizar: Callable[[str], str] | None = None,
        max_tokens: int = 128,
        host: str = "127.0.0.1",
        porta: int = 0,
    ) -> None:
        self.backend, self.nome, self.descricao, self.versao = backend, nome, descricao, versao
        self.preparar = preparar or (lambda texto, meta: texto)
        self.normalizar = normalizar or (lambda t: t)
        self.max_tokens = max_tokens
        self._host, self._porta_pedida = host, porta
        self._httpd: ThreadingHTTPServer | None = None
        self._thread: threading.Thread | None = None
        self._trava = threading.Lock()  # um especialista atende um pedido por vez

    @property
    def porta(self) -> int:
        assert self._httpd is not None
        return self._httpd.server_address[1]

    @property
    def url(self) -> str:
        return f"http://{self._host}:{self.porta}/"

    def cartao(self) -> dict:
        return {
            "protocolVersion": PROTOCOLO,
            "name": self.nome,
            "description": self.descricao,
            "url": self.url,
            "version": self.versao,
            "capabilities": {"streaming": False, "pushNotifications": False},
            "defaultInputModes": ["text"],
            "defaultOutputModes": ["text"],
            "skills": [
                {
                    "id": f"completar-api-{self.versao}",
                    "name": "Completar chamada de API",
                    "description": f"Completa uma chamada de API da versão {self.versao}.",
                    "tags": ["codigo", "api", self.versao],
                }
            ],
        }

    def iniciar(self) -> int:
        agente = self

        class Mao(BaseHTTPRequestHandler):
            def log_message(self, *args: object) -> None:
                pass

            def do_GET(self) -> None:
                if self.path == "/.well-known/agent.json":
                    self._enviar(200, agente.cartao())
                else:
                    self._enviar(404, {"erro": "rota inexistente"})

            def do_POST(self) -> None:
                n = int(self.headers.get("Content-Length") or 0)
                self._enviar(200, agente.tratar(self.rfile.read(n)))

            def _enviar(self, status: int, corpo: dict) -> None:
                dados = json.dumps(corpo, ensure_ascii=False).encode()
                self.send_response(status)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Content-Length", str(len(dados)))
                self.end_headers()
                self.wfile.write(dados)

        self._httpd = ThreadingHTTPServer((self._host, self._porta_pedida), Mao)
        self._httpd.daemon_threads = True
        self._thread = threading.Thread(target=self._httpd.serve_forever, daemon=True)
        self._thread.start()
        return self.porta

    def parar(self) -> None:
        if self._httpd is not None:
            self._httpd.shutdown()
            self._httpd.server_close()
            self._httpd = None

    def tratar(self, bruto: bytes) -> dict:
        """Trata uma requisição JSON-RPC 2.0 e devolve a resposta (nunca levanta)."""
        try:
            req = json.loads(bruto)
        except (ValueError, UnicodeDecodeError):
            return _erro(None, ERRO_JSON, "JSON inválido")
        if not isinstance(req, dict) or req.get("jsonrpc") != "2.0" or "method" not in req:
            return _erro(
                req.get("id") if isinstance(req, dict) else None,
                ERRO_REQUISICAO,
                "requisição inválida",
            )
        rid = req.get("id")
        if req["method"] != "message/send":
            return _erro(rid, ERRO_METODO, f"método não suportado: {req['method']}")
        params = req.get("params")
        mensagem = params.get("message") if isinstance(params, dict) else None
        texto = _texto_da_mensagem(mensagem)
        if texto is None:
            return _erro(rid, ERRO_PARAMS, "message.parts com texto é obrigatório")
        meta = mensagem.get("metadata") if isinstance(mensagem.get("metadata"), dict) else {}
        try:
            with self._trava:
                prompt = self.preparar(texto, meta)
                gerar = getattr(self.backend, "gerar_bruto", None)
                if gerar is None:
                    return _erro(rid, ERRO_INTERNO, "o backend não implementa gerar_bruto")
                resposta = gerar(prompt, max_tokens=self.max_tokens)
                metadados = {
                    "ms_geracao": resposta.ms,
                    "tokens_entrada": resposta.tokens_entrada,
                    "tokens_saida": resposta.tokens_saida,
                    "truncada": resposta.truncada,
                }
                pontuar = getattr(self.backend, "pontuar_resposta", None)
                if pontuar is not None:
                    t0 = time.perf_counter()
                    metadados["confianca"] = pontuar(prompt, self.normalizar(resposta.texto))
                    metadados["ms_confianca"] = round((time.perf_counter() - t0) * 1000)
        except Exception as e:  # noqa: BLE001
            return _erro(rid, ERRO_INTERNO, f"erro do especialista: {e}")
        return {
            "jsonrpc": "2.0",
            "id": rid,
            "result": {
                "kind": "message",
                "role": "agent",
                "messageId": uuid.uuid4().hex,
                "parts": [{"kind": "text", "text": resposta.texto}],
                "metadata": metadados,
            },
        }


def _erro(rid: object, codigo: int, mensagem: str) -> dict:
    return {"jsonrpc": "2.0", "id": rid, "error": {"code": codigo, "message": mensagem}}


class ClienteA2A:
    """Cliente mínimo: busca o cartão e envia ``message/send``."""

    def __init__(self, url: str, *, timeout: float = 600.0) -> None:
        self.url, self.timeout = url.rstrip("/") + "/", timeout

    def cartao(self) -> dict:
        with urllib.request.urlopen(self.url + ".well-known/agent.json", timeout=self.timeout) as r:
            return json.loads(r.read())

    def enviar(self, texto: str, metadata: dict | None = None) -> tuple[dict, int, int]:
        """Devolve (resposta JSON-RPC, bytes enviados, bytes recebidos)."""
        corpo = json.dumps(
            {
                "jsonrpc": "2.0",
                "id": uuid.uuid4().hex,
                "method": "message/send",
                "params": {
                    "message": {
                        "kind": "message",
                        "role": "user",
                        "messageId": uuid.uuid4().hex,
                        "parts": [{"kind": "text", "text": texto}],
                        "metadata": metadata or {},
                    }
                },
            },
            ensure_ascii=False,
        ).encode()
        req = urllib.request.Request(
            self.url, data=corpo, headers={"Content-Type": "application/json"}
        )
        with urllib.request.urlopen(req, timeout=self.timeout) as r:
            dados = r.read()
        return json.loads(dados), len(corpo), len(dados)
