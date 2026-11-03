"""Testes das variantes de prompt do plano de melhoria (sem GPU, sem rede)."""

import pytest

from save.bracos.b2_fronteira_rag import b2
from save.bracos.variantes import FIM_MEIO, FIM_PREFIXO, FIM_SUFIXO, mensagens_variante, prompt_fim
from save.experimentos.passo_zero_versao import Tarefa


class _Eco:
    nome = "eco"

    def gerar(self, mensagens, max_tokens=512):  # noqa: ANN001
        self.mensagens = mensagens
        return None


def _tarefa() -> Tarefa:
    return Tarefa(
        id_tarefa="t1",
        biblioteca="torch",
        versao_alvo="2.0.0",
        enunciado="Complete a expressão ... <CURSOR>",
        observacao="torch.compile(model)\n\nCompila o modelo.",
        left_context="x = ",
        right_context="\ny = 2\n" + "z" * 3000,
        target="torch.compile(model)",
    )


def test_a0_e_identico_ao_prompt_de_b2() -> None:
    eco = _Eco()
    b2(_tarefa(), eco)
    assert mensagens_variante(_tarefa(), "A0") == list(eco.mensagens)


def test_a1_inclui_contexto_a_direita_limitado() -> None:
    texto = mensagens_variante(_tarefa(), "A1")[0].conteudo
    assert "y = 2" in texto
    assert "z" * 1400 in texto and "z" * 1600 not in texto
    assert "Documentação da versão-alvo (2.0.0)" in texto


def test_a2_e_igual_a_a0_na_forma_so_o_tamanho_da_documentacao_vem_da_tarefa() -> None:
    assert mensagens_variante(_tarefa(), "A2") == mensagens_variante(_tarefa(), "A0")


def test_historico_vira_pares_de_mensagens() -> None:
    m = mensagens_variante(_tarefa(), "A3", [("codigo", "falhou")])
    assert [x.papel for x in m] == ["usuario", "assistente", "usuario"]


def test_variante_invalida_e_a4_nao_sao_de_chat() -> None:
    for v in ("A9", "A4"):
        with pytest.raises(ValueError):
            mensagens_variante(_tarefa(), v)


def test_prompt_fim_tem_os_tres_marcadores_na_ordem_e_a_documentacao_como_comentario() -> None:
    p = prompt_fim(_tarefa())
    assert p.startswith(FIM_PREFIXO) and p.endswith(FIM_MEIO)
    assert p.index(FIM_PREFIXO) < p.index(FIM_SUFIXO) < p.index(FIM_MEIO)
    assert "# Documentação da versão-alvo (2.0.0):" in p and "x = " in p


def test_tokenizar_fim_mascara_o_prompt_e_termina_com_fim_de_texto() -> None:
    from save.especializacao.treinar import _tokenizar_fim

    class _Tok:
        def __call__(self, texto, add_special_tokens=False):  # noqa: ANN001, ANN204
            return {"input_ids": [ord(c) % 251 for c in texto]}

    r = _tokenizar_fim(_Tok(), _tarefa(), 12000)
    n_resposta = sum(1 for x in r["labels"] if x != -100)
    assert len(r["input_ids"]) == len(r["labels"])
    assert n_resposta == len("torch.compile(model)<|endoftext|>")
    assert r["labels"][: len(r["labels"]) - n_resposta] == [-100] * (len(r["labels"]) - n_resposta)


def test_subconjunto_estratificado_e_reprodutivel() -> None:
    from dataclasses import replace

    from save.especializacao.treinar import _subconjunto_estratificado

    tarefas = [
        replace(_tarefa(), id_tarefa=f"t{i}", versao_alvo="1.1.0" if i < 8 else "1.2.0")
        for i in range(12)
    ]
    a = _subconjunto_estratificado(tarefas, 0.5)
    b = _subconjunto_estratificado(tarefas, 0.5)
    assert [t.id_tarefa for t in a] == [t.id_tarefa for t in b]
    assert (
        sum(t.versao_alvo == "1.1.0" for t in a) == 4
        and sum(t.versao_alvo == "1.2.0" for t in a) == 2
    )


def test_main_do_treino_nao_sombreia_nomes_do_modulo() -> None:
    """Regressão (31/10): `import Path` dentro de `main` quebrava os ramos que não o executavam."""
    import ast
    import inspect

    import save.especializacao.treinar as treinar

    arvore = ast.parse(inspect.getsource(treinar))
    main = next(n for n in ast.walk(arvore) if isinstance(n, ast.FunctionDef) and n.name == "main")
    importados = {
        a.asname or a.name
        for n in ast.walk(main)
        if isinstance(n, ast.Import | ast.ImportFrom)
        for a in n.names
    }
    assert "Path" not in importados


def test_limite_direita_parametrizado_nao_muda_o_padrao():
    from save.bracos.variantes import prompt_fim, prompt_fim_com_documentos
    from save.experimentos.passo_zero_versao import Tarefa

    t = Tarefa(
        id_tarefa="x",
        biblioteca="torch",
        versao_alvo="2.0.0",
        enunciado="",
        observacao="doc",
        left_context="a = ",
        right_context="z" * 4000,
        target="f()",
    )
    assert prompt_fim(t) == prompt_fim(t, 1500)
    assert len(prompt_fim(t, 8000)) > len(prompt_fim(t)) + 2000
    assert prompt_fim_com_documentos(t, ["d"]) == prompt_fim_com_documentos(t, ["d"], 350, 1500)
    assert len(prompt_fim_com_documentos(t, ["d"], 350, 8000)) > len(
        prompt_fim_com_documentos(t, ["d"])
    )
