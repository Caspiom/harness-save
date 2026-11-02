# Plano pré-registrado: tentativa de subir o recall do recuperador próprio (01/11/2026)

**Status:** registrado ANTES de qualquer execução deste plano; o hash do commit é a prova de que as regras precedem os resultados.
Desvios entram em "Registro de desvios", em commits novos. Continua `PLANO-recuperador-proprio-2026-10-31.md` (P3: *recall*@3 0,488 no dev e 0,548 nas 31; jusante 67 contra BM25 63 e exata 82).

## 1. Pergunta

O *recall*@3 do P3 (0,548) deixa quase metade das tarefas sem a API-alvo no topo 3, e a jusante isso limita o ganho a +4. **Pergunta:** mais épocas, negativos difíceis melhores e mais documentos no *prompt* (k = 5) elevam o *recall* e o desempenho a jusante?
Pedido do usuário após o resultado do plano anterior. Extensão exploratória; mesmo protocolo (escolha no dev, 31 tarefas uma vez por candidato final).

## 2. Variantes (todas pré-registradas; escolha só no dev)

Base idêntica ao P3 (Qwen3-Embedding-0.6B + LoRA r = 16, lote 16, lr 1e-4, mesmos dados), exceto:
| Id | Mudança |
|---|---|
| V0 | Réplica do P3 (3 épocas); sai de graça do V1 (instantâneo na época 3). |
| V1 | **5 épocas**, com avaliação no dev ao fim das épocas 3, 4 e 5. |
| V2 | 3 épocas, **dois negativos difíceis por exemplo**: o do BM25 (como no P3) **mais um irmão**: documento aleatório do mesmo pacote (três primeiros segmentos da chave) e API diferente da positiva. |

**Escolha no dev:** a configuração (V1 na época com maior *recall*@3 no dev, ou V2) de maior *recall*@3 no dev; empate: a menos cara (menos épocas, depois V1). Só vence se superar V0 no dev por ≥ 2 tarefas (≥ 0,047); senão, a configuração final é a do P3 (3 épocas, padrão).
**Final:** a configuração escolhida é treinada **uma vez** para a avaliação (2.0.0) e salva o ranking completo (top-10) dos dois conjuntos.

## 3. Medidas e regras (fixadas antes)

- *Recall*@3, @5, MRR no dev (43) e nas 31 tarefas.
- **Jusante (inferência apenas), nas 31 tarefas:** a configuração final com **k = 3 e k = 5** (documentos de 350 caracteres, mesmo *prompt*), 4 adaptadores existentes (1,5B, 7B Instruct, 7B base, 14B): 8 execuções. k é **reportado nos dois valores**, não escolhido pelo resultado.
- **"Recupera":** soma (k = 3 ou k = 5) ≥ 71 (BM25 + 8 = 63 + 8) e mais ganhas que perdidas contra o BM25; **"próximo do teto"**: ≥ 74 (exata = 82). Referências: P3 k = 3 = 67.
- Reporta-se qualquer resultado, inclusive nulo. Nenhuma variante adicional depois de ver as 31 tarefas.

## 4. Orçamento e ordem

O treino completo anterior levou ≈ 5,5 h para os dois conjuntos. Estimativa: V1 (5 épocas, dev) ≈ 3 h, V2 (dev) ≈ 2 h, final da escolhida ≈ 2 a 3 h, jusante ≈ 40 min; ≈ 8 h no total, sequencial, via `modellease`, com *checkpoint* por época, *heartbeat* com porcentagem a cada 5 min e sem repetição automática após falha de recurso. `nvidia-smi`/`docker ps` antes (Qwen3.8 derrubado).

## 5. Ameaças à validade

Uma semente por configuração; diferença de duas tarefas no dev (43) está no ruído; premissa de índice do plano anterior; k = 5 aumenta o *prompt* e pode inserir mais ruído.

## 6. Registro de desvios


- **02/11/2026, execução e desvio de código:** a primeira passagem do executor falhou ao ler `dev["V2"]["3"]` (chave inteira na memória, texto depois de gravada em JSON) **depois** de V1 e V2 terem sido treinados e salvos em `v2_dev.json`; a retomada leu o arquivo e seguiu sem refazer o dev. O servidor do Qwen3.8 subiu durante a execução e foi derrubado com autorização do usuário antes do treino final.
- **02/11/2026, resultado no dev (43; `v2_dev.json`):** V0 (réplica do P3, época 3 do V1) **18 acertos** (*recall*@3 0,419); V1 época 4 **21** (0,488); V1 época 5 **20** (0,465); V2 (negativo irmão) **18** (0,419). Regra: superar V0 por ≥ 2 tarefas → **escolhida V1@4** (+3). **Ruído:** a réplica deu 18, e o P3 original (mesma receita, 3 épocas) tinha dado 21; a diferença de uma execução para outra é de ≈ 3 tarefas no dev, do tamanho do "ganho" de V1@4. O negativo irmão não ajudou.
- **02/11/2026, resultado final (V1@4, 4 épocas, 10.263 pares; `v2_final.json`, `v2_top10_final.json`):** nas 31 tarefas *recall*@3 **0,548** (17 acertos; igual ao P3), *recall*@5 **0,613**, MRR **0,547** (P3: 0,485).
  **Jusante (inferência; `final-recproprio2-V1@4-<k>-<adaptador>`):** k = 3: 1,5B **16**, 7B Instruct **17**, 7B base **19**, 14B **19** (soma **71**); k = 5: **14, 18, 19, 19** (soma **70**). Referências: BM25 63; P3 anterior (k = 3) 67; exata 82.
  **Contra o BM25 (ganhas/perdidas):** k = 3: 4/1, 3/1, 3/1, 1/0 (total 11/3, teste dos sinais sobre as 14 discordâncias p = 0,057); k = 5: 2/1, 3/0, 3/1, 1/0 (total 9/2, p = 0,065). Contra o P3 anterior (k = 3): 6 ganhas e 2 perdidas.
  **Leitura pela regra registrada:** "recupera" (soma ≥ 71 e mais ganhas que perdidas): **k = 3 sim, no limiar exato (71; 11 > 3)**; k = 5 não (70). "Próximo do teto" (≥ 74): **não** (nenhum; faltam 11 para a exata, 82). k = 5 não ajudou (um adaptador perde 2 tarefas, três ficam iguais ou ganham pouco).
  **Ressalvas:** o resultado está **no limiar** da regra (71 de 71) e a escolha do V1@4 no dev (+3) tem o tamanho do ruído observado entre réplicas (3); o *recall*@3 nas 31 é igual ao do P3 (0,548), e a diferença a jusante (71 contra 67) vem de a ordem dos documentos mudar (MRR 0,547 contra 0,485), não de mais acertos no topo 3; os p combinados somam as quatro execuções sobre as mesmas 31 tarefas (não são independentes); uma semente por configuração; premissa de índice do plano anterior.
