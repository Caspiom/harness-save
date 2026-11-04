# Relatório da tarefa `modelos-recentes`

**Modelos pequenos mais recentes sem treino (Qwen3.5-9B chat/FIM, Mellum2.1-Thinking) — referência, não substituição da base**

_Gerado automaticamente a partir dos arquivos de resultado; as regras são as do plano pré-registrado. A interpretação (hipóteses, ressalvas) é feita depois pelo assistente e registrada no plano._

## Resultados (zero-shot, documentação exata, 31 tarefas)
Referências: 14B sem treino 21; melhores locais 22; B2 25. Os modelos recentes são **medições de referência** (não substituem a base Qwen2.5-Coder do SAVE).
| Id | Modelo | Dev | 31 tarefas | g/p vs 14B sem treino | Truncadas | Maior prompt (tokens) | Leitura pela regra |
|---|---|---|---|---|---|---|---|
| N1 | Qwen3.5-9B (chat, sem raciocínio) | 18/43 | 24/31 | 4/1 | 0 | 10147 | supera todos os locais (≥ 23) |
| N2 | Qwen3.5-9B-Base (FIM) | 17/43 | 13/31 | 2/10 | 1 | 10064 | abaixo do 14B sem treino (< 21) |
| N3 | Mellum2.1-12B-A2.5B-Thinking (chat, raciocínio) | 19/43 | 20/31 | 1/2 | 15 | 11852 | abaixo do 14B sem treino (< 21) |

## Execução e proteções contra queda
- Início: 2026-11-03 20:50:11 · fim: 2026-11-04 03:30:16 · tentativas por queda: 0 (máx. 2)
- Plano pré-registrado: `docs/PLANO-modelos-recentes-2026-11-03.md` · log: `~/Projetos/TRM-Experimentos/fila/logs/modelos-recentes.log`
- Proteções: estado em `fila.json` (gravação atômica); tarefa retomável por etapa/*checkpoint*; serviço `tcc-fila` sobe sozinho após reinício; sem `qwen38-down` automático; *heartbeat* de 5 min.
- Eventos:
- 2026-11-03 20:50:11: iniciada (pid 3710305)
