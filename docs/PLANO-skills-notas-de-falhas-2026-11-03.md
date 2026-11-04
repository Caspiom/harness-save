# Plano pré-registrado: "skills" (notas aprendidas das falhas), sem treinar pesos (03/11/2026)

**Status:** registrado ANTES de qualquer execução deste plano; o hash do commit é a prova de que as regras precedem os resultados.
Desvios entram em "Registro de desvios", em commits novos.

## 1. Pergunta e motivação

O artigo **WikiSkill** (arXiv:2608.27454, Tang *et al.*, 27/08/2026) melhora agentes **sem treino de pesos**: roda o agente em tarefas de treino, consolida os padrões de falha em uma base de conhecimento (a "wiki"), propõe *skills* (instruções em texto colocadas no *prompt*) e só aceita as que melhoram numa validação. Reporta ganhos médios de +12 a +24 pontos em cinco *benchmarks* (nenhum de código) com Qwen3.5/3.6, e que um 9B com *skills* supera um 27B sem elas. Li o resumo e partes do texto; os números são os do artigo, sem verificação independente.
**Pergunta:** **notas curtas aprendidas das falhas do próprio modelo nas tarefas de treino**, postas no *prompt*, melhoram o desempenho nas 31 tarefas, **além de um texto de controle do mesmo tamanho** que não vem das falhas? É um terceiro modo de dar conhecimento ao modelo, entre os pesos (LoRA) e a documentação em contexto (RAG).
Sugestão do usuário (03/11). Extensão exploratória, inferência apenas; não reabre a decisão do estudo de viabilidade.

## 2. Modelos avaliados (sem adaptador, FIM, documentação exata de 500 caracteres)

- **M14:** Qwen2.5-Coder-14B Instruct (referência: **21** nas 31; **26** no dev).
- **M7:** Qwen2.5-Coder-7B base (referência: **12** nas 31; **9** no dev).
Sem adaptador, porque os adaptadores foram treinados sem notas (formato novo). O 14B é o de menor espaço de ganho; o 7B base, o de maior.

## 3. Evolução das notas (o "Skill Proposer", adaptado)

- **Tarefas de treino:** os exemplos reais (≤ 1.10.0; **215** para o dev, sem a 1.10.0, e **258** para as 31 tarefas). Nenhuma tarefa de dev ou de avaliação entra. Divisão por API em **80% evolução** e **20% validação interna** (semente 0).
- **Rastros:** o modelo (M14 ou M7) roda nas tarefas de evolução com o verificador; guardam-se as falhas (resposta gerada, alvo, motivo).
- **Proposta:** o **próprio Qwen2.5-Coder-14B Instruct** (chat, determinístico, sem adaptador) lê as falhas em lotes de 20 e escreve notas gerais e curtas (cada nota: padrão de erro e como evitar); uma segunda chamada **funde** as notas em **no máximo 20 notas e 2.000 caracteres**, sem citar tarefas nem respostas literais.
- **Porta (*gating*):** as notas só são aceitas se a acurácia **com notas** na validação interna for **≥ a sem notas + 1 tarefa**; senão, o resultado é "nenhuma nota encontrada" e não vai às 31 (registrado).
- **Iterações:** K = 2 (a segunda reexecuta o modelo com as notas aceitas na evolução, recolhe as falhas restantes e propõe atualização, também com porta). Ao final, o texto aprovado é **fixado antes de qualquer execução no dev ou nas 31**.

## 4. Condições avaliadas (todas pré-registradas)

| Id | Notas no *prompt* (comentário antes da documentação) |
|---|---|
| K0 | sem notas (referências já medidas: M14 21; M7 12) |
| K1 | **notas evoluídas do próprio modelo** (das falhas dele) |
| K2 | **controle:** notas **gerais sobre PyTorch**, escritas pelo mesmo 14B **sem ver nenhuma falha**, mesmo tamanho (≤ 2.000 caracteres) |
| K3 | **transferência:** as notas evoluídas **do outro modelo** (M7 usa as de M14 e vice-versa) |

Execuções: no **dev** (43 tarefas), K1, K2 e K3 para M14 e M7 = **6**; nas **31 tarefas**, as mesmas **6**, para as notas fixadas (o dev serve para checar o descasamento e relatar, sem escolher: a configuração é única). Total de 12 execuções determinísticas. Implementação: `prompt_fim` ganha o parâmetro `notas` (comentário antes da documentação; padrão `None`, sem alterar execuções anteriores).

## 5. Medidas e regras (fixadas antes)

- Tarefas resolvidas por modelo e condição; ganhas/perdidas pareadas contra K0 e contra K2; teste dos sinais com Bonferroni para quatro comparações (K1 e K3 contra K0, K1 contra K2 e K3 contra K2).
- **"As notas ajudam":** nas 31 tarefas, K1 ≥ K0 + 3 (M14 ≥ 24; M7 ≥ 15) **e** mais ganhas que perdidas. **"Além do controle":** K1 ≥ K2 + 2 e mais ganhas que perdidas contra K2 (separa notas aprendidas de texto extra no *prompt*). **"Transfere":** K3 ≥ K0 + 3 nos dois modelos.
- Soma dentro de ±2 de K0: "dentro do ruído" (variação de ≈ 3 tarefas entre execuções).
- Qualquer resultado, inclusive nulo ou "nenhuma nota encontrada". Nenhuma variante depois de ver as 31 tarefas.

## 6. Orçamento e ordem

Inferência apenas: rastros nas 215 e 258 tarefas para M14 e M7 (≈ 10 min cada), propostas (≈ 15 a 20 chamadas curtas do 14B), portas e 12 execuções de avaliação: **≈ 2 h de GPU**. Sequencial, `modellease`, **depois do contexto longo e da rodada dos modelos recentes** (fila: uma tarefa de GPU por vez), `nvidia-smi`/`docker ps` antes (se o Qwen3.8 estiver residente, pedir autorização), *heartbeat* de 5 min com porcentagem, sem repetição automática após falha de recurso.

## 7. Ameaças à validade (declaradas)

- **Transferência de versão:** as notas vêm de tarefas de versões ≤ 1.10.0 e são aplicadas a tarefas da 2.0.0 (API introduzida ou depreciada); regras sobre o passado podem enganar.
- **Pouco material:** 215 a 258 tarefas, ~ 20% delas falhas do 14B (menos de 60 falhas); o 7B base falha mais (~ 60%), mas com notas de pior qualidade.
- **Autoria das notas:** o 14B é também o modelo avaliado (M14), o que favorece K1; o controle K2 usa o mesmo autor.
- **Ruído:** 31 tarefas usadas em dezesseis planos e ≈ 3 tarefas de variação entre execuções; formato de *prompt* novo para os modelos (sem adaptador).
- O artigo não avalia código; o ganho lá pode não existir aqui.

## 8. Registro de desvios

(vazio)
- **03/11/2026, correção de orçamento e simplificação (antes de qualquer execução deste plano):** a medição das execuções existentes mostra **8,9 s por tarefa no 14B e 6,2 s no 7B base** sem adaptador (sem fim de texto, as 128 *tokens* são geradas), o que eleva o custo das evoluções a ≈ 85 e ≈ 60 min por modelo com K = 2. Para caber no tempo, **cada modelo evolui um único conjunto de notas**, a partir dos **215 exemplos sem a 1.10.0** (o mesmo conjunto serve ao dev e às 31 tarefas; não contém nenhuma tarefa de dev nem de avaliação), em vez de dois conjuntos (215 e 258). Nova estimativa: ≈ 2,5 h de evolução + ≈ 1 h de avaliação = **≈ 3,5 h de GPU**. A chave de API usada na divisão 80/20 é extraída do alvo (nome pontilhado antes do primeiro parêntese). As regras da seção 5 não mudam.
- **04/11/2026, erro de código detectado na fila e evolução refeita (antes de qualquer avaliação no dev ou nas 31 tarefas):** os identificadores das tarefas de treino (`libevo-torch-01` etc.) **se repetem entre versões**; as 215 tarefas colapsavam em 49 identificadores, o que associava as falhas ao contexto errado e contava a validação (39 tarefas) em 10 e 7 acertos. O resultado da primeira evolução do 14B ("nenhuma nota", portas rejeitadas com 10 contra 10) é **inválido** (arquivos renomeados `INVALIDO_*`; não contam). Corrigido com a chave (versão, identificador) e a evolução dos **dois** modelos foi refeita do zero. Outro incidente: a primeira tentativa do 7B base foi **morta por falta de memória do sistema (`rc=137`)** porque o servidor Qwen3.8 subiu de madrugada durante a etapa; o servidor foi derrubado com autorização do usuário.
- **04/11/2026, resultados (fila, tarefa `skills`, evolução refeita após a correção; relatório `docs/relatorios/skills.md`; `resultados/skills_2026-11/`):**
  **Evolução (176 tarefas de evolução, 39 de validação, K = 2):** M14: 95 falhas na iteração 1 e 95 na 2 (a segunda repete a primeira porque nenhuma nota foi aceita), validação **18 antes e 18 com notas**, portas **rejeitadas**; M7 base: 137 falhas, validação **9 contra 9**, portas **rejeitadas**. **Resultado: "nenhuma nota encontrada" nos dois modelos**; K1 e K3 foram pulados pelo protocolo.
  **Controle K2 (14B escrevendo notas gerais de PyTorch sem ver falhas, 31 tarefas e dev):** M14 **23** nas 31 (K0 21; 2 ganhas e 0 perdidas, p = 0,50) e **22 no dev (K0 26)**; M7 **11** (K0 12; 1 ganha e 2 perdidas) e 7 no dev (K0 9).
  **Leitura pelas regras registradas:** as notas aprendidas das falhas **não ajudam** (nenhuma passou pela porta de validação); o controle com notas gerais ficou **dentro do ruído** nas 31 (+2 no 14B, −1 no 7B) e **abaixo do sem notas no dev** (−4 e −2), de modo que nem texto extra no *prompt* ajuda de forma reprodutível. **Resultado negativo.**
  **Interpretação (hipóteses, não testadas):** (1) as falhas no treino (versões ≤ 1.10.0) são sobretudo de conhecimento de API específico de cada tarefa, não de regras gerais que caibam em notas curtas; (2) 20 notas e 2.000 caracteres geradas por um 14B a partir de ≈ 100 falhas são pouco para mexer na acurácia de 39 tarefas de validação (um ganho exigido de ≥ 1 tarefa); (3) o artigo que motivou o plano (WikiSkill) não avalia código. **Ressalvas:** primeira evolução do 14B invalidada por erro de código (ids repetidos entre versões) e o 7B base morto por falta de memória (registrados acima); uma execução por candidato.
