---
title: "Relatório final da Etapa C (sistema) — TCC SAVE"
subtitle: "Protótipo construído e medido em 08 e 09/11/2026"
lang: pt-BR
---

# 1. Resumo executivo

- **O que foi feito:** os sete passos do plano da Etapa C (`docs/PLANO-etapa-c-2026-11-08.md`): servidor de geração (C1), *pool* de especialistas (C2), varredura da razão de memória (C3), políticas de residência (C4), triagem (C5), conversador com protocolo Agent2Agent (C6) e painel de terminal (C7). Cada passo teve critério de pronto fixado antes de rodar, verificação independente e registro no decisionlog.
- **Resultado principal:** com memória suficiente para todos os especialistas residentes, o sistema responde em cerca de 1,3 a 1,6 s por pedido; abaixo disso, a troca de especialistas custa de 5 a 10 vezes a geração, e **a memória pesa mais que a política de remoção**. A triagem pela confiança do próprio especialista local funciona (metade dos pedidos fica local sem perda contra o modelo de fronteira sozinho), e o conversador com protocolo A2A acrescenta só 5,6 ms por pedido.
- **Limite:** testar vários especialistas grandes residentes ao mesmo tempo, mais tecnologias e modelos maiores com ajuste fino exige **mais de 128 GB de memória unificada** do que a máquina disponível oferece.
- **Escopo:** protótipo com **um domínio** (PyTorch, duas versões), seis especialistas (1,5B, 7B e 14B, dev e final), modelo de fronteira **reproduzido do registro** (sem chamada nova) e cargas de pedidos sintéticas nas simulações. Não é o experimento principal sobre o sistema completo.

# 2. Resultados por passo

| Passo | Resultado | Critério de pronto |
|---|---|---|
| **C1** servidor | 31 tarefas pelo servidor HTTP reproduzem **22/31**, idêntico ao harness, nenhuma tarefa diferente; sobrecarga mediana de **18 ms** | atendido |
| **C2** *pool* | carga de **5,5 s por GB** (1,5B 16,2 s com 3,1 GB; 7B 85,2 s com 15,3 GB; 14B 165,4 s com 29,7 GB), descarga abaixo de 1 s; sem efeito de cache de disco; seis especialistas somam 96,1 GB | tabela de tempos medidos |
| **C3** razão de memória | LRU: falha de 43,6% (M = 0,31) a 0,3% (M = 1); tempo por pedido 10,5 s (mistura) e 16,6 s (uniforme) com M ≈ 0,8 (≈ 80 GB livres) contra **1,26 s e 1,64 s** com M = 1; joelho em M = 0,70 e 1,00 | curva medida por simulação |
| **C4** políticas | LFU, qualidade e custo **sem melhora** sobre o LRU pela regra pré-registrada; oráculo reduz a carga em apenas 9% a 16% nos M intermediários | regra aplicada: "sem melhora" |
| **C5** triagem | autopontuação do 7B: **27/31** com **48,4%** atendido localmente (todos corretos) e 62,4% dos *tokens* do B2 (−37,6%); concordância entre modelos: 25/31 com 45,2% | atendido (≥ 24 e ≥ 30% local) |
| **C6** conversador e A2A | **25/31**, **58,1%** local (16 de 18 corretos), 13 escaladas por confiança; sobrecarga de **5,6 ms** (A2A e decisão) e **295 ms** para pontuar a confiança; 4,9 KB enviados e 383 B recebidos | atendido; protocolo conforme aos testes |
| **C7** painel | painel Textual com conversa e estado do sistema; 4 testes | demonstração |

# 3. O que a Etapa C mostra

1. **O custo central de um sistema com especialistas é a memória, não a política.** A carga de um especialista custa 5,5 s por GB e domina a geração (0,3 a 3 s); com todos residentes, a latência cai de 8 a 10 vezes. Nenhuma política de remoção testada (LFU, qualidade, custo) bateu o LRU pela regra, e até um oráculo ganha pouco.
2. **A triagem funciona com um sinal que o próprio especialista já produz** (a confiança na resposta), ao contrário do categorizador de modelo (AUROC 0,44). O custo da triagem é o passe extra que pontua a resposta (cerca de 26% da geração), não o protocolo.
3. **O protocolo entre agentes é barato** (5,6 ms) e o conversador não gasta *tokens*; o custo de orquestração é tempo e bytes.
4. **A arquitetura é viável como protótipo** em uma máquina com 128 GB, com seis especialistas; mais domínios ou modelos maiores passam do limite de memória, e aí a política de residência passaria a importar, regime que não pôde ser testado.

# 4. Ressalvas

- Um único domínio real e duas versões; cargas de pedidos **sintéticas** em C3 e C4 (versão persistente com probabilidade 0,9, duas misturas de modelos).
- Os tempos de carga vêm de um equipamento (memória unificada), sem pressão de outros serviços.
- C5 e C6 usam as 31 tarefas já reutilizadas ao longo do trabalho; o sinal de confiança separa melhor nelas (AUROC 0,95) do que no desenvolvimento (0,73), então a cobertura pode ser otimista; 2 das 18 respostas aceitas no C6 estavam erradas.
- O modelo de fronteira foi **reproduzido do registro** do B2 (uma rodada, qualquer tentativa); não houve chamada de API nova.
- O protocolo A2A é um **subconjunto** (cartão do agente e `message/send`), sem *streaming*, tarefas longas nem autenticação.
- A revisão do conversador é determinística (`ast.parse`) e não reprovou nada na amostra; não há modelo grande de revisão (regra de modelos pequenos e locais).

# 5. Incidentes e desvios

- O servidor do Qwen3.8 (usado pelo ossagent) **travou duas vezes** na captura de CUDA graphs; o C1 foi gerado pelo ossagent, mas o C2 foi escrito diretamente, sem Qwen, com autorização do usuário para derrubar o servidor.
- C6: a primeira execução calibrou o limiar com 50 tarefas de desenvolvimento (faltou a exclusão de APIs). Foi **descartada** e refeita com o desenvolvimento de 43 tarefas; mantida em `c6_conversador_primeira_execucao_dev50.json` por transparência.
- C7: a captura revelou que colchetes no texto da resposta eram lidos como marcação; corrigido e coberto por teste.
- A causa dos reinícios anteriores da DGX **não** consta no texto do TCC, a pedido do usuário; o limite de memória aparece como condição para prosseguir os testes.

# 6. O que entrou no TCC (só acréscimos e ajustes de status)

Capítulo 7: seção "Resultados Preliminares da Etapa de Sistema" (C1 a C7, tabela de memória e figura do painel). Status da Etapa C ajustado de "não realizada" para "parcial" nos capítulos 1, 5 e 7, na figura da arquitetura e no resumo e no *abstract*. Limite de 128 GB registrado nas conclusões.

# 7. Por onde seguir (trabalho futuro)

Mais domínios (React, Java) com corpus e treino próprios; o regime com mais memória que 128 GB, para testar de verdade vários especialistas grandes residentes e as políticas de residência; integração do *pool* ao conversador e uso do modelo de fronteira em operação (API real); carga de trabalho real para caracterizar a fração triável; e o experimento principal sobre o sistema completo.

# 8. Onde estão os arquivos

`save/servidor/` (`api.py`, `pool.py`, `a2a.py`, `conversador.py`), `save/interface/` (painel), `tests/test_servidor.py`, `test_pool.py`, `test_a2a_conversador.py`, `test_interface.py`, `scripts/c1_reproduzir.py`, `c2_medir_trocas.py`, `c3_c4_simular.py`, `c5_triagem.py`, `c6_conversador.py`, `resultados/etapa_c_2026-11/`, `docs/PLANO-etapa-c-2026-11-08.md` (pré-registros e resultados por passo) e `docs/tarefas-ossagent/`.
