# Relatório da tarefa `skills`

**Skills: notas aprendidas das falhas (14B e 7B base, sem adaptador)**

_Gerado automaticamente a partir dos arquivos de resultado; as regras são as do plano pré-registrado. A interpretação (hipóteses, ressalvas) é feita depois pelo assistente e registrada no plano._

## Evolução das notas

**M14** — 176 tarefas de evolução, 39 de validação:
| Iteração | Falhas | Validação antes | Com notas | Porta |
|---|---|---|---|---|
| 1 | 95 | 18 | 18 | rejeitada |
| 2 | 95 | 18 | 18 | rejeitada |

Notas finais (7 caracteres):
```
NENHUMA
```

**M7** — 176 tarefas de evolução, 39 de validação:
| Iteração | Falhas | Validação antes | Com notas | Porta |
|---|---|---|---|---|
| 1 | 137 | 9 | 9 | rejeitada |
| 2 | 137 | 9 | 9 | rejeitada |

Notas finais (7 caracteres):
```
NENHUMA
```

## Avaliação (31 tarefas; dev entre parênteses)
| Modelo | Cond. | Notas | 31 (dev) | K0 (sem notas) | g/p vs K0 | p |
|---|---|---|---|---|---|---|
| M14 | K1 | notas evoluídas do próprio modelo | nenhuma nota encontrada na evolução | 21 | - | - |
| M14 | K2 | controle: notas gerais | 23 (22) | 21 | 2/0 | 0.50 |
| M14 | K3 | transferência: notas do outro modelo | nenhuma nota encontrada na evolução | 21 | - | - |
| M7 | K1 | notas evoluídas do próprio modelo | nenhuma nota encontrada na evolução | 12 | - | - |
| M7 | K2 | controle: notas gerais | 11 (7) | 12 | 1/2 | 1.00 |
| M7 | K3 | transferência: notas do outro modelo | nenhuma nota encontrada na evolução | 12 | - | - |



## Execução e proteções contra queda
- Início: 2026-11-04 09:21:36 · fim: 2026-11-04 12:47:26 · tentativas por queda: 2 (máx. 3)
- Plano pré-registrado: `docs/PLANO-skills-notas-de-falhas-2026-11-03.md` · log: `~/Projetos/TRM-Experimentos/fila/logs/skills.log`
- Proteções: estado em `fila.json` (gravação atômica); tarefa retomável por etapa/*checkpoint*; serviço `tcc-fila` sobe sozinho após reinício; sem `qwen38-down` automático; *heartbeat* de 5 min.
- Eventos:
- 2026-11-04 03:30:17: iniciada (pid 1031379)
- 2026-11-04 05:50:07: processo morreu (queda/reinício); tentativa 1
- 2026-11-04 09:16:34: iniciada (pid 2318730)
- 2026-11-04: reinício manual para aplicar a correção da chave de tarefa (ids repetem entre versões); evolução refeita
- 2026-11-04 09:21:36: terminou sem conclusão e sem erro (queda?); tentativa 2
- 2026-11-04 09:21:36: iniciada (pid 2334949)
