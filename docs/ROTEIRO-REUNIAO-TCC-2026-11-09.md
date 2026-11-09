---
title: "Roteiro da reunião do TCC SAVE — ponto de controle de 09/11/2026"
subtitle: "O que foi feito, o que alcançamos, o que falta até a entrega"
lang: pt-BR
---

# 0. Como usar este roteiro

- **Duração sugerida: 45 minutos** (35 de apresentação, 10 de decisões). Cada bloco tem tempo, objetivo e "frase-chave" para dizer em voz alta.
- **Quem fala:** o bloco 1 a 5 (estudo e resultados) é seu; o bloco 6 (texto e citações) pode ser do Lucas; o bloco 8 (decisões) é conduzido por você.
- **Hoje é o ponto de controle** do plano até 15/11: **experimentos congelados desde 08/11**, congelamento do texto em **10/11**, entrega por volta de **15/11**.

# 1. Abertura: a pergunta e o escopo (3 min)

**O que dizer:** o TCC pergunta se **um modelo pequeno e local, especializado em uma versão de uma biblioteca** (PyTorch 2.0.0), consegue completar chamadas de API sem um modelo de fronteira (que é caro e leva o código para fora).
**Escopo A acordado:** Etapa A (ambiente de avaliação + estudo de viabilidade) + um LoRA mínimo para responder "o modelo especializado ganha do de fronteira?". **Trabalhos futuros:** servidor de agentes, triagem, política de residência, os cinco especialistas, e o treinamento por reforço.
**Frase-chave:** "Medimos, com regras fixadas antes, se a ideia original do SAVE funciona. O resultado principal é negativo, e o que ele ensinou é o que vale o trabalho."

# 2. Como medimos (4 min)

| Elemento | Detalhe |
|---------------------|--------------------------------------------------|
| Tarefas | **31 tarefas reais** do LibEvolutionEval (completar uma chamada de API do PyTorch 2.0.0, incluindo APIs novas e depreciadas); 43 tarefas de desenvolvimento (versão 1.10.0) para escolher |
| Verificador | Correspondência estrutural por árvore sintática (AST), sem juiz de IA |
| Método | **Cada experimento registrado antes de rodar** (19 planos, com o *hash* do *commit* como prova); escolhas no desenvolvimento; **uma execução final** nas 31 tarefas |
| Estatística | Teste dos sinais pareado; ganhas e perdidas; relatamos também os resultados nulos |
| Ressalvas declaradas | 31 tarefas, um domínio, execução determinística; **a semente de treino faz o resultado variar até 4 tarefas** (medido) |

**Frase-chave:** "Com 31 tarefas, diferenças de 1 a 4 tarefas são ruído. Por isso o texto conta ganhas e perdidas e mostra tudo, inclusive o que não funcionou."

# 3. O resultado principal: a ideia original perdeu (5 min)

| Braço | O que é | Resolvidas (de 31) |
|----------------|--------------------------------------|------------|
| B2 | Claude **com** documentação | **25** |
| B1 | Claude sem documentação | 23 |
| E0 + LoRA | 7B local com documentação e ajuste fino | 18 |
| E0 | 7B local com documentação | 14 |
| **E** | **Ideia do SAVE: 7B ajustado, sem documentação** | **11** |

![A ideia original perdeu para o modelo de fronteira](/home/mavigo/Projetos/TRM-Experimentos/docs/resumo-grafico/fig1.png){width=85%}

**O que dizer:** o modelo local especializado **sem** documentação resolveu 11 contra 25. Pelo critério fixado antes, o eixo do trabalho deixa de ser "fixar a versão no modelo" e passa a ser **o porte do modelo e a documentação em contexto (RAG)**. O resultado não muda com o posto do LoRA nem com o número de épocas.

# 4. O que investigamos depois (10 min): 18 extensões

**Mensagem central:** *o que mais move o resultado é a qualidade do modelo-base e a documentação **exata** no prompt; o treino pesa pouco.*

| Achado | Números (de 31) |
|--------------------------|----------------------------------------|
| Ajuste fino ajuda os modelos fracos, pouco os fortes | 0,5B: 5 para 14; 1,5B: 9 para 19; 14B: 21 para 22 |
| Modelos locais com **documentação exata** | **22 a 24** (7B base 22,4 em média nas 5 sementes; 14B 22) |
| Documentação **recuperada** (BM25) em vez da exata | Soma dos 4 modelos cai de 82 para **63** |
| **Recuperador próprio** (Qwen3-Embedding + LoRA, dados sintéticos com 98% de cobertura) | *recall*@3 **0,26 para 0,55**, reproduzido no desenvolvimento; soma **63 para 71** |
| Contexto à direita completo na inferência (8.000 em vez de 1.500 caracteres) | soma 71 para 75 (semente 0); **mas** com 5 sementes a diferença **não se distingue** do ruído |
| Qwen3.5-9B (modelo recente, sem treino) | **24 de 31** com a documentação exata, mas **18 de 43 no desenvolvimento** e **13 de 31** com a documentação recuperada |

![A cadeia da recuperação: de 63 (BM25) a 75, contra 82 a 84 com a documentação exata](/home/mavigo/Projetos/TRM-Experimentos/docs/resumo-grafico/fig3.png){width=85%}

**O que dizer:** "O elo fraco é achar o documento certo. O recuperador próprio dobrou o *recall*, mas o desempenho real ainda fica abaixo do melhor caso (documento exato)."

## O que **não** funcionou (e está no texto como resultado negativo)

| Ideia | Resultado |
|--------------------------------|-------------------------------------|
| Categorizador "Sistema 1" que escolhe modelo barato ou caro | AUROC 0,78 na validação e **0,44** nas 31 (pior que o acaso) |
| *Reranker*, rascunho do modelo como consulta, exemplos de uso | Soma 67, 72 e 69 contra 71 de referência |
| Retreino com contexto longo; *imports* na consulta | Nenhuma regra de melhora atendida (jusante 62) |
| Notas aprendidas das falhas (*skills*, inspirado no WikiSkill) | Nenhuma nota aceita pela validação |
| Ajuste fino do 9B | Inviável (esgota a memória) |

**Frase-chave:** "Testamos de forma sistemática e registramos tudo. A maioria das ideias ficou dentro do ruído, e isso também é um resultado."

# 5. O achado metodológico que muda como lemos tudo (4 min)

**Variação entre sementes de treino:** treinando de novo só com outra semente, o 1,5B vai de **15 a 19** tarefas; o 7B base é mais estável (22 a 23 na exata).

| Modelo (5 sementes) | Cenário | Média (desvio) | Amplitude |
|---------|---------------------------------|-----------|---------|
| 1,5B | exata, direita 1.500 | 17,2 (2,0) | 4 |
| 1,5B | recuperador, direita 8.000 | 14,6 (1,1) | 3 |
| 7B base | exata, direita 1.500 | 22,4 (0,5) | 1 |
| 7B base | recuperador, direita 8.000 | 19,2 (0,8) | 2 |

**Consequências:** (1) diferenças de até 4 tarefas num único treino (como 71 contra 75) **não são distinguíveis**; (2) os números da semente 0 são **otimistas** no cenário real. **Frase-chave:** "Medimos o nosso próprio ruído em vez de supor. Isso fortalece o texto." (As sementes do 14B ficaram pendentes.)

# 5b. Auditoria do verificador (3 min)

- **O verificador estrutural (AST) é reprodutível e não é frouxo:** reverificando as 199 execuções gravadas, 0 discordâncias; só 0,5% dos acertos vieram de fora da primeira instrução. **Não há erro de leitura dos *tokens***.
- **Ressalvas nos níveis absolutos:** (1) o critério mede reprodução exata da chamada, não funcionamento (≈29% das falhas de 1ª tentativa usam a API certa com outros argumentos); (2) 6 das 31 tarefas têm o alvo copiável do contexto; (3) B1/B2 têm até 3 tentativas, os locais uma só; (4) a variação entre sementes chega a 4 tarefas.
- **Na 1ª tentativa, B2 = 21 a 22** (não 25), empatando com os locais com documentação exata (22 a 24). Sem as copiáveis: B2 20 a 21 contra 16 a 18 dos locais. A ordem entre braços não muda.
- **Escopo:** testamos **um** especialista (PyTorch 2.0.0, família Qwen2.5-Coder). Especialistas de outras tecnologias e o modelo maior que orquestra/revisa são trabalho futuro (Etapa C). Ambos estão no texto (subseção da auditoria e seção "Escopo da prova de conceito").

# 6. Estado do texto (6 min)

| Item | Estado |
|-----------------|-------------------------------------------------|
| PDF | **146 páginas**, sem citação indefinida; branch `homolog` enviada |
| Cap. 6a (resultados) | Subseções novas (recuperador próprio, categorizador, janela, contexto longo, modelos recentes, *skills*, sementes); **só acréscimos**; novas: fechamento (listas simuladas, recuperador-2, Qwen3.5), sementes do 14B e auditoria do verificador |
| Cap. 7 (etapa de sistema) | Nova seção de **resultados preliminares** da Etapa C (C1 a C7); status ajustado de "não realizada" para "parcial" nos cap. 1, 5 e 7, resumo e *abstract* |
| Branch do Lucas | **Integrada** na `homolog` (≈50 commits: revisões do Elton nos cap. 1 a 9, bibliografia, *pipeline* `vref`); 2 conflitos resolvidos preservando os dois lados |
| Revisão independente (agente) | Recalculou os números do cap. 6a: **nenhum erro numérico**; 5 ajustes de redação aplicados |
| Verificação de citações (`vref`) | E1 e E6 sem falhas; E2/E3 ok (2 falhas só de ambiente: Gartner bloqueia robô; Barroso exige evidência em disco); citação nova (WikiSkill) **verificada e revisada** |
| **Pendente** | O Lucas precisa rodar o **`vref tudo` completo** na máquina dele (tem as evidências) e atualizar o relatório; corrigir o defeito do `vref.py` com número "1.10.0" |

**Pergunta para o Lucas:** "Dá para rodar o `vref` completo hoje sobre a `homolog` integrada?"

# 7. Fechamento e Etapa C (6 min)

- **Experimentos congelados em 08/11.** Últimas tarefas da fila: `distratores` (sem melhora), `recuperador-2` (recall@3 de 0,548; soma a jusante de 65 contra 71, regra não atendida), `qwen35-fla` (inviável) e `sementes-14b` (o 14B é estável: amplitude de 0 a 2 tarefas, contra até 4 no 1,5B). Relatório: `docs/RELATORIO-FINAL-fechamento-2026-11.pdf`.
- **Etapa C (08 e 09/11): protótipo do sistema**, com regras fixadas antes. Servidor (22/31, 18 ms), *pool* (carga de 5,5 s por GB), varredura de memória e políticas por simulação, triagem pela confiança (**48% local, 27 de 31 contra 25 da fronteira sozinha, 38% menos *tokens* na fronteira**), conversador com protocolo A2A (**25/31, 58% local, 5,6 ms**) e painel de terminal. Relatório: `docs/RELATORIO-FINAL-etapa-c-2026-11.pdf`.
- **Frase-chave:** "A memória pesa mais que a política de remoção; com todos os especialistas residentes a latência cai de 8 a 10 vezes. Prosseguir os testes exige mais de 128 GB de memória unificada."
- **Limites:** um domínio e duas versões; fronteira reproduzida do registro; cargas sintéticas nas simulações; 31 tarefas reutilizadas.

# 8. Decisões e encaminhamentos (8 min)

| # | Tema | Encaminhamento proposto |
|---|----------------------------------------|----------------------------------------------|
| 1 | Revisão do texto (conteúdo e ABNT) | Grupo revisa até 10/11; só acréscimos |
| 2 | Verificação de citações (`vref` completo) | Lucas roda na máquina dele e atualiza o relatório |
| 3 | Trabalhos relacionados novos (*survey* de *skills*, Harness², SQL com 1,5B) | Incluir **só** os que passarem pelo `vref` |
| 4 | Slides da defesa | Usar o deck atualizado (fechamento e Etapa C incluídos) |
| 5 | Banca e ficha catalográfica | Precisamos das datas e dos nomes |
| 6 | Página do orientador e PR da `homolog` para a `main` | Enviar a versão de 09/11; abrir o PR depois da revisão |

# 9. Perguntas que podem aparecer (prepare as respostas)

| Pergunta | Resposta curta |
|------------------------|--------------------------------------------------|
| "O resultado é negativo. O TCC vale?" | Sim: método pré-registrado, resultado claro (o modelo especializado sem documentação perde), e um mapa do que move o desempenho (modelo-base, documentação exata, recuperação) |
| "Por que usar modelos antigos (Qwen2.5-Coder)?" | Mesma família em vários tamanhos isola o efeito do porte; formato de preenchimento nativo; decisão cedo. Medimos modelos novos como referência (Qwen3.5-9B, Mellum 2.1) |
| "31 tarefas bastam?" | É uma limitação declarada; por isso ganhas e perdidas, teste pareado e a medição da variação entre sementes |
| "O Qwen3.5-9B não é a resposta?" | 24 de 31 com a documentação exata, mas 18 de 43 no desenvolvimento e 13 de 31 com documentos recuperados: é indício, não conclusão |
| "O que falta para o SAVE completo?" | Há um protótipo do sistema (Etapa C). Faltam mais domínios (React, Java), o regime com mais de 128 GB de memória, o *pool* integrado ao conversador, a fronteira em operação e o experimento principal: trabalhos futuros; e reforço com verificador |
| "Os números estão corretos?" | Revisão independente recalculou o cap. 6a a partir da telemetria bruta (nenhum erro numérico); citações passam pelo `vref` |

# 10. Linha do tempo até a entrega

| Data | Marco |
|------------|--------------------------------------------------|
| 08/11 | Experimentos congelados; relatório final do fechamento |
| 08 e 09/11 | Etapa C (protótipo) concluída; relatório final da Etapa C |
| 09/11 (hoje) | Ponto de controle; `vref` completo pelo Lucas |
| **10/11** | **Congelamento do texto** |
| 11 a 14/11 | Revisão final, ABNT, slides |
| ~15/11 | Entrega |

# 11. Pendências suas (não técnicas)

Banca e ficha catalográfica; enviar a página ao orientador (a de 09/11 está atualizada); avisar o grupo (Gustavo, Lucas, Yuri, João Vitor) da integração do texto e do PR #1; **revogar a chave da API** no console.

# 12. Onde estão as coisas

- Relatórios finais: `harness-save/docs/RELATORIO-FINAL-fechamento-2026-11.pdf` (experimentos) e `harness-save/docs/RELATORIO-FINAL-etapa-c-2026-11.pdf` (Etapa C); auditoria do verificador: `docs/AUDITORIA-VERIFICADOR-2026-11-05.md`.
- Planos pré-registrados: `harness-save/docs/PLANO-*.md` (incluindo o da Etapa C, com C1 a C7); resultados e telemetria: `harness-save/resultados/`.
- Texto: `LATEX-TCC-SAVE`, ramo `homolog` (`template_bes/`).
- Verificação de citações: `LATEX-TCC-SAVE/verificacao/` (`README.md` e `rodada-merge-lucas-2026-11-04.md`).
