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
| `biblioteca` | string | Ex.: `pydantic` |
| `versao_alvo` | string | Versão exata. Ex.: `2.9.2` |
| `tentativa` | int | Começa em 1 |
| `tokens_entrada` | int | |
| `tokens_saida` | int | |
| `ms` | int | Tempo de parede da geração |
| `ok` | bool | O verificador aprovou |
| `truncada` | bool | A geração bateu no limite de tokens. Truncamento é artefato de avaliação conhecido: parte do que parece incapacidade do modelo é resposta cortada |
| `motivo_falha` | string \| null | `erro_execucao`, `teste_falhou`, `timeout`, `sem_codigo`, `api_erro` |
| `temperatura` | float | |
| `semente` | int \| null | |

### Regras

- **Sempre gravar**, inclusive em falha. Linha ausente é dado perdido.
- **Nunca sobrescrever** um arquivo de saída. Execução nova, arquivo novo.
- Nenhum campo agregado. Média, taxa de acerto e retrabalho são calculados no notebook.
- `tentativa` é o que permite medir retrabalho. Não é opcional.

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
