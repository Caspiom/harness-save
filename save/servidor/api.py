"""Servidor HTTP de geração, só com a biblioteca padrão.

Expõe qualquer backend do contrato ``save.backends.base`` em duas rotas
JSON: ``/v1/gerar`` (conversa) e ``/v1/gerar_bruto`` (prompt já montado,
formato FIM). Toda geração — inclusive a que falha no backend — vira um
``Registro`` na telemetria; a gravação é protegida por trava porque o
servidor atende uma requisição por thread.

Uso em primeiro plano: ``python -m save.servidor --modelo <id>``.
"""

from __future__ import annotations

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from save.backends.base import Backend, Mensagem, Resposta
from save.telemetria import Registro, Telemetria

PAPEIS = {"sistema", "usuario", "assistente"}


class _ServidorHTTP(ThreadingHTTPServer):
    """Threads de atendimento como daemon: o processo não espera requisição pendente."""

    daemon_threads = True

    def __init__(self, endereco: tuple[str, int], mao: type, servidor: Servidor) -> None:
        super().__init__(endereco, mao)
        self.servidor = servidor


class Servidor:
    """Um backend em HTTP: sobe em thread, porta efêmera por padrão.

    ``iniciar()`` devolve a porta real; ``parar()`` é idempotente. O
    servidor nunca cai por requisição ruim: corpo inválido vira 400,
    rota inexistente vira 404, falha do backend vira 500 — e a falha
    também é gravada na telemetria.
    """

    def __init__(
        self,
        backend: Backend,
        *,
        telemetria: Telemetria,
        host: str = "127.0.0.1",
        porta: int = 0,
    ) -> None:
        self._backend = backend
        self._telemetria = telemetria
        self._host = host
        self._porta = porta
        self._trava = threading.Lock()
        self._httpd: _ServidorHTTP | None = None
        self._thread: threading.Thread | None = None

    @property
    def backend(self) -> Backend:
        return self._backend

    @property
    def porta(self) -> int:
        """Porta real em uso (efêmera quando ``porta=0`` na construção)."""
        if self._httpd is None:
            raise RuntimeError("chame iniciar() antes de ler a porta")
        return self._httpd.server_address[1]

    def iniciar(self) -> int:
        """Sobe o servidor em uma thread e devolve a porta real."""
        if self._httpd is not None:
            raise RuntimeError("servidor já iniciado; chame parar() antes")
        httpd = _ServidorHTTP((self._host, self._porta), _Mao, self)
        self._httpd = httpd
        self._thread = threading.Thread(
            target=httpd.serve_forever, name="save-servidor", daemon=True
        )
        self._thread.start()
        return self.porta

    def parar(self) -> None:
        """Interrompe o loop de atendimento e fecha o socket. Idempotente."""
        if self._httpd is not None:
            self._httpd.shutdown()
            self._httpd.server_close()
            self._httpd = None
        if self._thread is not None:
            self._thread.join()
            self._thread = None

    def _gravar(self, id_tarefa: str, resposta: Resposta | None) -> None:
        """Grava a geração na telemetria; ``resposta=None`` é falha do backend."""
        registro = Registro(
            experimento="servidor",
            id_tarefa=id_tarefa,
            braco="servidor",
            modelo=resposta.modelo if resposta is not None else self._backend.nome,
            biblioteca="n/a",
            versao_alvo="n/a",
            tentativa=1,
            tokens_entrada=resposta.tokens_entrada if resposta is not None else 0,
            tokens_saida=resposta.tokens_saida if resposta is not None else 0,
            ms=resposta.ms if resposta is not None else 0,
            ok=resposta is not None,
            temperatura=None,
            truncada=resposta.truncada if resposta is not None else False,
            motivo_falha=None if resposta is not None else "erro_execucao",
            texto_gerado=resposta.texto if resposta is not None else None,
        )
        with self._trava:
            self._telemetria.registrar(registro)


class _Mao(BaseHTTPRequestHandler):
    """Atende uma requisição por thread; nunca deixa exceção escapar."""

    def log_message(self, *args: object) -> None:
        # Silencia o log padrão por requisição; a telemetria já registra tudo.
        pass

    @property
    def servidor(self) -> Servidor:
        return self.server.servidor

    def do_GET(self) -> None:
        if self.path == "/saude":
            self._responder(200, {"status": "ok", "modelo": self.servidor.backend.nome})
        else:
            self._responder(404, {"erro": "rota inexistente"})

    def do_POST(self) -> None:
        if self.path == "/v1/gerar":
            status, corpo = self._gerar()
        elif self.path == "/v1/gerar_bruto":
            status, corpo = self._gerar_bruto()
        else:
            status, corpo = 404, {"erro": "rota inexistente"}
        self._responder(status, corpo)

    def _gerar(self) -> tuple[int, dict]:
        try:
            corpo = self._corpo()
            if corpo is None:
                return 400, {"erro": "corpo deve ser um objeto JSON"}
            mensagens = _mensagens_de(corpo)
            max_tokens = _max_tokens_de(corpo, 512)
            id_tarefa = _id_de(corpo)
        except ValueError as e:
            return 400, {"erro": str(e)}
        try:
            resposta = self.servidor.backend.gerar(mensagens, max_tokens)
        except Exception as e:
            self.servidor._gravar(id_tarefa, None)
            return 500, {"erro": f"falha no backend: {e}"}
        self.servidor._gravar(id_tarefa, resposta)
        return 200, _corpo_de_resposta(resposta)

    def _gerar_bruto(self) -> tuple[int, dict]:
        try:
            corpo = self._corpo()
            if corpo is None:
                return 400, {"erro": "corpo deve ser um objeto JSON"}
            prompt = corpo.get("prompt")
            if not isinstance(prompt, str):
                return 400, {"erro": "campo 'prompt' (string) é obrigatório"}
            max_tokens = _max_tokens_de(corpo, 128)
            id_tarefa = _id_de(corpo)
        except ValueError as e:
            return 400, {"erro": str(e)}
        gerar_bruto = getattr(self.servidor.backend, "gerar_bruto", None)
        if gerar_bruto is None:
            return 501, {"erro": "o backend não implementa gerar_bruto"}
        try:
            resposta = gerar_bruto(prompt, max_tokens)
        except Exception as e:
            self.servidor._gravar(id_tarefa, None)
            return 500, {"erro": f"falha no backend: {e}"}
        self.servidor._gravar(id_tarefa, resposta)
        return 200, _corpo_de_resposta(resposta)

    def _corpo(self) -> dict | None:
        """Lê e decodifica o corpo JSON; ``None`` se não for um objeto válido."""
        try:
            tamanho = int(self.headers.get("Content-Length") or 0)
            bruto = self.rfile.read(tamanho)
            corpo = json.loads(bruto.decode("utf-8"))
        except (ValueError, UnicodeDecodeError, OSError):
            return None
        return corpo if isinstance(corpo, dict) else None

    def _responder(self, status: int, corpo: dict) -> None:
        bruto = json.dumps(corpo, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(bruto)))
        self.end_headers()
        self.wfile.write(bruto)


def _corpo_de_resposta(resposta: Resposta) -> dict:
    """O JSON devolvido pelas rotas de geração."""
    return {
        "texto": resposta.texto,
        "tokens_entrada": resposta.tokens_entrada,
        "tokens_saida": resposta.tokens_saida,
        "ms": resposta.ms,
        "modelo": resposta.modelo,
        "truncada": resposta.truncada,
    }


def _mensagens_de(corpo: dict) -> list[Mensagem]:
    """Valida ``mensagens`` e converte para o contrato do backend."""
    bruto = corpo.get("mensagens")
    if not isinstance(bruto, list):
        raise ValueError("campo 'mensagens' (lista de objetos) é obrigatório")
    mensagens: list[Mensagem] = []
    for i, item in enumerate(bruto):
        if not isinstance(item, dict):
            raise ValueError(f"mensagens[{i}] deve ser um objeto")
        papel = item.get("papel")
        conteudo = item.get("conteudo")
        if not isinstance(papel, str) or papel not in PAPEIS:
            raise ValueError(f"mensagens[{i}].papel deve ser um de {sorted(PAPEIS)}")
        if not isinstance(conteudo, str):
            raise ValueError(f"mensagens[{i}].conteudo deve ser string")
        mensagens.append(Mensagem(papel, conteudo))
    return mensagens


def _max_tokens_de(corpo: dict, padrao: int) -> int:
    valor = corpo.get("max_tokens", padrao)
    if isinstance(valor, bool) or not isinstance(valor, int):
        raise ValueError("campo 'max_tokens' deve ser inteiro")
    return valor


def _id_de(corpo: dict) -> str:
    valor = corpo.get("id", "sem-id")
    if not isinstance(valor, str):
        raise ValueError("campo 'id' deve ser string")
    return valor
