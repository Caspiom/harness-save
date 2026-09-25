# 7. Rascunho das dez tarefas de A3 (pandas 1.x → 2.x)

Rascunho produzido para acelerar o passo A3. **Não está pronto para uso** até que alguém rode o
teste de verdade contra as duas versões instaladas (`pip install "pandas<2"` e
`pip install "pandas>=2"`, conforme a Seção 4.4 do manual de dados) e confirme que cada teste
realmente distingue certo de errado — a Seção 4.4 já previa esse passo, ele não some por eu ter
rascunhado o conteúdo.

Três tarefas (05, 08, 10, marcadas abaixo) têm confiança factual mais baixa quanto à versão exata
de remoção — verificar contra o changelog oficial do pandas antes de aceitar.

Todas usam `versao_alvo: "2.2.3"`: o cenário testado é sempre "a organização já migrou para
pandas 2.x, o especialista não pode gerar sintaxe de 1.x removida".

```json
[
  {
    "id_tarefa": "pandas-01",
    "biblioteca": "pandas",
    "versao_alvo": "2.2.3",
    "enunciado": "Concatene uma nova linha ao final de um DataFrame existente chamado df.",
    "teste": "codigo_com_pd_concat_deve_passar; codigo_com_df_append_deve_falhar_AttributeError",
    "observacao": "DataFrame.append() foi removido em pandas 2.0 (depreciado desde 1.4). Correto em 2.x: pd.concat([df, nova_linha], ignore_index=True)."
  },
  {
    "id_tarefa": "pandas-02",
    "biblioteca": "pandas",
    "versao_alvo": "2.2.3",
    "enunciado": "Concatene um novo valor ao final de uma Series existente chamada s.",
    "teste": "codigo_com_pd_concat_deve_passar; codigo_com_series_append_deve_falhar_AttributeError",
    "observacao": "Series.append() foi removido em pandas 2.0, mesma remoção de DataFrame.append() mas em classe diferente (assinatura de argumento também difere). Correto em 2.x: pd.concat([s, pd.Series([novo_valor])])."
  },
  {
    "id_tarefa": "pandas-03",
    "biblioteca": "pandas",
    "versao_alvo": "2.2.3",
    "enunciado": "Itere sobre os pares (nome da coluna, Series da coluna) de um DataFrame df.",
    "teste": "codigo_com_items_deve_passar; codigo_com_iteritems_deve_falhar_AttributeError",
    "observacao": "DataFrame.iteritems() foi removido em pandas 2.0 (depreciado desde 1.5). Correto em 2.x: for nome, coluna in df.items()."
  },
  {
    "id_tarefa": "pandas-04",
    "biblioteca": "pandas",
    "versao_alvo": "2.2.3",
    "enunciado": "Itere sobre os pares (índice, valor) de uma Series s.",
    "teste": "codigo_com_items_deve_passar; codigo_com_iteritems_deve_falhar_AttributeError",
    "observacao": "Series.iteritems() foi removido em pandas 2.0, mesma remoção do DataFrame.iteritems() mas em classe diferente. Correto em 2.x: for idx, val in s.items()."
  },
  {
    "id_tarefa": "pandas-05",
    "biblioteca": "pandas",
    "versao_alvo": "2.2.3",
    "enunciado": "Crie um Index inteiro explícito a partir de uma lista de inteiros.",
    "teste": "codigo_com_pd_Index_dtype_deve_passar; codigo_com_Int64Index_deve_falhar_AttributeError",
    "observacao": "[VERIFICAR VERSAO EXATA] pd.Int64Index e pd.UInt64Index foram removidos em pandas 2.0 (depreciados desde 1.4). Correto em 2.x: pd.Index([1, 2, 3], dtype='int64')."
  },
  {
    "id_tarefa": "pandas-06",
    "biblioteca": "pandas",
    "versao_alvo": "2.2.3",
    "enunciado": "Crie um Index de ponto flutuante explícito a partir de uma lista de floats.",
    "teste": "codigo_com_pd_Index_dtype_deve_passar; codigo_com_Float64Index_deve_falhar_AttributeError",
    "observacao": "pd.Float64Index removido junto com a familia Int64Index/UInt64Index em pandas 2.0. Correto em 2.x: pd.Index([1.0, 2.0], dtype='float64')."
  },
  {
    "id_tarefa": "pandas-07",
    "biblioteca": "pandas",
    "versao_alvo": "2.2.3",
    "enunciado": "Calcule o desvio absoluto medio (mean absolute deviation) de uma Series s.",
    "teste": "codigo_com_calculo_manual_deve_passar; codigo_com_series_mad_deve_falhar_AttributeError",
    "observacao": "Series.mad() e DataFrame.mad() foram removidos em pandas 2.0 (depreciados desde 1.5), sem substituto direto de metodo unico. Correto em 2.x: (s - s.mean()).abs().mean()."
  },
  {
    "id_tarefa": "pandas-08",
    "biblioteca": "pandas",
    "versao_alvo": "2.2.3",
    "enunciado": "Configure o pandas para tratar valores infinitos como NaN nas operacoes.",
    "teste": "codigo_sem_use_inf_as_na_deve_passar; codigo_com_set_option_use_inf_as_na_deve_falhar_OptionError",
    "observacao": "[VERIFICAR NOME EXATO DA OPCAO E VERSAO] a opcao global use_inf_as_na foi removida em pandas 2.0 (depreciada desde 1.5). Nao ha substituto direto de opcao global; o tratamento passa a ser explicito por operacao (ex.: replace([np.inf, -np.inf], np.nan))."
  },
  {
    "id_tarefa": "pandas-09",
    "biblioteca": "pandas",
    "versao_alvo": "2.2.3",
    "enunciado": "Busque, para cada linha de um DataFrame df, o valor de uma coluna cujo nome esta especificado por linha em uma lista de rotulos.",
    "teste": "codigo_com_alternativa_vetorizada_deve_passar; codigo_com_dataframe_lookup_deve_falhar_AttributeError",
    "observacao": "DataFrame.lookup() foi removido em pandas 2.0 (depreciado desde 1.2). Alternativa vetorizada: df.melt() + filtragem, ou indexacao com numpy."
  },
  {
    "id_tarefa": "pandas-10",
    "biblioteca": "pandas",
    "versao_alvo": "2.2.3",
    "enunciado": "Exporte um DataFrame df para CSV especificando o caractere de fim de linha como '\\n'.",
    "teste": "codigo_com_lineterminator_deve_passar; codigo_com_line_terminator_deve_falhar_TypeError",
    "observacao": "[VERIFICAR VERSAO EXATA] o parametro line_terminator de to_csv() foi renomeado para lineterminator. Correto em 2.x: df.to_csv(caminho, lineterminator='\\n')."
  }
]
```

## Pendências antes de considerar A3 concluído

1. Rodar cada teste contra `pandas<2` e `pandas>=2` instalados separadamente (Seção 4.4 do manual) — confirmar 10/10 no gabarito certo e 0/10 no errado.
2. Verificar contra o changelog oficial do pandas as três tarefas marcadas `[VERIFICAR]` (05, 08, 10) — confiança factual mais baixa nesta revisão quanto à versão exata de remoção/renomeação.
3. Formalizar o formato final quando `save/tarefas/base.py` for escrito (passo A4) — o schema acima é o do manual de dados, pode mudar.
