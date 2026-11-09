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
