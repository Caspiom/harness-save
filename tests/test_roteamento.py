"""Testes das regras dos roteadores (plano do roteador), com dados sintéticos."""

from save.roteamento.roteadores import (
    auroc,
    escolher_tau,
    normalizar,
    r1_voto,
    r2_confianca,
    r3_cascata,
    r4_cruzada,
)

M = ("7b", "3b", "1_5b", "0_5b")


def _dados(respostas: dict[str, str], autos: dict[str, float]):
    cand = {m: {"t": respostas[m]} for m in M}
    auto = {m: {"t": autos[m]} for m in M}
    return cand, auto


def test_normalizar_corta_no_fechamento_e_colapsa_espacos() -> None:
    assert (
        normalizar("torch.compile( model ,  mode='x')\n resto")
        == "torch.compile( model , mode='x')"
    )
    assert normalizar("x = 1\ny = 2") == "x = 1"
    assert normalizar("f(a,\n  b)\nmais") == "f(a, b)"
    assert normalizar("") == ""


def test_voto_escolhe_a_maioria_e_empate_vai_ao_de_maior_prioridade() -> None:
    cand, _ = _dados({"7b": "a", "3b": "b", "1_5b": "b", "0_5b": "c"}, dict.fromkeys(M, 0.0))
    assert r1_voto("t", cand) == "3b"  # "b" tem 2 votos; autor de maior prioridade entre eles
    cand, _ = _dados({"7b": "a", "3b": "b", "1_5b": "c", "0_5b": "d"}, dict.fromkeys(M, 0.0))
    assert r1_voto("t", cand) == "7b"  # empate total: maior prioridade


def test_confianca_escolhe_a_maior_autopontuacao() -> None:
    _, auto = _dados(dict.fromkeys(M, "x"), {"7b": -0.5, "3b": -0.1, "1_5b": -0.3, "0_5b": -2.0})
    assert r2_confianca("t", auto) == "3b"


def test_cascata_para_no_primeiro_que_passa_e_cai_no_7b() -> None:
    _, auto = _dados(dict.fromkeys(M, "x"), {"7b": -5.0, "3b": -0.4, "1_5b": -0.15, "0_5b": -2.0})
    assert r3_cascata("t", auto, -0.2) == ("1_5b", ["0_5b", "1_5b"])
    assert r3_cascata("t", auto, -0.01) == ("7b", ["0_5b", "1_5b", "3b", "7b"])


def test_reordenacao_cruzada_usa_a_media_das_pontuacoes() -> None:
    cand, _ = _dados({"7b": "a", "3b": "b", "1_5b": "b", "0_5b": "c"}, dict.fromkeys(M, 0.0))
    cruz = {mp: {"t": {"7b": -1.0, "3b": -0.2, "1_5b": -0.2, "0_5b": -3.0}} for mp in M}
    assert r4_cruzada("t", cand, cruz) == "3b"


def test_tau_do_dev_maximiza_acertos_e_empata_no_menor_custo() -> None:
    auto = {m: {"t": v} for m, v in {"7b": -1.0, "3b": -1.0, "1_5b": -0.1, "0_5b": -0.4}.items()}
    ok = {m: {"t": m == "1_5b"} for m in M}
    # só τ de -0,1 a -0,3 deixam o 0,5B (errado) falhar e o 1,5B (certo) passar; o menor vence
    assert escolher_tau(["t"], auto, ok) == -0.3
    ok = {m: {"t": True} for m in M}
    assert escolher_tau(["t"], auto, ok) == -1.0  # todos acertam: empate, menor τ


def test_auroc() -> None:
    assert auroc([3, 2, 1, 0], [True, True, False, False]) == 1.0
    assert auroc([0, 1, 2, 3], [True, True, False, False]) == 0.0
    assert auroc([1, 1], [True, False]) == 0.5
    assert auroc([1, 2], [True, True]) is None
