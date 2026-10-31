# Plano pré-registrado: treino com documentos recuperados, modelo-base para FIM e ajuste fino do 14B (31/10/2026)

**Status:** registrado ANTES de qualquer execução deste plano; o hash do commit é a prova de que as regras precedem os resultados.
Desvios entram na seção "Registro de desvios", em commits novos.

## 1. Pergunta e posição

Três ideias que sobraram do ciclo anterior (`PLANO-fixacao-e-filtro-2026-10-30.md`):
- **Parte R (treino com recuperação):** a documentação recuperada (BM25, recall@3 de 0,26) piorou todos os adaptadores treinados com a documentação exata (105 → 63 na soma). Um adaptador **treinado com documentos recuperados**, no mesmo formato do uso, recupera o desempenho?
- **Parte B (modelo-base em vez de Instruct):** o formato de preenchimento no meio (FIM) é nativo do modelo **base** do Qwen2.5-Coder; usamos até aqui as versões Instruct.
- **Parte G (14B):** o ajuste fino de um modelo intermediário (Qwen2.5-Coder-14B-Instruct, Apache-2.0) fica entre o 7B ajustado (19) e o 27B sem treino (22)?

Extensão exploratória posterior à decisão (a decisão "E perde para B2" não é reaberta). Mesmo protocolo dos planos anteriores: verificador de correspondência estrutural, execução determinística, dev na 1.10.0 (43 tarefas), avaliação final nas 31 tarefas (2.0.0),
formato FIM, LoRA r=16/alpha 32/3 épocas/lr 2e-4 (receita T1 e C2), no máximo uma execução final por candidato. Todas as execuções abaixo são candidatas pré-registradas, exceto onde marcado como condicional.

## 2. Parte R: treino com documentos recuperados

**Escolha da configuração de recuperação (no dev, antes de treinar):** compara-se, por **recall@3 da API-alvo nas tarefas do dev**, quatro consultas BM25 sobre a documentação da versão do dev (1.10.0): (a) últimos 800 caracteres do contexto à esquerda (a usada na Parte C);
(b) esquerda 800 + direita 400 (primeiros caracteres do contexto à direita); (c) esquerda 400 + direita 400; (d) esquerda 800 + direita 400, com **k = 5** documentos em vez de 3. Vence a de maior recall; empate, a mais simples (a < b < c < d). Fixa-se também o corte de 350 caracteres por documento.
A configuração escolhida é aplicada **sem alteração** às 31 tarefas (documentação da 2.0.0) e ao treino.

**Treino:** para cada exemplo de treino, recuperam-se os documentos da **versão do próprio exemplo** pela configuração escolhida (a API-alvo entra entre eles apenas quando a recuperação a encontra; não se injeta o documento exato). Formato FIM com a documentação recuperada como comentário; 1,5B-Instruct (dev: 215 exemplos, final: 258),
mesma receita. **Avaliação:** dev e 31 tarefas, com documentos recuperados pela mesma configuração.

**Referências já medidas:** adaptador treinado com documentação exata e avaliado com a recuperada (X: 1,5B 11, 7B 13 nas 31); o mesmo adaptador com a documentação exata (U, o teto: 19 e 19); 1,5B controle e fixado.
**Leituras:** "recupera" se o adaptador treinado com recuperação resolver **3 ou mais líquidas** a mais que X nas 31, com mais ganhas que perdidas; "próximo do teto" se chegar a **U − 2 ou mais** (17 ou mais para o 1,5B).
**Condicional:** se "recupera" no 1,5B, treina-se também o **7B** com recuperação (258 exemplos, final apenas) e avalia-se uma vez nas 31 tarefas.

## 3. Parte B: modelo-base em vez de Instruct

Modelos **Qwen2.5-Coder-1.5B** e **Qwen2.5-Coder-7B** (base, Apache-2.0). Para cada um, quatro execuções, todas candidatas: base sem adaptador (dev e 31 tarefas, A4) e base com LoRA na receita T1/C2 (dev com 215 exemplos, 31 tarefas com 258), documentação **exata** de 500 caracteres.
Referências do Instruct: 1,5B sem adaptador (dev 9, final 9) e ajustado (19, 19); 7B sem adaptador com A4 (final 11) e ajustado (T1 23 no dev, C2 19 nas 31).
**Leitura:** o base ajustado é "relevante" se superar o Instruct ajustado do mesmo tamanho por **3 ou mais líquidas** nas 31, com mais ganhas que perdidas; reporta-se também o base sem adaptador (o FIM nativo deveria elevar esse ponto).

## 4. Parte G: ajuste fino do 14B

**Qwen2.5-Coder-14B-Instruct:** sem adaptador (dev e 31 tarefas, A4) e com LoRA na receita T1/C2 (dev 215, final 258), documentação exata. Referências: 7B ajustado (T1 23 no dev, C2 19 nas 31), 27B sem treino (26 no dev, 22 nas 31), B2 25.
**Leitura:** o 14B ajustado é "relevante" se resolver **22 ou mais** nas 31 tarefas ou **3 ou mais líquidas** a mais que C2 (19) com mais ganhas que perdidas; "competitivo com o 27B" se resolver **20 ou mais**. Treino estimado em ≈ 1,1 h (dev) e ≈ 1,3 h (final), com a taxa medida do 7B multiplicada por ≈ 2.

## 5. Regras comuns

- Escolhas no dev; as 31 tarefas só entram na avaliação final, uma execução por candidato; nada é ajustado olhando as 31. Teste dos sinais bicaudal, sem e com correção para o número de comparações de cada parte; contagens absolutas.
- **Multiplicidade:** as 31 tarefas já foram usadas em seis planos; as comparações cumulativas aumentam a chance de acaso favorável, e a leitura do texto será conservadora.
- Qualquer resultado, inclusive nulo, é reportado. Não se executam variantes adicionais depois de ver as 31 tarefas.

## 6. Orçamento e ordem (hoje é 31/10; controle em 5/11)

| Passo | GPU estimada |
|---|---|
| Escolha da recuperação (CPU) e downloads (1,5B base ≈ 3 GB, 7B base ≈ 15 GB, 14B Instruct ≈ 30 GB) | nenhuma |
| Parte R, 1,5B: 2 treinos (dev e final) e 2 avaliações | ≈ 1,3 h |
| Parte R, 7B (condicional): 1 treino e 1 avaliação | ≈ 0,7 h |
| Parte B: 1,5B e 7B base, com e sem adaptador (4 treinos, 8 avaliações) | ≈ 2,4 h |
| Parte G: 14B, 2 treinos e 4 avaliações | ≈ 2,6 h |

Um trabalho de GPU por vez, via `modellease`; **checar `nvidia-smi` e `free` antes de cada lançamento**: um servidor do Qwen3.8-27B costuma reaparecer residente (≈ 61 GB) e causou falta de memória em treino anterior; **derrubá-lo exige autorização do usuário**, e o 14B (≈ 30 GB) só cabe com ele derrubado.
Treino com *checkpoint* e sincronização; execuções retomáveis; heartbeat de 5 minutos por trabalho; sem repetição automática após falha de recurso compartilhado.

## 7. Ameaças à validade (declaradas)

- **Recuperação fraca** (recall baixo mesmo com a melhor consulta): o adaptador treinado com ela aprende a viver sem a API certa; o ganho possível é limitado pelo recall.
- **Uma semente e uma execução por configuração;** 31 e 43 tarefas; diferenças de uma a três tarefas estão no ruído.
- **Base contra Instruct:** o modelo-base não segue instruções; o formato FIM bruto não depende disso, mas o resultado vale só para este formato.
- **14B:** mesma receita, sem ajuste de hiperparâmetros por tamanho; um modelo e uma semente.
- **Licenças:** os modelos novos são Apache-2.0.

## 8. Entregas

Scripts de escolha de recuperação, treino com recuperação e execução; telemetria em `resultados/melhoria_2026-10/` e `resultados/recuperacao_treinada_2026-10/`; texto no Cap. 6a e nas Conclusões; revisão independente dos números antes do fechamento; registro no `decisionlog`.

## 9. Registro de desvios

- **31/10/2026, escolha da consulta de recuperação no dev (antes de qualquer treino com ela; `resultados/recuperacao_treinada_2026-10/escolha_recuperacao_dev.json`, `scripts/escolher_recuperacao.py`):**
  recall da API-alvo nas 43 tarefas do dev: (a) esquerda 800, k = 3: **0,186** (8/43); (b) esquerda 800 + direita 400, k = 3: **0,233** (10/43); (c) esquerda 400 + direita 400, k = 3: 0,163 (7/43); (d) esquerda 800 + direita 400, k = 5: 0,233 (10/43).
  **Escolhida: (b)** (empate com (d), vence a mais simples). O recall continua baixo (0,23), o que limita o ganho possível da Parte R, como já declarado.
- **31/10/2026, esclarecimento da referência X (antes de rodar a Parte R):** a referência "adaptador treinado com documentação exata e avaliado com a recuperada" (X: 1,5B 11, 7B 13 nas 31) foi medida com a consulta (a) da Parte C. Para comparação justa com a consulta escolhida (b),
  **X é refeita com (b)**, por inferência apenas, no 1,5B (dev e 31 tarefas, adaptadores `peq-1_5b-dev` e `peq-1_5b-final`); a regra de leitura passa a usar o X refeito. O X da Parte C permanece registrado como medida anterior.
- **31/10/2026, incidente de código (não de infraestrutura):** ao adicionar o formato `fimrec` ao `treinar.py`, deixei um `import` local de `Path` dentro de `main`, o que quebrou os treinos em FIM normal (`UnboundLocalError`); a fila das Partes B e G caiu ao iniciar o primeiro treino do 1,5B base
  (as duas avaliações sem adaptador já haviam saído). A Parte R, que passa pelo ramo corrigido, não foi afetada. Correção e teste de regressão no *commit* `84a9c4a`; a fila foi relançada sem repetir as avaliações existentes. Nenhum resultado foi alterado.
- **31/10/2026, resultado da Parte R (1,5B; execuções em `resultados/melhoria_2026-10/`, nomes `*-x-recb-1_5b` e `*-rec-1_5b`; adaptadores `rec-1_5b-dev` e `rec-1_5b-final`, treinados com documentos recuperados pela consulta (b), perda final 0,085 e 0,002):**
  **Dev (43):** X (treino com documento exato, uso com recuperação) 14; **treinado com recuperação 13**; teto (documento exato no treino e no uso) 19. **31 tarefas:** X **13**; **treinado com recuperação 12**; teto **19**.
  Pareamentos (ganhas/perdidas, p): treinado com recuperação contra X: dev 1/2 (1,0), 31 tarefas 2/3 (1,0); contra o teto: dev 0/6 (0,031), 31 tarefas 0/7 (0,016).
  **Pela regra registrada, não "recupera" (ficou 1 abaixo de X, e não 3 acima) e não está "próximo do teto" (17 ou mais).** O 7B condicional **não** é treinado. Ou seja, treinar com os documentos recuperados **não recuperou o desempenho** perdido em relação à documentação exata: o limite é o **recall da recuperação** (0,23), e não o descasamento de formato.
  Ressalvas: um modelo, uma semente, 31 e 43 tarefas; a consulta BM25 é simples e outra recuperação (por exemplo, por modelo de *embeddings* ou índice de exemplos de uso) não foi testada.
- **31/10/2026, resultado da Parte B para o 1,5B (execuções `*-base-1_5b-noad` e `*-base-1_5b-ft`):** modelo-base **sem adaptador** com A4: **dev 7, 31 tarefas 6**, abaixo do Instruct sem adaptador (9 e 9): o FIM nativo do base **não** elevou esse ponto.
  **Base com LoRA** (receita T1/C2): **dev 22, 31 tarefas 18**, contra Instruct com LoRA 19 e 19. **Leitura pela regra registrada:** o base ajustado **não** é "relevante" nas 31 tarefas (18 contra 19; é preciso 3 líquidas a mais), embora o dev mostre +3 (22 contra 19), o que **não se reproduz** nas 31 tarefas.
  O estágio do 7B base e o do 14B **pararam na trava de memória** (servidor do Qwen3.8 residente, ≈ 61 GB), aguardando a autorização do usuário para o `qwen38-down`, conforme previsto neste plano.
- **31/10/2026, autorização e incidentes de fila (infraestrutura, sem efeito nos resultados):** o usuário autorizou derrubar o servidor do Qwen3.8 (`qwen38-down`: 116 GB livres) para os estágios do 7B base e do 14B. A primeira tentativa de retomar saiu na trava de memória por **falso positivo**
  (`pgrep -f` casava com a própria linha de comando do lançador); a trava passou a consultar o contêiner (`docker ps`). A fila retomou do 7B base, sem repetir as avaliações do 1,5B.
- **31/10/2026, resultados das Partes B (7B) e G (14B) (execuções `*-base-7b-noad`, `*-base-7b-ft`, `*-g14b-noad`, `*-g14b-ft` em `resultados/melhoria_2026-10/`; adaptadores `base-7b-*` e `g14b-*`; sem nenhuma falha de memória após o `qwen38-down`):**
  **31 tarefas:** 7B **base** sem adaptador **12**, **com LoRA 22** (12 ganhas e 2 perdidas contra o sem adaptador, p = 0,013); 14B Instruct sem adaptador **21**, **com LoRA 22** (3 ganhas e 2 perdidas contra o sem adaptador, p = 1).
  **Dev (43):** 7B base 9 → **23** (igual ao Instruct T1, 23); 14B 26 → **28**.
  **Contra C2 (7B Instruct ajustado, 19):** 7B base ajustado 3 ganhas e 0 perdidas (p = 0,25); 14B ajustado 3 ganhas e 0 perdidas (p = 0,25); 14B **sem** adaptador 4 ganhas e 2 perdidas (p = 0,69). **Contra o 27B sem treino (22):** 7B base ajustado 1/1 (p = 1); 14B ajustado 1/1 (p = 1); 14B sem adaptador 1/2 (p = 1).
  Contra as 23 tarefas estáveis de B2: 7B base ajustado 3/4 e 14B ajustado 3/4 (p = 1 em ambos). Nenhuma geração truncada; F1 de API (1ª tentativa) 0,80 e 0,83.
  **Leituras pela regra registrada:** **7B base ajustado: "relevante"** (22 nas 31, 3 líquidas a mais que o Instruct ajustado e mais ganhas que perdidas; mas **não se reproduz no dev**, onde empata com o Instruct, 23 e 23); **14B ajustado: "relevante" (22 ou mais) e "competitivo com o 27B"**, porém o **14B sem adaptador já resolve 21**: o ajuste acrescenta apenas uma tarefa líquida (p = 1).
  **1,5B (resultado anterior):** base ajustado 18 contra Instruct ajustado 19, não relevante. Ou seja, o modelo-base ajuda no 7B e não no 1,5B.
  **União (descritiva):** 7B base ajustado, 14B ajustado e 27B juntos resolvem 23 (oráculo). **Ressalvas:** uma semente e uma execução por configuração; 31 e 43 tarefas; mesma receita em todos os tamanhos; as 31 tarefas foram usadas em sete planos, de modo que o acaso favorável é mais provável.

