"""Pool de especialistas (C2): residência, remoção, tempos medidos e concorrência."""

import threading

import pytest

from save.servidor.pool import LRU, Especialista, Pool, medir_trocas


class Relogio:
    """Relógio injetado: avança só quando um backend 'gasta' tempo."""

    def __init__(self) -> None:
        self.t = 0.0

    def __call__(self) -> float:
        self.t += 0.001  # cada leitura avança 1 ms: ``ultimo_uso`` fica estritamente crescente
        return self.t


class BackendTeste:
    def __init__(self, relogio: Relogio, ms_carga: float, ms_descarga: float, log: list) -> None:
        self.nome = "teste"
        self._r, self._c, self._d, self._log = relogio, ms_carga, ms_descarga, log

    def carregar(self) -> None:
        self._r.t += self._c / 1000
        self._log.append(("carregar", id(self)))

    def descarregar(self) -> None:
        self._r.t += self._d / 1000
        self._log.append(("descarregar", id(self)))


def montar(tamanhos: dict[str, float], orcamento: float, **kw):
    r = Relogio()
    log: list = []
    esps = [
        Especialista(n, g, lambda g=g: BackendTeste(r, 100.0 * g, 10.0, log))
        for n, g in tamanhos.items()
    ]
    return Pool(esps, orcamento_gb=orcamento, relogio=r, **kw), r, log


def test_hit_e_miss():
    pool, _, log = montar({"a": 1, "b": 1}, 4)
    ba = pool.obter("a")
    assert pool.obter("a") is ba
    pool.obter("b")
    e = pool.estatisticas()
    assert (e["hits"], e["misses"], e["remocoes"]) == (1, 2, 0)
    assert pool.residentes == ["a", "b"]
    assert [x[0] for x in log] == ["carregar", "carregar"]


def test_lru_remove_o_menos_usado():
    pool, _, _ = montar({"a": 2, "b": 2, "c": 2}, 4)
    pool.obter("a")
    pool.obter("b")
    pool.obter("a")  # b passa a ser o menos recente
    pool.obter("c")
    assert pool.residentes == ["a", "c"]
    assert pool.estatisticas()["remocoes"] == 1


def test_remove_mais_de_um_residente():
    pool, _, _ = montar({"a": 1, "b": 1, "c": 1, "grande": 3}, 4)
    for n in ("a", "b", "c"):
        pool.obter(n)
    pool.obter("grande")
    assert pool.residentes == ["c", "grande"] or pool.residentes == ["grande"]
    assert pool.memoria_usada_gb <= 4
    assert pool.estatisticas()["remocoes"] >= 2


def test_nao_cabe_nem_vazio_nao_remove_ninguem():
    pool, _, _ = montar({"a": 1, "enorme": 9}, 4)
    pool.obter("a")
    with pytest.raises(ValueError):
        pool.obter("enorme")
    assert pool.residentes == ["a"]


def test_nome_desconhecido():
    pool, _, _ = montar({"a": 1}, 4)
    with pytest.raises(KeyError):
        pool.obter("x")


def test_descarregar_idempotente_e_chama_backend():
    pool, _, log = montar({"a": 1}, 4)
    pool.obter("a")
    pool.descarregar("a")
    pool.descarregar("a")
    pool.descarregar("inexistente")
    assert [x[0] for x in log].count("descarregar") == 1
    assert pool.residentes == []


def test_descarregar_todos():
    pool, _, log = montar({"a": 1, "b": 1}, 4)
    pool.obter("a")
    pool.obter("b")
    pool.descarregar_todos()
    assert pool.residentes == [] and pool.memoria_usada_gb == 0
    assert [x[0] for x in log].count("descarregar") == 2


def test_tempos_medidos():
    pool, _, _ = montar({"a": 2}, 4)
    pool.obter("a")
    pool.descarregar("a")
    e = pool.estatisticas()
    assert 200 <= e["ms_carga_total"] < 210  # 100 ms/GB x 2 GB, mais as leituras do relógio
    assert 10 <= e["ms_descarga_total"] < 15


def test_eventos_registrados():
    eventos: list[dict] = []
    pool, _, _ = montar({"a": 2, "b": 2, "c": 2}, 4, registrar=eventos.append)
    pool.obter("a")
    pool.obter("a")
    pool.obter("b")
    pool.obter("c")  # remove a
    pool.descarregar("b")
    tipos = [(e["evento"], e["especialista"], e["motivo"]) for e in eventos]
    assert tipos == [
        ("carga", "a", None),
        ("hit", "a", None),
        ("carga", "b", None),
        ("descarga", "a", "remocao"),
        ("carga", "c", None),
        ("descarga", "b", "manual"),
    ]
    for e in eventos:
        campos = {"evento", "especialista", "ms", "motivo", "residentes", "memoria_gb", "ts"}
        assert set(e) == campos
    assert eventos[1]["ms"] == 0.0
    assert eventos[3]["residentes"] == ["b"]
    assert eventos[3]["memoria_gb"] == 2


def test_medir_trocas():
    pool, _, _ = montar({"a": 2, "b": 2, "c": 2}, 4)
    r = medir_trocas(pool, ["a", "a", "b", "c"])
    assert [x["hit"] for x in r] == [False, True, False, False]
    assert r[1]["ms"] < r[0]["ms"]
    assert r[3]["ms"] > r[2]["ms"]  # c remove um residente além de carregar


def test_politica_pluggavel():
    class MaisRecente:
        def escolher_vitima(self, residentes, necessario_gb):
            return max(residentes, key=lambda n: residentes[n].ultimo_uso)

    pool, _, _ = montar({"a": 2, "b": 2, "c": 2}, 4, politica=MaisRecente())
    pool.obter("a")
    pool.obter("b")
    pool.obter("c")
    assert pool.residentes == ["a", "c"]
    assert isinstance(LRU(), LRU)


def test_threads_nao_estouram_orcamento_nem_duplicam_carga():
    contagem = {"cargas": 0}

    class Rapido:
        nome = "r"

        def carregar(self) -> None:
            contagem["cargas"] += 1

        def descarregar(self) -> None:
            pass

    esps = [Especialista(n, 1.0, Rapido) for n in "abcd"]
    pool = Pool(esps, orcamento_gb=2.0)
    erros: list[Exception] = []

    def trabalho(nome: str) -> None:
        try:
            for _ in range(50):
                pool.obter(nome)
                assert pool.memoria_usada_gb <= 2.0
        except Exception as e:  # noqa: BLE001
            erros.append(e)

    ts = [threading.Thread(target=trabalho, args=(n,)) for n in "abcd"]
    [t.start() for t in ts]
    [t.join() for t in ts]
    assert not erros
    e = pool.estatisticas()
    assert e["misses"] == contagem["cargas"]
    assert e["hits"] + e["misses"] == 200
