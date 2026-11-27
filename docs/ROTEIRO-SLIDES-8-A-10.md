---
title: "Roteiro dos slides 8 a 10 — Defesa TCC SAVE (v5)"
subtitle: "Biblioteca e unidade de análise · Os braços · O harness de avaliação (≈ 5 minutos)"
lang: pt-BR
---

# Visão geral do bloco

- **Tempo sugerido:** 5 minutos (slide 8: 1min45; slide 9: 1min45; slide 10: 1min30).
- **Fio condutor:** "Para testar a ideia sem nos enganar, precisávamos de três decisões: **onde** testar (biblioteca e tarefas), **contra quem** comparar (os quatro braços) e **como medir** (o harness)."
- **Transição de entrada (do slide 7, trabalhos relacionados):** "Vistas as lacunas da literatura, vamos ao desenho do nosso estudo. Ele começa por uma pergunta: em qual biblioteca testar?"

# Slide 8 — Unidade de análise e escolha da biblioteca (1min45)

**O que o slide mostra:** três bibliotecas candidatas (Pydantic e pandas descartadas, PyTorch adotada), a unidade de análise (31 tarefas) e o que define o conjunto (PyTorch 2.0, LibEvolutionEval, 262 exemplos de LoRA).

**Roteiro falado**

1. "A biblioteca-alvo precisava atender **cinco critérios ao mesmo tempo**: ter sofrido uma quebra de interface ampla entre versões; ter essa quebra bem documentada; permitir verificação automática; ser frequente em código real; e, o quinto, estar coberta por um **benchmark público de geração condicionada à versão, com dados realmente disponíveis para baixar**."
2. "O quinto critério é o que protege o trabalho: ele nos obrigou a usar tarefas **externas**, e não tarefas escritas por nós. Assim, ninguém pode dizer que escolhemos as tarefas para favorecer a proposta."
3. "O caminho foi percorrendo três candidatas. A **Pydantic** cumpria os quatro primeiros critérios, mas nenhum dos quatro benchmarks que consultamos a cobria. A **pandas** foi mencionada no artigo do LibEvolutionEval, mas, ao inspecionar o repositório, vimos que os dados baixáveis existem só para PyTorch e Matplotlib. A **PyTorch** atendeu aos cinco."
4. "Esse percurso, aliás, é um achado metodológico: a biblioteca foi trocada duas vezes durante a construção, e isso está registrado no texto."
5. "A unidade de análise são **31 tarefas reais** do LibEvolutionEval, na versão 2.0 do PyTorch: trechos de código em que uma chamada de API foi removida e o modelo precisa completar. São APIs novas ou depreciadas entre versões. O adaptador LoRA foi treinado com **262 exemplos reais de versões antigas**, com regra de não vazamento entre treino e avaliação."

**Frase-chave:** "Escolhemos a biblioteca por critérios fixados antes, e as tarefas são externas."

**Cuidado ao falar:** são 31 tarefas de avaliação (mais 43 de desenvolvimento, que não aparecem no slide). Se perguntarem, o desenvolvimento serve para todas as escolhas e as 31 são medidas uma vez por candidato.

# Slide 9 — Os braços da comparação (1min45)

**O que o slide mostra:** quatro braços: B1 (fronteira, só o enunciado, o piso), B2 (fronteira + documentação, o *baseline* a alcançar), E0 (local 7B + documentação, isola a documentação) e E (local 7B + LoRA, a proposta com versão fixa).

**Roteiro falado**

1. "Para saber se a especialização funciona, comparamos **quatro braços**, e cada um responde a uma pergunta."
2. "**B1** é o modelo de fronteira recebendo só o enunciado: é o **piso**, o que um assistente comum faz sem ajuda. **B2** é o mesmo modelo de fronteira **com a documentação da versão**: é o *baseline* forte, o que precisamos alcançar."
3. "Do lado local, usamos um modelo de 7 bilhões de parâmetros. **E zero** recebe a documentação, mas **sem adaptador**: ele isola o efeito da documentação. E o braço **E** é a **proposta do SAVE**: o mesmo modelo com o adaptador LoRA treinado na versão, **sem documentação no pedido**."
4. "Cada diferença responde uma pergunta. B2 menos B1 mostra o que a documentação dá ao modelo de fronteira. E zero contra E mostra o que vale mais para o modelo local, documentação ou adaptador. E a comparação decisiva é **E contra B2**: a versão fixada no modelo substitui a documentação e o tamanho?"
5. "O critério de decisão foi **fixado antes de coletar dados**: se E superasse B2 com folga, o plano seguia; se empatasse, investigávamos; se perdesse, o eixo do trabalho mudaria, de fixar a versão para o porte do modelo."

**Frase-chave:** "A comparação que decide é E contra B2, e a regra de decisão foi escrita antes de ver os números."

**Cuidado ao falar:** no texto do TCC o braço E é o local sem documentação, com e sem adaptador; o slide resume como "7B + LoRA". Não antecipe o resultado aqui (ele vem no slide 11: E resolveu 11 contra 25 de B2).

# Slide 10 — O instrumento: harness de avaliação (1min30)

**O que o slide mostra:** o fluxo Tarefa → Braço → Backend (API ou local) → Verificador → Telemetria, com o laço "reprovada: retorna com histórico, até 3 tentativas".

**Roteiro falado**

1. "Para que a comparação seja justa, todos os braços passam **pelo mesmo instrumento**, o harness de avaliação. Ele tem cinco partes."
2. "A **tarefa** é um trecho real com a chamada de API removida. O **braço** monta o pedido de cada configuração. O **backend** é uma interface única: por trás dela pode estar a API do modelo de fronteira ou o modelo local, e o resto do harness não sabe a diferença. Isso garante que trocar de modelo não altera nada além do modelo."
3. "O **verificador** é estático, baseado em **árvore sintática**: ele não executa o código que o modelo escreveu. Procura se existe uma expressão com a mesma estrutura da chamada correta, com o mesmo nome completo, os mesmos argumentos e na mesma ordem. Por segurança, nada que o modelo gera é executado."
4. "Quando a resposta é reprovada, ela **volta ao modelo com o histórico**, e há **até três tentativas**."
5. "Por fim, a **telemetria** grava **uma linha por tentativa**: modelo, versão, tokens, tempo, se acertou e o texto bruto da resposta. Todas as médias saem depois desses arquivos, e isso permite auditar qualquer número."

**Frase-chave:** "Mesma prova para todos, verificador sem execução e tudo registrado linha a linha."

**Ressalvas honestas (use se perguntarem, ou numa fala curta):**

- O critério é **reprodução exata** da chamada, não funcionamento. Na auditoria, cerca de 29% das falhas de 1ª tentativa usavam a API certa com argumentos diferentes; mesmo assim, a ordem entre as configurações não muda quando o verificador é normalizado.
- As **três tentativas valem para os braços de fronteira**; os modelos locais, no formato de preenchimento, têm uma. Por isso, na comparação justa, na 1ª tentativa o B2 fica em 21 a 22 e empata com os locais que recebem a documentação exata.

**Transição de saída (para o slide 11, resultado):** "Com a biblioteca, os braços e o instrumento definidos, vamos ao que importa: o que aconteceu quando rodamos."

# Perguntas prováveis nesse bloco

| Pergunta | Resposta curta |
|---|---|
| "Por que PyTorch e não uma biblioteca mais comum?" | Só ela cumpriu os cinco critérios, em especial o benchmark público com dados baixáveis; a Pydantic e a pandas falharam nesse ponto. |
| "Por que 31 tarefas? É pouco." | É uma limitação declarada. Por isso usamos teste pareado, correção por comparações múltiplas e medimos o ruído por semente, que chega a 4 tarefas. |
| "Por que um modelo de 7 bilhões?" | Cabe na máquina local e permite comparar a família em vários tamanhos depois, de 0,5 a 14 bilhões. |
| "Por que não executar o código?" | Segurança e reprodutibilidade; a limitação é que o critério exato subestima os níveis absolutos, o que auditamos. |
| "Por que três tentativas?" | Reproduz o uso real de um assistente que recebe o erro e tenta de novo; o efeito foi medido e declarado (na 1ª tentativa o B2 empata com os locais). |

# Pontos para conferir antes da defesa

1. **Versão do PyTorch.** O slide fala em "PyTorch 2.0". No TCC, o quadro de seleção (cap. 6, quadro da trajetória) escreve "PyTorch 1.x para 2.14.0" na linha da biblioteca adotada, enquanto as 31 tarefas são da versão 2.0.0. Vale conferir e padronizar a redação para não gerar pergunta da banca.
2. **Braço E.** O slide diz "Local 7B + LoRA"; o TCC define E como o local sem documentação, com e sem adaptador. Se perguntarem, esclareça que o resultado principal usa o adaptador (E com LoRA: 11 tarefas).
3. **Quantidade de tentativas.** O slide 10 mostra "até 3 tentativas" sem distinguir fronteira de local; considere acrescentar "(fronteira)" no rótulo.
