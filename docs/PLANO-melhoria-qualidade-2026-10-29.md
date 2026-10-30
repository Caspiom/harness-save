# Plano pré-registrado: melhorar a qualidade do modelo local (29/10/2026)

**Status:** registrado ANTES de qualquer execução deste plano. O hash do commit que contém este arquivo é a
prova de que as regras abaixo precedem os resultados. Alterações posteriores devem ser feitas em commits
novos, com a justificativa no próprio arquivo (seção "Registro de desvios"), nunca reescrevendo o plano.

## 1. Pergunta e posição em relação ao resultado já reportado

**Pergunta.** O que, de fato, aproxima o modelo local de 7B do modelo de fronteira (B2: 25 de 31 tarefas) no
estudo de viabilidade?

**O resultado do Cap. 6a não é reaberto.** O critério de decisão do Cap. 6 foi aplicado a E (adaptador, sem
documentação): 11 de 31 contra 25, e o eixo do trabalho passou a ser o porte do modelo. As melhorias abaixo são
**extensões exploratórias posteriores à decisão**: não substituem aquele resultado, entram no texto em seção própria
e são rotuladas como tal. Se uma melhoria aproximar o modelo local de B2, isso será reportado como achado novo
(o que ajuda), e não como revisão retroativa da decisão.

## 2. O que a análise de falhas indicou (base das hipóteses)

- No melhor braço local (E0 + LoRA, 18 de 31), 12 das 13 falhas são de **argumento ou caminho** com a API certa;
  só 1 é de API errada. Sem documentação, o 7B erra a escolha da API em 15 de 24 falhas.
- A documentação (+7 tarefas) teve efeito maior que o adaptador (+4). Ambos não significativos, n = 31.
- O adaptador foi treinado **sem** documentação no prompt, mas o melhor braço (E0) **usa** documentação: há
  descasamento entre treino e uso.
- O prompt entrega só o contexto à esquerda do cursor, embora a tarefa traga o contexto à direita. A documentação
  é truncada em 500 caracteres (assinatura + descrição).

## 3. Hipóteses (direção prevista, sem magnitude prevista)

- **H1.** Incluir o contexto à direita do cursor aumenta os acertos (argumentos inferíveis do que vem depois).
- **H2.** Ampliar o limite da documentação de 500 para 1500 caracteres aumenta os acertos.
- **H3.** Treinar o adaptador com a documentação no prompt (casando treino e uso) aumenta os acertos de E0 + LoRA.
- **H4.** Um modelo local maior (Qwen3.8-27B) aumenta os acertos com o mesmo prompt.

## 4. Regra contra contaminação (central)

As 31 tarefas de avaliação (v2.0.0) já foram vistas muitas vezes e **não servem para escolher nada**.
- **Conjunto de desenvolvimento (dev):** os exemplos da versão 1.10.0 do mesmo recorte, mesma exclusão de APIs do
  treino, apenas os que têm documentação (43 exemplos). Toda escolha de variante é feita no dev.
- **Treino para o dev:** os 219 exemplos das demais versões (1.1.0 a 1.8.0). A versão 1.10.0 não entra.
- **Avaliação final:** as 31 tarefas, **no máximo uma execução por candidato final** (limite de 4 execuções, item 7),
  depois que todas as escolhas estiverem fechadas. Não se ajusta nada olhando as 31.
- Verificador: o mesmo do estudo (correspondência estrutural), até 3 tentativas. Métrica primária: tarefas
  resolvidas ao final das tentativas. Secundárias: resolvidas na 1ª tentativa e F1 de API.
- Todas as execuções locais são determinísticas (temperatura 0, semente 0).

## 5. Fases e variantes

**Fase 1: variantes de prompt (modelo-base 7B, sem adaptador), no dev.**

| Id | Descrição |
|---|---|
| A0 | Prompt atual de E0 (contexto à esquerda + documentação de 500 caracteres, formato de chat). Referência. |
| A1 | A0 + contexto à direita do cursor (até 1500 caracteres). Testa H1. |
| A2 | A0 com documentação de até 1500 caracteres. Testa H2. |
| A3 | A0 + contexto à direita + documentação de 1500 caracteres. |
| A4 | Formato FIM nativo do Qwen2.5-Coder (`<|fim_prefix|>`, `<|fim_suffix|>`, `<|fim_middle|>`), com a documentação de 500 caracteres como comentário no início do prefixo. Exploratório: se o modelo Instruct não responder de forma utilizável, descarta-se e registra-se. |

**Regra de escolha da Fase 1.** O vencedor é a variante com mais tarefas resolvidas no dev. Só substitui A0 se ganhar
**pelo menos 3 tarefas líquidas** (de 43). Em empate, vence a mais simples (A0 < A1 < A2 < A3 < A4). O vencedor é
chamado de **P\***.

**Fase 2: treino com documentação no prompt (H3), no dev.**
- **T0:** LoRA r=16, 3 épocas, treinado nos 219 exemplos **sem** documentação (formato atual), avaliado no dev com P\*.
  Reproduz o descasamento atual.
- **T1:** LoRA r=16, 3 épocas, mesmos 219 exemplos, treinado **no formato de P\*** (com documentação e demais
  elementos de P\*), avaliado no dev com P\*.
- Hiperparâmetros, semente e dados iguais aos do adaptador principal; só muda o formato do prompt de treino.
- **Regra:** T1 é adotado se resolver pelo menos 3 tarefas líquidas a mais que T0 no dev. Se T1 for adotado, o
  adaptador final é treinado nos **262 exemplos** (inclui a v1.10.0) no formato de P\*.

**Fase 3: avaliação final nas 31 tarefas (uma execução por candidato).**
- **C1:** modelo-base 7B com P\* (sem adaptador). Sempre executado.
- **C2:** adaptador final treinado em P\* (só se T1 foi adotado).
- Comparam-se com as referências já reportadas (E0 sem adaptador 14, E0 + LoRA r=16 18, B2 25) pelo teste dos sinais
  pareado, reportando contagens e p sem correção e com correção para o número de comparações.

**Fase 4: porte do modelo (H4).**
- **C3:** Qwen3.8-27B (backend `QwenLocalBackend`, via `modellease`, provider `qwen38`) com P\*, sem adaptador, nas 31
  tarefas, uma execução; e no dev, para contexto. Só roda depois de a Fase 3 estar fechada, e se a memória livre da
  DGX permitir (piso de 100 GB). O 27B é lento (modelo denso); o tempo é registrado.

Número total de execuções nas 31 tarefas: **C1, C2 (condicional) e C3**, no máximo 3 mais as já existentes.

## 6. Critérios de leitura (definidos antes)

- "Melhora relevante": ganho de pelo menos 3 tarefas líquidas sobre a referência de mesma condição **e** mais
  ganhas que perdidas no pareamento. Menos que isso é reportado como "sem diferença distinguível de ruído".
- "Aproxima de B2": o candidato final com mais acertos nas 31 tarefas, quando chegar a 22 ou mais (a até 3 de B2),
  é descrito como "dentro de ruído de B2 em contagem". Abaixo disso, descreve-se a distância restante.
- Qualquer resultado, inclusive nulo, é reportado. Não se executam variantes adicionais depois de ver as 31 tarefas.

## 7. Orçamento e ordem

| Passo | Estimativa de GPU | Observação |
|---|---|---|
| Implementação (variantes de prompt, FIM, carregador de dev, execução) | nenhuma | sem uso de GPU; com testes |
| Fase 1 (5 variantes, dev) | ~30 a 40 min | 43 tarefas, até 3 tentativas cada |
| Fase 2 (T0 e T1 + avaliação no dev) | ~1 h 15 min | dois treinos de ~27 min |
| Fase 3 (treino final condicional + 1 a 2 avaliações) | ~45 a 60 min | |
| Fase 4 (27B) | ~1 a 2 h | subida do contêiner + geração lenta |

Execução sequencial, um trabalho por vez, via `modellease`, com `warp-cli` desconectado e checagem de memória antes de
cada lançamento. Qualquer falha de recurso compartilhado (por exemplo, falta de memória) não é repetida sem autorização.
Janela alvo: concluir as Fases 1 a 3 até 2/11 e a Fase 4 até 4/11, antes do ponto de controle de 5/11.

## 8. Ameaças à validade deste plano (declaradas)

- **Dev pequeno (43):** diferenças de 1 a 3 tarefas estão no ruído; por isso o limiar de 3 tarefas líquidas e o desempate pelo
  mais simples.
- **Dev diferente da avaliação:** versão 1.10.0 contra 2.0.0, com sobreposição de API de apenas 4 de 43 exemplos; uma variante boa no dev
  pode não transferir. As 31 tarefas são o teste de transferência.
- **Seleção em duas fases:** o P\* é escolhido no dev e reusado na Fase 2, o que encadeia as escolhas; declarado.
- **Interação H1 e H3:** treinar no formato de P\* muda dois fatores de uma vez (documentação e contexto à direita, se P\* os incluir);
  não se separam seus efeitos individuais.
- **Verificador estrito:** respostas equivalentes mas diferentes na forma continuam reprovadas; a métrica mede fidelidade à referência.
- **Um modelo-base, um domínio, uma semente de treino.**

## 9. Entregas

Script de execução e de classificação por fase; telemetria arquivada em `resultados/melhoria_2026-10/` (JSONL,
manifestos); README com condições; texto no Cap. 6a (seção "Extensões exploratórias") e nas Conclusões; registro no `decisionlog`.

## 10. Registro de desvios

- **30/10/2026 (antes de qualquer execução do plano):** esclarecimentos de implementação, sem alterar hipóteses, regras de
  adoção nem o conjunto de avaliação. (1) A4 (FIM) roda **uma única tentativa**, pois é determinística e não admite histórico de
  falhas; por isso A4 é comparada com A0 pela métrica final, o que é conservador contra A4, e também reportada pela 1ª tentativa.
  (2) O dev tem 43 tarefas (confirmado); com o limite de 500 caracteres, 23 têm a documentação cortada, e com 1500, 6.
  (3) A0 usa exatamente o prompt de E0/B2 (testado). (4) O contexto à direita usa os primeiros 1500 caracteres após o cursor.
  (5) Código: `save/bracos/variantes.py`, `save/experimentos/melhoria.py`, `scripts/melhoria_fase1.py`, `tests/test_melhoria.py`.
- **30/10/2026, resultado da Fase 1 (dev, 43 tarefas; telemetria em `resultados/melhoria_2026-10/`, execuções 01 a 05):**
  A0 = 10, A1 = 13, A2 = 10, A3 = 13, A4 = 14 resolvidas. Pareadas contra A0: A1 +5/−2, A2 +1/−1, A3 +5/−2, A4 +7/−3
  (líquido +3, 0, +3, +4). Pela regra registrada (mais resolvidas, limiar de 3 líquidas), **P\* = A4 (FIM)**. Observações:
  A4 não se distingue de A1 e A3 por margem (A4 contra A3: +5/−4); 16 das 43 gerações de A4 chegaram ao limite de 128 tokens
  porque o modelo continua escrevendo código depois da expressão, e o verificador aceita a resposta quando a expressão correta
  aparece como candidato (mesma heurística de extração aplicada a todas as variantes); A2 (documentação maior) não ajudou sozinha.
- **30/10/2026, esclarecimento da Fase 2 (antes de qualquer execução dela):** como P\* é um formato FIM bruto, T0 (adaptador
  treinado no formato de chat sem documentação) avaliado em FIM é um ponto de comparação fraco. Para não favorecer T1, a regra de
  adoção passa a comparar T1 contra o **maior** entre T0 e o modelo-base com P\* (A4, 14 no dev): T1 só é adotado se resolver pelo
  menos 3 tarefas líquidas a mais que esse maior valor. O treino de T1 usa o formato FIM com a documentação de 500 caracteres,
  a resposta terminada por `<|endoftext|>` e perda só sobre a resposta, com os mesmos hiperparâmetros (r=16, 3 épocas).
- **30/10/2026, resultado da Fase 2 (dev, 43 tarefas; execuções 06 e 07):** T0 (chat, sem documentação, 219 exemplos, perda final 0,026) = 15;
  T1 (FIM com documentação, 215 exemplos, perda final 0,077) = 23; modelo-base com A4 = 14. T1 contra o base: +9 ganhas e 0 perdidas;
  T1 contra T0: +8 líquidas. Regra registrada (T1 contra o maior entre T0 e o base, limiar de 3): 23 − 15 = **+8, T1 é adotado**.
  Em T1 nenhuma geração chegou ao limite de tokens (o treino ensinou o modelo a parar após a expressão), contra 14 a 17 truncadas
  em A4 e T0. Ressalvas: dev com 43 tarefas e uma execução; a v1.10.0 compartilha poucas APIs com o treino (4 de 43), mas as
  documentações de APIs são parecidas entre versões; o ganho conjunto de formato e treino não separa os efeitos individuais.
- **30/10/2026, Fase 3 (esclarecimento antes de rodar):** C2 é treinado em **todos os exemplos com documentação**, isto é, 258 dos 262
  (4 não têm documentação e são descartados no formato FIM), com os mesmos hiperparâmetros de T1 (r=16, 3 épocas, semente 0). C1 e C2
  são avaliados nas 31 tarefas com A4 (documentação de 500 caracteres), **uma execução cada**.
- **30/10/2026, resultado da Fase 3 (31 tarefas, uma execução cada; execuções 08 e 09):** C1 (base 7B + A4) = **11**; C2 (adaptador final em FIM com
  documentação, 258 exemplos, perda final 0,0018) = **19**. Pareamentos (ganhas/perdidas, teste dos sinais bicaudal, sem correção): C2 contra C1
  8/0 (p = 0,008); C2 contra E0 sem adaptador (14) 8/3 (p = 0,23); **C2 contra E0 + LoRA r=16 (18) 5/4 (p = 1)**; C2 contra E + LoRA (11) 8/0 (p = 0,008);
  C2 contra as 23 tarefas que B2 resolve de forma estável 2/6 (p = 0,29). Pelos critérios do item 6: contra a melhor referência anterior (E0 + LoRA, 18)
  o ganho é de **uma tarefa líquida, abaixo do limiar de 3, sem diferença distinguível de ruído**; C2 não chega a 22, portanto **não está dentro de ruído de B2**
  (19 contra 25). O ganho do dev (T1 23 de 43 contra 14 do base) não se transferiu como ganho sobre o pipeline anterior: no dev o pipeline de comparação (T0)
  estava descasado (chat treinado, FIM avaliado), enquanto nas 31 tarefas a referência E0 + LoRA usa o mesmo formato de chat em treino e avaliação.
  Nenhuma geração de C2 chegou ao limite de tokens (5 de 31 em C1). C1 mostra que o formato FIM sozinho não ajuda nas 31 tarefas (11 contra 14 de E0 base).
- **30/10/2026, desvio antes da Fase 4:** o formato FIM (P\* = A4) é próprio do Qwen2.5-Coder e não se aplica ao Qwen3.8-27B (modelo generalista, sem FIM
  garantido). Para C3, usa-se a **melhor variante de chat** da Fase 1 (A1 e A3 empatadas com 13 no dev; por desempate, a mais simples, **A1**: contexto à
  direita, documentação de 500 caracteres), com o 27B sem adaptador, uma execução nas 31 tarefas. O 27B é de raciocínio: usa-se o limite de saída
  ampliado e o raciocínio desligado quando o gabarito do modelo permitir; o que for feito é registrado no manifesto da execução.
- **30/10/2026, resultado da Fase 4 (execuções 10 e 11; 27B com A1, raciocínio desligado, sem adaptador, temperatura 0 e semente 0):** dev = 26 de 43
  (contexto); **C3 nas 31 tarefas, uma execução = 22**. Pareamentos (ganhas/perdidas, p bicaudal sem correção): C3 contra E0 sem adaptador (14) 9/1 (p = 0,021);
  contra E0 + LoRA (18) 7/3 (p = 0,34); contra C2 (19) 4/1 (p = 0,38); contra as 23 tarefas que B2 resolve de forma estável 3/4 (p = 1). Pelo item 6, **C3 chega a 22
  e é descrito como dentro de ruído de B2 em contagem** (22 contra 25 em média). 19 das 23 tarefas estáveis de B2 foram resolvidas por C3; 1 tarefa foi resolvida por C3 e
  por B2 em nenhuma rodada. Nenhuma geração truncada. Tempo: 53 s para as 49 tentativas (1,1 s por tentativa), via servidor SGLang. Limites: uma execução determinística,
  sem variação medida; o 27B é outro modelo (outra família e quantização NVFP4), não um adaptador do 7B; a possível contaminação do benchmark em modelos mais novos não foi
  medida; o raciocínio foi desligado (não se testou com raciocínio).

