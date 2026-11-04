# Relatório da tarefa `variacao-sementes`

**Variação entre sementes de treino (1,5B e 7B base; cenários A, B, C)**

_Gerado automaticamente a partir dos arquivos de resultado; as regras são as do plano pré-registrado. A interpretação (hipóteses, ressalvas) é feita depois pelo assistente e registrada no plano._

## Tarefas resolvidas (31) por semente de treino
| Modelo | Cenário | semente 0 | semente 1 | semente 2 | média | amplitude | g/p das sementes 1 e 2 contra a 0 |
|---|---|---|---|---|---|---|---|
| 1_5b | exata, direita 1.500 | 19 | 15 | 19 | 17.7 | 4 | 1/5 e 3/3 |
| 1_5b | exata, direita 8.000 | 20 | 17 | 19 | 18.7 | 3 | 1/4 e 2/3 |
| 1_5b | recuperador V1@4, direita 8.000 | 16 | 13 | 15 | 14.7 | 3 | 0/3 e 1/2 |
| 7b-base | exata, direita 1.500 | 22 | 23 | 23 | 22.7 | 1 | 2/1 e 2/1 |
| 7b-base | exata, direita 8.000 | 21 | 23 | 24 | 22.7 | 3 | 2/0 e 3/0 |
| 7b-base | recuperador V1@4, direita 8.000 | 20 | 20 | 18 | 19.3 | 2 | 1/1 e 1/3 |

- **Maior amplitude observada: 4 tarefas**; amplitudes: [4, 3, 3, 1, 3, 2]. Regra: variação 'ocorre ≥ 3' se alguma amplitude ≥ 3 → **SIM**.
- Soma dos dois modelos no cenário A por semente: [41, 38, 42] (amplitude 4).
- Soma dos dois modelos no cenário B por semente: [41, 40, 43] (amplitude 3).
- Soma dos dois modelos no cenário C por semente: [36, 33, 33] (amplitude 3).

## Execução e proteções contra queda
- Início: 2026-11-04 13:35:06 · fim: 2026-11-04 15:37:01 · tentativas por queda: 0 (máx. 3)
- Plano pré-registrado: `docs/PLANO-variacao-entre-sementes-2026-11-04.md` · log: `~/Projetos/TRM-Experimentos/fila/logs/variacao-sementes.log`
- Proteções: estado em `fila.json` (gravação atômica); tarefa retomável por etapa/*checkpoint*; serviço `tcc-fila` sobe sozinho após reinício; sem `qwen38-down` automático; *heartbeat* de 5 min.
- Eventos:
- 2026-11-04 13:35:06: iniciada (pid 3260399)
