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
| **B1** | Modelo de referência, sem contexto adicional | Piso. Mostra o problema existindo |
| **B2** | Modelo de referência **com a documentação da versão-alvo no contexto** | **Baseline obrigatório.** É contra ele que a proposta precisa ganhar |
| **E** | Modelo local pequeno, fixado na versão-alvo (ajuste LoRA) | A proposta |
| **E0** | Mesmo modelo local pequeno de E, **sem treino**, com a documentação da versão-alvo no contexto (mesmo prompt de B2) | Degrau zero de E. Separa o ganho de *dar a documentação* ao modelo pequeno do ganho do *ajuste fino* |

Comparar apenas contra B1 seria desonesto: qualquer pessoa da banca perguntará "e se vocês simplesmente colocassem a documentação no prompt?". B2 é essa pergunta, respondida antes de ser feita.

### B1/B2 rodam contra a API paga da Anthropic (claude-sonnet-5) — revisado em 30/09/2026

> **Nota de histórico.** Este desenho já passou por duas viradas. (1) O original usava um modelo de fronteira pago (Anthropic) como B1/B2. (2) Em 29/09/2026 trocou-se por Qwen3.8-27B local, de custo marginal zero. (3) Em 30/09/2026 a equipe decidiu voltar à API paga da Anthropic — **claude-sonnet-5**, modelo de maior porte/parâmetros — aceitando o custo (estimado em ~R$7 no pior caso, muito abaixo do teto de R$50 da equipe). O texto abaixo reflete o desenho atual (3). A justificativa completa das três viradas, incluindo a rejeição do atalho por OAuth de assinatura, está em `docs/DECISIONS.md`.

Com B1/B2 num modelo de fronteira pago, a pergunta eliminatória volta a ser a original: "*um modelo local pequeno fixado em versão (ajuste LoRA) gera código compatível com mais frequência do que um modelo de fronteira maior que recebe a documentação correta no contexto?*". O braço E (local, especializado) disputa contra um adversário de porte muito maior — o cenário mais duro e mais defensável para a proposta.

Implementação: `save/backends/api.py` (`ApiBackend`, default `claude-sonnet-5`), que lê a chave de `ANTHROPIC_API_KEY` e grava `input_tokens`/`output_tokens` reais devolvidos pela resposta — essencial para a medição de custo e retrabalho (a variável central da defesa contra Peng et al.). Substitui o `QwenLocalBackend` nos braços B1/B2 do `__main__` de `save/experimentos/passo_zero_versao.py`. `QwenLocalBackend` continua no repositório, disponível caso se queira uma comparação adicional contra o modelo local.

> **Reprodutibilidade.** Fixar no texto do TCC: o snapshot datado exato do modelo, `temperatura=0` e a `semente`. Sem isso, a execução não é reproduzível pela banca. Foi por perder esse controle (além da violação de Termos de Uso e da perda da contabilidade por chamada) que o atalho de acessar o Claude pela assinatura Claude Code via OAuth foi rejeitado — ver `docs/DECISIONS.md`.

A chave de API é criada numa conta própria da equipe, com crédito pré-pago. Este é um projeto acadêmico, sem relação com contas corporativas de terceiros.

**Formato do prompt em tarefas de completação (21/10/2026).** Na primeira rodada real (31 tarefas do LibEvolutionEval, `claude-sonnet-5`), 10 das 31 primeiras tentativas de B2 e 28 de 65 de B1 foram truncadas no teto de 512 tokens: com a abertura "escreva código Python que resolva a tarefa", o modelo reescrevia o arquivo inteiro em vez de completar a expressão do `<CURSOR>`, e a resposta virava `sem_codigo`. Isso é artefato de formato, não incapacidade do modelo, e depreciava B1 e B2. Em tarefas de completação, todos os braços passam a usar a mesma instrução ("responda APENAS com a expressão que substitui `<CURSOR>`"), em `save/bracos/_prompt.py`. O resultado da primeira rodada (B1 51,6%, B2 71,0%) fica registrado como o efeito do prompt antigo, não como resultado do experimento.

**Orçamento de raciocínio (21/10/2026).** Mesmo com o prompt corrigido, o `claude-sonnet-5` raciocina por padrão e os tokens de raciocínio contam no `max_tokens`: com teto de 512, a resposta vinha como um único bloco `thinking` truncado, sem texto, e virava `sem_codigo`. O `ApiBackend` agora soma uma margem de 4096 tokens ao teto pedido (a resposta visível mantém o orçamento do braço); `tokens_saida` inclui o raciocínio, que é o custo real. Os braços locais não raciocinam e seguem com 512.

E0 (adicionado em 15/10/2026) responde "quanto do ganho vem só da documentação no contexto?": se E0 já se aproxima de B2, o LoRA se justifica menos como ganho de qualidade e mais como ganho de custo e de arquitetura (adaptador por versão, troca a quente); se E0 fica bem abaixo, o ajuste fino ganha um argumento forte. Implementação: `save/bracos/e0_local_doc.py` (reaproveita o prompt de B2; o backend local é injetado).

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

### Biblioteca-alvo — revisada em 28/09/2026

**PyTorch (versões 1.x → 2.14.0).** Substitui a escolha anterior (pandas 1.x → 2.x, fechada em 23/09/2026).

pandas satisfazia os critérios de quebra (ampla, documentada, testável) e era a biblioteca mais usada entre as candidatas, mas a checagem de disponibilidade real de dados do LibEvolutionEval — feita baixando e inspecionando o conteúdo de `data/` no repositório, não só o texto do paper — revelou que **o dataset baixável só existe para PyTorch e Matplotlib** (`pytorch_eval_examples.tar.gz`, `matplotlib_eval_examples.tar.gz`, e a documentação de API bruta em `package_apis.tar.gz`, que também só tem essas duas pastas). O paper cita "oito bibliotecas" avaliadas no cenário realista, mas essa avaliação mais ampla nunca foi liberada publicamente para as outras seis, incluindo pandas — a mesma categoria de erro do episódio anterior com o Pydantic (verificar menção no paper não é o mesmo que verificar dado baixável), só que descoberta uma camada mais adiante.

Diante disso, a escolha caiu sobre PyTorch: nove das dez tarefas de versão vêm da migração de funções de álgebra linear do topo do módulo (`torch.solve`, `torch.symeig`, `torch.qr`, `torch.cholesky`, `torch.eig`, `torch.matrix_rank`, `torch.lstsq`) para o submódulo `torch.linalg`, deprecada desde a versão 1.9 e removida nas versões atuais — a décima é a mudança do parâmetro `return_complex` em `torch.stft`. Todas as dez foram confirmadas por execução real contra `torch==2.14.0` (o mesmo já instalado no projeto) antes de fechar a decisão — ver `docs/07-tarefas-a3-rascunho.md`. `torch.solve` → `torch.linalg.solve` é, inclusive, o exemplo usado na própria Figura 1 do paper do LibEvolutionEval.

Isso mantém o passo A7 plenamente viável (dataset real, baixável, documentado, citável), ao custo de perder a vantagem de "biblioteca mais usada" (PyTorch: ~62,1 milhões de downloads/30 dias no PyPI, contra ~502,6 milhões do pandas) — considerado aceitável porque o objetivo do passo zero é testar a hipótese de fixação por versão com rigor estatístico real, não maximizar a popularidade da biblioteca escolhida.

Reabre o passo A3 (as dez tarefas já foram reescritas para PyTorch) e exige atualizar o código de A4, A5 e A6, que foi escrito de forma genérica o bastante (interface `Backend`, braços por injeção, `Tarefa` como dataclass agnóstica de biblioteca) para que a troca seja principalmente de dados, não de lógica.

## Critério de decisão

| Resultado | O que fazer |
|---|---|
| **E supera B2 com folga** em compatibilidade e retrabalho | Seguir o plano. A hipótese se sustenta |
| **E empata com B2** | Investigar se o degrau de especialização foi suficiente antes de descartar. Empate com custo local menor ainda é resultado |
| **E perde para B2** | **Reformular.** O eixo passa a ser porte de modelo em vez de versão. A política de residência continua válida, porque não depende de os modelos serem especialistas — depende apenas de existirem modelos com qualidades e custos diferentes que não cabem todos na memória |

Nenhum desses desfechos mata o trabalho. O desfecho que mataria é descobrir qualquer um deles tarde.
