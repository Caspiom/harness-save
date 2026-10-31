"""Testes da fusão e da seleção do recuperador denso (sem GPU nem rede)."""

from save.recuperador.densa import consulta, rrf


def test_rrf_favorece_o_que_aparece_bem_nas_duas_listas() -> None:
    a = ["x", "y", "z", "w"]
    b = ["y", "x", "w", "z"]
    assert rrf([a, b], topo=2) == ["x", "y"] or rrf([a, b], topo=2) == ["y", "x"]
    assert rrf([["a", "b"], ["c", "a"]], topo=1) == ["a"]


def test_consulta_usa_esquerda_800_e_direita_400() -> None:
    q = consulta("E" * 1000, "D" * 1000)
    assert q.startswith("E" * 800) and q.endswith("D" * 400)
