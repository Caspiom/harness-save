# Plano pré-registrado: fixação na versão-alvo, filtro por assinatura e (condicional) recuperação de documentação (30/10/2026)

**Status:** registrado ANTES de qualquer execução deste plano; o hash do commit é a prova de que as regras precedem os resultados.
Desvios entram na seção "Registro de desvios", em commits novos.

## 1. Pergunta e posição

Os adaptadores avaliados até aqui foram treinados em versões **anteriores** à avaliada (1.x contra 2.0.0), e o corpus piloto excluiu a 2.0.0 por precaução; por isso ele cobriu **0 das 25 APIs** da avaliação.
Mas a premissa do SAVE é que o especialista seja treinado **na documentação e no código da versão que a equipe usa**. Este plano testa essa premissa de forma justa (Parte A), testa um verificador sem gabarito
baseado na assinatura da API (Parte B) e, se nenhuma das duas trouxer melhora relevante, testa a documentação **recuperada** no lugar da documentação exata (Parte C, condicional).

Extensão exploratória posterior à decisão (a decisão "E perde para B2" não é reaberta). Mesmo protocolo dos planos anteriores: verificador de correspondência estrutural, execução determinística, dev na 1.10.0 (43 tarefas),
avaliação final nas 31 tarefas (2.0.0), formato FIM com documentação de 500 caracteres.

## 2. Parte A: fixação na versão-alvo

**Ideia:** corpus de treino derivado **da própria versão-alvo** (código de `torch/` na marca de versão e a documentação da versão), com decontaminação contra as tarefas.
- **Espelho no dev:** corpus fixado na **1.10.0** (marca `v1.10.0` e documentação 1.10.0), avaliado nas tarefas do dev (1.10.0).
- **Final:** corpus fixado na **2.0.0** (marca `v2.0.0` e documentação 2.0.0), avaliado nas 31 tarefas.
- **Fontes e decontaminação:** as mesmas de `PLANO-corpus-piloto-2026-10-30.md` (S1: exemplos `>>>` dos docstrings; S2: chamadas de API documentadas no código de `torch/`, sem diretórios de testes; remoção de todo candidato
  que compartilhe um trecho exato de 30 *tokens* com o dev ou com a avaliação, ou alvo igual com 15 *tokens* de contexto em comum). Para esta parte, a documentação da versão-alvo **pode** ser usada no treino (é a premissa da fixação e é o mesmo
  material que o B2 recebe em contexto), e **não** se usam os textos das tarefas.
- **Tamanho:** até 1.000 exemplos por fonte (≈ 2.000), no máximo 5 por API, sem duplicatas, semente fixa; se houver menos candidatos, usam-se todos e reporta-se.
- **Cobertura (medida e reportada antes de treinar):** quantas das APIs distintas do dev (38) e da avaliação (25) o corpus fixado cobre; contagens por fonte e remoções, com amostra manual de 30 exemplos.

**Mistura e treino:** corpus fixado + exemplos reais repetidos 3 vezes (215 para o dev, 258 para a avaliação, como em T1 e C2), 1 época, LoRA r=16 (receita dos planos anteriores). Modelo principal: **Qwen2.5-Coder-1,5B-Instruct** (rápido).

**Controle de mesmo tamanho (separa fixação de "mais dados"):** o mesmo treino com um subconjunto aleatório (semente fixa) do **corpus não fixado** do plano anterior (8 versões, 3.982 exemplos), com o **mesmo número de exemplos** do corpus fixado.

**Execuções pré-registradas, todas candidatas (sem seleção):** 1,5B fixado (dev e 31 tarefas) e 1,5B controle (dev e 31 tarefas): 4 treinos e 4 avaliações.
**Condicional:** se o 1,5B fixado nas 31 tarefas superar o adaptador de mesma família sem corpus (19) por **3 ou mais tarefas líquidas** com mais ganhas que perdidas, treina-se também o **7B fixado** (corpus da 2.0.0 + 258 reais x3, 1 época)
e avalia-se **uma vez** nas 31 tarefas (sem execução de dev para o 7B).

**Referências já medidas:** 1,5B ajustado só com os reais: dev 19, 31 tarefas 19; 7B: T1 dev 23, C2 31 tarefas 19; 27B sem treino 22; B2 25.

## 3. Parte B: filtro por assinatura (sem treino, sem gabarito)

**Ideia:** a maioria dos erros é de argumento ou de caminho. A assinatura da API-alvo (do arquivo de documentação) permite descartar candidatos inválidos **sem o gabarito**.
- **Candidatos:** a resposta gulosa já arquivada (tentativa única) mais **K = 8 respostas amostradas** (temperatura 0,7, `top_p` 0,95, semente fixa) por tarefa e adaptador.
- **Validade (fixada agora):** uma resposta é válida se, ao analisar a primeira chamada da resposta normalizada: (i) o nome final do chamador coincide com o nome final da API da documentação; (ii) todos os nomes de argumentos nomeados constam da assinatura (ou a assinatura aceita `**kwargs`);
  (iii) o número de argumentos posicionais não excede o de parâmetros posicionais da assinatura (ou a assinatura aceita `*args`). Se a assinatura estiver truncada (parênteses não balanceados) ou a resposta não for uma chamada analisável, a validade não é aplicada (a resposta é aceita).
- **Escolha:** entre as válidas, a de maior autopontuação (média do log-probabilidade por *token* da resposta normalizada, como no plano do roteador); se nenhuma for válida, a resposta gulosa.
- **Alvo de aplicação (candidatos pré-registrados):** os oito adaptadores já existentes (0,5B, 1,5B, 3B e 7B, de dev e finais) e, se existirem, os adaptadores fixados da Parte A. O verificador de correspondência só é usado depois, para medir.
- **Medidas:** tarefas resolvidas pela resposta escolhida contra a gulosa do mesmo adaptador (ganhas, perdidas, teste dos sinais); **teto** "alguma das K+1 respostas está correta"; fração de respostas gulosas inválidas pela assinatura, por adaptador.

## 4. Parte C (condicional): documentação recuperada

**Gatilho:** executa-se só se, nas 31 tarefas, **nem a Parte A nem a Parte B** produzirem melhora relevante (definida abaixo).
- **Recuperação:** BM25 sobre a documentação da versão-alvo (nome da API, assinatura e descrição), com consulta formada pelos últimos 800 caracteres do contexto à esquerda; os 3 melhores documentos entram no *prompt* (até 350 caracteres cada) no lugar do documento exato.
- **Medidas:** recall@3 da API-alvo (diagnóstico); tarefas resolvidas com os adaptadores finais já existentes, **inferência apenas** (não se retreina); contra as referências com documento exato (C2 etc.).
- Não se ajusta nada olhando as 31; se a recuperação degradar o desempenho em 3 ou mais tarefas, registra-se como desvio a possibilidade de treinar com documentos recuperados, sem executá-la neste plano.

## 5. Definições de leitura (fixadas antes)

- **Melhora relevante (Parte A):** em um modelo, o adaptador fixado resolve nas 31 tarefas **3 ou mais líquidas** a mais que a referência de mesmo modelo e treino sem corpus, **e** ganha mais do que perde no pareamento;
  ou chega a **22 ou mais**. Pergunta adicional: fixado contra o **controle de mesmo tamanho** (mesma regra).
- **Melhora relevante (Parte B):** em um adaptador, **2 ou mais líquidas** sobre a resposta gulosa dele nas 31 tarefas, com mais ganhas que perdidas. Reportam-se todos os adaptadores; nenhum é escolhido.
- Teste dos sinais bicaudal, sem correção e com correção para o número de comparações de cada parte. Qualquer resultado, inclusive nulo, é reportado. Não se executam variantes adicionais depois de ver as 31 tarefas.
- **Observação sobre multiplicidade:** as 31 tarefas já foram usadas em vários planos; as comparações cumulativas aumentam a chance de um acaso favorável. A leitura do texto será conservadora, com contagens absolutas.

## 6. Orçamento e ordem

| Passo | GPU estimada |
|---|---|
| Corpus fixado 1.10.0 e 2.0.0 (download das duas marcas, construção, decontaminação, cobertura) | nenhuma (CPU) |
| Parte A, 1,5B: 4 treinos (dev e final, fixado e controle) de ≈ 30 a 35 min cada e 4 avaliações | ≈ 2,3 h |
| Parte A condicional, 7B fixado final (treino ≈ 2,4 h) | ≈ 2,6 h |
| Parte B: geração de 8 respostas amostradas e pontuação para até 10 adaptadores (dev e 31 tarefas) | ≈ 40 a 60 min |
| Parte C (condicional): índice BM25 e inferência com os adaptadores finais | ≈ 20 min |

Um trabalho de GPU por vez, via `modellease`; checar `nvidia-smi` e `free` antes de cada lançamento (servidor do 27B derrubado); treino com *checkpoint*; sem repetição automática após falha de recurso. A Parte B roda depois dos treinos da Parte A (e usa os adaptadores fixados, se existirem).

## 7. Ameaças à validade (declaradas)

- **Contaminação residual:** o código de `torch/` na marca 2.0.0 contém as funções que as tarefas chamam; a decontaminação cobre trechos idênticos, não a mera presença da API (que é o conhecimento que a fixação quer transmitir). A auditoria manual é amostral.
- **Dev espelho não é a avaliação:** o corpus da 1.10.0 e o da 2.0.0 têm composições diferentes; o dev pode subestimar ou superestimar o ganho nas 31.
- **Uma semente e uma execução por configuração;** 31 e 43 tarefas; diferenças de uma a três tarefas estão no ruído.
- **O corpus é código de biblioteca,** diferente de scripts e testes de usuário das tarefas; o efeito pode ser pequeno mesmo com cobertura.
- **Parte B:** a validade pela assinatura é uma checagem fraca (aceita argumentos válidos e errados); assinaturas truncadas ficam sem filtro; a amostragem aumenta o custo de inferência em K+1 vezes.
- **Parte C:** o BM25 com consulta curta pode ter recall baixo; a comparação com o documento exato mede o custo de abrir mão do melhor caso.

## 8. Entregas

Scripts de construção do corpus fixado, de treino e avaliação, do filtro e da recuperação; telemetria em `resultados/fixacao_2026-10/` e `resultados/melhoria_2026-10/`; texto no Cap. 6a e nas Conclusões; registro no `decisionlog`.

## 9. Registro de desvios

- **30/10/2026, corpora fixados construídos (antes de qualquer treino com eles; `resultados/fixacao_2026-10/`, `scripts/construir_corpus_fixado.py`):**
  **1.10.0:** 1.503 exemplos (S1 503, S2 1.000), 528 APIs distintas, 22 candidatos removidos (2 por trecho de 30 *tokens*, 20 por alvo igual com contexto), **cobre 10 das 38 APIs do dev**.
  **2.0.0:** 1.627 exemplos (S1 627, S2 1.000), 585 APIs distintas, 46 candidatos removidos (16 por trecho de 30 *tokens*, 30 por alvo igual com contexto), **cobre 9 das 25 APIs da avaliação** (o corpus não fixado cobria 0).
  Controles de mesmo tamanho: subconjuntos aleatórios (semente fixa) do corpus não fixado, com 1.503 e 1.627 exemplos. S1 tem menos de 1.000 candidatos aproveitáveis por versão (503 e 627), por isso o corpus fixado é 1.503 e 1.627, e não ≈ 2.000.
  A auditoria manual de 30 exemplos de cada corpus fixado fica registrada abaixo em desvio posterior caso revele problema; aqui consta a verificação automática da decontaminação.
- **30/10/2026, resultado da Parte A (1,5B; execuções em `resultados/melhoria_2026-10/`, nomes `*-fixacao-fix-1_5b` e `*-fixacao-ctl-1_5b`; adaptadores fixados treinados em 2.148 e 2.409 amostras, 1 época):**
  **31 tarefas:** fixado **17**, controle de mesmo tamanho **19**, referência sem corpus (só reais) **19**. Pareamentos (ganhas/perdidas, p sem correção): fixado contra a referência 1/3 (0,63); controle contra a referência 2/2 (1,0); **fixado contra o controle 0/2 (0,5)**.
  **Dev:** fixado 18, controle 20, referência 19 (fixado contra a referência 1/2; fixado contra o controle 1/3). **Nenhuma melhora relevante:** o fixado ficou 2 tarefas abaixo da referência nas 31, de modo que o gatilho do 7B fixado **não** foi atingido e o 7B não foi treinado.
  Análise descritiva, **não pré-registrada** (rotulada como tal): 11 das 31 tarefas têm a API coberta pelo corpus fixado da 2.0.0 (9 APIs distintas); nessas, o fixado resolve 6, o controle 7 e a referência 6; nas 20 não cobertas, 11, 12 e 13. Ou seja, mesmo com a API coberta,
  a fixação não ajudou: não há sinal de que o conhecimento das APIs da versão-alvo, nesse volume (até 5 exemplos por API, código interno da biblioteca), chegue ao desempenho. Ressalvas: um modelo (1,5B), uma semente, 1 época sobre a mistura, 31 e 43 tarefas; o corpus é código de biblioteca e não scripts de usuário.
- **31/10/2026, incidente de infraestrutura:** a DGX reiniciou (queda abrupta) durante a Parte B, após 3 de 12 adaptadores gerados. Os arquivos íntegros foram aproveitados; o gerador passou a ser retomável (`JA_EXISTE`) e a gravar com sincronização em disco. Nenhum resultado foi alterado.
- **31/10/2026, resultado da Parte B (K = 8 amostras + gulosa; `resultados/fixacao_2026-10/filtro_*.json`, `filtro_resultado.json`; `scripts/filtro_gerar.py` e `scripts/filtro_avaliar.py`):**
  **31 tarefas, gulosa → filtro (ganhas/perdidas, p):** 7B 19 → **21** (2/0, 0,5); 3B 17 → **20** (3/0, 0,25); 1,5B 19 → 20 (2/1, 1,0); 0,5B 14 → 15 (1/0, 1,0); 1,5B controle 19 → 20 (1/0, 1,0); 1,5B fixado 17 → 18 (1/0, 1,0). Teto "alguma das 9 respostas correta": 23 (7B e 3B), 22 (1,5B), 20 (controle e fixado), 15 (0,5B).
  **Pela regra registrada ("2 ou mais líquidas e mais ganhas que perdidas em um adaptador"), a Parte B é relevante em 2 dos 6 adaptadores nas 31 tarefas (7B e 3B).**
  **Dev (43), gulosa → filtro:** 7B 23 → 20 (1/4), 3B 22 → 21 (0/1), 1,5B 19 → 19, 0,5B 13 → 13, controle 20 → 20, fixado 18 → 20 (3/1): **o ganho não se reproduz no dev** (soma dos seis adaptadores: 115 → 113).
  Respostas gulosas inválidas pela assinatura: 1 a 3 de 31 nas 31 tarefas e 5 a 7 de 43 no dev.
  **Ablação exploratória (não pré-registrada), soma dos seis adaptadores, gulosa / filtro do plano / só confiança entre as 9 respostas / só validade:** 31 tarefas **105 / 114 / 113 / 106**; dev **115 / 113 / 117 / 113**.
  Ou seja, nas 31 tarefas o ganho vem da **escolha pela confiança** entre as respostas amostradas (cada adaptador ganha de 1 a 2 tarefas), e a validade pela assinatura contribui com cerca de uma tarefa no total; a assinatura quase não filtra porque as respostas gulosas já costumam ser válidas
  (os erros são de valor de argumento ou de escolha, não de nome inexistente). **Leitura honesta:** sinal consistente em sinal nas 31 (nenhum adaptador piora), mas pequeno (de 0 a 3 tarefas), não significativo, sem reprodução no dev e com custo de 9 vezes a inferência; o melhor resultado do filtro (21) fica abaixo do 27B sem treino (22) e de B2 (25).
- **31/10/2026, sobre o gatilho da Parte C:** pela regra literal do plano, a Parte C **não dispara** (a Parte B teve melhora relevante nas 31 em dois adaptadores). Mesmo assim, o usuário pediu a recuperação "caso não fosse a resposta", e como nenhum resultado chega ao patamar do 27B ou de B2 nem se reproduz no dev,
  **a Parte C é executada por decisão do usuário, e não pelo gatilho do plano**; seus resultados são reportados separadamente, sem alterar a classificação das Partes A e B.
- **31/10/2026, resultado da Parte C (executada por decisão do usuário; `scripts/recuperacao_executar.py`, `resultados/fixacao_2026-10/recuperacao_final_*.json`):** BM25 sobre a documentação da 2.0.0 (consulta: últimos 800 caracteres do contexto à esquerda; 3 documentos de 350 caracteres no *prompt*).
  **Recall@3 da API-alvo = 0,258 (8 de 31)**: em três de cada quatro tarefas a API certa não está entre os três documentos recuperados. **31 tarefas, documentação exata → recuperada (ganhas/perdidas, p sem correção):** 0,5B 14 → 5 (0/9, 0,004); 1,5B 19 → 11 (0/8, 0,008); 3B 17 → 14 (1/4, 0,38);
  7B 19 → 13 (0/6, 0,031); 1,5B fixado 17 → 11 (1/7, 0,07); 1,5B controle 19 → 9 (0/10, 0,002); **soma dos seis 105 → 63**. Todos os adaptadores pioram; nenhum ganha. Nas 8 tarefas em que a API certa foi recuperada, a perda é menor (exata 4, 5, 3, 4, 4, 3; recuperada 3, 4, 2, 3, 3, 2),
  mas ainda existe, o que indica também o efeito do **descasamento de formato**: os adaptadores foram treinados com um único documento exato de 500 caracteres, e aqui recebem três de 350.
  Conforme o plano, como a degradação passou de 3 tarefas, registra-se (sem executar neste plano) a possibilidade de treinar com documentos recuperados e de melhorar a recuperação (consulta, índice por exemplos de uso, modelo de embeddings).
  **Leitura:** o desempenho dos adaptadores depende muito da documentação **exata** da API-alvo, o melhor caso; um sistema real, que precisaria recuperá-la, tende a ficar bem abaixo dos números reportados nas outras seções. É a limitação mais relevante para uso real que este conjunto de extensões revelou.

