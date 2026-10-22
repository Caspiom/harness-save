# 3. Convenções

## Estrutura de pastas

```
harness-save/
  pyproject.toml
  README.md
  docs/
  save/
    backends/        base.py · transformers_.py · api.py · llamacpp.py · vllm_.py
    tarefas/         base.py · carregador.py · libevolution.py
    verificadores/   base.py · python_exec.py
    telemetria/      jsonl.py
    bracos/          b1_fronteira.py · b2_fronteira_rag.py · e_local.py
    experimentos/    passo_zero_versao.py
  configs/           um YAML ou JSON por execução
  manifestos/        um JSON por especialista
  dados/
    tarefas/         conjuntos baixados        (ignorado pelo git)
    saida/           JSONL das execuções       (ignorado pelo git)
  notebooks/         analise.ipynb
  tests/
```

`manifestos/` existe desde o primeiro commit, mesmo vazio.

## O que **não** entra no repositório

Pesos de modelo · adaptadores LoRA · conjuntos de tarefas baixados · saídas de execução · ambientes virtuais · caches do Hugging Face.

Entram: código, documentação, configurações de execução e **manifestos**.

## Esquema da telemetria

Um arquivo JSONL por execução, em `dados/saida/`, nomeado `AAAA-MM-DD_<experimento>_<n>.jsonl`. Uma linha por **tentativa**, não por tarefa.

| Campo | Tipo | Observação |
|---|---|---|
| `ts` | string | ISO 8601 com fuso |
| `execucao` | string | Identificador da execução; igual em todas as linhas do arquivo |
| `experimento` | string | `passo_zero_versao`, `passo_zero_dominio`, … |
| `id_tarefa` | string | Identificador estável dentro do conjunto |
| `braco` | string | `b1`, `b2`, `e` |
| `modelo` | string | Nome e revisão. Ex.: `Qwen3-8B@a1b2c3d` |
| `adaptador` | string \| null | Identificador do manifesto, quando houver |
| `biblioteca` | string | Ex.: `torch` |
| `versao_alvo` | string | Versão exata. Ex.: `2.2.3` |
| `tentativa` | int | Começa em 1 |
| `tokens_entrada` | int | |
| `tokens_saida` | int | |
| `ms` | int | Tempo de parede da geração |
| `ok` | bool | O verificador aprovou |
| `truncada` | bool | A geração bateu no limite de tokens. Truncamento é artefato de avaliação conhecido: parte do que parece incapacidade do modelo é resposta cortada |
| `motivo_falha` | string \| null | `erro_execucao`, `teste_falhou`, `timeout`, `sem_codigo`, `api_erro`, `correspondencia_falhou` |
| `temperatura` | float \| null | Temperatura efetivamente usada pelo backend. `null` quando o backend não a controla (o `claude-sonnet-5` rejeita `temperature`, `top_p` e `seed`; verificado em 21/10/2026) |
| `semente` | int \| null | |
| `texto_gerado` | string \| null | Texto bruto devolvido pelo backend, antes da extração do código, para auditar falhas (o verificador só diz reprovado). Execuções anteriores a 21/10/2026 não têm o campo |
| `f1_api` | float \| null | Pontuação de correspondência de API (F1), só para tarefas de completação verificadas por correspondência (A7 em diante). `null` para tarefas de execução (A3-A6). Não decide `ok` — é métrica de apoio, registrada para comparação com os números do próprio paper do LibEvolutionEval |

### Regras

- **Sempre gravar**, inclusive em falha. Linha ausente é dado perdido.
- **Nunca sobrescrever** um arquivo de saída. Execução nova, arquivo novo.
- Nenhum campo agregado. Média, taxa de acerto e retrabalho são calculados no notebook.
- `tentativa` é o que permite medir retrabalho. Não é opcional.

### Dois métodos de verificação — execução e correspondência

"Verificáveis automaticamente, por execução de testes ou por correspondência exata" já estava
previsto desde o início deste documento. As tarefas manuais de A3-A6 usam **execução**
(`save/verificadores/python_exec.py`): o código roda isolado e o resultado é conferido. As
tarefas reais do LibEvolutionEval (A7 em diante, ver `docs/07`) não são executáveis isoladamente
— vêm de código real de projetos como torchvision, com dependências e fixtures que não cabem
num ambiente isolado simples. Para essas, a verificação é por **correspondência estrutural**
(`save/verificadores/correspondencia.py`, decisão de 29/09/2026, ver `docs/DECISIONS.md`):

- **`ok` é decidido por correspondência estrutural via AST** — procura, em qualquer
  posição do código gerado (expressão nua, lado direito de atribuição, subexpressão
  aninhada, cercada por prosa/contexto), uma subexpressão com a mesma estrutura do
  `target` de referência: mesmo nome de API, mesmos argumentos, mesma ordem,
  ignorando diferenças cosméticas (espaço, aspas). É verificação de **uso de API** —
  "o modelo usou a chamada certa da versão-alvo?" —, não igualdade textual do trecho
  inteiro. A folga é só de posição no texto, não de estrutura: ordem de argumentos
  trocada, API antiga ou argumento errado continuam reprovando. Essa busca por
  subexpressão substituiu, em 30/09/2026, a exigência anterior de o `target` ser a
  expressão nua e a primeira do texto, que gerava falso-negativo nas saídas de modelos
  de chat (ver `docs/DECISIONS.md`).
- **`f1_api` é métrica de apoio, não decide `ok`** — pontuação F1 por sobreposição da chamada
  de API extraída (nome + argumentos), do mesmo jeito que o paper do LibEvolutionEval avalia.
  Serve para comparar os resultados deste trabalho com os números publicados no paper, mas
  não substitui o critério binário de aprovação.

## Esquema do manifesto

Um JSON por especialista, em `manifestos/`. **É a prova material da hipótese de fixação por versão.** Quando a banca perguntar como se garante que um agente está fixado numa versão, a resposta é este arquivo.

| Campo | Observação |
|---|---|
| `id` | Identificador usado na telemetria |
| `modelo_base` | Nome e **hash da revisão** |
| `biblioteca` / `versao_alvo` | A fixação propriamente dita |
| `dependencias_travadas` | Versões exatas do ambiente de verificação |
| `dataset` | Origem e **hash** do conjunto de treino |
| `lora` | `rank`, `alpha`, módulos-alvo, épocas, taxa de aprendizado |
| `avaliacao` | Notas obtidas no passo zero |
| `criado_em` / `commit` | Data e hash do commit que o gerou |

Sem hash de revisão do modelo base e sem hash do dataset, o manifesto não prova nada — vira declaração de intenção.

## Configuração de execução

Um arquivo por execução, em `configs/`, versionado. Deve bastar para reproduzir: conjunto de tarefas, braços ativos, modelos, teto de tentativas, temperatura, semente.

Reproduzir um resultado é reexecutar com o mesmo arquivo. Se não for, o resultado não entra no TCC.

## Código

- **Português em tudo**: documentos, identificadores de código e campos de dados. O esquema da telemetria e o do manifesto já são em português, e misturar os dois idiomas obrigaria a traduzir nome de campo entre a camada que mede e a que grava
- Nomes de módulo terminados em `_` quando colidem com pacote instalado (`transformers_.py`, `vllm_.py`)
- Sem classe onde uma função resolve
- Sem dependência nova sem justificativa registrada em `05-decisoes-e-riscos.md`
- Formatação e checagem estática: `ruff`. Sem discussão de estilo em revisão

## Commits

Mensagem curta e imperativa, em português. Um commit por unidade que compila e passa nos testes.

Antes da entrega do TCC, criar a tag `tcc-entrega-v1` e registrar o hash no texto acadêmico.
