---
title: "SAVE — relatório do que foi feito, do que alcançamos e de por onde seguir"
subtitle: "Estudo de viabilidade, 19 planos de extensão e fila autônoma (30/10 a 04/11/2026)"
lang: pt-BR
---

# 1. Resumo executivo

- **Pergunta do TCC:** um modelo pequeno e local, especializado numa versão de biblioteca (PyTorch 2.0.0), dá conta de completar chamadas de API sem um modelo de fronteira? Medimos em **31 tarefas reais** (LibEvolutionEval), com verificador estrutural e regras fixadas antes de rodar.
- **Resposta central (estudo de viabilidade):** a ideia original (ajuste fino **sem** documentação) **perdeu**: 11 contra 25 do Claude com documentação. O eixo do trabalho passou a ser **o porte do modelo e a documentação em contexto (RAG)**.
- **O que mais moveu o resultado:** a qualidade do modelo-base e a documentação **exata** no *prompt*. Com ela, modelos locais de 7B a 14B resolvem **22 a 24 de 31** (Claude: 25). No cenário real (documentação **recuperada**), a soma dos 4 modelos fica em **71 a 75** contra **82 a 84** do melhor caso.
- **Resultado desta rodada (03 e 04/11):** seis tarefas na fila; **nenhuma melhoria confirmada**; um achado metodológico forte: **a variação só da semente de treino chega a 4 tarefas**, o que torna diferenças de até 4 tarefas (como 71 contra 75) indistinguíveis do acaso.
- **Texto do TCC:** só acréscimos (130 páginas, sem referências indefinidas); nada reescrito.

# 2. Regras seguidas e proteções

| Regra do usuário | Como foi atendida |
|----------------------|------------------------------------------------------------|
| Manter a ideia original (modelo **pequeno e local**) | Sujeito dos experimentos: Qwen2.5-Coder de 0,5B a 14B com adaptadores LoRA; modelos novos (Qwen3.5-9B, Mellum 2.1) só como **referência**, nunca como troca da base |
| Sem reescrita total do TCC | Apenas subseções novas no cap. 6a, frases nas Conclusões e itens na página do orientador |
| Todas as tarefas com proteção contra queda da DGX | Executor persistente (`systemd --user`, `Restart=always`, `linger`), estado atômico em `fila.json`, tarefas retomáveis, adoção de processos vivos, reexecução limitada, relatório por tarefa |
| Nunca derrubar o Qwen3.8 sem autorização | Mantido; a fila espera e avisa (autorizações dadas em 03 e 04/11) |
| Relatório ao fim de cada tarefa e um final | `docs/relatorios/<tarefa>.md` (automático) e este documento |

# 3. O estudo de viabilidade (decisão principal)

| Braço | O que é | Resolvidas (de 31) |
|---------------|--------------------------------------|---------|
| B2 | Claude com documentação | **25** |
| B1 | Claude sem documentação | 23 |
| E0 + LoRA | 7B local com documentação e ajuste fino | 18 |
| E0 | 7B local com documentação | 14 |
| **E** | **A ideia do SAVE: 7B ajustado, sem documentação** | **11** |

![A ideia original perdeu para o modelo de fronteira](img/fig1.png){width=90%}

**Leitura:** E não supera B2. O resultado é insensível ao posto do LoRA (4, 16, 64) e ao número de épocas.

# 4. O que fizemos depois (30/10 a 02/11): 14 extensões pré-registradas

| Extensão | O que se testou | Resultado (de 31) | Leitura |
|------------------------|------------------------------------|-------------------|-------------------------|
| Treino no formato do uso (FIM) | Prompt de preenchimento + documentação | 7B: 19 | Igual ao anterior (18) |
| Modelo maior (27B, referência) | Sem nenhum treino | 22 | Porte pesa mais que o treino |
| Modelos pequenos | 0,5B, 1,5B, 3B com LoRA | 14, 19, 17 (sem ajuste: 5, 9, 15) | Ajuste ajuda os fracos |
| Modelo-base e 14B | 7B base e 14B | 7B base 22; 14B 21 sem treino, 22 com | Base melhor que Instruct |
| Roteador entre modelos | Pontuação cruzada | 22 | Não se repete no dev |
| Corpus piloto e curva de dados | 3.982 exemplos versionados | Satura em ~75% | Não supera os reais |
| Corpus fixado na versão | Só código da 2.0.0 | 17 contra 19 | Sem ganho |
| Filtro por confiança | 8 respostas amostradas | +0 a +3 só nas 31 | Não se repete no dev |
| Documentação **recuperada** (BM25) | Troca da exata pela recuperada | Soma 105 para 63 | **Piora forte** |
| Treino com recuperação | Treina com docs recuperados | 12 contra 19 | Pior |
| 1º recuperador treinado | bge-small, 4,2 mil pares | Não supera o BM25 | Cobertura insuficiente |
| **Recuperador próprio** | Qwen3-Embedding + LoRA, dados sintéticos com 98% de cobertura | *recall*@3 0,26 para 0,55; soma 63 para **71** | **Melhor elo do trabalho** |
| Categorizador "Sistema 1" | Decide modelo barato ou caro antes de gerar | AUROC 0,78 (val) e 0,44 (31) | Falhou; sem economia |
| Reranker / rascunho / exemplos de uso | Três ajustes à recuperação | Soma 67, 72, 69 (ref. 71) | Dentro do ruído ou pior |

# 5. A fila autônoma (03 e 04/11)

| Tarefa | Duração | Pergunta | Resultado | Regra pré-registrada | Leitura |
|------------|--------|------------------|-----------------------|-----------------|------------------------|
| Janela de contexto completa | inferência | 8.000 caracteres à direita em vez de 1.500 | Soma **75** (ref. 71); exata 84 (ref. 82) | Melhora se soma >= 74 e mais ganhas que perdidas: **atende** | Melhor configuração local no cenário real, mas 4 ganhas/0 perdidas não é significativo |
| **contexto-longo** | 9 h | Retreinar com contexto longo e *imports* na consulta | Exata 86 (ref. 84); real 71 (ref. 75); recuperador *recall* 0,58 (31) e 0,44 (dev); jusante 62 | Nenhuma regra de melhora atendida | **Negativo**; contexto longo só na inferência é melhor |
| **modelos-recentes** | 6,7 h | Modelos pequenos novos, sem treino, doc exata | **Qwen3.5-9B 24** (dev 18/43); Qwen3.5-9B-Base FIM 13; Mellum 2.1 20 (15 truncadas) | 9B atende "supera locais" (>= 23) nas 31 | **Indício**: não se reproduz no dev |
| **skills** (notas das falhas) | 3,4 h | Notas aprendidas das falhas no *prompt* | **Nenhuma nota aceita** pela validação nos dois modelos; controle: 14B 23 (ref. 21; dev 22 contra 26), 7B 11 (ref. 12) | Porta: validação com notas >= sem notas + 1 | **Negativo** |
| **qwen35-rag** | 16 min | 9B sem treino com documentos recuperados | **13/31** (dev 11/43) contra 24 com a exata | Atende se >= 22: **não atende** | O 24 é o melhor caso; 9B muito sensível a distratores |
| **qwen35-lora** | falhou | Ajuste fino do 9B | Treino esgota a memória (104 s/passo, OOM) | Nenhum resultado produzido | **Inviável** como desenhado |
| **variacao-sementes** | 2 h | Quanto varia o resultado só com a semente do treino? | Amplitude de **1 a 4** tarefas (ver tabela 6) | Variação >= 3: **ocorre** | **Achado metodológico central** |

# 6. Variação entre sementes de treino (medida em 04/11)

| Modelo | Cenário | Sem. 0 | Sem. 1 | Sem. 2 | Amplitude |
|-------|-----------------------------|----|----|----|----|
| 1,5B | exata, direita 1.500 | 19 | 15 | 19 | **4** |
| 1,5B | exata, direita 8.000 | 20 | 17 | 19 | 3 |
| 1,5B | recuperador, direita 8.000 | 16 | 13 | 15 | 3 |
| 7B base | exata, direita 1.500 | 22 | 23 | 23 | 1 |
| 7B base | exata, direita 8.000 | 21 | 23 | 24 | 3 |
| 7B base | recuperador, direita 8.000 | 20 | 20 | 18 | 2 |

- Soma dos dois modelos por semente: exata/1.500 **41, 38, 42**; exata/8.000 **41, 40, 43**; recuperador **36, 33, 33**.
- **Consequências:** (1) o "ruído de ~3 tarefas" é um **piso**; (2) 71 contra 75 e 84 contra 82 **não são distinguíveis** da variação da semente; (3) no 7B base a janela de 8.000 **não supera** a de 1.500 em média (22,7 nos dois); (4) os números da semente 0 tendem a ser **otimistas** no cenário real (a média das sementes fica abaixo).
- **Limites:** só 2 sementes extras e 2 modelos.

# 7. O que alcançamos

| Cenário | Melhor resultado | Referência | Cuidado |
|---------------------|-----------------|--------------------|------------------------------|
| Claude com documentação (teto) | **25** | B1 sem documentação 23 | API paga, fora do SAVE |
| Local, documentação **exata**, uma tentativa | **22 a 24** (7B base e 14B ajustados; 7B base 22,7 em média) | Qwen3.5-9B sem treino 24 (dev 18/43) | 9B é indício; variação de semente até 4 |
| Local, documentação **recuperada** (cenário real) | Soma dos 4 modelos **71 a 75** | BM25: 63; exata: 82 a 84 | 75 é da semente 0; a média é menor |
| Recuperação da API certa (*recall*@3, 31 tarefas) | **0,55** (de 0,26 do BM25) | Teto com exata: 1,0 | Reproduzido no dev (0,49 contra 0,23) |
| Ajuste fino em modelos fracos | 0,5B: 5 para 14; 1,5B: 9 para 19 | Fortes: 14B 21 para 22 | Efeito significativo nos fracos |

![Escala dos modelos: ajuste fino ajuda os fracos, os fortes chegam perto sozinhos](img/fig2.png){width=90%}

![A cadeia da recuperação: de 63 (BM25) a 75 (janela completa), contra 82 a 84 (exata)](img/fig3.png){width=90%}

**Conclusão defensável para o TCC:** um modelo local de 7B a 14B, com a **documentação certa** no *prompt* e o **contexto completo**, chega a 22 a 24 de 31 tarefas, a poucas do Claude (25). O que separa o resultado real do melhor caso é **achar o documento certo** (recuperador próprio: 0,55 de *recall*), e com a variação entre sementes de até 4 tarefas, a maior parte das melhorias finas desta rodada está dentro do ruído.

# 8. Incidentes e lições

| Incidente | Causa | Resolução | Lição |
|-----------------|-----------------------|------------------------|------------------------------|
| `skills` morta com `rc=137` (03/11, 05:50) | O servidor Qwen3.8 sobe sozinho de madrugada; o sistema mata a tarefa por falta de memória | Qwen derrubado com autorização; a fila agora avisa quando ele sobe no meio de uma tarefa | O início automático do Qwen3.8 conflita com a fila |
| Evolução das *skills* corrompida | `id_tarefa` se repete entre versões (215 tarefas, 50 ids) | Chave (versão, id), evolução refeita antes de qualquer avaliação | Nunca indexar dados de treino por `id_tarefa` |
| Relatórios ausentes | Gerador quebrava em campo ausente; executor pulava o relatório após queda | Corrigidos; relatórios regenerados | Testar o gerador com dados parciais |
| Treino do 9B (OOM, 3 vezes) | Atenção linear sem núcleos rápidos (`fla`, `causal_conv1d`); memória unificada esgotada; o kernel matou também o executor | Encerrado sem resultado; nada instalado sem decisão do usuário | Modelos híbridos exigem as bibliotecas de núcleo |
| Primeira rodada do recuperador próprio sem a passada 3 | Executor não lia o arquivo novo | Reiniciado; número da rodada descartada registrado | Conferir as entradas antes de lançar |
| Comando `pgrep -f` matou meu shell (2 vezes) | O padrão casa com a própria linha de comando | Varredura de `/proc` | Nunca usar `-f` com o nome do próprio script |

# 9. O que entrou no TCC (só acréscimos)

- **Cap. 6a:** subseções sobre o recuperador próprio, categorizador, reordenação, rascunho, exemplos de uso e janela de contexto, retreino com contexto longo, modelos recentes, notas aprendidas das falhas e **variação entre sementes** (tabela 6).
- **Conclusões:** frases sobre a janela de contexto e as extensões negativas.
- **Bibliografia:** WikiSkill (arXiv 2608.27454).
- **Página do orientador:** atualizada (19 planos), pronta para envio.
- **Registro:** `decisionlog` e um plano pré-registrado por experimento (`docs/PLANO-*.md`).

# 10. Por onde seguir (opções, ordenadas por valor para o TCC)

| # | Caminho | Esforço | Ganho esperado | Risco | Compatível com as regras? |
|---|---------------------------|---------|----------------------|----------------------------|-------------------|
| 1 | **Congelar experimentos e fechar o texto** (recomendado) | Baixo | Estabilidade; dias livres para revisão antes do congelamento de 10/11 | Nenhum | Sim |
| 2 | **Revisão independente dos números novos do cap. 6a** (agente revisor recalcula tabelas e valores) | Baixo (~1 h) | Evita erros no texto final | Nenhum | Sim |
| 3 | **Mais sementes nos resultados centrais** (7B base e 14B, cenário real e exata; 3 a 5 sementes) | Médio (4 a 6 h de GPU) | Dá intervalo de confiança às conclusões principais | Baixo | Sim |
| 4 | Treinar o adaptador **robusto a distratores** (mistura de documento exato e recuperado) | Alto (8 h) | Possível ganho no cenário real; o "treino com recuperação" anterior piorou | Alto | Sim |
| 5 | **Segunda rodada do recuperador** (negativos difíceis do próprio recuperador) | Alto (5 h) | Subir o *recall*@3 acima de 0,55; o teto a jusante é 82 a 84 | Médio | Sim |
| 6 | Viabilizar o ajuste fino do Qwen3.5-9B (instalar `fla` e `causal_conv1d`) | Médio | Baixo: o 9B com recuperação faz 13 | Altera o ambiente | Decisão sua |
| 7 | Aprendizado por reforço leve com o verificador (inspirado no Mellum 2.1) | Alto | Incerto; teto pequeno em tarefa de uma linha | Alto | **Trabalho futuro** |
| 8 | Servidor de agentes, triagem e os 5 especialistas (Etapa C) | Muito alto | Fora do escopo A | n/a | **Trabalho futuro** |

**Minha recomendação:** caminhos **1 e 2 agora**, **3 se sobrar GPU** (é o que mais fortalece as conclusões diante do achado das sementes). Os caminhos 4 e 5 têm ganho possível pequeno diante da variação de 4 tarefas.

# 11. Pendências suas

| Item | Observação |
|---------------------------|-------------------------------------------------------|
| Banca e ficha catalográfica | Dados do *frontmatter* que dependem de você |
| Enviar a página ao orientador | Atualizada em 04/11 (o prazo de retorno era 3/11) |
| Avisar o grupo (Gustavo, Lucas, Yuri, João Vitor) | Das reescritas e acréscimos do texto e do PR #1 |
| Revogar a chave da API no console | O arquivo local foi apagado |
| **Desligar o início automático do Qwen3.8 durante a fila** | Evita as mortes por falta de memória |
| Decisão sobre instalar `fla` (caminho 6) | Só se quiser tentar o 9B |

# 12. Onde estão os arquivos

- Planos pré-registrados: `harness-save/docs/PLANO-*.md` (19); relatórios automáticos por tarefa: `docs/relatorios/`.
- Fila: `TRM-Experimentos/fila/` (`fila.json`, `LEIA-ME-AGENTE.md`, serviço `tcc-fila`).
- Telemetria: `harness-save/resultados/` (todas as execuções versionadas).
- TCC (LaTeX): `LATEX-TCC-SAVE/template_bes`, ramo `homolog`.
