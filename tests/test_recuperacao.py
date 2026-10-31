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
