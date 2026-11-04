# Relatório da tarefa `contexto-longo`

**Retreino com contexto longo (Fase A adaptadores, Fase B recuperador com imports)**

_Gerado automaticamente a partir dos arquivos de resultado; as regras são as do plano pré-registrado. A interpretação (hipóteses, ressalvas) é feita depois pelo assistente e registrada no plano._

## Fase A: adaptadores retreinados com contexto longo (direita 8.000, esquerda 32.000)
| Adaptador | (a) exata, novo (ganhas/perdidas vs antigo) | (a) antigo (W2) | (b) recuperador, novo (g/p) | (b) antigo (W1r) |
|---|---|---|---|---|
| 1_5b | 18 (0/2) | 20 | 15 (1/2) | 16 |
| 7b-instruct | 21 (1/0) | 20 | 18 (0/1) | 19 |
| 7b-base | 24 (3/0) | 21 | 19 (1/2) | 20 |
| 14b | 23 (0/0) | 23 | 19 (0/1) | 20 |

- **Soma (a): 86** (antigo 84; regra de melhora: ≥ 87) → sem melhora (dentro do ruído ou pior); ganhas/perdidas 4/2, p = 0.69.
- **Soma (b): 71** (antigo 75; regra de melhora: ≥ 78 e mais ganhas que perdidas) → sem melhora; ganhas/perdidas 2/6, p = 0.29.

## Fase B: recuperador com os *imports* do arquivo na consulta
| Conjunto | recall@1 | recall@3 | recall@5 | recall@10 | MRR | referência V1@4 (recall@3) |
|---|---|---|---|---|---|---|
| dev | None | 0.442 | 0.558 | - | 0.423 | 0,488 |
| final | None | 0.581 | 0.613 | - | 0.55 | 0,548 |

- Regra ('melhor'): recall@3 nas 31 ≥ 0,648 e no dev ≥ 0,538 → não atende (dev 0.442; 31: 0.581).

**Jusante (adaptadores antigos, recuperador com *imports*, direita 8.000):** 1_5b 13, 7b-instruct 15, 7b-base 16, 14b 18 → soma **62** (referência W1r 75; regra: ≥ 78 e mais ganhas que perdidas) · ganhas/perdidas 0/13 (p = 0.00) → sem melhora.

## Execução e proteções contra queda
- Início: 2026-11-03 11:54:42 · fim: 2026-11-03 20:50:09 · tentativas por queda: 0 (máx. 3)
- Plano pré-registrado: `docs/PLANO-contexto-longo-treino-2026-11-03.md` · log: `~/Projetos/TRM-Experimentos/logs/lng.log`
- Proteções: estado em `fila.json` (gravação atômica); tarefa retomável por etapa/*checkpoint*; serviço `tcc-fila` sobe sozinho após reinício; sem `qwen38-down` automático; *heartbeat* de 5 min.
- Eventos:
- (sem eventos)
