# 1. O que estamos respondendo

## A pergunta eliminatória

> Um modelo pequeno, local e **fixado na versão** que a organização usa gera código compatível com essa versão com mais frequência do que um modelo de fronteira que recebe a documentação correta no contexto?

Se a resposta for não, a hipótese central do trabalho cai e o eixo precisa mudar antes de qualquer código de servidor.

## Atenção: este não é o passo zero descrito no caderno do projeto

O documento `05 Especialistas e tarefas` do TCC descreve um passo zero diferente: rodar generalista e especialistas candidatos em SQL, código, extração estruturada, chamada de ferramenta e classificação, montando uma matriz de acurácia por domínio.

**A palavra "versão" não aparece naquele protocolo.** Ele responde *"especialista de domínio ganha de generalista?"*, que era a pergunta correta quando o plano era usar modelos prontos do Hugging Face sem treinar nada.

O trabalho mudou de direção: adotou-se ajuste real por LoRA e a fixação por versão passou a ser o eixo principal. São dois experimentos legítimos e ambos serão necessários:

| Experimento | Responde | Alimenta | Prioridade |
|---|---|---|---|
| **Versão** (este) | A fixação por versão melhora a compatibilidade do código? | A hipótese central | **Eliminatório. Primeiro.** |
| **Domínio** (o do caderno) | Há diferenciação de qualidade entre modelos pequenos? | Os valores de acurácia da política de residência | Depois |

O harness é o mesmo nos dois casos. O que muda é o conjunto de tarefas e a composição dos braços. Por isso a arquitetura descrita em `02` não presume nenhum dos dois.

## Os braços de comparação

Três, no mínimo. O segundo é obrigatório e não negociável.

| Braço | O que é | Papel |
|---|---|---|
| **B1** | Modelo de fronteira, sem contexto adicional | Piso. Mostra o problema existindo |
| **B2** | Modelo de fronteira **com a documentação da versão-alvo no contexto** | **Baseline obrigatório.** É contra ele que a proposta precisa ganhar |
| **E** | Modelo local pequeno, fixado na versão-alvo | A proposta |

Comparar apenas contra B1 seria desonesto: qualquer pessoa da banca perguntará "e se vocês simplesmente colocassem a documentação no prompt?". B2 é essa pergunta, respondida antes de ser feita.

Conforme o trabalho avança, `E` se desdobra em degraus — instrução por prompt, recuperação de contexto, adaptador LoRA — mas o passo zero pode começar com um único degrau.

## O que é medido

Três grandezas por tentativa. As duas primeiras são óbvias; a terceira é a que a maioria dos trabalhos esquece.

**1. Compatibilidade.** O código roda contra a versão-alvo? Verificação por execução de teste, nunca por juiz baseado em modelo de linguagem. Um juiz LLM reintroduz exatamente a incerteza que o experimento quer eliminar.

**2. Custo.** Tokens de entrada, tokens de saída e tempo de parede, por tentativa.

**3. Retrabalho.** Quantas tentativas foram necessárias até passar, dentro de um teto fixo.

> A terceira é obrigatória por causa de Peng, Lin e Lee (*Inference Economics of Enterprise Coding Agents*, arXiv:2607.13080). O estudo compara, em produção, serviço externo contra infraestrutura própria e conclui que o local sai **mais caro por token** quando o reaproveitamento de contexto é alto, e exige **muito mais correção** — *Fix Commit Ratio* de 74,9% contra 45,9%.
>
> Esse é o resultado adverso mais forte contra a premissa do SAVE. A resposta adotada é que aquele estudo compara um modelo local **genérico** contra a API, enquanto o SAVE propõe um modelo local **fixado em versão** — atacando precisamente a variável em que o local perdeu. Se o retrabalho não for medido desde a primeira execução, essa defesa não tem dado que a sustente.

## Conjunto de tarefas

**Usar o LibEvolutionEval** (`amazon-science/LibEvolutionEval`), benchmark de geração de código condicionada à versão. Ele já é citado no TCC como `kuhar2025libevoeval`, na fundamentação e nos trabalhos relacionados.

Usar o benchmark que o próprio texto fundamenta é muito mais defensável que um conjunto caseiro, e elimina a suspeita de que as tarefas foram escolhidas para favorecer a proposta.

**Não usar** Spider, BIRD, HumanEval ou MBPP neste experimento. SQL e algoritmos clássicos não são sensíveis a versão de biblioteca — eles pertencem ao experimento de domínio, não ao de versão.

### Biblioteca-alvo — revisada em 23/09/2026

**pandas 1.x → 2.x.** Substitui a escolha anterior (Pydantic v1 → v2), fechada mais cedo no mesmo dia.

O Pydantic continua satisfazendo os critérios originais — quebra ampla, bem documentada, fácil de testar, frequente no código real —, mas **não é coberto por nenhum benchmark de geração de código condicionada à versão** verificado nesta revisão (LibEvolutionEval, GitChameleon 2.0, VersiCode, PyMigBench). Isso inviabilizava o passo A7 como planejado: não há como substituir as dez tarefas manuais por um benchmark externo que não existe para essa biblioteca.

pandas satisfaz os mesmos quatro critérios — a transição 1.x → 2.x removeu métodos depreciados (`DataFrame.append()`, `Series.append()`, `iteritems()`, `mad()`), eliminou `Int64Index`/`UInt64Index`/`Float64Index` e mudou o comportamento padrão de cópia (copy-on-write), com guia oficial de migração — e **é uma das oito bibliotecas nativamente cobertas pelo LibEvolutionEval**, o que mantém o passo A7 viável sem gambiarra. É também, disparado, a mais usada das bibliotecas do benchmark: ~502,6 milhões de downloads/30 dias no PyPI, contra ~158,8 milhões do Matplotlib e ~62,1 milhões do PyTorch (pepy.tech, 23/09/2026).

Desbloqueia o passo A3.

## Critério de decisão

| Resultado | O que fazer |
|---|---|
| **E supera B2 com folga** em compatibilidade e retrabalho | Seguir o plano. A hipótese se sustenta |
| **E empata com B2** | Investigar se o degrau de especialização foi suficiente antes de descartar. Empate com custo local menor ainda é resultado |
| **E perde para B2** | **Reformular.** O eixo passa a ser porte de modelo em vez de versão. A política de residência continua válida, porque não depende de os modelos serem especialistas — depende apenas de existirem modelos com qualidades e custos diferentes que não cabem todos na memória |

Nenhum desses desfechos mata o trabalho. O desfecho que mataria é descobrir qualquer um deles tarde.
