# Plano pré-registrado: janela de contexto completa na inferência (W1/W2) (03/11/2026)

**Status:** registrado ANTES de qualquer execução deste plano; o hash do commit é a prova de que as regras precedem os resultados.
Desvios entram em "Registro de desvios", em commits novos. Continua `PLANO-rag-exemplos-de-uso-2026-11-03.md` (em execução na data do registro; U1/U2/U3 ainda sem leitura final).

## 1. Pergunta e motivação

Observação do usuário (03/11): "podar a janela de contexto sempre trouxe problemas, devemos usar o máximo de tokens de entrada". Medido nas 31 tarefas (`resultados` do plano; cálculo em `scripts` inline): o **contexto à direita** do cursor é cortado a **1.500 caracteres** e isso atinge **19 de 31 tarefas** (mediana 2.211, p90 9.440, máximo 14.790 caracteres); o contexto à esquerda não é cortado na inferência (máximo 31.274 caracteres); a documentação recuperada é cortada a 350 caracteres e atinge **6 de 31** APIs-alvo (mediana real 193, máximo 878).
**Pergunta:** usar o contexto à direita completo (e documentos sem o corte de 350) melhora o desempenho a jusante, com os mesmos adaptadores e recuperador?
Extensão exploratória, inferência apenas. Os adaptadores foram treinados com contexto à direita de até 1.500 caracteres; usar mais é um desvio de formato pequeno (mais sufixo), declarado.

## 2. Candidatos (todos pré-registrados; sem seleção)

| Id | Contexto à direita | Documentos | Fonte dos documentos |
|---|---|---|---|
| W0 | 1.500 (atual) | 350 | referências já medidas: recuperador V1@4 **71**; exata **82** |
| W1r | **8.000** | 350 | recuperador V1@4, k = 3 (isola o efeito do contexto à direita) |
| W1 | **8.000** | **1.000** | recuperador V1@4, k = 3 (janela completa no cenário real) |
| W2 | **8.000** | exata, sem corte (observação até 1.000) | documentação exata, caminho A4 (melhor caso) |

Os 8.000 caracteres cobrem 27 de 31 tarefas por completo (p90 = 9.440; o restante é cortado a 8.000 por memória e latência); contexto à esquerda sem corte; ver "ameaças". 12 execuções: W1r, W1 e W2 com os 4 adaptadores finais (1,5B, 7B Instruct, 7B base, 14B), tentativa única, determinísticas.
Implementação: `LIMITE_DIREITA` vira parâmetro (`limite_direita`, padrão 1.500) em `prompt_fim`, `prompt_fim_com_documentos` e nas funções de execução; nenhuma execução anterior muda.

## 3. Medidas e regras (fixadas antes)

- Tarefas resolvidas por adaptador e soma; ganhas/perdidas pareadas contra a referência correspondente (W1r e W1 contra 71; W2 contra 82); teste dos sinais com Bonferroni para três comparações; contagem de gerações truncadas e do maior *prompt* em *tokens* (para documentar que a janela de 32 mil *tokens* não foi excedida).
- **"Melhora" (W1r ou W1):** soma ≥ 74 **e** mais ganhas que perdidas. Soma de 72 a 73: "dentro do ruído" (≈ 3 tarefas). **"O contexto completo sobe o teto" (W2):** soma ≥ 85.
- Se W1r ≈ W1 e ambos ≈ 71, a leitura é que o corte do contexto à direita **não** era o limitante (resultado negativo informativo).
- Qualquer resultado, inclusive nulo, é reportado. O retreino do recuperador com consulta longa **não** faz parte deste plano.

## 4. Orçamento

Inferência apenas; os *prompts* ficam maiores (até ≈ 10 mil *tokens*), então ≈ 1 a 1,5 h para as 12 execuções. Sequencial, `modellease`, só depois do término do plano do RAG com exemplos de uso (a GPU não é dividida); `nvidia-smi`/`docker ps` antes; *heartbeat* de 5 min com porcentagem; sem repetição automática após falha de recurso.

## 5. Ameaças à validade

31 tarefas já usadas em treze planos; uma execução por candidato; ruído de ≈ 3 tarefas; formato de *prompt* fora da distribuição de treino (sufixo mais longo); 4 tarefas ainda são cortadas a 8.000 caracteres à direita; o ganho possível está em poucas tarefas.

## 6. Registro de desvios

(vazio)
- **03/11/2026, resultados (12 execuções `final-jan-<W1r|W1|W2>-<adaptador>`; log `jan.log`; `scripts/janela_jusante.py`; maior *prompt* 9.700 *tokens*, **nenhuma geração truncada**):**
  **W1r (contexto à direita 8.000, documentos a 350):** 1,5B 16, 7B Instruct 19, 7B base 20, 14B 20 = **75** (contra 71: **4 ganhas e 0 perdidas**, p = 0,12). **W1 (8.000 e documentos a 1.000):** 15, 19, 20, 20 = **74** (4 ganhas e 1 perdida, p = 0,38). **W2 (exata a 1.000 e 8.000 à direita):** 20, 20, 21, 23 = **84** (contra 82: 5 ganhas e 3 perdidas, p = 0,73).
  **Leitura pelas regras registradas:** W1r (75) e W1 (74) **atendem "melhora"** (soma ≥ 74 e mais ganhas que perdidas contra 71) e chegam à faixa pré-definida de "próximo do teto" (≥ 74 = 82 − 8); **nenhuma diferença é estatisticamente significativa** (os p não passam de 0,12 e, com Bonferroni para três comparações, de 0,36). W2 (84) **não** atinge "o contexto completo sobe o teto" (≥ 85); +2 é ruído.
  **Quem ganha:** o ganho de W1r vem dos adaptadores de 7B Instruct (+2), 7B base (+1) e 14B (+1); o 1,5B fica igual a U0 (16). **Os documentos de 1.000 caracteres não acrescentam ao contexto à direita** (W1 = 74 contra W1r = 75), o que é coerente com a medida de que só 6 de 31 APIs-alvo passam de 350 caracteres. **O contexto à direita completo é o que ajuda**, mas em poucas tarefas, no limite do ruído de ≈ 3 tarefas.
  **Ressalvas:** 31 tarefas usadas em treze planos; uma execução por candidato; os adaptadores foram treinados com até 1.500 caracteres à direita (o desvio de formato foi para mais sufixo, e não prejudicou); o melhor valor local (75, ou 84 com a exata) deriva de uma comparação não ajustada por múltiplos planos. Retreinar adaptadores e recuperador com contexto longo ficou fora deste plano.
