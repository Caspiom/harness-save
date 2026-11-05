# Relatório da tarefa `sementes-2`

**Mais sementes: 1,5B e 7B base (3,4); cenários A, B, C (14B separado em sementes-14b)**

_Gerado automaticamente a partir dos arquivos de resultado; as regras são as do plano pré-registrado. A interpretação (hipóteses, ressalvas) é feita depois pelo assistente e registrada no plano._

## Tarefas resolvidas (31) por semente de treino (semente:valor)
| Modelo | Cenário | Valores | n | média | dp | mín | máx | amplitude |
|---|---|---|---|---|---|---|---|---|
| 1_5b | exata, direita 1.500 | 0:19 1:15 2:19 3:15 4:18 | 5 | 17.2 | 2.0 | 15 | 19 | 4 |
| 1_5b | exata, direita 8.000 | 0:20 1:17 2:19 3:16 4:20 | 5 | 18.4 | 1.8 | 16 | 20 | 4 |
| 1_5b | recuperador V1@4, direita 8.000 | 0:16 1:13 2:15 3:14 4:15 | 5 | 14.6 | 1.1 | 13 | 16 | 3 |
| 7b-base | exata, direita 1.500 | 0:22 1:23 2:23 3:22 4:22 | 5 | 22.4 | 0.5 | 22 | 23 | 1 |
| 7b-base | exata, direita 8.000 | 0:21 1:23 2:24 3:22 4:23 | 5 | 22.6 | 1.1 | 21 | 24 | 3 |
| 7b-base | recuperador V1@4, direita 8.000 | 0:20 1:20 2:18 3:19 4:19 | 5 | 19.2 | 0.8 | 18 | 20 | 2 |
| 14b | exata, direita 1.500 | 0:22 | 1 | 22.0 | 0.0 | 22 | 22 | 0 |
| 14b | exata, direita 8.000 | 0:23 | 1 | 23.0 | 0.0 | 23 | 23 | 0 |
| 14b | recuperador V1@4, direita 8.000 | 0:20 | 1 | 20.0 | 0.0 | 20 | 20 | 0 |

- Soma das médias dos três modelos, cenário A: **61.6**.
- Soma das médias dos três modelos, cenário B: **64.0**.
- Soma das médias dos três modelos, cenário C: **53.8**.

## Execução e proteções contra queda
- Início: 2026-11-05 11:02:38 · fim: 2026-11-05 11:04:07 · tentativas por queda: 3 (máx. 6)
- Plano pré-registrado: `docs/PLANO-fechamento-experimental-2026-11-04.md` · log: `~/Projetos/TRM-Experimentos/fila/logs/sementes-2.log`
- Proteções: estado em `fila.json` (gravação atômica); tarefa retomável por etapa/*checkpoint*; serviço `tcc-fila` sobe sozinho após reinício; sem `qwen38-down` automático; *heartbeat* de 5 min.
- Eventos:
- 2026-11-04 16:27:03: iniciada (pid 3905144)
- 2026-11-04 20:04:44: processo morreu (queda/reinício); tentativa 1
- 2026-11-04 20:04:52: iniciada (pid 7069)
- 2026-11-04 20:48:23: processo morreu (queda/reinício); tentativa 2
- 2026-11-04 20:48:31: iniciada (pid 6728)
- 2026-11-04 20:52: PAUSA pedida pelo usuário (TCC em pausa); processo encerrado com SIGTERM, retoma do checkpoint
- 2026-11-05 09:46:03: iniciada (pid 2897982)
- 2026-11-05 10:23:22: processo morreu (queda/reinício); tentativa 3
- 2026-11-05 10:23:31: iniciada (pid 7054)
- 2026-11-05 10:23: REINÍCIO DA DGX detectado (kernel boot 10:23:17); fila recuperou sozinha; max_tentativas elevado a 6 (queda de máquina não é falha da tarefa)
- 2026-11-05 10:24: PAUSA por superaquecimento da DGX (desligamentos térmicos); processo encerrado, retoma do checkpoint
- 2026-11-05: guarda térmica implementada (pausa a 80 °C, retoma a 66 °C, log em fila/logs/termico.csv); retomada
- 2026-11-05 10:31:22: iniciada (pid 90194)
- 2026-11-05 10:35:55: PAUSA TÉRMICA a 84.2 °C (limite 80.0); retoma do checkpoint após resfriar
- 2026-11-05 10:36:12: iniciada (pid 104846)
- 2026-11-05 10:40:14: PAUSA TÉRMICA a 83.3 °C (limite 80.0); retoma do checkpoint após resfriar
- 2026-11-05 10:40:31: iniciada (pid 118046)
- 2026-11-05 10:44:33: PAUSA TÉRMICA a 83.3 °C (limite 80.0); retoma do checkpoint após resfriar
- 2026-11-05 10:44:50: iniciada (pid 131179)
- 2026-11-05 10:48:53: PAUSA TÉRMICA a 83.2 °C (limite 80.0); retoma do checkpoint após resfriar
- 2026-11-05 10:49:10: iniciada (pid 144424)
- 2026-11-05 10:53:12: PAUSA TÉRMICA a 80.7 °C (limite 80.0); retoma do checkpoint após resfriar
- 2026-11-05 10:53:29: iniciada (pid 157618)
- 2026-11-05 10:57:31: PAUSA TÉRMICA a 82.1 °C (limite 80.0); retoma do checkpoint após resfriar
- 2026-11-05 10:57:48: iniciada (pid 170780)
- 2026-11-05 11:02:21: PAUSA TÉRMICA a 85.4 °C (limite 80.0); retoma do checkpoint após resfriar
- 2026-11-05 11:02:38: iniciada (pid 185422)
- 2026-11-05 11:04: 14B separado em 'sementes-14b' (último da fila): os reinícios da DGX ocorreram durante o treino do 14B e a guarda térmica mostrou ciclos pausa/recarga sem progresso
