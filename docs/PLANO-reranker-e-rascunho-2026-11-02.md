# Plano pré-registrado: reordenação (*reranker*) e "gerar primeiro, recuperar depois" (02/11/2026)

**Status:** registrado ANTES de qualquer execução deste plano; o hash do commit é a prova de que as regras precedem os resultados.
Desvios entram em "Registro de desvios", em commits novos. Continua `PLANO-recuperador-proprio-v2-2026-11-01.md` (recuperador V1@4: *recall*@3 0,548, @5 0,613, @10 0,677 nas 31; jusante k = 3: 71; exata 82; BM25 63).

## 1. Pergunta

A maior folga medida é a recuperação (71 contra 82). Duas estratégias, pedidas pelo usuário (02/11): **(1)** reordenar os 10 primeiros do recuperador com um *reranker*; **(2)** escrever um **rascunho** da chamada com um modelo sem documentação e usar a API do rascunho como consulta ("gerar, depois recuperar"), que ataca os 32% de tarefas sem a API certa nem no topo 10.
Teto da (1): *recall*@10 = 0,677, de modo que levar a API certa do topo 10 ao topo 3 acrescenta no máximo ≈ 4 tarefas com a API no topo 3. A (2) não tem teto conhecido.

## 2. Estratégia 1: *reranker*

- **R1:** Qwen3-Reranker-0,6B (Apache-2.0, `Qwen3ForCausalLM` padrão, sem código remoto), **sem treino**, formato oficial (sim/não; pontuação = P(sim)), sobre os 10 primeiros do recuperador V1@4; consulta = esquerda 800 + direita 400 caracteres; documento = até 2.000 caracteres.
- **R2:** o mesmo com **LoRA** (r = 16, alpha 32, todas as projeções), 1 época, lr 1e-4, perda de entropia cruzada binária sobre os logits sim/não; dados: 5.000 positivos sorteados (semente 0) dos mesmos pares do recuperador (reais, corpus fixado e sintéticos; dev sem a 1.10.0; final sem a 2.0.0 real), cada um com **3 negativos** (2 do BM25 e 1 irmão do mesmo pacote), sem nenhuma tarefa de dev ou avaliação.
- **Escolha no dev:** o de maior *recall*@3 do topo 10 reordenado (empate: R1). Final: uma aplicação do escolhido.

## 3. Estratégia 2: rascunho

- **Gerador do rascunho:** Qwen2.5-Coder-14B Instruct **sem adaptador e sem documentação** (FIM nativo, observação vazia), determinístico, 128 *tokens*. Roda no dev (43) e nas 31.
- **API do rascunho:** a primeira chamada do rascunho cujo caminho (resolvido pelos *imports* do contexto à esquerda e do rascunho) existe no índice da versão; se nenhuma existe, o rascunho não contribui.
- **Documentos (k = 3, 350 caracteres):** D1 = [API do rascunho] + os 2 primeiros do recuperador V1@4 (sem duplicar); se não há API do rascunho, os 3 primeiros do recuperador. D2 = o mesmo com a ordem do *reranker* escolhido na estratégia 1.
- **Escolha no dev:** *recall*@3 de D1 e D2; ambos vão ao final (nenhum é escolhido pelo resultado nas 31).

## 4. Medidas e regras (fixadas antes)

- *Recall*@1, @3, @5 e MRR da API-alvo, no dev (43) e nas 31, para: V1@4 (referência), R1, R2, D1, D2.
- **Jusante nas 31 (inferência apenas, k = 3, 4 adaptadores existentes, mesmo *prompt*):** os candidatos **R*, D1 e D2** (R* = reordenação escolhida no dev): 12 execuções. Correção de Bonferroni para três comparações contra V1@4 k = 3 (71).
- **"Melhora":** soma ≥ 74 (próximo do teto = 82 − 8) **e** mais ganhas que perdidas contra V1@4 k = 3. Soma entre 72 e 73 é lida como "dentro do ruído" (a variação entre execuções foi de ≈ 3 tarefas no dev).
- Qualquer resultado, inclusive nulo, é reportado. Nenhuma variante adicional depois de ver as 31 tarefas.

## 5. Orçamento e ordem

*Reranker* R1: minutos; R2: ≈ 1 a 2 h de treino; rascunho: ≈ 10 min; jusante: 12 execuções ≈ 1 h. Sequencial, via `modellease`, `nvidia-smi`/`docker ps` antes (se o Qwen3.8 estiver residente, pedir autorização para `qwen38-down`), *heartbeat* de 5 min com porcentagem, sem repetição automática após falha de recurso.

## 6. Ameaças à validade

Uma semente e uma execução por candidato; 31 tarefas e a variação de ≈ 3 tarefas entre execuções; o rascunho da 14B pode apontar a API errada e prejudicar (D1 troca um documento do recuperador por um do rascunho); o *reranker* tem teto de ≈ +4; 31 tarefas já foram usadas em onze planos.

## 7. Registro de desvios

(vazio)
- **02/11/2026, desvio de código (antes de qualquer resultado de R2, rascunho ou jusante):** a primeira execução do R2 falhou no passo ≈ 300: alguns exemplos têm menos de três negativos (o BM25 devolveu menos candidatos) e o vetor de rótulos assumia sempre quatro documentos por grupo (`Target size [8]` contra `input [6]`). Corrigido para `[1] + [0] * (n − 1)` e relançado; falha de código, e não de recurso. Resultado do R1 (zero-shot) já visto, antes da correção: *recall*@3 **0,442 no dev e 0,516 nas 31** contra 0,488 e 0,548 do V1@4; MRR 0,332 e 0,494 contra 0,421 e 0,535. O R1 não melhora a recuperação (o formato genérico não conhece a tarefa).
- **03/11/2026, resultados (`resultados/recuperador_proprio_2026-10/rr_metricas.json`, `rd_metricas.json`, `rascunhos_*.json`; telemetria `final-rr-<R|D1|D2>-<adaptador>`; log `rr.log`):**
  **Estratégia 1 (*reranker*), *recall*@3 dev (43) e 31 tarefas:** V1@4 0,488; 0,548 (MRR 0,421; 0,535) · R1 sem treino 0,442; 0,516 (MRR 0,332; 0,494) · R2 com LoRA 0,326; 0,355 (MRR 0,306; 0,273; perda de treino 0,19). *Recall*@10 igual (0,674; 0,677), como esperado. **Escolhido no dev: R1** (19 acertos contra 14 do R2). Nenhum supera o V1@4: o *reranker* não melhora a recuperação.
  **Estratégia 2 (rascunho):** o 14B sem documentação encontrou uma API do índice em 38 de 43 tarefas (dev) e 22 de 31, e **acertou a API-alvo em 29 de 43 e 16 de 31**. *Recall*@3: **D1 (rascunho + recuperador) 0,744 no dev e 0,645 nas 31** (MRR 0,717; 0,629); D2 (rascunho + R1) 0,721; 0,645. O *recall* sobe porque o rascunho sozinho já acerta a API em 52% (31 tarefas) a 67% (dev) das tarefas.
  **Jusante (31 tarefas, k = 3, soma dos 4 adaptadores 1,5B, 7B Instruct, 7B base, 14B):** R* (R1) **67** (14, 17, 18, 18); **D1 72** (17, 17, 19, 19); D2 70 (16, 17, 19, 18). Referências: V1@4 k = 3 = 71; BM25 63; exata 82. **Contra V1@4 (ganhas/perdidas):** R* 2/6 (p = 0,29); D1 3/2 (p = 1,00); D2 4/5 (p = 1,00).
  **Leitura pela regra registrada ("melhora": soma ≥ 74 e mais ganhas que perdidas contra o V1@4):** **nenhum candidato melhora**. D1 (72) fica na faixa 72–73 pré-definida como "dentro do ruído" (+1 sobre o V1@4, três ganhas e duas perdidas); R* (67) e D2 (70) ficam abaixo. Faltam 10 tarefas até a documentação exata (82).
  **Interpretação (hipótese):** o ganho de *recall* do rascunho vem de o 14B sem documentação já escrever a API certa em ≈ 52% das tarefas; essas são em grande parte as que o gerador acertaria de qualquer modo, e a documentação do rascunho errado (cerca de metade) não ajuda. O *reranker* genérico não conhece a tarefa e o treinado com 5.000 pares piorou. Resultado negativo para as duas estratégias.
