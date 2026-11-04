# Plano pré-registrado: variação entre sementes de treino (04/11/2026)

**Status:** registrado ANTES de qualquer execução deste plano; o hash do commit é a prova de que as regras precedem os resultados.
Desvios entram em "Registro de desvios", em commits novos. Tarefa escolhida pelo assistente na fila autônoma (regra de melhoria possível), coerente com as regras permanentes: **modelos pequenos e locais, só acréscimos ao TCC, proteções contra queda**.

## 1. Pergunta e motivação

O texto repete duas ressalvas: "**uma semente de treino por candidato**" e "**ruído de ≈ 3 tarefas**" entre execuções. A segunda foi uma estimativa (a réplica de um recuperador deu 18 onde a original deu 21 no dev), **não uma medição com o ajuste fino**. A execução de inferência é determinística, então a variação vem **da semente do treino** (inicialização do LoRA e ordem dos exemplos).
**Pergunta:** quanto varia o número de tarefas resolvidas quando só a semente do treino muda? Isso calibra quais diferenças relatadas nos planos anteriores (por exemplo, 71 contra 75; 22 contra 19) estão acima ou dentro da variação do próprio treino.

## 2. Desenho

- **Adaptadores:** 1,5B Instruct e 7B base, receita idêntica à dos adaptadores finais existentes (FIM com documentação exata de 500 caracteres, 258 exemplos reais, LoRA r = 16, alpha 32, 3 épocas, lr 2e-4, acumulação 8), **sementes 1 e 2** (a semente 0 já existe). Quatro treinos: 1,5B ≈ 15 min cada, 7B base ≈ 40 min cada.
- **Três cenários de avaliação por adaptador (31 tarefas, determinísticos):** **A** documentação exata, contexto à direita de 1.500 (a configuração principal dos adaptadores); **B** documentação exata, direita de 8.000; **C** recuperador V1@4 (top 3, 350 caracteres), direita de 8.000 (o melhor cenário real). 12 avaliações.
- Referências da semente 0: A = 19 (1,5B) e 22 (7B base); B = 20 e 21; C = 16 e 20.

## 3. Medidas e regras (fixadas antes)

- Para cada modelo e cenário: tarefas resolvidas nas sementes 0, 1 e 2, **média, mínimo, máximo e amplitude**; ganhas/perdidas pareadas entre as sementes.
- **Soma dos dois modelos por cenário** (ex.: C: 16 + 20 = 36 na semente 0) e sua amplitude entre sementes.
- **Leitura:** a variação entre sementes é "**≥ ruído suposto**" se a amplitude de algum modelo-cenário for **≥ 3 tarefas**; as diferenças dos planos anteriores só são tratadas como acima do ruído se excederem a **maior amplitude observada**. Se a semente 0 for um *outlier* (fora do intervalo das outras duas por ≥ 2 tarefas), declara-se.
- Reporta-se tudo, inclusive amplitude 0. Nenhuma semente adicional depois de ver os resultados.

## 4. Proteções contra queda e orçamento

Tarefa na fila (`variacao-sementes`): treino com *checkpoint* a cada 5 passos + `os.sync`; resultado por arquivo (adaptador × cenário); etapas puladas se já existem; `modellease`; não inicia com o Qwen3.8 residente. **Estimativa ≈ 3 h de GPU** (treinos ≈ 1,9 h + 12 avaliações ≈ 1 h).

## 5. Ameaças à validade

Apenas duas sementes extras (amplitude subestimada); dois modelos; 31 tarefas; só a semente do treino varia (a ordem dos exemplos e a inicialização do LoRA; os dados são os mesmos).

## 6. Registro de desvios

(vazio)
- **04/11/2026, resultados (fila, tarefa `variacao-sementes`, 13:35 a 15:37; relatório `docs/relatorios/variacao-sementes.md`; `resultados/sementes_2026-11/`; 4 treinos e 12 avaliações, sem falha):**
  **Tarefas resolvidas por semente de treino (0, 1, 2) nas 31:** 1,5B: A (exata, direita 1.500) **19, 15, 19**; B (exata, 8.000) **20, 17, 19**; C (recuperador V1@4, 8.000) **16, 13, 15**. 7B base: A **22, 23, 23**; B **21, 23, 24**; C **20, 20, 18**. **Amplitudes: 4, 3, 3, 1, 3 e 2** (maior: **4 tarefas**). Soma dos dois modelos por semente: A **41, 38, 42** (amplitude 4); B **41, 40, 43** (3); C **36, 33, 33** (3).
  **Leitura pela regra registrada:** a variação "≥ 3 tarefas" **ocorre** (amplitude 3 ou 4 em quatro dos seis casos). O 7B base é mais estável (amplitude 1 a 3; média 22,7 na exata) que o 1,5B (3 a 4). **Semente 0 como *outlier*** (fora do intervalo das outras duas por ≥ 2): apenas **7B base, cenário B** (21 contra 23 e 24, a semente 0 é a menor); nos demais, dentro do intervalo.
  **Consequências para os planos anteriores (interpretação):** (1) **o "ruído de ≈ 3 tarefas" suposto se confirma e é um piso**: diferenças de até 4 tarefas em um único treino (por exemplo, 71 contra 75 no cenário real, ou 84 contra 82) **não são distinguíveis** da variação da semente; (2) no 7B base, **a janela de 8.000 não supera a de 1.500 na média** (22,7 nos dois, com a exata), e no cenário C a média do 1,5B (14,7) e a do 7B base (19,3) ficam **abaixo** dos valores da semente 0 (16 e 20), de modo que os números da semente 0 usados nos planos tendem a ser **otimistas no cenário real**; (3) a média das três sementes da soma dos dois modelos no cenário real é **34**, contra 36 da semente 0. **Ressalvas:** apenas duas sementes extras (a amplitude é subestimada), dois modelos, 31 tarefas, a avaliação é determinística (a variação é só do treino).
