# Plano: Etapa C, o sistema (08/11/2026)

**Pedido do usuário (08/11):** seguir com a Etapa C enquanto o texto é revisado. Os experimentos da Etapa A e as extensões estão congelados; a Etapa C é **construção**, não extensão experimental, e portanto não está sujeita ao prazo de 08/11 às 22:00 da fila de experimentos. Regras permanentes: modelos pequenos e locais; só acréscimos ao TCC; toda execução pesada via `modellease`, com *checkpoint* e retomada; nada de modelo grande no lugar dos especialistas; perguntar antes de lançar jobs pesados na DGX compartilhada.

## 1. O que a Etapa C entrega

A arquitetura do SAVE (docs/02 e TCC cap. 7): especialistas locais versionados (modelo-base pequeno + adaptador LoRA) hospedados por um servidor que gerencia **residência em memória finita**, uma camada de **triagem** e um **conversador** que orquestra e revisa, com protocolo Agent2Agent, e uma bancada que mede custo. Ordem do plano do TCC (quadro "Ordem de construção"): servidor com um modelo; *pool* com carga e descarga; varredura da razão de memória; política de residência; triagem; conversador e protocolo; interface de terminal.

## 2. Especialistas reais disponíveis

Já existem adaptadores versionados treinados: 1,5B, 7B base e 14B, cada um com a versão **final** (PyTorch 2.0.0) e **dev** (1.10.0), além de variantes. Dois especialistas por modelo-base permitem um *pool* real de versões distintas sem treinar nada novo. Para mais tecnologias (React, Java), falta corpus e treino: **trabalho posterior**.

## 3. Limite de memória (declarado)

O equipamento (DGX Spark) tem 128 GB de memória unificada, dos quais cerca de 80 GB ficam livres para os experimentos. Isso permite construir e medir os passos 1 a 4 com **orçamento de memória simulado** (a razão M = memória disponível / memória total dos especialistas é um parâmetro, e as cargas e descargas reais de um especialista por vez medem o custo de troca). **Não permite** testar, com carga real, vários especialistas grandes residentes ao mesmo tempo nem modelos maiores com ajuste fino: isso exige **mais de 128 GB de memória unificada**, e fica registrado como necessidade para prosseguir os testes.

## 4. Passos e marcos (pré-registrados)

| # | Passo | Critério de pronto |
|---|---|---|
| C1 | Servidor com um modelo (Backend existente), API de conversa, telemetria JSONL por requisição | as 31 tarefas passam pelo servidor e reproduzem a contagem do harness (7B base+LoRA = 22) |
| C2 | *Pool*: carga e descarga de especialistas (modelo-base + adaptador), tempo de troca medido (1,5B, 7B, 14B) | tabela de tempos de carga, descarga e troca, com repetições |
| C3 | Varredura da razão de memória M com 6 especialistas (3 modelos × dev/final), orçamento simulado | curva de latência e *miss* contra M, com carga de trabalho de pedidos das 74 tarefas |
| C4 | Políticas de residência (LRU, por qualidade, por custo de troca) comparadas na mesma carga | tabela de política × M; contribuição medida |
| C5 | Triagem local×fronteira (já houve resultado negativo para o categorizador por modelo; testar assinatura/confiança) | fração triável medida |
| C6 | Conversador e protocolo A2A, com sobrecarga de orquestração explicitada | custo de tokens/tempo da delegação |
| C7 | Interface de terminal (Textual) | demonstração |

C1 a C4 são o escopo desta rodada. C5 a C7 seguem depois, conforme o tempo e a decisão do usuário.

## 5. Guardrails

Uma única carga de modelo por vez na GPU, sempre via `modellease run <nome> --provider none`; estado e telemetria em arquivos retomáveis; guarda térmica da DGX (pausar a 90 °C); nenhum `qwen38-down` sem autorização; resultados com ruído declarado (variação de sementes de até 4 tarefas); o *pool* simulado usa tempos de troca **medidos**, não supostos. O código novo é entregue ao ossagent como tarefa pequena e verificável por passo, com verificação independente (testes) antes de aceitar.

## 6. Texto do TCC

Só acréscimos: o capítulo 7 já descreve a etapa de sistema como plano; à medida que C1 a C4 produzirem número, entram subseções novas de resultados. O limite de 128 GB de memória unificada entra como condição para prosseguir os testes (já registrado nas conclusões).

## 7. Registro de execução

- **C1 (08/11/2026): concluído.** Servidor implementado pelo ossagent (`save/servidor/`, 8 testes, suíte com 164 testes passando, `ruff` limpo; verificação independente repetida com `uv run`). Reprodução com o modelo real (`scripts/c1_reproduzir.py`): 7B base + adaptador final, formato FIM, 31 tarefas pelo servidor HTTP: **22/31, idêntico à referência do harness, nenhuma tarefa diferente**. Sobrecarga HTTP mediana de **18 ms** por requisição (contra 0,7 a 2,5 s de geração). Resultado em `resultados/etapa_c_2026-11/c1_reproducao.json`.
- **C2, código (08/11/2026): escrito pelo assistente.** O ossagent não conseguiu rodar: o servidor do Qwen3.8 travou duas vezes seguidas na captura de CUDA graphs (GPU a 0%), então o `save/servidor/pool.py` e `tests/test_pool.py` foram escritos diretamente (12 testes, suíte com 176 passando, `ruff` limpo). API: `Especialista`, `Pool` (`obter`, `descarregar`, `descarregar_todos`, `estatisticas`), política `LRU` pluggável, eventos de carga e descarga com tempo, `medir_trocas`. Falta a medição do tempo de troca com modelos reais (1,5B, 7B, 14B, um por vez).
- **C2, medição com modelos reais (08/11/2026): concluída** (`scripts/c2_medir_trocas.py`, `resultados/etapa_c_2026-11/c2_trocas.json`; três ciclos de carga, geração curta e descarga por especialista, uma carga por vez via `modellease`). Tempos médios de **carga** (modelo-base com o adaptador fundido): **1,5B 16,2 s (3,1 GB)**, **7B base 85,2 s (15,3 GB)**, **14B 165,4 s (29,7 GB)**; **descarga** 0,16, 0,31 e 0,71 s. A carga custa cerca de **5,5 s por GB** e é praticamente igual dev e final; não houve efeito de cache de disco (a 1ª repetição, a frio, ficou no mesmo valor), e a descarga é desprezível, de modo que o custo de uma falha é a carga. Os seis especialistas somam **96,2 GB** (2 × (3,1 + 15,3 + 29,7)). Sequência de 10 pedidos com orçamento de 33,3 GB: 9 falhas, 1 acerto, 8 remoções, 841 s de carga no total (14 a 162 s por passo). Esses tempos medidos alimentam o C3 (varredura da razão de memória) e o C4 (políticas de residência).

## 8. Pré-registro de C3 e C4 (08/11/2026, antes de rodar)

**Simulação com tempos medidos** (`scripts/c3_c4_simular.py`, usando o `Pool` real com relógio simulado; nenhum modelo é carregado).
- **Especialistas e custos (C2):** seis (1,5B, 7B base e 14B; dev e final). Tamanhos 3,1, 15,3 e 29,7 GB (total 96,2 GB); carga 16,2, 85,2 e 165,4 s; descarga 0,16, 0,31 e 0,71 s; geração por pedido (mediana medida) 0,32/0,38, 1,10/1,39 e 2,13/3,01 s (final/dev). Qualidade (fração das tarefas resolvidas): final 0,61, 0,71, 0,71; dev 0,44, 0,53, 0,65.
- **Carga de pedidos (hipótese declarada, não medida):** 2.000 pedidos por semente, 20 sementes. A versão persiste com probabilidade 0,9 entre pedidos (sessões de trabalho em uma versão) e troca com 0,1. O modelo de cada pedido: W1 mistura (1,5B 0,5, 7B 0,35, 14B 0,15); W2 uniforme.
- **C3, razão de memória** M = orçamento / 96,2 GB, com M em {0,31, 0,35, 0,40, 0,50, 0,60, 0,70, 0,80, 0,90, 1,00} (o piso é o orçamento do 14B, 29,7 GB). Marcar M ≈ 0,83 (≈ 80 GB, o livre hoje na máquina) e M = 1 (exige 96 GB livres). **Joelho:** menor M com taxa de falha do LRU ≤ 10%.
- **C4, políticas:** LRU; LFU (menos usos na residência); qualidade (remove o de menor qualidade, desempate LRU); custo (remove o de menor usos × custo de carga); e um oráculo (Belady aproximado, só como referência). **Regra de melhora sobre o LRU:** redução de pelo menos 10% no tempo médio de carga por pedido em pelo menos dois valores de M ≤ 0,85, nas duas cargas, com diferença maior que 2 erros-padrão sobre as 20 sementes. Caso contrário: "sem melhora".
- **Ameaças:** a carga é sintética (só existe um domínio real e duas versões); a política de qualidade ignora a qualidade esperada por pedido; os tempos de carga são de um único equipamento (DGX Spark, memória unificada), sem pressão de memória de outros serviços.

## 9. Resultado de C3 e C4 (08/11/2026)

Execução: `scripts/c3_c4_simular.py`; dados em `resultados/etapa_c_2026-11/c3_c4_resultados.{json,csv}` e figura `c3_c4_carga_por_pedido.png`. Os seis especialistas somam 96,1 GB.

- **C3 (razão de memória), LRU:** taxa de falha de 43,6% (W1) e 60,8% (W2) com o orçamento mínimo (M = 0,31, só o 14B), 7,9% e 14,2% com M = 0,8, e 0,3% (só as seis cargas iniciais) com M = 1. **Joelho** (falha ≤ 10%): M = 0,70 em W1 e M = 1,00 em W2. **Tempo por pedido** (LRU, carga + geração): 17,97 s (W1) e 22,52 s (W2) com M = 0,5; 10,50 s e 16,62 s com M ≈ 0,8 (≈ 80 GB, o livre hoje); **1,26 s e 1,64 s com M = 1**. A carga domina a geração (0,3 a 3 s) em todo M < 1: **residência completa reduz a latência por pedido de 8 a 10 vezes** em relação ao melhor caso com falta de memória.
- **C4 (políticas):** pela regra pré-registrada (redução de pelo menos 10% no tempo de carga por pedido sobre o LRU, em pelo menos dois M ≤ 0,85, nas duas cargas, com diferença acima de 2 erros-padrão), **LFU, qualidade e custo ficaram "sem melhora"**. O LFU reduz a carga em alguns M (por exemplo, M = 0,40 em W1: 31,8 para 29,8 s, e M = 0,70 e 0,80 em W1: 9,5 para 7,9 s) e piora em outros (M = 0,5 e 0,6); as políticas de qualidade e custo foram piores que o LRU em quase todo M < 1. O oráculo (referência) reduz a carga em 9% a 16% sobre o LRU em M = 0,5 e 0,6, de modo que **a margem de ganho de qualquer política de remoção é pequena frente ao ganho de ter memória suficiente**.
- **Leitura:** o resultado não depende da política, depende da memória. Com M = 1 (96 GB livres, ou 128 GB de memória unificada sem outros serviços) todos os especialistas ficam residentes e a latência cai a ~1,3 a 1,6 s; abaixo disso, a troca custa de 5 a 10 vezes mais que a geração. Mais tecnologias (React, Java…) ou modelos maiores elevam o total acima de 128 GB, e a política passa a importar mais; esse regime não pôde ser testado aqui.
- **Ressalvas:** carga de pedidos sintética (hipótese declarada), um domínio real e duas versões, tempos de um único equipamento, sem pressão de memória de outros serviços; simulação, não medição ponta a ponta.

## 10. Pré-registro de C5, triagem local ou fronteira (08/11/2026, antes de rodar)

**Pergunta.** Dá para decidir, sem gabarito, quais pedidos o especialista local atende e quais vão para o modelo de fronteira (B2), sem perder qualidade contra o B2 sozinho? O categorizador de modelo (02/11) já deu negativo (AUROC 0,44 nas 31); aqui testam-se sinais da própria resposta local.

**Insumos (nenhuma geração nova, sem GPU):** `resultados/roteador_2026-10/pontuacoes_{dev,final}.json` (respostas e pontuações dos quatro modelos pequenos ajustados: 0,5B, 1,5B, 3B, 7B; autopontuação e pontuação cruzada) e o desfecho do B2 nas 31 tarefas (`passo_zero_versao`, rodada de 22/10 01, qualquer tentativa) com os *tokens* de entrada do B2. O desfecho do verificador só serve para medir, nunca para decidir.

**Triagem.** O especialista local é o 7B ajustado (o da tabela de pontuações: `melhoria-t1` no dev, `melhoria-final-fim` nas 31). Dois sinais fixados agora: **S1**, a autopontuação do 7B para a própria resposta (média do log-probabilidade por *token*); **S2**, a concordância (fração dos quatro modelos cuja resposta normalizada é igual à do 7B). O pedido é atendido localmente se o sinal ≥ τ; senão vai ao B2. **τ é escolhido só no dev** (43 tarefas, sem B2): o menor τ com precisão ≥ 90% entre as respostas aceitas; se nenhum atingir, o sinal é declarado inutilizável. O τ do dev é aplicado sem mudança nas 31.

**Medidas nas 31:** fração atendida localmente (cobertura); acertos do sistema (local se aceito, B2 se escalado) contra B2 sozinho (25), contra o 7B sozinho (19) e contra o oráculo de triagem (local se o local acerta, senão B2); fração dos *tokens* de entrada do B2 que ainda são gastos.

**Regra.** A triagem **funciona** se, nas 31, o sistema resolve **pelo menos 24** (B2 menos uma tarefa, o ruído) **e** atende localmente **pelo menos 30%** dos pedidos. Caso contrário, "não funciona". Também se relata a curva completa (cobertura e acertos contra τ) como exploratória, e AUROC de cada sinal para prever o acerto local.

**Ameaças.** O 7B desse conjunto de saídas é o de formato FIM com adaptador T1/C2 (19 das 31), mais fraco que o 7B base atual (22); 31 tarefas; B2 com uma rodada; uma carga real teria distribuição diferente (mais tarefas fáceis).

## 11. Resultado de C5 (08/11/2026)

Execução: `scripts/c5_triagem.py`; dados em `resultados/etapa_c_2026-11/c5_triagem.json`. Referências nas 31 tarefas: B2 sozinho 25 (1ª tentativa: 21), 7B local sozinho 19, oráculo de triagem 27 (cobertura local de 61,3%).

- **S1 (autopontuação do 7B):** AUROC 0,73 no dev e 0,95 nas 31. τ do dev (precisão ≥ 90%) = −0,0083 (dev: 11 de 12 aceitas corretas, cobertura de 27,9%). **Nas 31: 15 de 31 pedidos (48,4%) atendidos localmente, todos os 15 corretos; o sistema resolve 27 de 31**, igual ao oráculo de triagem e acima do B2 sozinho (25), gastando **62,4% dos *tokens* de entrada do B2** (redução de 37,6%). Com o B2 na 1ª tentativa (21 sozinho), o sistema resolve 24. **Regra atendida: "a triagem funciona".**
- **S2 (concordância entre os quatro modelos):** AUROC 0,80 (dev) e 0,80 (31); τ = 1 (todos concordam); 14 atendidas localmente (45,2%), 12 corretas, **25 de 31** (igual ao B2), 59,2% dos *tokens*. Também atende a regra, com sinal mais fraco.
- **Leitura:** diferente do categorizador por modelo (AUROC 0,44), a confiança da própria resposta local serve como triagem: metade dos pedidos fica local sem perda contra o B2 sozinho e com cerca de 38% menos *tokens* enviados ao modelo de fronteira. O ganho de 2 tarefas sobre o B2 (27 contra 25) está dentro do ruído; o resultado robusto é "sem perda, com menos custo".
- **Ressalvas:** (1) as 31 tarefas já foram usadas em muitos planos, e a pontuação delas já era conhecida do plano do roteador; só o τ foi escolhido no dev, como pré-registrado; (2) o sinal separa muito melhor nas 31 (AUROC 0,95) que no dev (0,73), então a cobertura de 48% nas 31 pode ser otimista (no dev seria 28%); (3) o 7B desse conjunto (19 de 31) é mais fraco que o 7B base atual (22); (4) B2 com uma única rodada e qualquer tentativa; (5) a carga real pode ter distribuição de dificuldade diferente.

## 12. Pré-registro de C6, conversador e protocolo Agent2Agent (08/11/2026, antes de rodar)

**Escopo.** (1) **Agente A2A:** `save/servidor/a2a.py` expõe um especialista como agente em um subconjunto do protocolo Agent2Agent (cartão do agente em `/.well-known/agent.json` e JSON-RPC 2.0 `message/send`; sem *streaming*, tarefas longas nem autenticação), devolvendo a resposta e, quando o backend pontua, a **confiança** (autopontuação). (2) **Conversador:** `save/servidor/conversador.py` recebe o pedido, escolhe o especialista pela versão, delega por A2A, **revisa** a resposta e escala ao modelo de fronteira se a confiança ficar abaixo do limiar (C5, S1) ou se a revisão reprovar. A revisão é **determinística e barata** (a resposta tem de ser Python que passa em `ast.parse`); não há modelo grande de revisão (regra de modelos pequenos e locais). O conversador não consome *tokens* de LLM: o custo de orquestração é tempo e bytes.

**Medidas (31 tarefas, 7B base + adaptador final como especialista; limiar τ escolhido no dev com o adaptador dev, pelo mesmo critério do C5):** acertos do sistema, cobertura local, e **sobrecarga de orquestração**: mediana de ms por pedido gasta fora do especialista (HTTP e JSON-RPC do A2A, revisão, decisão) e de ms da pontuação de confiança, e bytes trocados por pedido. A fronteira é **reproduzida do registro** do B2 (rodada de 22/10 01, qualquer tentativa); não há chave de API nem chamada nova.

**Regra.** C6 está **pronto** se (a) o protocolo é conforme ao subconjunto declarado (testes: cartão, `message/send`, erros JSON-RPC −32700, −32600, −32601 e −32602), (b) o sistema resolve **pelo menos 24 de 31** e atende **pelo menos 30%** localmente (mesma regra do C5), e (c) a sobrecarga é relatada com valores. Não há limiar de aprovação para a sobrecarga.

**Ameaças.** Especialista único (7B base, 22 de 31 sozinho); fronteira por reprodução do registro; τ do dev com adaptador diferente do adaptador final; só um domínio; subconjunto do A2A, não a especificação completa.

## 13. Resultado de C6 (09/11/2026)

Execução: `scripts/c6_conversador.py` (7B base real, A2A real por HTTP, fronteira reproduzida do registro do B2); dados em `resultados/etapa_c_2026-11/c6_conversador.json`. Testes: `tests/test_a2a_conversador.py` (13 testes; suíte com 189 passando).

- **Protocolo:** subconjunto A2A (cartão do agente e `message/send`) conforme os testes (cartão, resposta, erros JSON-RPC −32700, −32600, −32601, −32602 e −32603).
- **Calibração (dev de 43 tarefas, adaptador dev):** 23 de 43 resolvidas; **τ = −0,0103** (12 de 43 aceitas).
- **Nas 31 tarefas:** **25 de 31 resolvidas** pelo sistema (B2 sozinho 25; 7B base sozinho 22); **18 pedidos (58,1%) atendidos localmente, 16 corretos**; 13 escalados por confiança baixa; nenhuma escalada por revisão, por especialista ausente ou por erro de A2A. **Regra atendida** (≥ 24 e ≥ 30% local).
- **Sobrecarga de orquestração (medianas por pedido):** **5,6 ms** de A2A, JSON-RPC e decisão fora do especialista; **295 ms** para pontuar a confiança (cerca de 26% da geração do especialista, 1.114 ms); **4,9 KB** enviados e **383 B** recebidos. O conversador não gasta *tokens* de LLM. Somando, a orquestração acrescenta cerca de 0,3 s por pedido atendido localmente, quase todo da pontuação de confiança, contra 5 a 10 s de uma falta de residência (C3).
- **Leitura:** o custo do protocolo é desprezível; o custo real da triagem é o passe extra para pontuar a resposta. A revisão determinística (`ast.parse`) não reprovou nada: o especialista local já devolve Python válido, de modo que a revisão é uma salvaguarda e não um filtro nesta amostra.
- **Desvio registrado:** a primeira execução calibrou o τ com 50 tarefas de desenvolvimento (faltou aplicar a exclusão de APIs, `excluir_api=_excluido`) e deu τ = −0,0005 (5 aceitas), 27 de 31 e 11 atendidas localmente (35,5%), todas corretas; foi descartada por violar o protocolo (dev de 43) e mantida em `c6_conversador_primeira_execucao_dev50.json` por transparência. A segunda execução, com o dev correto, é a que vale.
- **Ressalvas:** especialista único (7B base); fronteira por reprodução do registro (sem chamada nova); 31 tarefas já reutilizadas; 2 das 18 respostas aceitas estavam erradas, de modo que a triagem não é infalível; a sobrecarga vale para uma máquina e um especialista; subconjunto do A2A, não a especificação completa.

## 14. Resultado de C7 (09/11/2026)

`save/interface/` (`tui.py`, `__main__.py`) e `tests/test_interface.py` (4 testes, com o piloto do Textual; suíte base inalterada, os testes pulam sem `textual`). Painel de terminal com a conversa (pedido, resposta, origem local ou fronteira, confiança, tempo e motivo da escalada) e, ao lado, o estado do sistema (versão ativa, especialistas, pedidos, fração local, escaladas por motivo, sobrecarga mediana); comandos `/v <versão>` e `/sair`. A interface só exibe: recebe uma função `atender(texto, versão)` (o conversador). Uso: `uv run --with textual python -m save.interface --demo` (especialistas de demonstração, sem GPU) ou `--agente VERSAO=URL` para agentes A2A reais. Captura da demonstração: `resultados/etapa_c_2026-11/c7_painel.png`. Erro encontrado e corrigido na captura: colchetes do texto da resposta eram interpretados como marcação; o texto agora é escapado (teste incluído). Demonstração, não resultado experimental.
