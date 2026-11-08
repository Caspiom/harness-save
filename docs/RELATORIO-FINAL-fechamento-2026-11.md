---
title: "Relatório final de fechamento dos experimentos — TCC SAVE"
subtitle: "Estado em 08/11/2026: experimentos congelados"
lang: pt-BR
---

# 1. Resumo executivo

- **Pergunta:** um modelo pequeno e local, especializado em uma versão da biblioteca (PyTorch 2.0.0), completa chamadas de API sem um modelo de fronteira? Medimos em **31 tarefas reais** do LibEvolutionEval (mais 43 de desenvolvimento), com verificador estrutural por árvore sintática (AST) e regras fixadas antes de rodar.
- **Resposta:** a ideia original (ajuste fino **sem** documentação) **perdeu**: 11 contra 25 do modelo de fronteira com documentação. O que mais pesa é a **qualidade do modelo-base** e a **documentação exata no prompt**; o ajuste fino pesa pouco.
- **Com documentação exata**, os locais resolvem **22 a 24 de 31**. Na **1ª tentativa**, o modelo de fronteira (B2) fica em 21–22 (o 25 usa até 3 tentativas).
- **Cenário real** (documentação recuperada): soma dos quatro adaptadores de **63** (BM25) a **71** (recuperador próprio) e **75** (janela de 8.000 caracteres), contra **82–84** com a documentação exata.
- **Todas as extensões finais deram resultado negativo** (seção 3). O experimento está **congelado**.
- **Achado metodológico:** a variação só da semente de treino chega a **4 tarefas** nos modelos de 1,5B e 7B; o de 14B é estável (amplitude de 0 a 2).
- **Auditoria da medição** (05/11): verificador reprodutível e não frouxo; sem erro de leitura de *tokens*; mede reprodução exata, não funcionamento.
- **Escopo:** prova de conceito de **um** especialista (PyTorch 2.0.0, família Qwen2.5-Coder). Outros especialistas e o orquestrador revisor ficam como trabalho futuro (Etapa C).

# 2. Regras seguidas

Modelos pequenos e locais (nenhuma troca por modelo grande); TCC só com acréscimos; toda tarefa com proteção contra queda da DGX (estado atômico, *checkpoints*, retomada, guarda térmica); relatório por tarefa; nenhuma tarefa nova depois de 08/11 às 22:00; sem `qwen38-down` sem autorização (autorizado em 04, 05 e 07/11); chave de API nunca repetida; WARP desligado.

# 3. Tarefas finais da fila

| Tarefa | Resultado | Regra pré-registrada |
|---|---|---|
| `sementes-2` | 1,5B e 7B base com cinco sementes; amplitude máxima de 4 tarefas | descritivo |
| `distratores` | treinar com listas simuladas de documentos imperfeitos **não ajudou**: diferença das médias de −3,2 a −0,2 tarefa | sem melhora |
| `recuperador-2` | negativos difíceis minerados: recall@3 de 0,558 (dev) e 0,548 (31); jusante 65 (11+16+19+19) contra 71 do recuperador anterior | **não atende** (31 ≥ 0,613 e dev ≥ 0,535) |
| `qwen35-lora` | treino do Qwen3.5-9B estourou a memória unificada | inviável |
| `qwen35-fla` | com *flash-linear-attention* não passou do passo 5 na guarda de tempo | inviável |
| `sementes-14b` | 14B, sementes 1 e 2 (cenário A 22 e 22, B 23 e 23, C 20 e 18); com a semente 0: A 22, 22, 22; B 23, 23, 23; C 20, 20, 18 | descritivo |

Leitura do `sementes-14b`: o modelo de 14B é **muito mais estável entre sementes** que o de 1,5B (amplitude de 0 nos cenários A e B e de 2 no C, contra 3 e 4), de modo que os resultados do 14B têm menos incerteza de treino.

# 4. Resultados consolidados (31 tarefas)

- **Viabilidade:** E 11, E0 14, E0+LoRA 18, B1 23, B2 25 (qualquer tentativa); na 1ª tentativa B1 21–22 e B2 21–22.
- **Locais com documentação exata:** 7B base+LoRA 22, 14B+LoRA 22, Qwen3.8-27B sem treino 22, Qwen3.5-9B sem treino 24 (não se reproduz no desenvolvimento, 18 de 43).
- **Ajuste fino:** ajuda os fracos (0,5B 5→14; 1,5B 9→19) e pouco os fortes (14B 21→22); posto e épocas não mudaram nada.
- **Recuperação:** BM25 63; recuperador próprio 71; com janela de 8.000, 75; documentação exata 82–84. Recuperador próprio: recall@3 de 0,26 para 0,55.
- **Negativos documentados:** categorizador Sistema 1 (AUROC 0,44 nas 31), reordenação, rascunho, exemplos de uso, contexto longo, *skills*, fixação de versão, corpus piloto, treino com recuperação, distratores, recuperador com negativos minerados.

# 5. Auditoria da medição (05/11)

- **Reprodutível:** 0 discordâncias em 199 grupos; só 0,5% dos acertos vieram de fora da 1ª instrução; extração perdeu a chamada-alvo em 0 de 8.069 respostas.
- **Limitações:** reprodução exata, não funcionamento; 6 das 31 tarefas são copiáveis do contexto (sem elas, B2 20–21 e locais 16–18); B1/B2 têm até 3 tentativas e os locais uma.
- **Revisão manual das falhas de mesma API:** 15 casos nas 31 tarefas (4 equivalentes, 2 incertos, 9 erros reais) e 52 no desenvolvimento (14, 3 e 35).
- **Sensibilidade com verificador normalizado** (ordem de argumentos nomeados, lista/tupla, alias de módulo): 0 a 1 tarefa nas 31 e até 4 no desenvolvimento; a ordem entre configurações não muda.

# 6. Incidentes e lições

- **Superaquecimento e reinícios da DGX** (7 reinícios em 11 dias, no treino do 14B): guarda térmica com pausa a 90 °C e retomada a 72 °C; 14B movido para o fim da fila; ventilador aplicado. O treino do 14B ainda aquece a 90 °C em poucos minutos e avança em ciclos de pausa e retomada.
- **Falta de memória no `recuperador-2` (06/11):** o treino chegou a 117 GB e era morto (rc=137) em laço; resolvido com *gradient checkpointing* (variável `RECUP_CKPT=1`), uso de cerca de 9,5 GB, mesma perda e mesmos gradientes.
- **Qwen3.8 residente** bloqueia a fila por desenho (não há `qwen38-down` automático).
- **Lições:** `pgrep -f` pode matar o próprio *shell*; scripts sem guarda `__main__` executam no *import*; `qwen38-up --help` sobe o servidor.

# 7. O que entrou no TCC (só acréscimos)

Capítulo 6a: subseções de recuperador próprio, categorizador, reordenação/rascunho/exemplos/janela, contexto longo, modelos recentes, *skills*, variação entre sementes, auditoria do verificador e, nesta rodada, treino com listas simuladas, recuperador com negativos minerados, tentativa com o Qwen3.5-9B e as sementes do 14B. Capítulo 5: seção de escopo da prova de conceito. A causa dos reinícios da DGX **não** consta no texto, a pedido do usuário.

# 8. Congelamento

Os experimentos estão **congelados** a partir de 08/11/2026. Somente o treinamento por reforço e a Etapa C (servidor de agentes, triagem, cinco especialistas) ficam como trabalho futuro.

# 9. Pendências suas (não técnicas)

Revogar a chave Anthropic no console; o Lucas rodar o `vref tudo` completo na máquina dele; banca e ficha catalográfica; enviar a página de acompanhamento ao orientador; avisar o grupo; as referências novas (levantamento sobre *skills*, Harness², artigo de SQL com 1,5B) só entram se passarem pelo `vref`.

# 10. Onde estão os arquivos

`docs/PLANO-*.md` (planos pré-registrados), `docs/relatorios/*.md` (relatório por tarefa), `docs/AUDITORIA-VERIFICADOR-2026-11-05.md`, `resultados/` (telemetria e resultados), `~/Projetos/TRM-Experimentos/fila/` (fila e logs), TCC em `~/Projetos/LATEX-TCC-SAVE/template_bes/`.
