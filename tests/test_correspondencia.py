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
