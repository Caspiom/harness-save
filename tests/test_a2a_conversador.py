"""Agente A2A e conversador (C6): protocolo, delegação, revisão, escalada e sobrecarga."""

import json
import urllib.request

import pytest

from save.backends.base import Resposta
from save.servidor.a2a import AgenteA2A, ClienteA2A
from save.servidor.conversador import Conversador, codigo_valido


class BackendEsp:
    nome = "esp"

    def __init__(self, texto: str, confianca: float | None = -0.01, falha: bool = False) -> None:
        self.texto, self.falha = texto, falha
        if confianca is not None:
            self.pontuar_resposta = lambda prompt, resposta: confianca

    def gerar_bruto(self, prompt: str, max_tokens: int = 128) -> Resposta:
        if self.falha:
            raise RuntimeError("falhou")
        self.ultimo_prompt = prompt
        return Resposta(self.texto, 5, 3, 0, "esp", False)

    def descarregar(self) -> None:
        pass


def agente(backend, versao="2.0.0", **kw):
    a = AgenteA2A(backend, nome="esp", descricao="d", versao=versao, **kw)
    a.iniciar()
    return a


def rpc(url: str, corpo: bytes) -> dict:
    req = urllib.request.Request(url, data=corpo, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.loads(r.read())


@pytest.fixture
def servido():
    criados = []

    def fazer(backend, **kw):
        a = agente(backend, **kw)
        criados.append(a)
        return a

    yield fazer
    for a in criados:
        a.parar()


def test_cartao(servido):
    a = servido(BackendEsp("x"))
    c = ClienteA2A(a.url).cartao()
    for chave in ("protocolVersion", "name", "url", "version", "capabilities", "skills"):
        assert chave in c
    assert c["version"] == "2.0.0" and c["capabilities"]["streaming"] is False
    assert c["skills"][0]["id"].startswith("completar-api-")


def test_message_send_devolve_texto_e_confianca(servido):
    a = servido(BackendEsp("torch.relu(x)", -0.02), preparar=lambda t, m: f"P:{t}")
    resp, env, rec = ClienteA2A(a.url).enviar("oi")
    r = resp["result"]
    assert resp["jsonrpc"] == "2.0" and r["role"] == "agent" and r["kind"] == "message"
    assert r["parts"][0]["text"] == "torch.relu(x)"
    assert r["metadata"]["confianca"] == -0.02 and r["metadata"]["ms_geracao"] == 0
    assert env > 0 and rec > 0


def test_sem_pontuar_nao_ha_confianca(servido):
    a = servido(BackendEsp("x", confianca=None))
    resp, _, _ = ClienteA2A(a.url).enviar("oi")
    assert "confianca" not in resp["result"]["metadata"]


def test_erros_jsonrpc(servido):
    a = servido(BackendEsp("x"))
    assert rpc(a.url, b"{nao e json")["error"]["code"] == -32700
    assert rpc(a.url, b'{"id":1,"method":"message/send"}')["error"]["code"] == -32600
    assert rpc(a.url, b'{"jsonrpc":"2.0","id":1,"method":"tasks/get"}')["error"]["code"] == -32601
    ruim = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "message/send", "params": {}}).encode()
    assert rpc(a.url, ruim)["error"]["code"] == -32602


def test_erro_do_especialista_vira_erro_interno(servido):
    a = servido(BackendEsp("x", falha=True))
    resp, _, _ = ClienteA2A(a.url).enviar("oi")
    assert resp["error"]["code"] == -32603


def test_codigo_valido():
    assert codigo_valido("torch.relu(x)")
    assert codigo_valido("```python\nx = f(1)\n```")
    assert not codigo_valido("torch.relu(")
    assert not codigo_valido("   ")


def conversador(servido, backend, limiar=-0.05, **kw):
    a = servido(backend, versao="2.0.0")
    chamadas = []

    def fronteira(texto, meta):
        chamadas.append(texto)
        return "fronteira(x)"

    c = Conversador({"2.0.0": ClienteA2A(a.url)}, fronteira, limiar=limiar, **kw)
    return c, chamadas


def test_atende_localmente_com_confianca_alta(servido):
    c, ch = conversador(servido, BackendEsp("torch.relu(x)", -0.01))
    r = c.atender("pedido", versao="2.0.0")
    assert (r.origem, r.motivo_escalada, r.texto) == ("local", None, "torch.relu(x)")
    assert ch == [] and r.bytes_enviados > 0 and r.bytes_recebidos > 0
    assert r.ms_orquestracao >= 0 and r.ms_total >= r.ms_especialista


def test_escala_por_confianca_baixa(servido):
    c, ch = conversador(servido, BackendEsp("torch.relu(x)", -0.9))
    r = c.atender("pedido", versao="2.0.0")
    assert (r.origem, r.motivo_escalada, r.texto) == ("fronteira", "confianca", "fronteira(x)")
    assert ch == ["pedido"]


def test_escala_por_revisao_reprovada(servido):
    c, _ = conversador(servido, BackendEsp("torch.relu(", -0.01))
    r = c.atender("pedido", versao="2.0.0")
    assert (r.origem, r.motivo_escalada) == ("fronteira", "revisao")


def test_escala_sem_confianca_disponivel(servido):
    c, _ = conversador(servido, BackendEsp("torch.relu(x)", confianca=None))
    assert c.atender("p", versao="2.0.0").motivo_escalada == "confianca"


def test_escala_quando_nao_ha_especialista_da_versao(servido):
    c, _ = conversador(servido, BackendEsp("x"))
    assert c.atender("p", versao="9.9").motivo_escalada == "sem_especialista"


def test_escala_em_erro_do_especialista(servido):
    c, _ = conversador(servido, BackendEsp("x", falha=True))
    assert c.atender("p", versao="2.0.0").motivo_escalada == "erro_a2a"


def test_escala_quando_agente_fora_do_ar(servido):
    c, _ = conversador(servido, BackendEsp("x"))
    c.especialistas["2.0.0"].url = "http://127.0.0.1:1/"
    assert c.atender("p", versao="2.0.0").motivo_escalada == "erro_a2a"
