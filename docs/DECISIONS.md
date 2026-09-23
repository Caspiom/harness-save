# Registro de Decisões — harness-save

*Gerado por `decisionlog`. Mais recente no topo.*

## 23/09/2026 20:18 — Desenvolvimento do harness passa a ocorrer na branch homolog, espelho de main, até a decisão de abrir PR
**Por quê:** Isola trabalho em andamento de main e cria ponto de revisão explícito antes de integrar; pedido direto do usuário para não desenvolver direto sobre main.
**Refs:** branch homolog, publicada em 23/09/2026

## 23/09/2026 20:18 — Toda decisão do projeto SAVE passa a ser registrada no decisionlog, com racional explícito, para servir de trilha de evidência no texto do TCC
**Por quê:** Pedido explícito do usuário: manter um diário de trabalho que explique o porquê de cada decisão, não só o que foi decidido, para sustentar o TCC com evidência do processo.

## 23/09/2026 20:18 — Biblioteca-alvo do passo zero de versão: Pydantic v1 -> v2
**Por quê:** Recomendação do próprio planejamento do harness-save (docs/01): quebra de interface ampla, bem documentada e fácil de verificar por execução de teste; desbloqueia o passo A3. Alternativas de reserva registradas: Pandas, PyTorch e Matplotlib, já cobertas em profundidade pelo LibEvolutionEval.
**Refs:** commit da7ee7e; docs/01-o-que-estamos-respondendo.md

