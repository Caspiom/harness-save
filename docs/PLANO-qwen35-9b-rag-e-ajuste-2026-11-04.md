# Plano pré-registrado: Qwen3.5-9B no cenário real e com ajuste fino (04/11/2026)

**Status:** registrado ANTES de qualquer execução deste plano; o hash do commit é a prova de que as regras precedem os resultados.
Desvios entram em "Registro de desvios", em commits novos. Continua `PLANO-modelos-recentes-2026-11-03.md` (N1: Qwen3.5-9B sem treino, chat A1, documentação exata: **24/31** nas 31 e **18/43** no dev) e a regra permanente: **modelos pequenos e locais** (o 9B é pequeno; não é troca para modelo grande).

## 1. Pergunta e motivação (identificada pela fila, tarefa `modelos-recentes`)

O N1 é a única medição acima de 22 e é um modelo de **9 bilhões**, compatível com a ideia do SAVE (modelo pequeno, local, especializável por LoRA). Duas perguntas:
**(1) cenário real:** com a **documentação recuperada** (V1@4, 3 documentos de 350 caracteres), em vez da exata, o 9B sem treino mantém o desempenho? A referência a vencer são os melhores adaptadores locais no cenário real: 14B e 7B base com 20 cada (janela completa W1r).
**(2) ajuste fino:** um LoRA do 9B no formato exato do uso (chat A1: contexto à direita + documentação exata) eleva o 24? Ressalva herdada: o N1 **não se reproduz no dev** (18/43, contra 26/43 do 14B sem treino), então **ambos os conjuntos são avaliados**.

## 2. Desenho (inferência e treino; sem seleção entre candidatos)

- **P1 (sem treino, recuperação):** Qwen3.5-9B, chat A1 (até 3 tentativas), raciocínio desligado, documentação = **top 3 do V1@4** (350 caracteres cada) no lugar da exata; dev (43) e 31 tarefas. 2 execuções.
- **P2 (ajuste fino):** LoRA r = 16, alpha 32, dropout 0,05, 3 épocas, lr 2e-4, acumulação 8, semente 0 (receita dos adaptadores finais), alvos: `q_proj, k_proj, v_proj, o_proj, gate_proj, up_proj, down_proj` **e** `in_proj_qkv, in_proj_z, out_proj` (camadas de atenção linear do modelo híbrido). Formato **chat A1**: as mesmas mensagens do uso (contexto à direita de 1.500 caracteres + documentação exata de 500) e resposta ```python alvo```; contexto à esquerda cortado em 12.000 caracteres; perda só na resposta; `enable_thinking = false`. **Dois adaptadores:** **dev** (215 exemplos, sem a 1.10.0) e **final** (258).
- **Avaliação do P2 (4 execuções):** (a) adaptador dev na documentação **exata**, dev; (b) adaptador final na **exata**, 31 tarefas; (c) adaptador dev com **recuperada**, dev; (d) adaptador final com **recuperada**, 31 tarefas.
Total: 2 treinos + 6 avaliações, determinísticas. Nenhuma tarefa de avaliação no treino; sem dev para escolha (configuração única).

## 3. Medidas e regras (fixadas antes)

- Tarefas resolvidas; ganhas/perdidas pareadas; teste dos sinais com Bonferroni; truncamentos; maior *prompt*.
- **P1:** "**iguala ou supera os melhores locais no cenário real**" se ≥ **22** nas 31 (os melhores adaptadores têm 20); "mantém o N1" se ≥ 22 também; abaixo de 20: "pior que os adaptadores". Reporta-se o dev ao lado (referência: N1 exata 18/43).
- **P2, "melhora confirmada":** (b) ≥ **27** (24 + 3, o ruído de ≈ 3 tarefas) **e** mais ganhas que perdidas contra o N1 exato **e** (a) ≥ **21** no dev (18 + 3). Se só as 31 melhorarem: "não reproduzida no dev". **Cenário real:** (d) ≥ P1 + 3 e mais ganhas que perdidas.
- Qualquer resultado, inclusive nulo. Nenhuma variante depois de ver as 31 tarefas.

## 4. Proteções contra queda e orçamento

Tarefas na fila (`qwen35-rag`, depois `qwen35-lora`): treino com *checkpoint* a cada 5 passos e `os.sync`; resultados por arquivo; etapas puladas se já existem; `modellease` por etapa; a etapa não inicia com o Qwen3.8 residente. **Estimativa: P1 ≈ 25 min; P2 ≈ 3 a 4,5 h** (2 treinos de ≈ 1 a 1,5 h e 4 avaliações de ≈ 15 min). **Risco declarado:** as bibliotecas de núcleo rápido da atenção linear (`fla`, `causal_conv1d`) **não estão instaladas**; o treino usa o caminho em PyTorch, possivelmente mais lento; cada etapa de treino tem limite de 4 h e, se estourar, a falha é registrada (não se instala nada sem decisão do usuário).

## 5. Ameaças à validade

31 tarefas usadas em dezoito planos; uma semente; ruído de ≈ 3 tarefas; **o N1 não se reproduz no dev**; adaptação parcial (LoRA só nas projeções listadas); o 9B é de outra família que a do restante do trabalho (Qwen3.5 contra Qwen2.5-Coder) e foi escolhido **depois** de ver o resultado nas 31 tarefas (risco de seleção: por isso o dev é obrigatório na leitura).

## 6. Registro de desvios

(vazio)
- **04/11/2026, resultados do P1 e falha do P2 (fila: `qwen35-rag` concluída; `qwen35-lora` falhou; relatório `docs/relatorios/qwen35-rag.md`):**
  **P1 (Qwen3.5-9B sem treino, chat A1, documentos recuperados V1@4 top 3):** **13/31** nas 31 (13 na 1ª tentativa; maior *prompt* 10.365 *tokens*) e **11/43** no dev, contra **24 e 18** com a documentação exata (0 ganhas e **11 perdidas** nas 31, p < 0,001; 1 ganha e 8 perdidas no dev). **Leitura pela regra (≥ 22 nas 31): não atende**; fica **7 abaixo** dos melhores adaptadores locais no cenário real (14B e 7B base: 20 cada) e abaixo até do 14B Instruct sem treino com exata. **O 24 do N1 é o melhor caso: o modelo depende da documentação exata e é muito sensível a documentos recuperados imperfeitos.**
  **P2 (ajuste fino do 9B): não executado, inviável como desenhado.** O treino em chat A1 (3.000 *tokens* de mediana, até 11 mil) executou o primeiro passo em ≈ 104 s (8 exemplos) e em seguida **esgotou a memória unificada da GPU** (`NV_ERR_NO_MEMORY` e *OOM killer* do kernel, três vezes; o kernel matou também o executor da fila, que reiniciou sozinho às 13:10 e às 13:24). Causa provável: as camadas de atenção linear do modelo híbrido rodam no caminho em PyTorch, porque `fla` e `causal_conv1d` **não estão instalados** (não se instala nada sem decisão do usuário), e o *checkpoint* de gradiente não basta com sequências longas. A estimativa de 81 passos por época a ≈ 100 s inviabilizaria também o tempo (≈ 2 h por época). **Decisão registrada:** o P2 é encerrado sem resultado; com o P1 pior que os adaptadores existentes no cenário real, o ajuste fino com a documentação exata não ataca a limitação medida (a sensibilidade à recuperação).
