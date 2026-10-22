"""Testes do verificador por correspondência estrutural (passo A7).

Os pares abaixo são extraídos de fato do LibEvolutionEval
(torch_hard_introduced_or_deprecated) — não são sintéticos. O critério de
aprovação é a correspondência estrutural via AST (docs/03-convencoes.md,
"Dois métodos de verificação"); ``f1_api`` é métrica de apoio e não decide
aprovação.
"""

from save.verificadores.correspondencia import pontuar_f1_api, verificar_correspondencia

ALVO_1 = "torch.linalg.eig(psd_s)"
ALVO_2 = "torch.linalg.lstsq(a_matrix, b_matrix, driver='gels')"
ALVO_3 = 'nn.utils.weight_norm(self.conv, name="weight", dim=2)'
ALVO_4 = "torch.is_grad_enabled()"


def test_identico_aprova_com_f1_perfeita():
    resultado = verificar_correspondencia(ALVO_1, ALVO_1)
    assert resultado.aprovado
    assert resultado.motivo is None
    assert pontuar_f1_api(ALVO_1, ALVO_1) == 1.0


def test_espacamento_diferente_aprova():
    # O AST ignora espaço: mesma chamada, mesmos argumentos, mesma ordem.
    resultado = verificar_correspondencia("torch.linalg.eig( psd_s )", ALVO_1)
    assert resultado.aprovado
    assert pontuar_f1_api("torch.linalg.eig( psd_s )", ALVO_1) == 1.0


def test_api_antiga_reprova_com_f1_parcial():
    # Nome de função diferente: reprova no AST exato, mas o argumento bate,
    # então o F1 fica entre 0 e 1.
    gerado = "torch.eig(psd_s)"
    resultado = verificar_correspondencia(gerado, ALVO_1)
    assert not resultado.aprovado
    assert resultado.motivo == "correspondencia_falhou"
    assert 0.0 < pontuar_f1_api(gerado, ALVO_1) < 1.0


def test_argumento_errado_reprova_com_f1_parcial():
    # Nome bate, argumento não: reprova, F1 parcial.
    gerado = "torch.linalg.eig(outro_tensor)"
    resultado = verificar_correspondencia(gerado, ALVO_1)
    assert not resultado.aprovado
    assert resultado.motivo == "correspondencia_falhou"
    assert 0.0 < pontuar_f1_api(gerado, ALVO_1) < 1.0


def test_cercas_de_markdown_ao_redor_da_expressao_aprovam():
    # O modelo devolveu a cerca junto: a primeira expressão parseável é
    # extraída e aprovada como o caso idêntico.
    gerado = "```python\ntorch.linalg.eig(psd_s)\n```"
    resultado = verificar_correspondencia(gerado, ALVO_1)
    assert resultado.aprovado
    assert pontuar_f1_api(gerado, ALVO_1) == 1.0


def test_kwarg_faltando_reprova_com_f1_parcial():
    # Faltou o kwarg driver: reprova no AST exato. O alvo tem 4 componentes
    # (nome + 2 posicionais + kwarg), o gerado tem 3 (nome + 2 posicionais);
    # 3 batem, então o F1 é parcial (entre 0 e 1).
    gerado = "torch.linalg.lstsq(a_matrix, b_matrix)"
    resultado = verificar_correspondencia(gerado, ALVO_2)
    assert not resultado.aprovado
    assert resultado.motivo == "correspondencia_falhou"
    assert 0.0 < pontuar_f1_api(gerado, ALVO_2) < 1.0


def test_identico_com_kwarg_aprova_com_f1_perfeita():
    resultado = verificar_correspondencia(ALVO_2, ALVO_2)
    assert resultado.aprovado
    assert pontuar_f1_api(ALVO_2, ALVO_2) == 1.0


def test_aspas_diferentes_aprovam():
    # O AST normaliza o tipo de aspas: 'weight' == "weight".
    gerado = "nn.utils.weight_norm(self.conv, name='weight', dim=2)"
    resultado = verificar_correspondencia(gerado, ALVO_3)
    assert resultado.aprovado
    assert pontuar_f1_api(gerado, ALVO_3) == 1.0


def test_gerado_vazio_reprova_com_sem_codigo():
    resultado = verificar_correspondencia("", ALVO_4)
    assert not resultado.aprovado
    assert resultado.motivo == "sem_codigo"


def test_texto_solto_reprova_com_sem_codigo():
    resultado = verificar_correspondencia("Nao sei completar isso.", ALVO_4)
    assert not resultado.aprovado
    assert resultado.motivo == "sem_codigo"


def test_f1_zero_quando_gerado_nao_e_parseavel():
    assert pontuar_f1_api("", ALVO_4) == 0.0
    assert pontuar_f1_api("Nao sei completar isso.", ALVO_4) == 0.0


def test_comparacao_ignora_espaco_e_aspas_mas_nao_nome_nem_argumento():
    # Ignora cosmético:
    assert verificar_correspondencia("torch.linalg.eig( psd_s )", ALVO_1).aprovado
    assert verificar_correspondencia(
        "nn.utils.weight_norm(self.conv, name='weight', dim=2)", ALVO_3
    ).aprovado
    # Não ignora nome de função nem argumento:
    assert not verificar_correspondencia("torch.eig(psd_s)", ALVO_1).aprovado
    assert not verificar_correspondencia("torch.linalg.eig(outro_tensor)", ALVO_1).aprovado


def test_detalhe_da_reprovacao_e_legivel():
    resultado = verificar_correspondencia("torch.eig(psd_s)", ALVO_1)
    assert not resultado.aprovado
    assert "torch.eig(psd_s)" in resultado.detalhe
    assert "torch.linalg.eig(psd_s)" in resultado.detalhe
    assert len(resultado.detalhe) <= 300


def test_gerado_com_linhas_ao_redor_da_expressao_aprova():
    # Texto com a expressão no meio (primeira statement parseável): aprova.
    gerado = "import torch\ntorch.linalg.eig(psd_s)"
    assert verificar_correspondencia(gerado, ALVO_1).aprovado


def test_entrada_adversarial_nao_crasha():
    # ``gerado`` é não confiável: byte nulo (ValueError em ast.parse) e
    # aninhamento profundo (RecursionError) devem virar sem_codigo / 0.0,
    # nunca uma exceção propagada.
    assert verificar_correspondencia("torch.linalg.eig(\x00)", ALVO_1).motivo == "sem_codigo"
    assert pontuar_f1_api("torch.linalg.eig(\x00)", ALVO_1) == 0.0
    aninhado = "(" * 5000 + ")" * 5000
    assert verificar_correspondencia(aninhado, ALVO_1).motivo == "sem_codigo"
    assert pontuar_f1_api(aninhado, ALVO_1) == 0.0


# --- A chamada-alvo embrulhada em saída realista de modelo de chat ---------
# Regressão para o defeito corrigido em 30/09/2026 (docs/DECISIONS.md): o
# verificador exigia que a chamada-alvo fosse a expressão nua e a PRIMEIRA
# parseável do texto, reprovando ``x = <alvo>``, blocos com atribuição e
# respostas com prosa — formatos que modelos de chat (B1/B2) produzem o tempo
# todo. Agora a chamada-alvo é procurada EM QUALQUER POSIÇÃO. Cada caso abaixo
# usa exatamente a API certa e DEVE aprovar.


def test_alvo_do_lado_direito_de_atribuicao_aprova():
    assert verificar_correspondencia(f"x = {ALVO_1}", ALVO_1).aprovado
    assert pontuar_f1_api(f"x = {ALVO_1}", ALVO_1) == 1.0


def test_alvo_com_codigo_extra_depois_aprova():
    assert verificar_correspondencia(f"{ALVO_1}\nprint(x)", ALVO_1).aprovado


def test_alvo_precedido_de_prosa_aprova():
    # O modelo respondeu com uma frase antes do código (sem cercas).
    assert verificar_correspondencia(f"Claro! Use:\n{ALVO_1}", ALVO_1).aprovado


def test_alvo_em_atribuicao_dentro_de_bloco_markdown_aprova():
    gerado = f"```python\nx = {ALVO_1}  # comentário\n```"
    assert verificar_correspondencia(gerado, ALVO_1).aprovado


def test_alvo_precedido_de_identificador_solto_aprova():
    # "resultado" sozinho é uma expressão parseável que vinha antes do alvo;
    # o verificador antigo travava nela. Agora varre todas as expressões.
    assert verificar_correspondencia(f"resultado\n{ALVO_1}", ALVO_1).aprovado


def test_alvo_como_subexpressao_aninhada_aprova():
    # A chamada-alvo exata aparece como argumento de outra chamada.
    assert verificar_correspondencia(f"y = outer({ALVO_1})", ALVO_1).aprovado


def test_alvo_com_kwarg_embrulhado_aprova():
    gerado = f"resultado = {ALVO_2}"
    assert verificar_correspondencia(gerado, ALVO_2).aprovado
    assert pontuar_f1_api(gerado, ALVO_2) == 1.0


def test_ordem_de_argumentos_ainda_reprova_mesmo_embrulhado():
    # A folga é só de POSIÇÃO no texto — não de estrutura. Ordem trocada de
    # argumentos continua sendo chamada diferente, mesmo dentro de atribuição.
    assert not verificar_correspondencia(
        "x = torch.linalg.lstsq(b_matrix, a_matrix, driver='gels')", ALVO_2
    ).aprovado


def test_api_antiga_embrulhada_ainda_reprova():
    # Embrulhar a API ERRADA em atribuição não deve fazê-la passar.
    assert not verificar_correspondencia("x = torch.eig(psd_s)", ALVO_1).aprovado


def test_referencia_a_funcao_sem_chamar_reprova():
    # ``torch.linalg.eig`` (sem parênteses) não é a chamada ``eig(psd_s)``.
    assert not verificar_correspondencia("f = torch.linalg.eig", ALVO_1).aprovado


def test_alvo_ausente_do_codigo_reprova():
    # Código parseável e real, mas sem a chamada-alvo em lugar nenhum.
    assert not verificar_correspondencia("self.dequant = DeQuantStub()", "QuantStub()").aprovado


def test_f1_pega_a_melhor_chamada_entre_varias():
    # Com várias chamadas no texto, o F1 reflete a mais parecida com o alvo,
    # não a primeira nem a última.
    gerado = "a = foo(1)\nb = torch.linalg.eig(psd_s)\nc = bar()"
    assert pontuar_f1_api(gerado, ALVO_1) == 1.0


# --- Completação em contexto indentado (respostas REAIS de claude-sonnet-5, 21/10/2026) ---
# O modelo responde como uma completação: 1ª linha na posição do cursor, linhas
# seguintes indentadas no nível do bloco. O texto inteiro não parseia
# ("unexpected indent"), e a recuperação antiga só descartava linhas do começo,
# perdendo justamente a 1ª linha (que tem o alvo): falso negativo do verificador.

RESPOSTA_REAL_25 = (
    "torch._foreach_zero_(neg_pre_grads)\n"
    "    torch._foreach_add_(neg_pre_grads, grads, alpha=-1.0)"
)
ALVO_25 = "torch._foreach_zero_(neg_pre_grads)"

RESPOSTA_REAL_20_B2 = (
    "dynamo.reset()\n"
    "        static_inputs_pool.clear()\n"
    "        gc.collect()\n"
    "        torch.cuda.empty_cache()\n"
    "        yield\n"
    "    finally:\n"
    "        dynamo.config.cache_size_limit = cache_limit\n"
    "        dynamo.reset()\n"
    "        static_inputs_pool.clear()\n"
    "        gc.collect"
)
RESPOSTA_REAL_20_B1 = (
    "yield\n"
    "    finally:\n"
    "        dynamo.reset()\n"
    "        static_inputs_pool.clear()\n"
    "        gc.collect()\n"
    "        torch.cuda.empty_cache()\n"
    "        dynamo.config.cache_size_limit = cache_limit"
)
ALVO_20 = "dynamo.reset()"


def test_alvo_na_primeira_linha_com_continuacao_indentada_aprova():
    resultado = verificar_correspondencia(RESPOSTA_REAL_25, ALVO_25)
    assert resultado.aprovado, resultado.detalhe
    assert pontuar_f1_api(RESPOSTA_REAL_25, ALVO_25) == 1.0


def test_alvo_na_primeira_linha_com_resto_nao_parseavel_aprova():
    resultado = verificar_correspondencia(RESPOSTA_REAL_20_B2, ALVO_20)
    assert resultado.aprovado, resultado.detalhe


def test_alvo_dentro_de_bloco_incompleto_aprova_por_linha_isolada():
    # ``yield`` + ``finally:`` sem ``try``: nada disso parseia, mas a chamada
    # literal está numa linha própria.
    resultado = verificar_correspondencia(RESPOSTA_REAL_20_B1, ALVO_20)
    assert resultado.aprovado, resultado.detalhe


def test_continuacao_indentada_com_argumento_errado_ainda_reprova():
    gerado = "torch.linalg.eig(outro)\n    x = 1"
    resultado = verificar_correspondencia(gerado, ALVO_1)
    assert not resultado.aprovado
    assert resultado.motivo == "correspondencia_falhou"


def test_bloco_incompleto_sem_o_alvo_ainda_reprova():
    gerado = "yield\n    finally:\n        outra_coisa()\n        gc.collect()"
    resultado = verificar_correspondencia(gerado, ALVO_20)
    assert not resultado.aprovado


def test_linhas_nao_parseaveis_sem_nenhuma_expressao_valida_dao_sem_codigo():
    resultado = verificar_correspondencia("    finally:\n    else:\n    )(", ALVO_20)
    assert not resultado.aprovado
    assert resultado.motivo == "sem_codigo"
