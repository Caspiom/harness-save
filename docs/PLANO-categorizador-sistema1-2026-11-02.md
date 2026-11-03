# Plano pré-registrado: categorizador "Sistema 1" que roteia entre modelos (02/11/2026)

**Status:** registrado ANTES de qualquer execução deste plano; o hash do commit é a prova de que as regras precedem os resultados.
Desvios entram em "Registro de desvios", em commits novos.

## 1. Pergunta

Um **categorizador pequeno e barato** (Sistema 1), que olha só a tarefa **antes de gerar**, consegue decidir se basta o modelo barato (**S1**) ou se vale o caro (**S2**), preservando o resultado de S2 com menos custo? Diferença para o roteador anterior (`PLANO-roteador-2026-10-30.md`): aquele escolhia entre respostas já geradas pelos quatro modelos (custava 12 bilhões de parâmetros por tarefa); este decide **antes**, e só chama S2 quando necessário.
Ideia do usuário (02/11): "um modelo categorizador, Sistema 1, roteando entre os modelos". Extensão exploratória; não reabre a decisão do estudo de viabilidade.

## 2. Modelos roteados e teto conhecido (calculado a partir de execuções existentes, antes de treinar)

- **S1:** Qwen2.5-Coder-1,5B Instruct + adaptador final (`peq-1_5b-final`), documentação exata. **S2:** Qwen2.5-Coder-14B Instruct + adaptador final (`g14b-final`), documentação exata. Mesmo *prompt* (FIM, A4).
- **Nas 31 tarefas:** S1 = 19, S2 = 22, união = **23** (18 resolvidas pelos dois, 4 só por S2, 1 só por S1; 8 por nenhum). Roteamento perfeito (S2 só onde S1 falha: 12 de 31 tarefas) daria 23 com custo médio de ≈ 1,5 + 0,39 × 14 ≈ 7,0 bilhões de parâmetros por tarefa, contra 14 de usar sempre S2: **o teto da economia é ≈ 50%, e o teto de acerto é +1 sobre S2**.
- Custo medido em parâmetros ativos (bilhões) por tarefa: S1 sempre roda (1,5); S2 roda quando acionado (+14); o categorizador entra com o seu tamanho.

## 3. Dados de rótulo (sem tocar nas 31 tarefas nem no dev)

- **Fonte:** o corpus piloto decontaminado (`resultados/corpus_2026-10/corpus.jsonl`, 3.982 exemplos de 0.4.0 a 1.13.0, 545 APIs), **nunca visto pelos adaptadores** (treinados só nos 258 exemplos reais). Remove-se qualquer exemplo que compartilhe sequência de 30 *tokens* com os 258 exemplos reais de treino (para que S1 e S2 não tenham visto a resposta).
- **Amostra:** 800 exemplos estratificados por versão (100 por versão; no máximo 3 por API), semente 0; **divisão por API**: 70% treino do categorizador, 30% validação interna (nenhuma API em ambos).
- **Rótulos:** S1 e S2 geram para cada exemplo (documentação exata do corpus, 500 caracteres, verificador de correspondência estrutural, determinístico). Registram-se `ok_S1` e `ok_S2`. Rótulo de roteamento: **precisa de S2** = `ok_S2 e não ok_S1`; **S1 basta** = `ok_S1`; **nenhum resolve** = ambos falham (não ajuda gastar S2; o categorizador pode tratar como "S1 basta" para fins de custo).
- Estimativa: S1 ≈ 1 h e S2 ≈ 4 a 5 h de geração para 800 exemplos; sequencial via `modellease`, *heartbeat* de 5 min, retomável (um arquivo por exemplo).

## 4. Categorizadores (candidatos; escolha só na validação interna)

Entrada: contexto à esquerda (800 caracteres) e à direita (400) + nome da API-alvo (conhecido pelo recuperador, mas aqui só a saída do recuperador próprio **não** é usada) — **somente a tarefa, nunca a resposta de S1 ou S2**.
| Id | Descrição |
|---|---|
| C0 | Linha de base trivial: prevê a classe majoritária; e roteamento **aleatório** com a mesma fração para S2. |
| C1 | TF-IDF (*tokens* e *n*-gramas de caracteres) + regressão logística. |
| C2 | *Embeddings* do Qwen3-Embedding-0.6B (congelado) + regressão logística. |
| C3 | Qwen2.5-Coder-0,5B + LoRA como classificador (cabeça linear, 3 épocas, semente 0). |
Escolhe-se o de maior **AUROC** na validação interna para prever "S1 basta" (empate: o menor). Só o escolhido é aplicado às 31 tarefas, **uma vez**.

## 5. Política e medidas (fixadas antes)

- **Política:** executa S1; se o categorizador prevê `P(S1 basta) < τ`, executa S2 e usa a resposta de S2. O limiar τ é escolhido na validação interna para que a fração enviada a S2 seja a menor que mantém, na validação, uma taxa de acerto da política ≥ 98% da de "sempre S2". Reporta-se também a curva completa (fração a S2 de 0 a 100%).
- **Avaliação nas 31 tarefas (sem gerar nada novo; usam-se as saídas existentes de S1 e S2):** tarefas resolvidas pela política, fração enviada a S2, custo médio em bilhões de parâmetros por tarefa, AUROC; contra "sempre S1" (19), "sempre S2" (22), "roteamento perfeito" (23) e roteamento aleatório na mesma fração (média de 1.000 sorteios).
- **"Funciona":** nas 31 tarefas, a política resolve **≥ 21** (a até 1 de S2) usando S2 em **≤ 60%** das tarefas (custo ≤ ≈ 9,9 bilhões contra 14) **e** supera o roteamento aleatório da mesma fração por ≥ 1 tarefa em média. **"Economiza sem perder":** ≥ 22 com S2 em ≤ 60%.
- Qualquer resultado, inclusive nulo, é reportado. Nenhuma variante adicional depois de ver as 31 tarefas.

## 6. Ameaças à validade (declaradas)

- **Rótulos do corpus ≠ tarefas reais:** código-fonte de versões antigas, mascarado, mais fácil que as tarefas do *benchmark* (que são casos difíceis de API introduzida/depreciada); a taxa de acerto de S1 e S2 no corpus pode ser bem maior que nas 31, e o categorizador pode não transferir. Mede-se e reporta-se a taxa de acerto de S1 e S2 no corpus.
- **Teto pequeno:** o ganho de acerto possível é +1 sobre S2 (23 contra 22); o interesse é a **economia de custo**, não a acurácia.
- **31 tarefas:** 4 tarefas só-S2 e 1 só-S1 decidem a leitura; diferenças de uma tarefa estão no ruído. Uma execução determinística por candidato e uma semente.
- **Custo contado em parâmetros**, não em energia nem latência (S1 sempre roda antes do desvio).

## 7. Entregas

`resultados/categorizador_2026-11/`; texto no Cap. 6a e Conclusões; página do orientador; `decisionlog`.

## 8. Registro de desvios

(vazio)
- **02/11/2026, rotulagem (800 exemplos; `rotulos_S1.json`, `rotulos_S2.json`):** no corpus, S1 (1,5B) acerta **322** (40%), S2 (14B) **513** (64%), **só S2 207** (26%) e **nenhum 271** (34%); nas 31 tarefas, 19, 22 e união 23 (só S2: 4). Amostra: 231 exemplos do corpus removidos por sobreposição de 30 *tokens* com o treino real; 591 de treino e 209 de validação (divisão por API).
  **Desvio de código (antes de qualquer AUROC ou resultado nas 31):** a primeira execução da avaliação falhou no C3 porque 19 exemplos da amostra têm contexto vazio dos dois lados (texto vazio dá zero *tokens*). Corrigido com o marcador `#` em todos os candidatos e relançado; não houve falha de recurso.
- **02/11/2026, resultado (`resultados/categorizador_2026-11/resultado.json`; `scripts/categorizador_avaliar.py`; log `categorizador_avaliar.log`):** AUROC na validação interna (209 exemplos, 'S1 basta'): **C1 0,764, C2 0,779, C3 0,768**; escolhido **C2** (*embeddings* do Qwen3-Embedding congelado + regressão logística). Limiar τ = 0,662, escolhido na validação pela regra (≥ 98% da taxa de sempre-S2: 0,596 de 0,608), o que exigiu mandar **93,8% da validação a S2** (S1 sozinho: 0,344 na validação).
  **Nas 31 tarefas (uma aplicação):** a política resolve **21** (S1 19, S2 22, perfeito 23) enviando **93,5%** das tarefas a S2: custo médio **14,6** bilhões de parâmetros por tarefa (S2 sempre: 14; S1 mais S2 acionado: 1,5 + 0,935 × 14). Roteamento aleatório com a mesma fração: 21,8 em média. **AUROC nas 31: 0,44** (abaixo do acaso), contra 0,78 na validação.
  **Leitura pela regra registrada: não "funciona" (≥ 21 com S2 em ≤ 60%) e não "economiza sem perder" (≥ 22 com S2 em ≤ 60%).** O categorizador escolhido só atinge a taxa de S2 exigida mandando quase tudo a S2, ou seja, sem economia, e não supera o roteamento aleatório.
  **Observação não pré-registrada (exploratória, nas 31):** com poucas tarefas enviadas a S2 (3% a 10%), a política chega a 20, mas a curva não é monótona (19 a 21 entre 13% e 90%), compatível com ruído sobre 4 tarefas só-S2; não é evidência de funcionamento.
  **Interpretação (hipótese, não testada):** (1) o rótulo do corpus (código-fonte mascarado) não transfere para as tarefas de API introduzida/depreciada, com AUROC 0,78 na validação e 0,44 nas 31; (2) só 4 das 31 tarefas precisam de S2, o que dá pouco sinal; (3) a entrada, só o código ao redor, não contém a pista provavelmente mais forte (se a documentação recuperada traz a API certa; a confiança de S1). **Resultado negativo; a linha é encerrada.** Teto, mesmo com roteamento perfeito: +1 tarefa sobre S2 e ≈ 50% de economia de custo.
