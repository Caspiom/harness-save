# Plano pré-registrado: RAG com exemplos de uso (descrição + trecho) (03/11/2026)

**Status:** registrado ANTES de qualquer execução deste plano; o hash do commit é a prova de que as regras precedem os resultados.
Desvios entram em "Registro de desvios", em commits novos. Continua `PLANO-reranker-e-rascunho-2026-11-02.md` (nenhum candidato melhorou o recuperador V1@4: k = 3 soma 71; exata 82; BM25 63).

## 1. Pergunta

Até aqui o RAG recuperou **descrições de API** (assinatura e texto). Para completar uma chamada, o modelo talvez aprenda mais com **como a chamada se escreve** do que com a descrição. **Pergunta:** acrescentar, a cada documento recuperado, um **trecho de uso** (exemplo de código da API) melhora o desempenho a jusante, tanto com o recuperador real quanto no melhor caso (documento exato)?
Sugestão do usuário (03/11). Extensão exploratória, inferência apenas, mesmos adaptadores finais e mesmo verificador.

## 2. Banco de exemplos de uso

- **Fonte:** os trechos sintéticos da 2.0.0 já gerados para o recuperador próprio (`sintetico_2_0_0.jsonl`, `sintetico_p2_*`, `sintetico_p3_*`): código escrito pelo Qwen2.5-Coder-7B Instruct **somente a partir da documentação da API**, com o rótulo checado pela árvore sintática e decontaminado (30 *tokens*) contra o dev e a avaliação. **Nenhuma tarefa de avaliação ou de dev entra no banco**; a premissa de índice (a geração viu a documentação das APIs-alvo) é a mesma já declarada.
- **Um trecho por API (determinístico):** o primeiro aceito pela ordem dos arquivos (passada 1, 2, 3; amostra de menor índice); o trecho = as linhas de *import* do código gerado que o precedem + a linha da chamada (alvo) e a linha seguinte, limitado a **250 caracteres**. APIs sem trecho aceito (≈ 2%) ficam só com a descrição.

## 3. Candidatos (todos pré-registrados; sem seleção)

| Id | Documentos no *prompt* (k = 3, recuperador V1@4 como no jusante de 71) |
|---|---|
| U0 | referência já medida: descrição de 350 caracteres por documento (soma **71**) |
| U1 | **descrição (350 caracteres) + trecho de uso (até 250)** por documento recuperado |
| U2 | **somente o trecho de uso** (até 250) por documento recuperado, sem a descrição (separa o efeito do trecho) |
| U3 | **diagnóstico de melhor caso:** documento **exato** (500 caracteres, como no treino dos adaptadores) **mais** o trecho de uso da API-alvo; referência: exata sozinha, soma **82** |

12 execuções: U1, U2 e U3 com os 4 adaptadores finais (1,5B, 7B Instruct, 7B base, 14B), *prompt* FIM, execução determinística, tentativa única. Implementação: `prompt_fim_com_documentos` ganha o parâmetro `limite` (padrão 350, sem mudar as execuções anteriores).

## 4. Medidas e regras (fixadas antes)

- Tarefas resolvidas por adaptador e a soma; ganhas/perdidas pareadas contra a referência correspondente (U1 e U2 contra U0 = 71; U3 contra a exata = 82); teste dos sinais, com correção de Bonferroni para três comparações.
- **"Melhora" (U1 ou U2):** soma ≥ 74 **e** mais ganhas que perdidas contra U0. Soma de 72 a 73: "dentro do ruído" (variação entre execuções de ≈ 3 tarefas no dev).
- **"O trecho ajuda no melhor caso" (U3):** soma ≥ 85 (+3 sobre a exata). Abaixo disso, o trecho não acrescenta no teto.
- **Ameaça de formato:** os adaptadores foram treinados com **uma** descrição de 500 caracteres; o *prompt* com trechos é um formato novo. Se U3 ficar abaixo de 82, a leitura é ``o formato novo atrapalha'' (não ``o trecho não ajuda''), e isso é declarado; não se treina nada novo neste plano.
- Qualquer resultado, inclusive nulo, é reportado. Nenhuma variante depois de ver as 31 tarefas.

## 5. Orçamento

Inferência apenas: ≈ 12 execuções × 5 a 10 min ≈ 1 h; sequencial, `modellease`, `nvidia-smi`/`docker ps` antes (se o Qwen3.8 estiver residente, pedir autorização), *heartbeat* de 5 min com porcentagem, sem repetição automática após falha de recurso.

## 6. Ameaças à validade

Mesmas dos planos anteriores (31 tarefas usadas em doze planos; uma execução por candidato; ruído de ≈ 3 tarefas); trechos escritos por um 7B a partir da mesma documentação podem não acrescentar informação além da assinatura; formato de *prompt* fora da distribuição de treino dos adaptadores; os trechos de APIs-alvo existem por causa da premissa de índice.

## 7. Registro de desvios

(vazio)
- **03/11/2026, resultados (12 execuções `final-ex-<U1|U2|U3>-<adaptador>`; log `ex.log`; `scripts/rag_exemplos_jusante.py`; banco de 3.501 APIs com trecho, as 31 APIs-alvo todas cobertas):**
  **U1 (descrição + trecho):** 1,5B 14, 7B Instruct 17, 7B base 19, 14B 19 = **69** (contra U0 = 71: 1 ganha e 3 perdidas, p = 0,62). **U2 (só o trecho):** 13, 17, 20, 19 = **69** (3 ganhas e 5 perdidas, p = 0,73). **U3 (exata + trecho):** 20, 20, 21, 21 = **82** (exata sozinha 82: 3 ganhas e 3 perdidas, p = 1,00).
  **Leitura pelas regras registradas:** U1 e U2 **não melhoram** (soma 69 < 74; abaixo da referência 71); U3 **não sobe o teto** (82 < 85; igual a 82). **Resultado negativo: o trecho de uso não acrescenta nada à descrição, nem no cenário real nem no melhor caso.** Hipótese (não testada): os trechos foram escritos por um 7B a partir da mesma documentação e carregam pouca informação além da assinatura; o formato com trecho também é novo para os adaptadores, treinados só com a descrição.
