# Relatório da tarefa `contexto-longo`

**Retreino com contexto longo (Fase A adaptadores, Fase B recuperador com imports)**

_Gerado automaticamente a partir dos arquivos de resultado; as regras são as do plano pré-registrado. A interpretação (hipóteses, ressalvas) é feita depois pelo assistente e registrada no plano._

## Fase A: adaptadores retreinados com contexto longo (direita 8.000, esquerda 32.000)
| Adaptador | (a) exata, novo (ganhas/perdidas vs antigo) | (a) antigo (W2) | (b) recuperador, novo (g/p) | (b) antigo (W1r) |
|---|---|---|---|---|
| 1_5b | 18 (0/2) | 20 | 15 (1/2) | 16 |
| 7b-instruct | 21 (1/0) | 20 | 18 (0/1) | 19 |
| 7b-base | 24 (3/0) | 21 | 19 (1/2) | 20 |
| 14b | pendente | 23 | pendente | 20 |

- Fase A incompleta nesta data.

## Fase B: recuperador com os *imports* do arquivo na consulta

- Recuperador com *imports* ainda não terminou.

## Execução e proteções contra queda
- Início: ? · fim: ? · tentativas por queda: 0 (máx. 3)
- Plano pré-registrado: `docs/PLANO-contexto-longo-treino-2026-11-03.md` · log: `~/Projetos/TRM-Experimentos/logs/lng.log`
- Proteções: estado em `fila.json` (gravação atômica); tarefa retomável por etapa/*checkpoint*; serviço `tcc-fila` sobe sozinho após reinício; sem `qwen38-down` automático; *heartbeat* de 5 min.
- Eventos:
- (sem eventos)
