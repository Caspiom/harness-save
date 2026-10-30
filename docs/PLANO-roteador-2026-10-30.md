# Plano pré-registrado: roteador real entre os modelos pequenos ajustados (30/10/2026)

**Status:** registrado ANTES de qualquer execução deste plano; o hash do commit é a prova de que as regras precedem os resultados.
Desvios entram na seção "Registro de desvios", em commits novos.

## 1. Pergunta e posição

**Pergunta.** A união das tarefas resolvidas pelos quatro modelos ajustados (0,5B, 1,5B, 3B e 7B; **22 de 31**, contra 19 do melhor isolado) é um teto que supõe saber de antemão qual modelo acerta.
Um roteador **sem acesso ao gabarito**, que decide só pelas saídas e pela confiança dos próprios modelos, recupera parte dessa diferença de três tarefas?

Extensão exploratória posterior à decisão, no mesmo protocolo dos planos anteriores (`PLANO-modelos-pequenos-2026-10-30.md`). O **verificador nunca é usado para rotear**: só para
medir, depois, se a resposta escolhida acertou. Isso reproduz a restrição do uso real, em que não há gabarito.

## 2. Insumos (nenhum treino novo)

- **Modelos:** os adaptadores já treinados e as saídas já geradas (formato FIM com documentação, tentativa única, temperatura 0).
  - **Dev (43 tarefas):** adaptadores treinados nos 215 exemplos (1.10.0 retida): 0,5B, 1,5B e 3B (`peq-*-dev`) e 7B (T1, `melhoria-t1`).
  - **Avaliação (31 tarefas):** adaptadores treinados nos 258 exemplos: 0,5B, 1,5B e 3B (`peq-*-final`) e 7B (C2, `melhoria-final-fim`).
- **Textos gerados:** os já arquivados na telemetria (`texto_gerado`); o desfecho de cada resposta no verificador também já está arquivado.
- **Computação nova:** apenas a **pontuação** de respostas candidatas por cada modelo (uma passada direta, sem geração), descrita abaixo.

## 3. Definições (fixadas agora)

- **Resposta normalizada:** do texto gerado, extrai-se o código (o primeiro bloco cercado, se houver; senão o texto inteiro), toma-se o trecho **até o fechamento do primeiro parêntese, colchete ou chave
  aberto** (ou a primeira linha, se não houver abertura), e colapsam-se os espaços em branco. É a unidade de comparação para votação e pontuação.
- **Pontuação de uma resposta por um modelo:** média do log-probabilidade por *token* da resposta normalizada seguida de `<|endoftext|>`, dado o mesmo *prompt* FIM com documentação, sob o adaptador
  correspondente. A **autopontuação** é a pontuação de um modelo para a própria resposta (confiança).
- **Ordem de prioridade (desempates):** 7B, 3B, 1,5B, 0,5B (ordem decrescente de tarefas resolvidas no dev: 23, 22, 19, 13), fixada agora.

## 4. Roteadores (todos candidatos finais; nenhum é escolhido pelo resultado)

| Id | Regra | Parâmetros livres |
|---|---|---|
| R1, voto | Escolhe a resposta normalizada mais frequente entre os quatro modelos; empate: a do modelo de maior prioridade entre os empatados. | nenhum |
| R2, confiança | Escolhe a resposta de maior autopontuação. | nenhum |
| R3, cascata | Percorre 0,5B → 1,5B → 3B → 7B e devolve a primeira resposta cuja autopontuação seja ≥ τ; se nenhuma passar, a do 7B. **τ é escolhido no dev** na grade {−0,05, −0,1, −0,2, −0,3, −0,5, −1,0} pelo maior número de tarefas resolvidas; empate: menor custo (menor τ). | τ |
| R4, reordenação cruzada | Para cada resposta normalizada única, média das pontuações dos quatro modelos; escolhe a de maior média; empate: a do modelo de maior prioridade. | nenhum |

A resposta **roteada** é o texto gerado do modelo que a produziu (no voto e na reordenação, o de maior prioridade entre os que a produziram); seu desfecho no verificador é o já arquivado.

## 5. Medidas e leituras (fixadas antes)

- **Primária:** tarefas resolvidas nas 31 pela resposta roteada. **Referências:** melhor isolado (1,5B e 7B: 19), oráculo (22), roteador aleatório (esperança = média dos quatro: 17,25) e o 27B sem treino (22).
- **Custo (proxy):** bilhões de parâmetros acionados por tarefa (soma dos tamanhos dos modelos que rodaram: isolados 0,5, 1,5, 3 e 7; R1, R2 e R4: 12; R3: média observada). Reportam-se qualidade e custo juntos.
- **"Melhora relevante" de um roteador:** **21 ou mais** nas 31 (pelo menos duas tarefas acima de 19) **e** mais ganhas que perdidas contra o 7B isolado no pareamento; caso contrário, "sem diferença distinguível de ruído".
- **Calibração (descritiva):** por modelo, a área sob a curva ROC da autopontuação para prever o acerto da própria resposta, no dev e nas 31. Diz se a confiança é informativa.
- Teste dos sinais pareado, sem correção e com correção para as quatro comparações. Qualquer resultado, inclusive nulo, é reportado; não se executam roteadores adicionais depois de ver as 31.

## 6. Orçamento e ordem

Sem treino. Cálculo das pontuações: ≈ 4 carregamentos de modelo com adaptador e ≈ 1.200 passadas diretas (4 modelos × 4 respostas × 74 tarefas): ≈ 15 a 25 min de GPU. R1 não usa GPU.
Um trabalho por vez via `modellease`; checar `nvidia-smi` e `free` antes; sem repetição automática após falha de recurso.

## 7. Ameaças à validade (declaradas)

- **n = 31 e uma execução:** o ganho possível (de 19 a 22) é de três tarefas, no ruído; por isso o limiar de "21 ou mais" é exigente e a conclusão provável é "sem diferença distinguível".
- **τ calibrado no dev com adaptadores treinados em 215 exemplos**, aplicado a adaptadores treinados em 258: a escala de confiança pode se deslocar.
- **O oráculo (22) pressupõe a escolha perfeita;** os roteadores competem também com o ruído de escolha. A autopontuação de modelos ajustados em poucos exemplos tende a ser **supreconfiante** (perda de treino muito baixa).
- **Mesma família e mesmos dados:** os modelos erram em tarefas parecidas (12 de 31 são resolvidas pelos quatro e 9 por nenhum), o que limita a complementaridade por construção.
- **Sem roteador aprendido:** com 43 exemplos de dev, treinar um classificador de roteamento não é viável; fica como trabalho futuro.
- **Verificador estrito** (correspondência estrutural): respostas equivalentes podem ser contadas como erro.

## 8. Entregas

Script de pontuação e de roteamento; tabela de pontuações e de escolhas em `resultados/roteador_2026-10/`; texto no Cap. 6a e nas Conclusões; registro no `decisionlog`.

## 9. Registro de desvios

(vazio na data do registro)
