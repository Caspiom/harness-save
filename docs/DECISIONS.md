# Registro de Decisões — harness-save

*Gerado por `decisionlog`. Mais recente no topo.*

## 28/09/2026 21:03 — Reverte biblioteca-alvo do passo zero de versão: de pandas 1.x -> 2.x para PyTorch 1.x -> 2.14.0
**Por quê:** pandas satisfazia os critérios de quebra e era a biblioteca mais usada, mas ao baixar e inspecionar de verdade o conteúdo de data/ no repositório do LibEvolutionEval (não só o texto do paper), confirmou-se que o dataset baixável e documentado só existe para PyTorch e Matplotlib (pytorch_eval_examples.tar.gz, matplotlib_eval_examples.tar.gz; até o package_apis.tar.gz, a documentação de API bruta, só tem essas duas pastas). O paper cita oito bibliotecas avaliadas no cenário realista, mas essa avaliação mais ampla nunca foi liberada publicamente para pandas. Mesma categoria de erro do episódio anterior com o Pydantic, descoberta uma camada mais funda (dessa vez o erro foi confiar na lista de bibliotecas do paper sem checar se havia arquivo de dados de fato). PyTorch tem 9 das 10 tarefas na migração torch.X -> torch.linalg (solve, symeig, qr, cholesky, eig, matrix_rank, lstsq) e a décima em torch.stft/return_complex, todas confirmadas por execução real contra torch 2.14.0 antes de fechar a decisão -- nenhuma ficou pendente de verificação, diferente do conjunto anterior de pandas. Perde o argumento de popularidade (62,1M vs 502,6M downloads/mês) mas ganha rigor estatistico real (LibEvolutionEval tem 20,8K exemplos de PyTorch). Reabre A3 (tarefas já reescritas) e exige atualizar os dados hardcoded de A4/A5/A6 -- a lógica dessas etapas foi desenhada de forma agnóstica de biblioteca, então a troca é principalmente de dados.
**Refs:** docs/01-o-que-estamos-respondendo.md; docs/07-tarefas-a3-rascunho.md; README.md

## 28/09/2026 19:46 — A6 (laço de retrabalho) concluído — reapresentação de erro até teto configurável, uma linha de telemetria por tentativa
**Por quê:** Entregue via ossagent, escalou só por revisor inconclusivo (limite de passos, sem achado real) — mesmo padrão de A4 e A5. Verificação independente: uv run pytest -q = 52 passed, 2 deselected (integracao); ruff limpo; testes novos inspecionados linha a linha provam de verdade que (a) o motivo da falha da tentativa 1 chega no prompt da tentativa 2 via BackendFalso.chamadas, (b) o teto configurável para exatamente no número certo sem tentar pra sempre, (c) o teto padrão é 3. Braços b1/b2/e ganharam parâmetro historico opcional, compatível com A5 quando vazio.
**Refs:** save/bracos/, save/experimentos/passo_zero_versao.py, tests/test_experimento.py

## 28/09/2026 11:34 — A5 (os três braços) concluído — JSONL real de 21 linhas gerado, schema conferido, ApiBackend falha rápido sem chave
**Por quê:** Entregue via ossagent em duas tentativas (a primeira escalou por limite de passos, tarefa grande: 15 arquivos). A segunda completou. Relatório trazia 2 falsos positivos, verificados e descartados pelo supervisor: (1) revisor não concluiu 2 rodadas seguidas (limite de passos), sem apontar bug real; (2) gate de verify rodou com Python do sistema em vez do ambiente uv do projeto. Verificação independente: uv run pytest -q = 47 passed; uv run pytest -m integracao = 2 passed (braço E com TransformersBackend real + modelo de fumaça); ruff limpo; JSONL de demonstração com 21 linhas (7 tarefas x 3 braços) confirmado por jq — B1 e B2 com BackendFalso deram 7/7 (configurado para simular acerto), braço E com o modelo de fumaça real deu 0/7 por erro_execucao, resultado honesto e esperado de um modelo generalista pequeno não especializado em pandas. ApiBackend testado sem ANTHROPIC_API_KEY: levanta RuntimeError na construção, como especificado — ainda não foi chamado de verdade (sem chave configurada).
**Refs:** save/backends/api.py, save/backends/falso.py, save/bracos/, save/experimentos/, tests/test_bracos.py, tests/test_experimento.py

## 28/09/2026 07:07 — A4 (verificador por execução) concluído — 7/7 gabarito correto, 0/7 incorreto, ambos confirmados de forma independente
**Por quê:** Entregue via ossagent (dois falsos positivos no relatório de revisão automática, verificados e descartados pelo supervisor: (1) o revisor alegou que Series.items() devolve numpy.int64 cru e quebraria a serialização JSON — testei direto no ambiente real, pandas 2.2.3 já converte para int nativo do Python, a alegação não se sustenta; (2) o gate de verificação objetiva rodou com o Python do sistema em vez do ambiente uv do projeto, reportando falha por falta de torch que não existe quando rodado corretamente — uv run pytest dá 25 passed. A única correção real aplicada foi a sugestão menor do revisor: encoding=utf-8 explícito nas duas chamadas de subprocess.run, por robustez de locale.
**Refs:** save/verificadores/, tests/test_verificadores.py

## 24/09/2026 21:16 — Rascunho das 10 tarefas de A3 produzido pelo assistente, pendente de verificação pelo time
**Por quê:** Destrava o gargalo real de A3 (ninguém tinha escrito as tarefas ainda). 7 de 10 com confiança factual alta; 3 (05, 08, 10) marcadas para verificação contra o changelog oficial do pandas antes de aceitar, conforme checklist da Seção 4.4 do manual de dados.
**Refs:** docs/07-tarefas-a3-rascunho.md

## 23/09/2026 22:19 — Reverte biblioteca-alvo do passo zero de versão: de Pydantic v1 -> v2 para pandas 1.x -> 2.x
**Por quê:** Pydantic satisfazia os critérios originais (quebra ampla, bem documentada, fácil de testar, frequente no código real), mas checagem em 4 benchmarks de geração de código condicionada à versão (LibEvolutionEval, GitChameleon 2.0, VersiCode, PyMigBench) confirmou que nenhum cobre Pydantic, o que inviabilizava o passo A7 (substituir as 10 tarefas manuais por benchmark externo). pandas satisfaz os mesmos 4 critérios via a transição 1.x->2.x (remoção de métodos depreciados, mudança de copy-on-write, guia oficial de migração) e é uma das 8 bibliotecas nativamente cobertas pelo LibEvolutionEval, mantendo A7 viável. pandas também é a mais usada das bibliotecas do benchmark: ~502,6M downloads/30 dias no PyPI (pepy.tech, 23/09/2026), contra ~158,8M do Matplotlib e ~62,1M do PyTorch.
**Refs:** docs/01-o-que-estamos-respondendo.md; README.md; docs/03-convencoes.md

## 23/09/2026 20:18 — Desenvolvimento do harness passa a ocorrer na branch homolog, espelho de main, até a decisão de abrir PR
**Por quê:** Isola trabalho em andamento de main e cria ponto de revisão explícito antes de integrar; pedido direto do usuário para não desenvolver direto sobre main.
**Refs:** branch homolog, publicada em 23/09/2026

## 23/09/2026 20:18 — Toda decisão do projeto SAVE passa a ser registrada no decisionlog, com racional explícito, para servir de trilha de evidência no texto do TCC
**Por quê:** Pedido explícito do usuário: manter um diário de trabalho que explique o porquê de cada decisão, não só o que foi decidido, para sustentar o TCC com evidência do processo.

## 23/09/2026 20:18 — Biblioteca-alvo do passo zero de versão: Pydantic v1 -> v2
**Por quê:** Recomendação do próprio planejamento do harness-save (docs/01): quebra de interface ampla, bem documentada e fácil de verificar por execução de teste; desbloqueia o passo A3. Alternativas de reserva registradas: Pandas, PyTorch e Matplotlib, já cobertas em profundidade pelo LibEvolutionEval.
**Refs:** commit da7ee7e; docs/01-o-que-estamos-respondendo.md

