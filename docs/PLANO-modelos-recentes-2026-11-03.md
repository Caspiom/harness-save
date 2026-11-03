# Plano pré-registrado: modelos pequenos mais recentes, sem treino (03/11/2026)

**Status:** registrado ANTES de qualquer execução deste plano; o hash do commit é a prova de que as regras precedem os resultados.
Desvios entram em "Registro de desvios", em commits novos.

## 1. Pergunta e motivação

Todos os adaptadores usam a família **Qwen2.5-Coder** (2024): escolha por tamanhos comparáveis na mesma família, formato FIM nativo, licença e encaixe técnico, fixada cedo (stack de setembro; piloto de 27/10). O resultado geral do trabalho é que **o modelo-base pesa mais que qualquer técnica** e já há modelos pequenos mais novos. **Pergunta:** um modelo pequeno mais recente, **sem nenhum treino**, e com a documentação exata no *prompt*, alcança os melhores resultados locais (22 de 31: 14B e 7B base ajustados, 27B sem treino) ou o de B2 (25)? Sugestão do usuário (03/11), após o artigo do Mellum 2.1.

## 2. Candidatos (verificados no Hugging Face em 03/11/2026)

| Id | Modelo | Licença | Tamanho | Observações verificadas |
|---|---|---|---|---|
| N1 | `Qwen/Qwen3.5-9B` (pós-treinado), modo **chat**, raciocínio desligado | Apache-2.0 | 19,3 GB | arquitetura `Qwen3_5ForConditionalGeneration` (multimodal), sem código remoto; `transformers` 5.17 a reconhece |
| N2 | `Qwen/Qwen3.5-9B-Base`, modo **FIM** (A4), com os *tokens* `<\|fim_prefix\|>`, `<\|fim_suffix\|>`, `<\|fim_middle\|>` | Apache-2.0 | ≈ 19 GB | os *tokens* FIM existem no tokenizador, **mas o cartão do modelo não afirma que o FIM foi treinado**: pode falhar |
| N3 | `JetBrains/Mellum2.1-12B-A2.5B-Thinking` (MoE, 2,5 bilhões ativos), modo **chat com raciocínio** | Apache-2.0 | 24,3 GB | arquitetura `MellumForCausalLM`, sem código remoto, reconhecida pelo `transformers`; **o Mellum 2.1 só tem versões "Thinking"**: o *checkpoint* Base (com *tokens* FIM `<fim_prefix>` etc.) é o do Mellum 2, e o formato FIM dele não é documentado, por isso **FIM do Mellum fica fora** |

Fora do escopo: treino de qualquer modelo novo; outros tamanhos; a versão multimodal; modelos de 27B ou mais.

## 3. Protocolo (idêntico ao do C3, o 27B de 22 de 31)

- **Documentação exata** de 500 caracteres, sem adaptador, execução **determinística** (temperatura 0), verificador de correspondência estrutural, 31 tarefas. N1 e N3 em **chat com a variante A1** e até 3 tentativas (como o C3); N2 em FIM, tentativa única (como as variantes A4).
- **Raciocínio:** N1 com o raciocínio **desligado** (`enable_thinking = false`, como o Qwen3.8 do C3); N3 **com** raciocínio, porque o modelo só existe nessa versão (limite de 4.096 *tokens* de saída; a resposta é extraída depois do bloco de raciocínio; gerações truncadas são contadas).
- **Verificação de compatibilidade no dev (43 tarefas), antes das 31:** uma execução de cada candidato no dev, **só para confirmar que o modelo carrega e que a saída é interpretável**. Se N2 acertar menos de 5 do dev (o piso de um modelo que não sabe FIM), é registrado como "FIM não funcional" e **não** vai às 31; nenhum candidato é escolhido pelo dev.
- Falhas de carga ou de formato são desvios de código/compatibilidade, relatados, e não resultados.

## 4. Medidas e regras (fixadas antes)

- Tarefas resolvidas, truncamentos e tokens por tarefa; ganhas/perdidas pareadas contra: o 14B sem treino (21), os melhores locais (22, C3) e B2 (25); teste dos sinais com Bonferroni para três comparações.
- **"Iguala os melhores locais":** ≥ 22. **"Supera todos os locais":** ≥ 23. **"Dentro do ruído de B2":** ≥ 22 (a três de 25). Abaixo de 21: "abaixo do 14B sem treino".
- Reporta-se cada candidato; nada é escolhido pelo resultado nas 31 tarefas. Qualquer resultado, inclusive nulo.

## 5. Orçamento e ordem

Só inferência. Estimativa: N1 e N2 ≈ 15 a 30 min cada; N3 mais lento pelo raciocínio (≈ 30 a 60 min); download ≈ 63 GB. Sequencial, `modellease`, **só depois do término do plano do contexto longo** (a GPU não é dividida; o treino está em andamento), com `nvidia-smi`/`docker ps` antes (se o Qwen3.8 estiver residente, pedir autorização), *heartbeat* de 5 min com porcentagem e sem repetição automática após falha de recurso.

## 6. Ameaças à validade

31 tarefas já usadas em quinze planos e ruído de ≈ 3 tarefas; **zero-shot com documentação exata** é o melhor caso (a recuperação ficou fora); chat contra FIM não é comparável ponto a ponto; o Mellum 2.1 é um modelo de raciocínio treinado para agentes, não para completar linhas; o N2 pode simplesmente não ter FIM; modelos mais recentes podem ter visto o *benchmark* (contaminação não avaliada).

## 7. Registro de desvios

(vazio)
