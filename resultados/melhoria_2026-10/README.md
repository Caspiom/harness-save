# Telemetria das extensões exploratórias posteriores à decisão (30/10/2026)

Cada arquivo `2026-10-30_melhoria_prompt_NN.jsonl` é uma execução determinística (uma linha por tentativa; esquema em `docs/03-convencoes.md`). As extensões seguem planos pré-registrados:
`docs/PLANO-melhoria-qualidade-2026-10-29.md` (execuções 01 a 11), `docs/PLANO-corpus-piloto-2026-10-30.md` (12 a 15) e `docs/PLANO-modelos-pequenos-2026-10-30.md` (16 a 27) e `docs/PLANO-fixacao-e-filtro-2026-10-30.md` (28 a 31, Parte A).
Os roteadores (`docs/PLANO-roteador-2026-10-30.md`) usam as saídas arquivadas aqui e gravam em `resultados/roteador_2026-10/`; o corpus e a decontaminação, em `resultados/corpus_2026-10/`.

| Execução | O que é | Resolvidas |
|---|---|---|
| 01 | Fase 1 do plano de melhoria, variante A0 (prompt atual de E0), dev | 10/43 |
| 02 | Fase 1 do plano de melhoria, variante A1 (+ contexto à direita), dev | 13/43 |
| 03 | Fase 1 do plano de melhoria, variante A2 (documentação de 1500 caracteres), dev | 10/43 |
| 04 | Fase 1 do plano de melhoria, variante A3 (A1 + A2), dev | 13/43 |
| 05 | Fase 1 do plano de melhoria, variante A4 (FIM, base 7B), dev | 14/43 |
| 06 | Fase 2 do plano de melhoria: T0 (LoRA em chat, sem documentação, 219 exemplos) avaliado no dev com A4 | 15/43 |
| 07 | Fase 2: T1 (LoRA em FIM com documentação, 215 exemplos), dev | 23/43 |
| 08 | Fase 3: C1, modelo-base 7B com A4, 31 tarefas | 11/31 |
| 09 | Fase 3: C2, adaptador final em FIM com documentação (258 exemplos), 31 tarefas | 19/31 |
| 10 | Fase 4: Qwen3.8-27B com A1 (raciocínio desligado), dev | 26/43 |
| 11 | Fase 4: C3, Qwen3.8-27B com A1, 31 tarefas | 22/31 |
| 12 | Curva de aprendizado: 25% dos exemplos reais, dev | 19/43 |
| 13 | Curva de aprendizado: 50%, dev | 20/43 |
| 14 | Curva de aprendizado: 75%, dev | 23/43 |
| 15 | Piloto de corpus: P_dev (3.982 exemplos sintéticos + 215 reais x3, 1 época), dev | 21/43 |
| 16 | Modelos pequenos: Qwen2.5-Coder 0,5B, base (sem adaptador), dev (43) | 2/43 |
| 17 | Modelos pequenos: Qwen2.5-Coder 0,5B, com adaptador LoRA (FIM + documentação), dev (43) | 13/43 |
| 18 | Modelos pequenos: Qwen2.5-Coder 0,5B, base (sem adaptador), 31 tarefas | 5/31 |
| 19 | Modelos pequenos: Qwen2.5-Coder 0,5B, com adaptador LoRA (FIM + documentação), 31 tarefas | 14/31 |
| 20 | Modelos pequenos: Qwen2.5-Coder 1,5B, base (sem adaptador), dev (43) | 9/43 |
| 21 | Modelos pequenos: Qwen2.5-Coder 1,5B, com adaptador LoRA (FIM + documentação), dev (43) | 19/43 |
| 22 | Modelos pequenos: Qwen2.5-Coder 1,5B, base (sem adaptador), 31 tarefas | 9/31 |
| 23 | Modelos pequenos: Qwen2.5-Coder 1,5B, com adaptador LoRA (FIM + documentação), 31 tarefas | 19/31 |
| 24 | Modelos pequenos: Qwen2.5-Coder 3B, base (sem adaptador), dev (43) | 11/43 |
| 25 | Modelos pequenos: Qwen2.5-Coder 3B, com adaptador LoRA (FIM + documentação), dev (43) | 22/43 |
| 26 | Modelos pequenos: Qwen2.5-Coder 3B, base (sem adaptador), 31 tarefas | 15/31 |
| 27 | Modelos pequenos: Qwen2.5-Coder 3B, com adaptador LoRA (FIM + documentação), 31 tarefas | 17/31 |
| 28 | Plano de fixação, Parte A: 1,5B com corpus **fixado** na 1.10.0 (+ 215 reais x3, 1 época), dev | 18/43 |
| 29 | Plano de fixação, Parte A: 1,5B com **controle** de mesmo tamanho (corpus não fixado), dev | 20/43 |
| 30 | Plano de fixação, Parte A: 1,5B com corpus fixado na 2.0.0 (+ 258 reais x3), 31 tarefas | 17/31 |
| 31 | Plano de fixação, Parte A: 1,5B com controle de mesmo tamanho, 31 tarefas | 19/31 |

## Execuções de 31/10/2026 (`2026-10-31_melhoria_prompt_NN.jsonl`)

Planos: `docs/PLANO-recuperacao-treinada-14b-base-2026-10-31.md` (todas as linhas abaixo). Referência X e treino com recuperação (consulta escolhida no dev) em 01 a 04; modelo-base e 14B em 05 a 20.
As execuções 09 a 12 **repetem** 07 e 08 (a fila foi relançada duas vezes e reavaliou o adaptador do 1,5B base, que já estava treinado): os resultados são idênticos (22/43 e 18/31), o que confirma o determinismo; **contam-se 07 e 08**.

| Execução | O que é | Resolvidas |
|---|---|---|
| 01 | Referência X: adaptador 1,5B Instruct treinado com documento exato, avaliado com documentos recuperados (consulta b), dev | 14/43 |
| 02 | X, 31 tarefas | 13/31 |
| 03 | 1,5B Instruct treinado com documentos recuperados, dev | 13/43 |
| 04 | 1,5B Instruct treinado com documentos recuperados, 31 tarefas | 12/31 |
| 05 | Qwen2.5-Coder 1,5B base, sem adaptador, dev | 7/43 |
| 06 | 1,5B base, sem adaptador, 31 tarefas | 6/31 |
| 07 | 1,5B base com LoRA (FIM + documentação), dev | 22/43 |
| 08 | 1,5B base com LoRA, 31 tarefas | 18/31 |
| 09 a 12 | Repetições de 07 e 08 (determinismo) | 22/43, 18/31 |
| 13 | Qwen2.5-Coder 7B base, sem adaptador, dev | 9/43 |
| 14 | 7B base, sem adaptador, 31 tarefas | 12/31 |
| 15 | 7B base com LoRA, dev | 23/43 |
| 16 | 7B base com LoRA, 31 tarefas | 22/31 |
| 17 | Qwen2.5-Coder 14B Instruct, sem adaptador, dev | 26/43 |
| 18 | 14B Instruct, sem adaptador, 31 tarefas | 21/31 |
| 19 | 14B Instruct com LoRA, dev | 28/43 |
| 20 | 14B Instruct com LoRA, 31 tarefas | 22/31 |

Os resultados do filtro por assinatura, da recuperação (Parte C) e da fixação estão em `resultados/fixacao_2026-10/`.

