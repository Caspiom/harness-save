# Plano: fila autônoma de tarefas e relatórios (03/11/2026)

**Pedido do usuário (03/11):** enfileirar as tarefas pendentes, gerar **relatório ao fim de cada tarefa** e um **relatório final detalhado**;
se o assistente observar uma melhoria possível, **tomá-la e testá-la, sempre enfileirando ao final da última tarefa**.
**Restrições do usuário:** (1) manter a ideia original do paper: **modelos pequenos e locais**; não trocar para um modelo grande;
(2) **nenhuma reescrita total do TCC** (apenas acréscimos); (3) **nenhuma tarefa sem proteções caso a DGX caia**.

## Fila (ordem de execução; uma tarefa de GPU por vez)
1. `contexto-longo` — retreino com contexto longo (Fase A adaptadores; Fase B recuperador com *imports*) — `PLANO-contexto-longo-treino-2026-11-03.md` (em andamento; **adotada** pelo executor).
2. `modelos-recentes` — Qwen3.5-9B (chat; FIM base) e Mellum2.1-Thinking, zero-shot, como **referência** (não substituem a base) — `PLANO-modelos-recentes-2026-11-03.md`.
3. `skills` — notas aprendidas das falhas (14B e 7B base, sem adaptador), com controle e transferência — `PLANO-skills-notas-de-falhas-2026-11-03.md`.
4. Melhorias que o assistente identificar ao ler cada relatório: plano pré-registrado + implementação + **acréscimo ao final de `fila.json`**; **nenhuma nova tarefa depois de 08/11/2026 22:00** (texto congela em 10/11).

## Proteções contra queda da DGX (aplicadas a TODAS as tarefas)
- **Executor persistente** (`fila/fila.py`, serviço `systemd --user tcc-fila`, `Restart=always`, `linger=yes`): sobe sozinho após reinício da máquina.
- **Estado em disco** (`fila/fila.json`), gravação atômica (tmp + fsync + rename). Ao subir: processos vivos são **adotados**; tarefa cujo processo morreu volta a `pendente` com `tentativas + 1` (até `max_tentativas`); se o arquivo/linha `pronto_se` já existe, vira `pronta`.
- **Etapas idempotentes e retomáveis:** treino com *checkpoint* a cada 5 passos + `os.sync`; resultados por (modelo, conjunto) em arquivo; scripts pulam o que já existe.
- **Sem repetição insegura:** falta de memória → `bloqueada_recurso` e espera pelo usuário; servidor Qwen3.8 residente → a tarefa **não inicia** (aviso por hora); **nunca** `qwen38-down` automático; erro de código → `falhou`, a fila segue.
- ***Heartbeat* de 5 min** (posição na fila, progresso da tarefa, próximas) e aviso ao iniciar/concluir cada tarefa.
- **Relatório por tarefa** (`scripts/relatorios.py` → `docs/relatorios/<id>.md`, *commit* local) e **relatório final** quando a fila esvazia (`docs/RELATORIO-FINAL-fila-2026-11.md`).
- O assistente é **reacionado periodicamente** para interpretar relatórios, registrar nos planos e propor melhorias (instruções em `fila/LEIA-ME-AGENTE.md`).

## Interpretação, TCC e limites
Os relatórios por tarefa são números e regras aplicadas (automáticos); **a interpretação** (hipóteses, ressalvas) é feita pelo assistente e registrada no "Registro de desvios" do plano correspondente. O TCC recebe **apenas acréscimos** (subseções no cap. 6a, frases nas Conclusões, bullet na página do orientador). Plano, regras e resultados seguem o método já usado (pré-registro, dev, uma execução final, ruído de ≈ 3 tarefas).

## Registro de desvios
(vazio)
