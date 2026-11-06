# Relatório da tarefa `distratores`

**Adaptadores robustos a documentos recuperados imperfeitos (treino com listas simuladas)**

_Gerado automaticamente a partir dos arquivos de resultado; as regras são as do plano pré-registrado. A interpretação (hipóteses, ressalvas) é feita depois pelo assistente e registrada no plano._

## Adaptadores treinados com listas simuladas de documentos (distratores)
| Modelo | Cenário | Padrão (média das sementes) | Distratores (sementes 0, 1) | Diferença das médias |
|---|---|---|---|---|
| 1_5b | exata, direita 1.500 | 17.2 (5 sem.: [19, 15, 19, 15, 18]) | 14.0 ([15, 13]) | -3.2 |
| 1_5b | recuperador V1@4, direita 8.000 | 14.6 (5 sem.: [16, 13, 15, 14, 15]) | 13.0 ([13, 13]) | -1.6 |
| 7b-base | exata, direita 1.500 | 22.4 (5 sem.: [22, 23, 23, 22, 22]) | 21.5 ([22, 21]) | -0.9 |
| 7b-base | recuperador V1@4, direita 8.000 | 19.2 (5 sem.: [20, 20, 18, 19, 19]) | 19.0 ([19, 19]) | -0.2 |

- **Regra** (média das duas sementes no cenário C >= padrão + 3 nos dois modelos, e cenário A sem piorar mais que 2): **sem melhora**.

## Execução e proteções contra queda
- Início: 2026-11-06 02:39:24 · fim: 2026-11-06 02:47:58 · tentativas por queda: 0 (máx. 6)
- Plano pré-registrado: `docs/PLANO-fechamento-experimental-2026-11-04.md` · log: `~/Projetos/TRM-Experimentos/fila/logs/distratores.log`
- Proteções: estado em `fila.json` (gravação atômica); tarefa retomável por etapa/*checkpoint*; serviço `tcc-fila` sobe sozinho após reinício; sem `qwen38-down` automático; *heartbeat* de 5 min.
- Eventos:
- 2026-11-05 11:04:08: iniciada (pid 190393)
- 2026-11-05 11:41:51: PAUSA TÉRMICA a 90.1 °C (limite 90.0); retoma do checkpoint após resfriar
- 2026-11-05 11:42:09: iniciada (pid 348493)
- 2026-11-05 11:45:41: PAUSA TÉRMICA a 90.0 °C (limite 90.0); retoma do checkpoint após resfriar
- 2026-11-05 11:45:58: iniciada (pid 360008)
- 2026-11-05 11:50:30: PAUSA TÉRMICA a 90.8 °C (limite 90.0); retoma do checkpoint após resfriar
- 2026-11-05 11:50:47: iniciada (pid 374399)
- 2026-11-05 11:53:50: PAUSA TÉRMICA a 90.0 °C (limite 90.0); retoma do checkpoint após resfriar
- 2026-11-05 11:54:07: iniciada (pid 384496)
- 2026-11-05 11:58:09: PAUSA TÉRMICA a 90.3 °C (limite 90.0); retoma do checkpoint após resfriar
- 2026-11-05 11:58:26: iniciada (pid 397462)
- 2026-11-05 12:01: parada segura para o usuário mover/religar a DGX com ventilador; retoma sozinha no boot (serviço habilitado)
- 2026-11-05 23:44:10: iniciada (pid 7156)
- 2026-11-05 23:49:12: PAUSA TÉRMICA a 90.5 °C (limite 90.0); retoma do checkpoint após resfriar
- 2026-11-05 23:49:29: iniciada (pid 87751)
- 2026-11-05 23:56:33: PAUSA TÉRMICA a 90.0 °C (limite 90.0); retoma do checkpoint após resfriar
- 2026-11-05 23:56:50: iniciada (pid 117433)
- 2026-11-06 00:01:23: PAUSA TÉRMICA a 90.4 °C (limite 90.0); retoma do checkpoint após resfriar
- 2026-11-06 00:01:40: iniciada (pid 137742)
- 2026-11-06 00:05:42: PAUSA TÉRMICA a 90.5 °C (limite 90.0); retoma do checkpoint após resfriar
- 2026-11-06 00:05:59: iniciada (pid 155799)
- 2026-11-06 00:09:31: PAUSA TÉRMICA a 90.0 °C (limite 90.0); retoma do checkpoint após resfriar
- 2026-11-06 00:09:49: iniciada (pid 171047)
- 2026-11-06 00:12:51: PAUSA TÉRMICA a 90.7 °C (limite 90.0); retoma do checkpoint após resfriar
- 2026-11-06 00:13:39: iniciada (pid 187736)
- 2026-11-06 00:18:11: PAUSA TÉRMICA a 90.7 °C (limite 90.0); retoma do checkpoint após resfriar
- 2026-11-06 00:18:28: iniciada (pid 208021)
- 2026-11-06 00:22:01: PAUSA TÉRMICA a 90.8 °C (limite 90.0); retoma do checkpoint após resfriar
- 2026-11-06 00:22:18: iniciada (pid 225040)
- 2026-11-06 00:25:50: PAUSA TÉRMICA a 91.4 °C (limite 90.0); retoma do checkpoint após resfriar
- 2026-11-06 00:26:07: iniciada (pid 241968)
- 2026-11-06 00:29:09: PAUSA TÉRMICA a 91.0 °C (limite 90.0); retoma do checkpoint após resfriar
- 2026-11-06 00:29:26: iniciada (pid 256814)
- 2026-11-06 00:32:28: PAUSA TÉRMICA a 90.4 °C (limite 90.0); retoma do checkpoint após resfriar
- 2026-11-06 00:32:47: iniciada (pid 270370)
- 2026-11-06 00:36:49: PAUSA TÉRMICA a 90.0 °C (limite 90.0); retoma do checkpoint após resfriar
- 2026-11-06 00:37:06: iniciada (pid 289574)
- 2026-11-06 00:40:09: PAUSA TÉRMICA a 91.6 °C (limite 90.0); retoma do checkpoint após resfriar
- 2026-11-06 00:40:26: iniciada (pid 304688)
- 2026-11-06 00:45:28: PAUSA TÉRMICA a 90.8 °C (limite 90.0); retoma do checkpoint após resfriar
- 2026-11-06 00:45:45: iniciada (pid 374015)
- 2026-11-06 00:49:17: PAUSA TÉRMICA a 91.5 °C (limite 90.0); retoma do checkpoint após resfriar
- 2026-11-06 00:49:35: iniciada (pid 389638)
- 2026-11-06 00:54:37: PAUSA TÉRMICA a 90.0 °C (limite 90.0); retoma do checkpoint após resfriar
- 2026-11-06 00:54:54: iniciada (pid 410132)
- 2026-11-06 00:58:26: PAUSA TÉRMICA a 90.1 °C (limite 90.0); retoma do checkpoint após resfriar
- 2026-11-06 00:58:44: iniciada (pid 425159)
- 2026-11-06 01:04:47: PAUSA TÉRMICA a 90.8 °C (limite 90.0); retoma do checkpoint após resfriar
- 2026-11-06 01:05:04: iniciada (pid 449502)
- 2026-11-06 01:09:07: PAUSA TÉRMICA a 92.0 °C (limite 90.0); retoma do checkpoint após resfriar
- 2026-11-06 01:09:24: iniciada (pid 467875)
- 2026-11-06 01:26:31: PAUSA TÉRMICA a 90.2 °C (limite 90.0); retoma do checkpoint após resfriar
- 2026-11-06 01:26:49: iniciada (pid 537863)
- 2026-11-06 01:45:27: PAUSA TÉRMICA a 90.1 °C (limite 90.0); retoma do checkpoint após resfriar
- 2026-11-06 01:45:44: iniciada (pid 657619)
- 2026-11-06 01:58:20: PAUSA TÉRMICA a 90.1 °C (limite 90.0); retoma do checkpoint após resfriar
- 2026-11-06 01:58:37: iniciada (pid 706960)
- 2026-11-06 02:04:11: PAUSA TÉRMICA a 90.3 °C (limite 90.0); retoma do checkpoint após resfriar
- 2026-11-06 02:04:28: iniciada (pid 729700)
- 2026-11-06 02:19:35: PAUSA TÉRMICA a 90.4 °C (limite 90.0); retoma do checkpoint após resfriar
- 2026-11-06 02:19:52: iniciada (pid 789105)
- 2026-11-06 02:23:25: PAUSA TÉRMICA a 90.4 °C (limite 90.0); retoma do checkpoint após resfriar
- 2026-11-06 02:23:42: iniciada (pid 804702)
- 2026-11-06 02:27:44: PAUSA TÉRMICA a 90.0 °C (limite 90.0); retoma do checkpoint após resfriar
- 2026-11-06 02:28:01: iniciada (pid 821901)
- 2026-11-06 02:39:07: PAUSA TÉRMICA a 90.2 °C (limite 90.0); retoma do checkpoint após resfriar
- 2026-11-06 02:39:24: iniciada (pid 865373)
