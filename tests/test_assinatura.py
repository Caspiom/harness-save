"""Testes do filtro por assinatura (plano de fixação e filtro)."""

from save.roteamento.assinatura import escolher, ler_assinatura, valida

SIG = "torch.compile(model=None, *, fullgraph=False, backend='inductor', mode=None)\n\nCompila."


def test_ler_assinatura() -> None:
    a = ler_assinatura(SIG)
    assert a is not None
    assert a.nome == "compile"
    assert a.posicionais == ["model"]
    assert a.nomeados == {"model", "fullgraph", "backend", "mode"}
    assert not a.aceita_args and not a.aceita_kwargs


def test_classe_com_prefixo_e_kwargs() -> None:
    a = ler_assinatura("classtorch.nn.Foo(a, b=2, *args, **kwargs)\n\ntexto")
    assert a is not None and a.nome == "Foo" and a.aceita_args and a.aceita_kwargs


def test_assinatura_truncada_nao_se_aplica() -> None:
    assert ler_assinatura("torch.foo(a, b=(1, 2") is None
    assert valida("torch.foo(a)", "torch.foo(a, b=(1, 2") is None


def test_valida_nome_nomeados_e_posicionais() -> None:
    assert valida("torch.compile(model)", SIG) is True
    assert valida("torch.compile(model, backend='x')", SIG) is True
    assert valida("torch.compile(model=m, mode='r')", SIG) is True
    assert valida("torch.compile(model, dynamic=True)", SIG) is False  # argumento inexistente
    assert valida("torch.compile(m, n)", SIG) is False  # posicionais demais
    assert valida("torch.jit.trace(m)", SIG) is False  # outro nome de API


def test_resposta_nao_chamada_nao_se_aplica() -> None:
    assert valida("x + 1", SIG) is None
    assert valida("torch.compile(", SIG) is None


def test_escolher_entre_validas_pela_maior_pontuacao_ou_cai_na_gulosa() -> None:
    amostras = [
        ("torch.compile(model, dynamic=True)", -0.1),  # inválida, maior pontuação
        ("torch.compile(model)", -0.5),
        ("torch.compile(model, mode='r')", -0.3),
    ]
    assert escolher("torch.compile(m, n)", amostras, SIG) == "torch.compile(model, mode='r')"
    assert escolher("g", [("torch.compile(m, n)", -0.1)], SIG) == "g"
