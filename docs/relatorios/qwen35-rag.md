# Relatório da tarefa `qwen35-rag`

**Qwen3.5-9B sem treino no cenário real (documentos recuperados) — P1**

_Gerado automaticamente a partir dos arquivos de resultado; as regras são as do plano pré-registrado. A interpretação (hipóteses, ressalvas) é feita depois pelo assistente e registrada no plano._

## P1: Qwen3.5-9B sem treino com documentos recuperados (V1@4, top 3)
| Conjunto | Resolvidas | 1ª tentativa | Truncadas | Maior prompt | N1 exata (g/p) | Melhores locais com recuperação |
|---|---|---|---|---|---|---|
| dev | 11/43 | 10 | 0 | 11821 | 18 (g/p 1/8) | n/a |
| final | 13/31 | 13 | 0 | 10365 | 24 (g/p 0/11) | 14B e 7B base: 20 cada (W1r) |

- Regra: ≥ 22 nas 31 = iguala ou supera os melhores locais com recuperação (20) → **não atende** (13).

## Execução e proteções contra queda
- Início: 2026-11-04 12:47:27 · fim: 2026-11-04 13:03:32 · tentativas por queda: 0 (máx. 2)
- Plano pré-registrado: `docs/PLANO-qwen35-9b-rag-e-ajuste-2026-11-04.md` · log: `~/Projetos/TRM-Experimentos/fila/logs/qwen35-rag.log`
- Proteções: estado em `fila.json` (gravação atômica); tarefa retomável por etapa/*checkpoint*; serviço `tcc-fila` sobe sozinho após reinício; sem `qwen38-down` automático; *heartbeat* de 5 min.
- Eventos:
- 2026-11-04 12:47:27: iniciada (pid 3073897)
