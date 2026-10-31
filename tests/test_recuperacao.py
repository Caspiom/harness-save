"""Testes da recuperação BM25 (Parte C)."""

from save.roteamento.recuperacao import BM25, tokenizar


def test_tokenizar() -> None:
    assert tokenizar("torch.nn.Conv2d(3, x_1)") == ["torch", "nn", "conv", "2", "d", "3", "x", "1"]


def test_bm25_ranqueia_pelo_termo_raro() -> None:
    docs = {
        "torch.add": "add tensors elementwise sum",
        "torch.quantize": "quantize per tensor scale zero point dtype",
        "torch.mul": "multiply tensors elementwise",
    }
    bm = BM25(docs)
    assert bm.melhores("x = quantize per tensor scale", 1) == ["torch.quantize"]
    assert set(bm.melhores("elementwise", 3)) == {"torch.add", "torch.mul"}  # só os que têm o termo
    assert bm.melhores("nada em comum zzz", 3) == []


def test_consulta_da_configuracao_combina_esquerda_e_direita() -> None:
    from save.roteamento.recuperacao import CONFIGURACOES, consulta_da_configuracao

    assert consulta_da_configuracao("E" * 1000, "D" * 1000, CONFIGURACOES["a"]) == "E" * 800
    q = consulta_da_configuracao("E" * 1000, "D" * 1000, CONFIGURACOES["b"])
    assert q.startswith("E" * 800) and q.endswith("D" * 400)
    assert CONFIGURACOES["d"]["k"] == 5
