# Plano pré-registrado: recuperador de documentação treinado (31/10/2026)

**Status:** registrado ANTES de qualquer execução deste plano; o hash do commit é a prova de que as regras precedem os resultados.
Desvios entram na seção "Registro de desvios", em commits novos.

## 1. Pergunta e posição

A recuperação de documentação por BM25 teve *recall* da API-alvo de apenas 0,23 a 0,26 e fez todos os adaptadores piorarem (105 → 63 na soma, `PLANO-fixacao-e-filtro-2026-10-30.md`);
treinar o gerador com a recuperação não corrigiu (`PLANO-recuperacao-treinada-14b-base-2026-10-31.md`). A recuperação é, portanto, o **elo mais fraco** do conjunto, e o gerador já está perto do teto do que o seu porte entrega.
**Pergunta:** um **recuperador treinado** (modelo pequeno de *embeddings*, ajustado para casar contexto de código com a documentação da API) eleva o *recall* e recupera o desempenho perdido em relação à documentação exata?

É a primeira peça do raciocínio "um modelo por etapa da *pipeline*": especializar só o elo em que as evidências mostram mais a ganhar. Extensão exploratória posterior à decisão (a decisão "E perde para B2" não é reaberta). Mesmo protocolo: dev na 1.10.0 (43 tarefas),
avaliação nas 31 tarefas (2.0.0), verificador de correspondência estrutural, execução determinística, uma execução por candidato.

## 2. Recuperadores (todos candidatos pré-registrados, sem seleção)

| Id | Descrição |
|---|---|
| R0 | **BM25** com a consulta (b) (esquerda 800 + direita 400 caracteres), k = 3: a referência. |
| R1a, R1b | **Densos, sem treino:** `BAAI/bge-small-en-v1.5` (33 M, MIT) e `BAAI/bge-base-en-v1.5` (110 M, MIT); *embedding* da consulta e dos documentos, similaridade por cosseno. |
| R2 | **Denso treinado** (a melhor base entre R1a e R1b **por *recall*@3 no dev**), treinado com os pares do item 3, com corpus não fixado. |
| R2p | O mesmo, treinado com o corpus **fixado na versão-alvo** (1.10.0 para o dev e 2.0.0 para a avaliação). |
| R3 | **Fusão por ordem recíproca (RRF, constante 60)** entre R0 e R2. |

Só se usam encoders de arquitetura padrão, **sem `trust_remote_code`** (não se executa código remoto de repositórios de modelos). Documento = nome da API + assinatura + descrição da versão (até 512 *tokens*); consulta = esquerda 800 + direita 400 caracteres.

## 3. Treino do recuperador (R2 e R2p)

- **Pares positivos:** (consulta do exemplo, documento da API-alvo do exemplo **na versão do próprio exemplo**), extraídos de: os exemplos reais de treino (215 para o dev, com a 1.10.0 retida; 258 para a avaliação) e o corpus decontaminado (R2: o corpus não fixado, 3.982 exemplos; R2p: o corpus fixado da versão-alvo, 1.503 para o dev e 1.627 para a avaliação, mais os reais).
  A decontaminação dos corpora (trechos de 30 *tokens* contra o dev e a avaliação) já vale; **nenhuma tarefa de dev ou de avaliação entra no treino**.
- **Perda:** InfoNCE com negativos intra-lote e **um negativo difícil por exemplo** (o melhor documento do BM25 diferente do positivo, da mesma versão); temperatura 0,05; AdamW, lr 2e-5, lote de 32, 3 épocas; semente 0; bf16 quando disponível.
- **Escolha da base de R2 e R2p:** a de maior *recall*@3 no dev entre R1a e R1b (empate: a menor).
- **Cobertura reportada antes de treinar:** quantas APIs da avaliação aparecem como positivos em R2 e em R2p (esperado: 0 e 9).
- Treino: minutos de GPU. Para o dev, os documentos e os pares excluem a 1.10.0; para a avaliação, excluem a 2.0.0 (exceto, em R2p, o corpus fixado da 2.0.0, que é a premissa da fixação).

## 4. Medidas

**Recuperação (diagnóstico principal):** *recall*@3, *recall*@5 e MRR da API-alvo, no dev (43) e nas 31 tarefas, para R0 a R3.
**Desempenho a jusante (inferência apenas, sem retreinar nada):** os adaptadores finais já existentes, **1,5B Instruct, 7B Instruct (C2), 7B base e 14B Instruct**, com os três documentos recuperados por cada retriever (350 caracteres cada, mesmo *prompt* da Parte C e da Parte R), nas 31 tarefas, tentativa única.
Referências já medidas: documentação **exata** (teto: 19, 19, 22 e 22), BM25 (a) da Parte C (1,5B 11, 7B 13; 7B base e 14B ainda sem medida) e BM25 (b) para o 1,5B (13). **R0 com consulta (b) é medido aqui para os quatro adaptadores** (esclarecimento: as medidas anteriores usaram a consulta (a)).
Total: 6 retrievers × 4 adaptadores = 24 execuções de inferência.

## 5. Leituras (fixadas antes)

- **Recuperador "melhor":** *recall*@3 nas 31 tarefas **0,15 ou mais acima de R0** e **0,45 ou mais** em termos absolutos.
- **"Recupera" (a jusante):** em um adaptador, o retriever resolve **3 ou mais líquidas** a mais que R0 com o mesmo adaptador, com mais ganhas que perdidas; **"próximo do teto"** se chegar a **teto − 2 ou mais**.
- Pareamento por teste dos sinais bicaudal, sem e com correção; contagens absolutas. Qualquer resultado, inclusive nulo, é reportado. Não se executam variantes depois de ver as 31 tarefas.
- **Multiplicidade:** as 31 tarefas já foram usadas em oito planos; a leitura será conservadora, e R2 e R2p são candidatos simultâneos (a comparação entre eles é descritiva).

## 6. Orçamento e ordem

| Passo | Recurso |
|---|---|
| Downloads (bge-small ≈ 0,3 GB, bge-base ≈ 0,5 GB) | rede |
| Recuperação sem treino (R0, R1a, R1b) no dev e nas 31 tarefas; construção dos pares | CPU e alguns minutos de GPU |
| Treino de R2 e R2p (dev e avaliação: 4 treinos de encoder) | ≈ 20 a 40 min de GPU |
| Inferência a jusante (24 execuções; 14B mais lento) | ≈ 1 h de GPU |

Um trabalho de GPU por vez, via `modellease`; checar `nvidia-smi` e `free` antes de cada lançamento (o servidor do Qwen3.8 reaparece; **derrubá-lo exige autorização**; os encoders e a inferência de 1,5B cabem ao lado, o 14B não);
execuções retomáveis, heartbeat de 5 minutos, sem repetição automática após falha de recurso compartilhado. Em *scripts* de fila, **não** usar `pgrep -f` para detectar processos cujo nome aparece na própria linha de comando.

## 7. Ameaças à validade (declaradas)

- **Generalização do recuperador:** as APIs da avaliação não aparecem como positivos em R2 (e só 9 de 25 em R2p); o ganho depende de o encoder aprender correspondência semântica, e não decorar APIs.
- **R2p é favorecido** pela cobertura de 9 das 25 APIs da avaliação; é reportado à parte.
- **Descasamento de formato** a jusante persiste (adaptadores treinados com um documento exato de 500 caracteres recebem três de 350); o teto de cada adaptador é a documentação exata.
- **Encoders gerais** (bge) não são específicos de código; um encoder de código pode ser melhor (não testado por exigir código remoto).
- **Uma semente, 31 e 43 tarefas;** diferenças de uma a três tarefas estão no ruído.

## 8. Entregas

Scripts de construção dos pares, treino e avaliação do recuperador e inferência a jusante; resultados em `resultados/recuperador_2026-10/` e telemetria em `resultados/melhoria_2026-10/`;
texto no Cap. 6a e nas Conclusões e, como trabalho futuro, a descrição do *pipeline* modular (recuperador, gerador, seletor); revisão independente dos números antes do fechamento; registro no `decisionlog`.

## 9. Registro de desvios
- **31/10/2026, resultado do estágio 1 (recuperação; `resultados/recuperador_2026-10/metricas.json` e `top3_*`; `scripts/recuperador_executar.py`):** base escolhida para R2 e R2p, por *recall*@3 no dev entre os densos sem treino: **bge-small** (R1a: 0,116; R1b: 0,093).
  **Cobertura de positivos de treino:** R2: **0 das 32 APIs do dev e 0 das 23 da avaliação**; R2p: **9 das 32 e 9 das 23**. Pares: R2 4.197 (dev) e 4.240 (avaliação); R2p 1.718 e 1.885. Perda de treino na última época: 1,27 a 1,28 (R2) e 1,82 (R2p).
  ***Recall*@3 (dev; 31 tarefas):** R0 BM25 **0,233; 0,258**; R1a 0,116; 0,226; R1b 0,093; 0,194; R2 0,140; **0,032**; R2p 0,209; **0,290**; R3 (RRF de R0 e R2) 0,209; **0,419**. ***Recall*@5 (31):** 0,355; 0,226; 0,226; 0,129; 0,355; 0,516. **MRR (31):** 0,277; 0,159; 0,170; 0,101; 0,267; 0,332.
  **Leitura pela regra registrada ("melhor": *recall*@3 ≥ 0,15 acima de R0 e ≥ 0,45 absoluto, nas 31):** **nenhum recuperador é "melhor"**: R3 chega a 0,419 (+0,161 sobre R0), abaixo do 0,45 absoluto; R2p (0,290) fica 0,03 acima de R0.
  **Observações:** (1) os densos sem treino e o R2 ficam abaixo do BM25 (R2 quase nada nas 31 tarefas: 1 acerto), o que indica que o ajuste com ≈ 4 mil pares não generaliza a APIs não vistas; (2) o ganho de R3 nas 31 tarefas **não se reproduz no dev** (0,209 contra 0,233 do BM25); (3) R2p tem os mesmos 9 APIs de avaliação cobertos como positivos de treino, de modo que seu *recall* nas 31 tarefas vem, em boa parte, da cobertura.
  A inferência a jusante (24 execuções) segue como pré-registrada.
- **31/10/2026, resultado da inferência a jusante (24 execuções, `final-recup-<recuperador>-<adaptador>` em `resultados/melhoria_2026-10/`; `scripts/recuperador_jusante.py`; sem falha de memória, servidor do Qwen3.8 derrubado):**
  **Tarefas resolvidas nas 31 (adaptador: teto com documentação exata | R0 BM25, R1a, R1b, R2, R2p, R3):** 1,5B Instruct: 19 | 13, 13, 13, 11, 12, 13; 7B Instruct (C2): 19 | 15, 13, 17, 15, 16, 16; 7B base: 22 | 17, 15, 18, 20, 17, 18; 14B Instruct: 22 | 18, 17, 17, 17, 18, 18.
  **Soma dos quatro adaptadores:** documentação exata **82**; R0 **63**; R1a 58; R1b **65**; R2 63; R2p 63; R3 **65**. Nenhum recuperador recupera a perda de ≈ 19 tarefas em relação à documentação exata, e as diferenças entre recuperadores (58 a 65) estão no ruído.
  **Pelas regras registradas ("recupera": 3 ou mais líquidas sobre R0 com o mesmo adaptador e mais ganhas que perdidas; "próximo do teto": teto − 2 ou mais):** das 20 comparações contra R0, **uma** atende as duas leituras: **R2 com o 7B base (20 contra 17; 3 ganhas e 0 perdidas, p = 0,25; 20 é teto − 2)**,
  justamente o recuperador de **menor *recall*** (1 acerto em 31): atribuir esse resultado à recuperação seria um erro; é uma flutuação. Demais pareamentos de R3 contra R0: 1,5B 3/3; 7B Instruct 4/3; 7B base 3/2; 14B 1/1.
  **Análise descritiva (não pré-registrada), soma dos quatro adaptadores:** a taxa de acerto nas tarefas em que o top-3 **contém** a API-alvo e nas que **não contém**: R0 0,50 contra 0,51 (8 tarefas com acerto); R1a 0,50 contra 0,46; R1b 0,67 contra 0,49; R2 0,25 contra 0,52 (1 tarefa); R2p 0,50 contra 0,51; **R3 0,71 contra 0,39** (13 tarefas com acerto).
  Ou seja, para quase todos os recuperadores, ter a API certa entre os três documentos **não** elevou a taxa de acerto; só no R3, o de maior *recall*, a diferença aparece, e o conjunto de tarefas em que ele acerta é diferente (confusão de seleção). A leitura mais prudente é que a perda de 82 para ≈ 63 vem de o documento exato ser um caso favorável (documento correto, em primeiro e único, no formato do treino), e não apenas de achar a API certa entre três.
  **Conclusão do plano:** o recuperador treinado com ≈ 4 mil pares **não** é melhor que o BM25 pela regra do *recall*, e a inferência a jusante **não** mostra recuperação do desempenho; o único resultado que atende a regra a jusante é artefato (R2 com o 7B base). O *pipeline* modular com recuperador próprio fica como **trabalho futuro**, com mais dados e um encoder específico de código.
  **Ressalvas:** uma semente; 31 tarefas; diferenças de uma a três tarefas estão no ruído; adaptadores treinados com um documento exato de 500 caracteres recebendo três de 350; as 31 tarefas foram usadas em oito planos (o protocolo e sete extensões).

