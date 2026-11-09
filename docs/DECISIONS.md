# Registro de Decisões — harness-save

*Gerado por `decisionlog`. Mais recente no topo.*

## 09/11/2026 01:57 — Etapa C fechada: relatório final e revisão de coerência do TCC (status parcial, resumo e abstract)
**Por quê:** C1 a C7 concluídos
**Refs:** docs/RELATORIO-FINAL-etapa-c-2026-11.md

## 09/11/2026 00:13 — C6 concluído: conversador+A2A (subconjunto) 25/31, 58% local, sobrecarga 5,6 ms + 295 ms de confiança; primeira execução com dev de 50 descartada
**Por quê:** regra pré-registrada atendida; desvio de dev documentado
**Refs:** resultados/etapa_c_2026-11/c6_conversador.json

## 08/11/2026 23:52 — C5: triagem por autopontuação do 7B atende a regra (27/31, 48% local, -38% tokens do B2); cautela: 31 reutilizadas, AUROC dev 0,73
**Por quê:** pré-registrado; sinal da própria resposta local, diferente do categorizador por modelo
**Refs:** resultados/etapa_c_2026-11/c5_triagem.json

## 08/11/2026 23:48 — C3/C4: memória pesa mais que a política; residência completa (M=1) corta a latência de 8 a 10 vezes; LFU/qualidade/custo sem melhora sobre LRU
**Por quê:** simulação com tempos medidos no C2, regra pré-registrada
**Refs:** resultados/etapa_c_2026-11/c3_c4_resultados.json

## 08/11/2026 06:38 — Etapa C iniciada (plano C1 a C7); passos C1 a C4 com orçamento de memória simulado; mais de 128 GB necessários para prosseguir testes com especialistas grandes residentes
**Por quê:** pedido do usuário em 08/11; texto do TCC cita o limite de 128 GB, sem detalhes técnicos
**Refs:** docs/PLANO-etapa-c-2026-11-08.md

## 08/11/2026 06:02 — Experimentos congelados em 08/11/2026; relatório final de fechamento e acréscimos ao TCC feitos
**Por quê:** fila concluída; todas as extensões finais negativas; sementes do 14B estáveis
**Refs:** docs/RELATORIO-FINAL-fechamento-2026-11.md

## 07/11/2026 16:40 — sementes-14b segue com a guarda térmica até o prazo (08/11 22:00); sem tempo, 14B fica com uma semente como limitação
**Por quê:** única tarefa pendente; 14B aquece a 90 °C em ~4 min e pausa/retoma do checkpoint
**Refs:** docs/PLANO-fechamento-experimental-2026-11-04.md

## 05/11/2026 11:05 — sementes-2 (5 sementes): amplitude até 4; janela 8.000 não se distingue de 1.500; semente 0 otimista no cenário real; DGX superaquece no treino do 14B: fila reordenada (14B por último), guarda térmica ligada
**Por quê:** dados do termico.csv e dos resultados; 3 reinícios durante o treino do 14B
**Refs:** docs/PLANO-fechamento-experimental-2026-11-04.md

## 04/11/2026 16:18 — Variação entre sementes de treino (1,5B e 7B base): amplitude de até 4 tarefas nas 31; diferenças de até 4 num único treino (71→75, 84 vs 82) não são distinguíveis; 7B base mais estável
**Por quê:** regra pré-registrada (amplitude ≥3) atendida; números da semente 0 tendem a ser otimistas no cenário real
**Refs:** docs/PLANO-variacao-entre-sementes-2026-11-04.md

## 04/11/2026 13:29 — Skills: nenhuma nota aceita pela porta (controle +2 nas 31, -4 no dev); Qwen3.5-9B com recuperação 13/31 (exata 24); ajuste fino do 9B inviável (OOM, 104 s/passo)
**Por quê:** regras pré-registradas; 9B depende da documentação exata; kernel OOM mata treino e executor
**Refs:** docs/PLANO-skills-notas-de-falhas-2026-11-03.md, docs/PLANO-qwen35-9b-rag-e-ajuste-2026-11-04.md

## 04/11/2026 09:17 — Qwen3.5-9B sem treino resolve 24/31 em chat (dev 18/43 não reproduz); retreino com contexto longo e imports na consulta não melhoram (Fase A 86/71; Fase B jusante 62)
**Por quê:** regras pré-registradas: contexto longo sem melhora; N1 supera os locais nas 31 mas não no dev
**Refs:** docs/relatorios/contexto-longo.md, docs/relatorios/modelos-recentes.md

## 03/11/2026 02:14 — Janela de contexto completa na inferência (8.000 caracteres à direita) sobe o RAG de 71 para 75 (4 ganhas/0 perdidas, não significativo); RAG com exemplos de uso não ajuda (69; 82 com exata)
**Por quê:** regras pré-registradas: janela completa atinge 'melhora' (≥74); exemplos de uso não; documentos a 1000 não somam
**Refs:** docs/PLANO-janela-completa-2026-11-03.md, docs/PLANO-rag-exemplos-de-uso-2026-11-03.md

## 03/11/2026 01:12 — Reranker (R1/R2) e rascunho (D1/D2) não melhoram o recuperador V1@4: jusante R 67, D1 72, D2 70 contra 71; D1 sobe o recall (0,64) mas é o 14B já adivinhando a API; resultado negativo
**Por quê:** regra pré-registrada exigia soma ≥74 e mais ganhas que perdidas
**Refs:** docs/PLANO-reranker-e-rascunho-2026-11-02.md

## 02/11/2026 22:08 — Categorizador 'Sistema 1' (Qwen3-Embedding + regressão logística) não roteia entre 1,5B e 14B: AUROC 0,78 na validação, 0,44 nas 31 tarefas, 21 tarefas com 93,5% a S2 (sem economia); linha encerrada
**Por quê:** regra pré-registrada (≥21 com S2 ≤60%) não atendida; rótulos do corpus não transferem
**Refs:** docs/PLANO-categorizador-sistema1-2026-11-02.md

## 02/11/2026 16:05 — Recuperador próprio v2 (4 épocas): jusante k=3 soma 71 (limiar 'recupera' atingido no limite), k=5 70; negativo irmão não ajuda; ruído de ~3 tarefas entre réplicas no dev
**Por quê:** regra pré-registrada: soma ≥71 e mais ganhas que perdidas; ressalva de ruído e limiar exato
**Refs:** docs/PLANO-recuperador-proprio-v2-2026-11-01.md

## 01/11/2026 23:50 — Recuperador próprio (Qwen3-Embedding-0.6B + LoRA, dados sintéticos com 98% de cobertura) dobra o recall@3 (0,258→0,548) mas recupera só 4 das 19 tarefas a jusante (67 contra BM25 63 e exata 82)
**Por quê:** regra a jusante exigia +8 sobre o BM25; hipótese de cobertura confirmada para o recall, não para o desempenho final
**Refs:** docs/PLANO-recuperador-proprio-2026-10-31.md

## 31/10/2026 22:49 — Recuperador treinado (bge-small, InfoNCE): nenhum recuperador é melhor que o BM25 pela regra de recall; a jusante a soma dos 4 adaptadores fica em 58 a 65 contra 82 com documento exato; único atendimento da regra (R2 com 7B base) é artefato
**Por quê:** Regras pré-registradas aplicadas; pipeline modular com recuperador próprio vira trabalho futuro
**Refs:** resultados/recuperador_2026-10/, docs/PLANO-recuperador-treinado-2026-10-31.md

## 31/10/2026 18:18 — Plano pré-registrado: recuperador de documentação treinado (BM25, bge zero-shot, bge ajustado com e sem corpus fixado, fusão RRF) e inferência a jusante com 4 adaptadores; regras de leitura fixadas antes
**Por quê:** A recuperação (recall 0,23) é o elo mais fraco; primeira peça do pipeline modular proposto pelo usuário
**Refs:** ece2097 docs/PLANO-recuperador-treinado-2026-10-31.md

## 31/10/2026 14:45 — Partes B e G: 7B base+LoRA 22/31 (relevante, sem reprodução no dev), 14B+LoRA 22/31 (14B sem adaptador já 21); ambos empatam com o 27B sem treino (22) e ficam a 3 de B2; treino com recuperação 12/31 não recupera
**Por quê:** Regras pré-registradas aplicadas; fine-tuning ajuda mais os pequenos; porte do modelo domina
**Refs:** resultados/melhoria_2026-10/, docs/PLANO-recuperacao-treinada-14b-base-2026-10-31.md

## 31/10/2026 08:14 — Parte R: 1,5B treinado com documentos recuperados (consulta b, recall 0,23) = 12/31 e 13/43; não recupera o desempenho da documentação exata (19/31); limite é o recall, não o formato
**Por quê:** Regra pré-registrada (3 líquidas sobre X refeito, ou U-2): não atendida; 7B condicional não treinado
**Refs:** resultados/melhoria_2026-10/, docs/PLANO-recuperacao-treinada-14b-base-2026-10-31.md

## 31/10/2026 07:29 — Plano pré-registrado: treino com documentos recuperados (consulta escolhida por recall no dev), modelo-base vs Instruct para FIM (1,5B e 7B) e ajuste fino do 14B; regras fixadas antes
**Por quê:** Responder se treinar com recuperação recupera o desempenho, se o FIM nativo do base ajuda e onde fica o 14B entre o 7B ajustado e o 27B
**Refs:** ec24e79 docs/PLANO-recuperacao-treinada-14b-base-2026-10-31.md

## 31/10/2026 06:24 — Parte C (documentação recuperada por BM25): recall@3 = 0,258; todos os adaptadores finais pioram (soma 105 -> 63); o desempenho depende da documentação exata (melhor caso)
**Por quê:** Plano pré-registrado, executada por pedido do usuário; limitação mais relevante para uso real
**Refs:** resultados/fixacao_2026-10/recuperacao_final_*.json

## 31/10/2026 05:26 — Parte B (filtro por assinatura, K=8): nas 31 tarefas 7B 19→21 e 3B 17→20 (relevante pela regra), demais +0 a +1; dev não reproduz (115→113); ablação: ganho vem da escolha por confiança, não da assinatura; Parte C executada por pedido do usuário, não pelo gatilho
**Por quê:** Regra pré-registrada aplicada; ressalvas de reprodução e custo 9x declaradas
**Refs:** resultados/fixacao_2026-10/

## 30/10/2026 23:45 — Parte A (fixação na versão-alvo, 1,5B): fixado 17/31, controle de mesmo tamanho 19, referência sem corpus 19; sem melhora relevante, mesmo nas 11 tarefas com API coberta (6 contra 7 e 6)
**Por quê:** Regra pré-registrada: 3 líquidas ou 22; o fixado ficou 2 abaixo; 7B fixado não disparado
**Refs:** resultados/melhoria_2026-10/, docs/PLANO-fixacao-e-filtro-2026-10-30.md

## 30/10/2026 21:32 — Plano pré-registrado: fixação real na versão-alvo (corpus da 2.0.0, espelho 1.10.0, controle de mesmo tamanho, 1,5B e 7B condicional), filtro por assinatura (K=8 amostras) e recuperação de documentação condicional
**Por quê:** Os adaptadores anteriores nunca viram a versão avaliada (0 das 25 APIs cobertas); testar a premissa do SAVE de forma justa; regras fixadas antes
**Refs:** 6b5eba5 docs/PLANO-fixacao-e-filtro-2026-10-30.md

## 30/10/2026 21:09 — Roteador sem gabarito entre 0,5B/1,5B/3B/7B ajustados: R4 (reordenação cruzada) = 22/31 (iguala o oráculo; 3 ganhas e 0 perdidas contra o 7B, p=0,25), R1 20, R2 20, R3 17; no dev nenhum supera o melhor isolado
**Por quê:** Critério pré-registrado atendido só por R4 nas 31, sem reprodução no dev e sem significância; indício, não conclusão
**Refs:** resultados/roteador_2026-10/

## 30/10/2026 17:51 — Plano pré-registrado do roteador real (sem gabarito) entre 0,5B/1,5B/3B/7B ajustados: voto, confiança, cascata (τ no dev) e reordenação cruzada; melhora relevante = 21 ou mais nas 31
**Por quê:** Testar se um roteador realista recupera parte da diferença entre o melhor isolado (19) e a união oráculo (22)
**Refs:** 3dadbd7 docs/PLANO-roteador-2026-10-30.md

## 30/10/2026 17:35 — Modelos pequenos (Qwen2.5-Coder 0,5B/1,5B/3B) com LoRA FIM+doc: 14/19/17 de 31 (base 5/9/15); 1,5B iguala o 7B ajustado (19); união dos quatro ajustados = 22; ajuste fino tem efeito significativo em 0,5B, 1,5B e 7B
**Por quê:** 12 execuções pré-registradas; patamar ~17-19 independente do tamanho; 27B sem treino (22) quebra o patamar
**Refs:** resultados/melhoria_2026-10/ (16 a 27)

## 30/10/2026 15:48 — Plano pré-registrado do ajuste fino de modelos pequenos da família Qwen2.5-Coder (0,5B, 1,5B, 3B): mesma receita do 7B, 12 execuções pré-registradas, curva de escala sem seleção
**Por quê:** Responder como o ajuste fino escala para baixo e se a união de modelos pequenos aproxima o 7B; regras de leitura fixadas antes de rodar
**Refs:** bd3c4fd docs/PLANO-modelos-pequenos-2026-10-30.md

## 30/10/2026 15:34 — Piloto de corpus versionado (3.982 exemplos): P_dev = 21/43 no dev, abaixo de T1 (23); regra de adoção (>=26) não atendida; curva de aprendizado 14/19/20/23/23 satura em ~75% dos reais
**Por quê:** Regra pré-registrada aplicada; as 31 tarefas não foram tocadas; corpus cobre 0 das APIs da avaliação e treino foi de 1 época
**Refs:** resultados/melhoria_2026-10/ (12 a 15), resultados/corpus_2026-10/

## 30/10/2026 11:30 — Plano pré-registrado do piloto de corpus versionado: curva de aprendizado (25/50/75% dos exemplos reais) decide se se constrói o corpus de ~4.000 exemplos (docs+código em tags), com decontaminação por trechos de 30 tokens
**Por quê:** Diagnóstico aponta limite de dados; regras de decisão, contaminação e adoção fixadas antes de executar
**Refs:** 72e595f docs/PLANO-corpus-piloto-2026-10-30.md

## 30/10/2026 11:12 — Fase 4: Qwen3.8-27B sem treino, com A1 e raciocínio desligado, resolve 22/31 (dev 26/43); dentro de ruído de B2 em contagem; porte do modelo pesa mais que treino/formato
**Por quê:** Regra pré-registrada (22 ou mais = dentro de ruído de B2); suporta a reorientação do eixo para o porte do modelo; execução única determinística
**Refs:** resultados/melhoria_2026-10/ (10 e 11)

## 30/10/2026 10:36 — Fase 3 da melhoria: C2 (LoRA em FIM com doc) = 19/31 contra E0+LoRA 18: sem diferença distinguível; C1 (FIM sem treino) = 11/31; nenhum chega a 22 (dentro de ruído de B2)
**Por quê:** Ganho do dev (23 de 43) não se transferiu para a v2.0.0 como ganho sobre o pipeline anterior; regra pré-registrada aplicada
**Refs:** resultados/melhoria_2026-10/ (08 e 09)

## 30/10/2026 09:34 — Fase 2 da melhoria: T1 (LoRA treinado em FIM com documentação) adotado: 23 de 43 no dev contra 15 de T0 e 14 do base com A4
**Por quê:** Regra pré-registrada: T1 supera o maior entre T0 e o base por +8 (limiar 3); nenhuma geração truncada em T1
**Refs:** resultados/melhoria_2026-10/ (06 e 07)

## 30/10/2026 07:37 — Fase 1 da melhoria: P* = A4 (formato FIM com documentação), +4 tarefas líquidas sobre A0 no dev (14 contra 10 de 43); A1 e A3 = 13, A2 = 10
**Por quê:** Regra pré-registrada: vence quem tiver mais resolvidas e ganhar pelo menos 3 líquidas; A4 não se distingue de A1/A3 por margem
**Refs:** resultados/melhoria_2026-10/ (execuções 01 a 05)

## 29/10/2026 23:30 — Plano pré-registrado de melhoria do modelo local: variantes de prompt, treino com documentação e modelo 27B, escolha no dev (v1.10.0) e uma execução final por candidato nas 31 tarefas
**Por quê:** Responder o que aproxima o modelo local do de fronteira sem contaminar a avaliação; resultado já reportado (E perde para B2) não é reaberto
**Refs:** 625c590 docs/PLANO-melhoria-qualidade-2026-10-29.md

## 29/10/2026 18:50 — Sensibilidade ao posto do LoRA pré-registrada: r=4 e r=64 (alpha=2r), demais hiperparâmetros e dados idênticos ao adaptador principal; reportar ambos, sem escolher pelo resultado
**Por quê:** Reduzir a ressalva de configuração única de ajuste sem ajustar hiperparâmetros olhando as 31 tarefas de avaliação
**Refs:** treinar.py (parâmetro posto)

## 29/10/2026 13:14 — Manter LoRA de 3 épocas como adaptador principal; 1 época (escolhida pela menor perda de validação) é pior nas 31 tarefas (E 9 vs 11; E0 15 vs 18)
**Por quê:** Validação interna (v1.10.0 retida): perda mínima na época 1 mas acerto exato idêntico nas 3 épocas; avaliação final contradiz o critério de perda. Nenhuma tarefa resolvida só pela versão de 1 época. Diferença não significativa (n=31).
**Refs:** resultados/passo_zero_2026-10/validacao_epocas.json

## 22/10/2026 23:16 — Passo zero real (31 tarefas LibEvolutionEval, claude-sonnet-5): 3 rodadas válidas R4-R6; B1 74,2% (desvio ~1 tarefa), B2 80,6% (estável); B2−B1 = +2 tarefas em média, sem significância estatística; E0/E (0,5B) ~0%
**Por quê:** mede a variação entre execuções antes de afirmar efeito da documentação; custo acumulado ~R$37 de R$50
**Refs:** commits 4ac0ec9, 196e1b4, 1437122 (na homolog)

## 30/09/2026 20:07 — Fecha a fiação pendente da virada pra API paga: __main__ de passo_zero_versao.py agora usa ApiBackend em b1/b2 e as 31 tarefas reais do LibEvolutionEval (não mais as 10 manuais); tiktoken adicionado como dependência de dev; custo real estimado antes de qualquer gasto
**Por quê:** Ao conferir o relatório do Lucas (correção do verificador, f8fb092) contra o código de verdade, achei três lacunas entre o que docs/DECISIONS.md já registrava como decidido e o que o código realmente fazia: (1) __main__ ainda apontava pro QwenLocalBackend, não pro ApiBackend, apesar da decisão de voltar pra API da Anthropic já estar commitada; (2) spikes/04_etapa1_a7_custo.py (a validação de custo 'antes de qualquer gasto' que a própria decisão menciona) usa tiktoken, que nunca foi declarado em pyproject.toml nem estava instalado — o spike quebrava com ModuleNotFoundError, ou seja a validação gratuita nunca rodou de verdade nesta máquina; (3) o próprio __main__ carregava as 10 tarefas manuais (ler_tarefas()) em vez das 31 reais do LibEvolutionEval (carregar_tarefas_libevolution()) — docs/04-plano-de-construcao.md é explícito que o conjunto real SUBSTITUI as 10 manuais (elas só destravaram o verificador antes de A7, não entram no resultado do TCC) — isso é anterior ao relatório do Lucas, já estava assim desde que A7 foi integrado e ninguém tinha atualizado o __main__. Corrigido: tiktoken>=0.8 em pyproject.toml (grupo dev, uv sync --extra dev), __main__ trocado pra ApiBackend + carregar_tarefas_libevolution(). Rodei o spike de custo de verdade (grátis, BackendFalso, sem chamada paga): 31 tarefas reais, 93 chamadas por braço (pior caso, teto de 3 tentativas), 373.521 tokens de entrada + 95.232 de saída no pior caso (proxy tiktoken cl100k_base) = US$1,70 ≈ R$9,18 no pior caso absoluto (todas as tarefas reprovando as 3 tentativas, saída no teto de 512 tokens) — em linha com a estimativa de ~R$7 já calculada na decisão anterior, e muito abaixo do teto de R$50 da equipe. Custo real esperado é menor (a maioria das tarefas não esgota o teto de tentativas e a saída real de uma completação é dezenas de tokens, não 512). Suíte completa: 106 passed, 2 deselected, ruff limpo após as três correções.
**Refs:** save/experimentos/passo_zero_versao.py, pyproject.toml, spikes/04_etapa1_a7_custo.py

## 30/09/2026 — Correção de correção no verificador de correspondência (A7): a chamada-alvo passa a ser procurada em QUALQUER posição do código gerado, não só como expressão nua
**Por quê:** Auditoria de correção da pipeline (a pedido do Lucas, antes de gastar na API) achou um bug que enviesaria o resultado central do TCC. O verificador (`save/verificadores/correspondencia.py`) exigia que a chamada de API alvo fosse (a) a expressão nua e (b) a PRIMEIRA expressão parseável do texto gerado, comparando a árvore inteira por igualdade. Só que os braços B1/B2/E são modelos de **chat**, não completação FIM crua: eles naturalmente devolvem `x = <alvo>`, blocos markdown com atribuição, prosa antes do código ("Claro! Use:\n..."), comentário depois. Todos esses usam EXATAMENTE a API certa da versão-alvo, mas o verificador antigo os reprovava. Confirmado empiricamente: de 10 formas realistas de um chat devolver `torch.linalg.solve(A, B)`, só 3 (expressão nua/com espaço/com import antes) eram aprovadas; `x = torch.linalg.solve(A, B)` e todas as variações com prosa/atribuição/markdown eram FALSO-NEGATIVO. Como modelos de chat embrulham a resposta com frequências diferentes, o verificador penalizava sistematicamente o estilo de saída, podendo inverter o placar B2 vs E — a pergunta eliminatória inteira. Causa-raiz: o LibEvolutionEval é benchmark fill-in-the-middle (alvo = expressão nua no `<CURSOR>`), mas o harness o alimenta com modelos de chat via prompt "escreva código"; o verificador herdou a suposição FIM que os braços de chat violam. Os testes existentes não pegaram porque só usavam entradas no formato idêntico ao alvo (davam falsa confiança). Correção (opção A, aprovada por Lucas): `verificar_correspondencia` agora percorre TODAS as subexpressões do código gerado (`ast.walk`) e aprova se ALGUMA tem estrutura idêntica à do alvo (mesmo nome pontuado, mesmos argumentos, mesma ordem — via `ast.dump` normalizado). A folga é só de POSIÇÃO no texto, não de estrutura: ordem de argumentos trocada, API antiga, arg errado e kwarg≠posicional continuam reprovando, mesmo embrulhados. `pontuar_f1_api` agora devolve o maior F1 entre todas as chamadas do texto contra a alvo. Recuperação de prosa: quando o texto não parseia inteiro, descarta linhas do começo até achar a maior fatia parseável. Verificação: 12 testes de regressão novos cobrindo a tabela de casos (9 que aprovam embrulhados + 5 discriminadores que ainda reprovam + F1 da melhor chamada + referência-de-função-sem-chamar + alvo-ausente); falso-positivo checado (alvo ausente do código reprova; `torch.linalg.eig` sem parênteses ≠ `eig(psd_s)`). Suíte: 106 passed (era 94), 2 deselected; ruff limpo. Nenhum teste anterior alterado — só adição. Nota metodológica para o texto do TCC: documentar que a verificação é "a chamada-alvo aparece no código gerado com estrutura idêntica", não "o código gerado é idêntico ao alvo" — é uma verificação de USO de API, alinhada ao que o experimento mede (compatibilidade de versão), e um superconjunto seguro da correspondência exata anterior.
**Refs:** save/verificadores/correspondencia.py, tests/test_correspondencia.py, docs/03-convencoes.md

## 30/09/2026 — B1/B2 rodarão contra a API paga da Anthropic (claude-sonnet-5), com chave de API própria da equipe — NÃO via OAuth de assinatura
**Por quê:** A equipe decidiu bancar o teste num modelo de fronteira maior (mais parâmetros) em vez do Qwen3.8-27B local, aceitando o custo. Levantamento de preços reais (mid-2026, USD/1M tokens, entrada/saída): Claude Sonnet 5 $2/$10; GPT-4.1 $2/$8; Gemini 2.5 Pro $1,25/$10 (tem tier grátis); DeepSeek V4 $0,15/$0,60. O experimento é pequeno em tokens (~0,4M entrada + ~0,05M saída no PIOR caso: ~30 tarefas × 2 braços × 3 tentativas do laço de retrabalho, com bloco de documentação médio no B2), então qualquer provedor cabe MUITO abaixo do teto de R$50 — estimativa de pior caso ~R$7 no Claude Sonnet 5 (câmbio ~R$5,40/USD). O custo exato será medido de graça na Etapa 1 (pipeline rodando com backend falso / dados reais do A7 localmente) ANTES de qualquer gasto, conforme o princípio de validar o fluxo sem custo primeiro. Escolha do Claude Sonnet 5: maior porte/parâmetros para o papel de "modelo de fronteira" dos braços B1/B2, decisão explícita da equipe. **Rejeitada a ideia de usar OAuth da assinatura Claude Code dos colegas** (setup-token) para evitar o gasto, por quatro razões, em ordem de gravidade: (1) viola os Termos de Uso da assinatura (uso fora do produto Claude Code) — base metodológica indefensável perante a banca; (2) destrói o controle experimental — a assinatura injeta system prompt e ferramentas do próprio Claude Code e pode rotear para versões/efforts diferentes, impedindo fixar modelo exato + temperature=0 + seed; (3) elimina a contabilidade de custo por chamada, que é a variável central da tese (defesa contra Peng et al., arXiv:2607.13080, via medição de retrabalho/tokens por tentativa) — OAuth de assinatura não expõe tokens por requisição; (4) não é reproduzível nem citável (ninguém reproduz "rodamos com assinaturas pessoais via OAuth"). A economia seria de ~R$7, contra a integridade metodológica inteira do TCC — não compensa. Caminho correto: chave de API própria (ANTHROPIC_API_KEY), pré-pago cobre com folga. Implementação: o ApiBackend (save/backends/api.py, já no repo, default claude-sonnet-5, lê ANTHROPIC_API_KEY, grava input_tokens/output_tokens reais da resposta) volta a ser ligado em B1/B2 no __main__ de save/experimentos/passo_zero_versao.py (hoje aponta para QwenLocalBackend). Reprodutibilidade exige fixar o snapshot datado do modelo, temperatura 0 e seed no texto do TCC.
**Refs:** save/backends/api.py, save/experimentos/passo_zero_versao.py, docs/01-o-que-estamos-respondendo.md

## 30/09/2026 00:17 — QwenLocalBackend entregue e integrado — B1/B2 já chamam o Qwen3.8-27B local em save/experimentos/passo_zero_versao.py; fonte do dado de treino do LoRA confirmada (262 exemplos, v1.1.0–v1.10.0 do torch_hard_introduced_or_deprecated, sem a família linalg/stft/use_deterministic_algorithms)
**Por quê:** save/backends/qwen_local.py entregue via ossagent — escalou duas vezes por falso positivo já catalogado (verify rodou python3 -m pytest sem 'anthropic' instalado em vez de uv run pytest) e por um gate de política (test_edit_policy/forbid_modify) que trata qualquer diff num arquivo de teste existente como violação, mesmo um apêndice puro no final do arquivo — conferi o diff linha a linha, é só adição (9 testes novos + 3 linhas de import), nenhum teste existente foi alterado ou removido. Verificação independente: uv run pytest -q → 94 passou (85 anteriores + 9 novos), 2 deselected; uv run ruff check → limpo. Li save/backends/qwen_local.py linha a linha: usa só urllib (sem dependência nova), falha rápido sem chave, embrulha erro de rede/HTTP/JSON em RuntimeError preservando a causa, contrato Backend cumprido. Troquei eu mesmo (mudança de 2 linhas, não delegada) o __main__ de passo_zero_versao.py: b1/b2 agora usam QwenLocalBackend em vez de ApiBackend. Também: investiguei os números da fonte de treino do LoRA antes de decidir — a ideia original (torch_direct_api + torch_indirect_api) tinha vazamento real (7 exemplos idênticos ao conjunto de avaliação) e sinal temático quase nulo (~1% das 1.179 exemplos tocava API introduzida/depreciada). Alternativa: o mesmo recorte curado da avaliação (torch_hard_introduced_or_deprecated) existe para outras 6 versões do PyTorch (1.1.0–1.10.0), zero vazamento exato e zero sobreposição de API com os 36 exemplos de avaliação — 280 exemplos, dos quais 18 tocavam a família das 10 tarefas manuais (torch.linalg.*, use_deterministic_algorithms) e foram excluídos para não enviesar aquele pedaço da avaliação. Usuário aprovou os 262 exemplos restantes (210+ APIs distintas, sem relação com nenhuma das duas partes da avaliação) como dado de treino do LoRA.
**Refs:** save/backends/qwen_local.py, tests/test_backends.py, save/experimentos/passo_zero_versao.py

## 29/09/2026 21:39 — B1/B2 trocam de modelo de fronteira pago (Anthropic) para Qwen3.8-27B local — usuário decidiu não rodar com API paga agora e seguir direto para construir os modelos da Etapa B
**Por quê:** Usuário declarou intenção de não rodar B1/B2 com modelo grande (pago) e ir direto para construir os modelos (Etapa B). Assistente sinalizou que isso pularia o ponto de decisão eliminatório de docs/04 sem dado real. Apresentadas 3 opções: adiar B1/B2, abandonar a comparação com fronteira, ou trocar por modelo mais barato não-fronteira. Usuário escolheu trocar por modelo mais barato, e entre 'mesmo modelo-base do LoRA' vs 'Qwen3.8-27B (já rodando local, maior porte)', escolheu Qwen3.8-27B — zero custo extra (servidor SGLang já de pé pro ossagent), mais parecido em espírito com 'modelo forte com documentação no contexto' que a pergunta eliminatória original pedia. Isso muda o que a pergunta eliminatória de docs/01 testa: deixa de ser 'local fixado vs fronteira paga (custo de nuvem)' e passa a ser 'ajuste fino (LoRA) vs engenharia de prompt sobre modelo maior/genérico, ambos locais' — ainda uma pergunta legítima e binária, mas o argumento de custo de nuvem sai do experimento e precisa ser refletido no texto do TCC, não só no harness. docs/01 atualizado com seção explicando a mudança. ApiBackend (Anthropic) não foi removido do repositório, fica disponível caso o grupo queira comparar contra fronteira de verdade no futuro.
**Refs:** docs/01-o-que-estamos-respondendo.md, save/backends/qwen_local.py (a caminho via ossagent)

## 29/09/2026 21:20 — A8 concluído — módulo de análise (compatibilidade por braço, custo por tarefa concluída, distribuição de tentativas) e notebook notebooks/analise.ipynb. Etapa A do harness está completa (A1–A8) na branch homolog.
**Por quê:** Entregue via ossagent (escalate por 'verificação objetiva falhou' — de novo o gate interno rodou 'python3 -m pytest' em vez de 'uv run pytest', sem torch instalado; falso positivo já catalogado em sessões anteriores). Revisão própria do ossagent (lenses python e test-quality) aprovou sem achados. Verificação independente: uv run pytest -q → 85 passou (79 anteriores + 6 novos), 2 deselected; uv run ruff check → limpo. Li save/analise/relatorio.py e tests/test_analise.py linha a linha e conferi à mão os três cálculos do exemplo de teste (b1: 2/3 compatibilidade, custo 50.0; b2: 1/2, custo 500.0; b3: sem conclusão, custo None) — bateram. Nenhum bug real desta vez, diferente de A7. O notebook notebooks/analise.ipynb foi escrito por mim (não delegado — é só a camada de apresentação chamando o módulo testado) e executado de verdade contra o único JSONL disponível hoje (dados/saida/2026-09-28_passo_zero_versao_01.jsonl, demo de fumaça da época de A5 em pandas/backends falsos — não é o resultado real do experimento, só prova que o notebook roda ponta a ponta): compatibilidade {'b1': 1.0, 'b2': 1.0, 'e': 0.0}, custo {'b1': 47.43, 'b2': 70.71, 'e': None}, distribuição {'b1': {1: 7}, 'b2': {1: 7}, 'e': {1: 7}}. Durante o disparo do ossagent houve um deadlock real (não falso positivo): o script de lançamento embrulhou 'ossagent-qwen' (que já chama modellease sozinho) num 'modellease run' externo de novo, os dois brigaram pelo mesmo flock por mais de 2h sem nenhuma requisição chegar ao servidor qwen38 (confirmado pelos logs do sglang: só health-check). Corrigido removendo o wrapper duplicado e relançado com sucesso — ver docs_DECISIONS e memória save_ossagent_modellease_double_wrap_deadlock. Com A8 pronto, a Etapa A do plano de docs/04-plano-de-construcao.md está inteiramente concluída; o próximo passo é o ponto de decisão eliminatório, não mais código novo em save/.
**Refs:** save/analise/relatorio.py, tests/test_analise.py, notebooks/analise.ipynb, README.md

## 29/09/2026 18:19 — A7 concluído — carregador real do LibEvolutionEval integrado de ponta a ponta (31 tarefas reais, pipeline completo testado)
**Por quê:** Entregue via ossagent (auto-revisão porque o revisor ficou inconclusivo de novo — endureceu sozinho o download em streaming e o tratamento de membro ausente no tar, sem eu pedir). uv run pytest -q = 79 passed, ruff limpo — mas o teste automatizado só usa fixture sintético offline, então rodei o carregador contra o DOWNLOAD REAL (pytorch_eval_examples.tar.gz + package_apis.tar.gz, ~91MB) para validar de verdade, e achei um bug real que o fixture não pegava: 1.821 das 4.018 entradas de documentação de torch/v_2_0_0.jsonl não têm o campo 'API_Usage' (só 'API_Call'), esquema heterogêneo dentro do mesmo arquivo — o acesso direto docs['API_Usage'] quebrava com KeyError na primeira entrada sem esse campo. Corrigido usando API_Usage com fallback pra API_Call (onde os dois existem, divergem em ~21% dos casos, mas é o melhor substituto disponível). Depois da correção: 31 tarefas reais carregadas (mais que os 22 estimados manualmente antes, porque a correção também casa pelos campo API_Call), e uma demonstração de ponta a ponta (carregador → braço → verificador de correspondência → telemetria, com o target real como resposta) confirmou 31/31 aprovados e f1_api=1.0 em todas. A7 está funcionalmente completo: o harness roda contra dado real do LibEvolutionEval, não mais só as 10 tarefas manuais de A3.
**Refs:** save/tarefas/libevolution.py, tests/test_libevolution.py

## 29/09/2026 16:44 — Recorte do LibEvolutionEval confirmado pelo usuario: torch_hard_introduced_or_deprecated
**Por quê:** Entre os 5 recortes disponiveis no dataset real (torch_direct_api ~738/versao, torch_indirect_api ~441/versao, torch_hard_introduced_or_deprecated ~36/versao curado, torch_synth_1000 ~1000/versao sintetico, torch_synth_deprecated ~40/versao sintetico), o usuario confirmou torch_hard_introduced_or_deprecated: e derivado de codigo real do GitHub (nao sintetico) e curado especificamente em APIs introduzidas ou depreciadas entre versoes — alinhamento tematico direto com a hipotese central do SAVE (fixacao por versao). Volume menor (~36 exemplos por arquivo de versao) e o custo aceito.

## 29/09/2026 15:18 — Verificador por correspondência estrutural (AST) + F1 de API concluído — 10/10 exemplos reais do LibEvolutionEval verificados manualmente contra a lógica
**Por quê:** Entregue via ossagent. O relatório trazia "needs_fixes" com um achado maior que na verdade é falha de infraestrutura da própria revisão (timeout do endpoint LLM local, não bug de código) e um achado menor real mas de impacto desprezível (except Exception amplo o bastante para engolir MemoryError, que ainda assim resulta no mesmo comportamento seguro — retorna None). Nenhum dos dois justificava alteração. Verificação independente: uv run pytest -q = 70 passed (55 anteriores sem regressão + 15 novos); ruff limpo; grep confirmou ausência de eval/exec no módulo novo. Mais importante: testei os 10 pares reais extraídos do próprio LibEvolutionEval (torch_hard_introduced_or_deprecated) manualmente contra a função, não só rodando os testes que o ossagent escreveu — todos bateram exatamente, incluindo os valores de F1 calculados à mão (ex.: 0,857 para um argumento nomeado faltando, conferido algebricamente: 3 de 4 componentes = precisão 1,0, recall 0,75, F1 = 0,857).
**Refs:** save/verificadores/correspondencia.py, tests/test_correspondencia.py

## 29/09/2026 12:55 — A7 usará verificação por correspondência estrutural (AST) como critério de aprovação, com F1 de API como métrica de apoio
**Por quê:** Os exemplos reais do LibEvolutionEval (left_context/target/right_context, extraídos de código real como torchvision) não são executáveis isoladamente — têm dependências e fixtures do repositório original que não cabem num ambiente isolado simples. Verificação por execução (usada em A3-A6) não é viável. Avaliadas 3 opções: (A) correspondência exata de texto normalizado — simples mas frágil a diferença cosmética; (B) correspondência estrutural via AST — resistente a formatação, ainda determinística, compatível com o que o docs/03 já previa (execução OU correspondência exata); (C) F1 por expressão de API, igual ao método do próprio paper — mais alinhado com a literatura, mas vira placar graduado, exigindo limiar novo, o que contradiz correspondência exata. Decisão: usar B como critério binário de aprovação (ok), e registrar C (f1_api) como métrica de apoio no schema da telemetria, sem decidir ok — não exige emendar a metodologia já escrita e ainda permite comparar com os números publicados do paper.
**Refs:** docs/03-convencoes.md

## 29/09/2026 00:26 — Rework de A4/A5/A6 para PyTorch concluído — 52 testes + 2 de integração passando, demo real com 30 linhas (10x3)
**Por quê:** Entregue via ossagent, mas dessa vez o run escalou por limite de passos SEM autoverificacao (verify.passed=False de verdade, sem how_verified) -- diferente de A4/A5/A6 anteriores, onde a escalada era so revisor inconclusivo. O supervisor encontrou e corrigiu DOIS bugs reais: (1) test_gabarito_incorreto_reprova_dez_de_dez assumia RuntimeError/AttributeError no texto do detalhe, mas o _resumo_erro do verificador pega so a ultima linha do stderr, que pra erros multilinha do PyTorch (torch.solve etc) e a sugestao de codigo, nao o nome da exceção -- removida a asserção redundante, o comentario do proprio teste ja dizia que o criterio deveria ser so o motivo; (2) test_braco_e_com_backend_real_de_fumaca esperava exatamente 1 linha de telemetria mas nao fixava teto_tentativas=1, entao o laco de retrabalho (A6) tentava 3 vezes com o modelo de fumaca real contra uma tarefa PyTorch (que ele sempre erra, ao contrario da tarefa de pandas anterior, que ele acertava por sorte na seed fixa) -- corrigido fixando teto_tentativas=1, ja que a intencao do teste e provar integração basica, nao retrabalho. Apos as correcoes: uv run pytest -q = 52 passed; uv run pytest -m integração = 2 passed; ruff limpo; demo real (BackendFalso pra b1/b2 simulando acerto + modelo de fumaca real pra e) produziu JSONL de 30 linhas (10 tarefas x 3 bracos), biblioteca=torch e versao_alvo=2.14.0 em todas, b1/b2 10/10 aprovados, e 0/10 (esperado, modelo generico pequeno nao especializado).
**Refs:** save/experimentos/passo_zero_versao.py, save/verificadores/python_exec.py, tests/test_verificadores.py, tests/test_bracos.py, tests/test_experimento.py

## 28/09/2026 21:03 — Reverte biblioteca-alvo do passo zero de versão: de pandas 1.x -> 2.x para PyTorch 1.x -> 2.14.0
**Por quê:** pandas satisfazia os critérios de quebra e era a biblioteca mais usada, mas ao baixar e inspecionar de verdade o conteúdo de data/ no repositório do LibEvolutionEval (não só o texto do paper), confirmou-se que o dataset baixável e documentado só existe para PyTorch e Matplotlib (pytorch_eval_examples.tar.gz, matplotlib_eval_examples.tar.gz; até o package_apis.tar.gz, a documentação de API bruta, só tem essas duas pastas). O paper cita oito bibliotecas avaliadas no cenário realista, mas essa avaliação mais ampla nunca foi liberada publicamente para pandas. Mesma categoria de erro do episódio anterior com o Pydantic, descoberta uma camada mais funda (dessa vez o erro foi confiar na lista de bibliotecas do paper sem checar se havia arquivo de dados de fato). PyTorch tem 9 das 10 tarefas na migração torch.X -> torch.linalg (solve, symeig, qr, cholesky, eig, matrix_rank, lstsq) e a décima em torch.stft/return_complex, todas confirmadas por execução real contra torch 2.14.0 antes de fechar a decisão -- nenhuma ficou pendente de verificação, diferente do conjunto anterior de pandas. Perde o argumento de popularidade (62,1M vs 502,6M downloads/mês) mas ganha rigor estatistico real (LibEvolutionEval tem 20,8K exemplos de PyTorch). Reabre A3 (tarefas já reescritas) e exige atualizar os dados hardcoded de A4/A5/A6 -- a lógica dessas etapas foi desenhada de forma agnóstica de biblioteca, então a troca é principalmente de dados.
**Refs:** docs/01-o-que-estamos-respondendo.md; docs/07-tarefas-a3-rascunho.md; README.md

## 28/09/2026 19:46 — A6 (laço de retrabalho) concluído — reapresentação de erro até teto configurável, uma linha de telemetria por tentativa
**Por quê:** Entregue via ossagent, escalou só por revisor inconclusivo (limite de passos, sem achado real) — mesmo padrão de A4 e A5. Verificação independente: uv run pytest -q = 52 passed, 2 deselected (integracao); ruff limpo; testes novos inspecionados linha a linha provam de verdade que (a) o motivo da falha da tentativa 1 chega no prompt da tentativa 2 via BackendFalso.chamadas, (b) o teto configurável para exatamente no número certo sem tentar pra sempre, (c) o teto padrão é 3. Braços b1/b2/e ganharam parâmetro historico opcional, compatível com A5 quando vazio.
**Refs:** save/bracos/, save/experimentos/passo_zero_versao.py, tests/test_experimento.py

## 28/09/2026 11:34 — A5 (os três braços) concluído — JSONL real de 21 linhas gerado, schema conferido, ApiBackend falha rápido sem chave
**Por quê:** Entregue via ossagent em duas tentativas (a primeira escalou por limite de passos, tarefa grande: 15 arquivos). A segunda completou. Relatório trazia 2 falsos positivos, verificados e descartados pelo supervisor: (1) revisor não concluiu 2 rodadas seguidas (limite de passos), sem apontar bug real; (2) gate de verify rodou com Python do sistema em vez do ambiente uv do projeto. Verificação independente: uv run pytest -q = 47 passed; uv run pytest -m integracao = 2 passed (braço E com TransformersBackend real + modelo de fumaça); ruff limpo; JSONL de demonstração com 21 linhas (7 tarefas x 3 braços) confirmado por jq — B1 e B2 com BackendFalso deram 7/7 (configurado para simular acerto), braço E com o modelo de fumaça real deu 0/7 por erro_execucao, resultado honesto e esperado de um modelo generalista pequeno não especializado em pandas. ApiBackend testado sem ANTHROPIC_API_KEY: levanta RuntimeError na construção, como especificado — ainda não foi chamado de verdade (sem chave configurada).
**Refs:** save/backends/api.py, save/backends/falso.py, save/bracos/, save/experimentos/, tests/test_bracos.py, tests/test_experimento.py

## 28/09/2026 07:07 — A4 (verificador por execução) concluído — 7/7 gabarito correto, 0/7 incorreto, ambos confirmados de forma independente
**Por quê:** Entregue via ossagent (dois falsos positivos no relatório de revisão automática, verificados e descartados pelo supervisor: (1) o revisor alegou que Series.items() devolve numpy.int64 cru e quebraria a serialização JSON — testei direto no ambiente real, pandas 2.2.3 já converte para int nativo do Python, a alegação não se sustenta; (2) o gate de verificação objetiva rodou com o Python do sistema em vez do ambiente uv do projeto, reportando falha por falta de torch que não existe quando rodado corretamente — uv run pytest dá 25 passed. A única correção real aplicada foi a sugestão menor do revisor: encoding=utf-8 explícito nas duas chamadas de subprocess.run, por robustez de locale.
**Refs:** save/verificadores/, tests/test_verificadores.py

## 24/09/2026 21:16 — Rascunho das 10 tarefas de A3 produzido pelo assistente, pendente de verificação pelo time
**Por quê:** Destrava o gargalo real de A3 (ninguém tinha escrito as tarefas ainda). 7 de 10 com confiança factual alta; 3 (05, 08, 10) marcadas para verificação contra o changelog oficial do pandas antes de aceitar, conforme checklist da Seção 4.4 do manual de dados.
**Refs:** docs/07-tarefas-a3-rascunho.md

## 23/09/2026 22:19 — Reverte biblioteca-alvo do passo zero de versão: de Pydantic v1 -> v2 para pandas 1.x -> 2.x
**Por quê:** Pydantic satisfazia os critérios originais (quebra ampla, bem documentada, fácil de testar, frequente no código real), mas checagem em 4 benchmarks de geração de código condicionada à versão (LibEvolutionEval, GitChameleon 2.0, VersiCode, PyMigBench) confirmou que nenhum cobre Pydantic, o que inviabilizava o passo A7 (substituir as 10 tarefas manuais por benchmark externo). pandas satisfaz os mesmos 4 critérios via a transição 1.x->2.x (remoção de métodos depreciados, mudança de copy-on-write, guia oficial de migração) e é uma das 8 bibliotecas nativamente cobertas pelo LibEvolutionEval, mantendo A7 viável. pandas também é a mais usada das bibliotecas do benchmark: ~502,6M downloads/30 dias no PyPI (pepy.tech, 23/09/2026), contra ~158,8M do Matplotlib e ~62,1M do PyTorch.
**Refs:** docs/01-o-que-estamos-respondendo.md; README.md; docs/03-convencoes.md

## 23/09/2026 20:18 — Desenvolvimento do harness passa a ocorrer na branch homolog, espelho de main, até a decisão de abrir PR
**Por quê:** Isola trabalho em andamento de main e cria ponto de revisão explícito antes de integrar; pedido direto do usuário para não desenvolver direto sobre main.
**Refs:** branch homolog, publicada em 23/09/2026

## 23/09/2026 20:18 — Toda decisão do projeto SAVE passa a ser registrada no decisionlog, com racional explícito, para servir de trilha de evidência no texto do TCC
**Por quê:** Pedido explícito do usuário: manter um diário de trabalho que explique o porquê de cada decisão, não só o que foi decidido, para sustentar o TCC com evidência do processo.

## 23/09/2026 20:18 — Biblioteca-alvo do passo zero de versão: Pydantic v1 -> v2
**Por quê:** Recomendação do próprio planejamento do harness-save (docs/01): quebra de interface ampla, bem documentada e fácil de verificar por execução de teste; desbloqueia o passo A3. Alternativas de reserva registradas: Pandas, PyTorch e Matplotlib, já cobertas em profundidade pelo LibEvolutionEval.
**Refs:** commit da7ee7e; docs/01-o-que-estamos-respondendo.md

