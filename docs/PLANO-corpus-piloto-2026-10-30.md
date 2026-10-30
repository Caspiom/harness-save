# Plano pré-registrado: curva de aprendizado e piloto de corpus versionado (30/10/2026)

**Status:** registrado ANTES de qualquer execução deste plano; o hash do commit que contém este arquivo é a prova de que as regras
precedem os resultados. Mudanças posteriores entram na seção "Registro de desvios", em commits novos, sem reescrever o plano.

## 1. Pergunta, posição e relação com o plano anterior

**Pergunta.** O limite do modelo local de 7B é a quantidade de dados de treino? Se for, um corpus maior, **versionado** e com documentação,
aproxima o modelo de B2 (25 de 31) e do Qwen3.8-27B (22 de 31)?

Este plano é uma **extensão exploratória posterior à decisão** do estudo de viabilidade, como o `PLANO-melhoria-qualidade-2026-10-29.md`:
não reabre o resultado "E perde para B2". Usa o **mesmo protocolo**: escolhas no conjunto de desenvolvimento (dev = versão 1.10.0, 43 tarefas),
avaliação final nas 31 tarefas (v2.0.0), uma execução por candidato, verificador de correspondência estrutural, execução determinística.

**Indícios que motivam o plano:** o treino com 262 exemplos ajuda pouco; o posto do adaptador (4, 16, 64) e o número de épocas não mudam o resultado;
as falhas do 7B são sobretudo de detalhe da API na versão certa; o 27B, que viu muito mais dados, chega a 22 sem treino.

## 2. Hipóteses (direção prevista, sem magnitude prevista)

- **H5 (curva).** No dev, o acerto do adaptador cresce com o número de exemplos de treino reais disponíveis (o problema é de volume).
- **H6 (piloto).** Um corpus piloto de milhares de exemplos versionados, com documentação, supera o adaptador treinado nos 215 exemplos reais.

## 3. Passo 0: curva de aprendizado (barato, antes de construir o corpus)

- **Formato e receita:** os do adaptador T1 já adotado (FIM com documentação de 500 caracteres, resposta terminada por `<|endoftext|>`, LoRA r=16,
  alpha 32, lr 2e-4, 3 épocas, acumulação 8, semente 0). A versão 1.10.0 fica retida (dev).
- **Subconjuntos** dos 215 exemplos reais de treino (1.1.0 a 1.8.0, com documentação), amostrados estratificados por versão com semente 0:
  **25% (≈54), 50% (≈108), 75% (≈161)**. Os pontos de 100% (T1: 23 de 43) e de 0% (modelo-base com A4: 14 de 43) já existem.
- **Medida:** tarefas resolvidas no dev (43) com A4, final de até uma tentativa (A4 não tem retrabalho), execução determinística.
- **Regra de decisão (fixada agora):** seja d25 o resultado de 25% e d100 = 23.
  - Se **d100 − d25 ≥ 4**: a curva é ascendente; segue-se o piloto completo (itens 4 a 6, alvo ≈ 4.000 exemplos sintéticos).
  - Se **2 ≤ d100 − d25 ≤ 3**: segue-se um piloto **reduzido** (alvo ≈ 2.000 exemplos).
  - Se **d100 − d25 ≤ 1**: a curva é plana; **não se constrói o corpus**. Reporta-se que, nesta faixa, o volume não é o limitador e registra-se o corpus como trabalho futuro.
- Reportam-se os quatro pontos e a inclinação; a curva tem uma única amostragem de subconjunto por ponto (limitação declarada).
- Custo estimado: cerca de 40 min de treino no total e 10 min de avaliação.

## 4. Piloto de corpus (só se o Passo 0 mandar)

**Princípio:** tudo versionado (cada exemplo traz a versão e a documentação daquela versão no prompt, como em T1) e tudo derivado de fontes com
procedência, para a decontaminação ser auditável.

**Fontes (todas com versão):**
- **S1, exemplos da documentação.** Entradas do arquivo de documentação por versão (`package_apis`, campo `Example`): mascara-se uma chamada de API dentro do
  exemplo e gera-se um exemplo de completação (prefixo, sufixo, alvo). Aproveita-se a assinatura e a descrição da API daquela versão como documentação do prompt.
- **S2, código real em marcas de versão.** Código-fonte de `torch/` do repositório `pytorch/pytorch` nas marcas das versões de treino; por análise sintática,
  mascaram-se chamadas de API **cuja documentação existe naquela versão**, o que garante a documentação no prompt. É código de biblioteca, em geral limpo.
- **Fora do piloto (futuro):** pares de renomeação e descontinuação entre versões, repositórios do ecossistema (torchvision, torchaudio), tutoriais,
  e corpora gerais de código limpo ou da documentação da linguagem.

**Versões usadas:** 0.4.0, 1.1.0, 1.2.0, 1.4.0, 1.6.0, 1.8.0, 1.12.0, 1.13.0. **Excluídas por regra:** 1.10.0 (dev) e 2.0.0 e 2.2.0 (versão de avaliação e vizinha:
a documentação de 2.0.0 é justamente a que o braço B2 recebe como contexto).

**Tamanho e composição:** alvo ≈ 4.000 exemplos (≈ 2.000 de S1 e ≈ 2.000 de S2), no máximo 5 exemplos por API (evita dominância), sem duplicatas, balanceados por versão
na medida do possível. O treino usa os exemplos sintéticos mais os 215 reais **repetidos 3 vezes** (equivalente às 3 épocas dos reais), em **1 época** sobre a mistura (≈ 4.650 amostras,
estimativa de ≈ 3 a 3,5 h de treino com a taxa medida de ≈ 2,5 s por amostra).

## 5. Decontaminação (regra pré-registrada)

O benchmark foi construído com arquivos públicos de repositórios conhecidos; o corpus não pode conter as respostas das tarefas.
- **Regra de remoção:** descarta-se todo exemplo candidato cujo texto (20 *tokens* antes do alvo, o alvo e 20 depois) compartilhe um trecho exato de 30 *tokens*
  com **qualquer** tarefa do dev ou das 31 de avaliação (contexto à esquerda, alvo e contexto à direita), ou cujo alvo normalizado seja igual ao de uma dessas tarefas com ao menos
  15 *tokens* de contexto em comum.
- **Procedência:** registram-se, por fonte e por versão, o número de candidatos e o de removidos; arquivam-se os identificadores dos removidos.
- **Auditoria manual:** amostra aleatória de 30 exemplos do corpus final, inspecionada à mão, relatada no texto.
- Fontes de S2 limitam-se a `pytorch/pytorch` (código de `torch/`), sem os testes dos repositórios de onde vêm as tarefas.

## 6. Treino, avaliação e regras de adoção

- **Treino do piloto no dev (P_dev):** mistura do item 4, sem nada da 1.10.0, mesma receita de T1 exceto o número de épocas (1 sobre a mistura).
- **Avaliação no dev:** A4, 43 tarefas. **P_dev é adotado se resolver pelo menos 3 tarefas líquidas a mais que T1 (23)**, isto é, 26 ou mais.
- **Candidato final C4:** o próprio P_dev (sem retreino, para economizar ≈ 3 h), avaliado **uma vez** nas 31 tarefas, só se adotado.
- **Leitura nas 31 tarefas:** "melhora relevante" se C4 resolver pelo menos 3 tarefas líquidas a mais que C2 (19), isto é, 22 ou mais, **e** ganhar mais do que perder no pareamento;
  caso contrário, "sem diferença distinguível de ruído". Comparam-se também com C3 (27B, 22) e com B2 (25), pelo teste dos sinais, sem e com correção.
- Qualquer resultado é reportado, inclusive nulo. Não se executam variantes adicionais depois de ver as 31 tarefas.

## 7. Orçamento e cronograma (hoje é 30/10; controle em 5/11)

| Quando | O quê | GPU |
|---|---|---|
| 30/10 | Passo 0: curva de aprendizado (3 treinos pequenos + avaliações) | ≈ 50 min |
| 30/10 a 1/11 | Construção e decontaminação do corpus (CPU, download das marcas de versão) | nenhuma |
| 1/11 (noite) | Treino de P_dev | ≈ 3 a 3,5 h |
| 2/11 | Avaliação no dev e, se adotado, C4 nas 31 tarefas | ≈ 20 min |
| 3 a 5/11 | Texto (extensão do cap. 6a, conclusões) e relato ao ponto de controle | nenhuma |

**Regras de recurso compartilhado:** um trabalho de GPU por vez, via `modellease`; checar `nvidia-smi` e `free` antes de cada lançamento (o servidor do Qwen3.8-27B
residente ocupa ≈ 60 GB e **causou falta de memória** em treino anterior); **derrubá-lo exige autorização do usuário**; sem repetição automática após falha de recurso;
treino longo com *checkpoint* e sincronização em disco (queda de energia de 27/10).

## 8. Ameaças à validade (declaradas)

- **Contaminação residual:** a regra de 30 *tokens* pode deixar passar variações; a auditoria manual é amostral.
- **Distribuição diferente da avaliação:** S1 e S2 são código de biblioteca e exemplos de documentação, não scripts de usuário e testes como nas tarefas.
- **Uma só curva e uma só amostragem por ponto;** diferenças de um a dois exemplos no dev estão no ruído (43 tarefas).
- **Compromisso de orçamento:** 1 época sobre a mistura e piloto de milhares, não de dezenas de milhares; um resultado nulo não exclui um corpus maior.
- **Confusão de fatores:** o piloto muda volume, fonte e proporção ao mesmo tempo; não separa seus efeitos.
- **Um modelo-base, um domínio, uma semente.**

## 9. Entregas

Scripts de subconjunto, de construção e de decontaminação; corpus piloto com manifesto (contagens por fonte, versão e remoções); telemetria em `resultados/corpus_2026-10/`;
texto no Cap. 6a e nas Conclusões; registro no `decisionlog`.

## 10. Registro de desvios

- **30/10/2026, antes de construir o corpus: desvio na fonte S1.** O campo `Example` do arquivo de documentação por versão **não preserva as quebras de linha**
  (os *tokens* vêm separados por espaço, por exemplo `import  numpy  as  np   img  =  np . zeros (( 3 ,  100 ,  100 ))`); medido nas 8 versões de treino, apenas
  0,5% a 4% desses exemplos são analisáveis como código Python (4 de 360 na 0.4.0 a 43 de 957 na 1.13.0). Mascarar chamadas por análise sintática, como previsto, é inviável.
  **S1 passa a ser: os exemplos `>>>` dos docstrings do código-fonte de `torch/` nas mesmas marcas de versão** (código real, com quebras de linha, analisável, versionado, com
  a documentação da API como no restante). S2 (chamadas de API no código de `torch/`) fica como previsto. Para a decontaminação, usam-se **todos** os exemplos da 1.10.0 e da 2.0.0
  do recorte (e não só os que têm documentação), por ser mais conservador. Inalterados: versões, exclusões, tamanho-alvo, mistura, regras de adoção e cronograma.
  O documento de API de cada versão continua sendo a fonte da documentação (assinatura e descrição, 500 caracteres) que entra no prompt.
- **30/10/2026, corpus construído (antes de qualquer treino com ele; `resultados/corpus_2026-10/`, `scripts/construir_corpus.py`):** 3.982 exemplos
  (S1 1.982 e S2 2.000; 500 por versão, exceto a 0.4.0 com 482), 545 APIs distintas, 604 exemplos com contexto à esquerda vazio ou curto (trechos de docstring).
  Decontaminação: 101 candidatos removidos (13 por trecho de 30 *tokens* e 88 por alvo igual com 15 *tokens* de contexto em comum), todos de S2; nenhum de S1.
  Auditoria manual de 30 exemplos aleatórios: código bem formado e plausível, sem relação visível com as tarefas; o corpus é dominado por chamadas básicas
  (módulos `nn`, criadores de tensor, distribuições, RPC). **Esclarecimentos:** (1) o limite de 5 exemplos por API vale **por fonte e por versão** (até 80 por API no total),
  pois um limite global de 5 daria no máximo ≈ 2.700 exemplos, abaixo do alvo de 4.000; (2) **cobertura medida:** o corpus cobre **0 das 25 APIs distintas da avaliação**
  e 12 das 38 do dev (24 exemplos do corpus), porque as APIs da avaliação são as introduzidas ou movidas na 2.0 (quantização, compilação) e não existem nas documentações
  de versões anteriores; isso reforça a ameaça de distribuição diferente da avaliação e torna provável que o efeito do corpus seja pequeno nas 31 tarefas, enquanto o dev (12 APIs cobertas)
  pode mostrar um ganho que não se transfira. A regra de adoção do plano permanece como registrada.
- **30/10/2026, resultado parcial do Passo 0 (execução `dev-curva-f25`):** 25% dos exemplos reais (53) resolvem **19 de 43** no dev; com 0% = 14 e 100% = 23, **d100 − d25 = 4,
  exatamente o limiar da regra ("≥ 4: piloto completo")**. Pela regra registrada, segue-se o piloto **completo** (≈ 4.000 exemplos, já construído). O ponto está no limiar, de modo que
  a decisão é marginal, e os pontos de 50% e 75% (em execução) são reportados mesmo sem alterar a decisão. O treino do piloto (P_dev) é encadeado para começar quando a curva terminar.
- **30/10/2026, resultado final do Passo 0 (dev, 43 tarefas; execuções 12 a 14):** curva de aprendizado com o formato FIM e documentação: **0% = 14, 25% = 19, 50% = 20, 75% = 23, 100% = 23**. O ganho está no início
  (53 exemplos já dão +5) e satura entre 75% e 100%. A decisão do piloto (limiar 4 em d100 − d25) foi tomada com d25 = 19, como registrado acima.
- **30/10/2026, resultado do piloto de corpus (execução 15; P_dev: 1 época sobre 3.982 exemplos do corpus + 215 reais repetidos 3 vezes, 579 passos, perda final 0,064, 2 h 13 min de treino):**
  **21 de 43 no dev.** Contra T1 (23): 1 ganha e 3 perdidas (p = 0,63); contra o modelo-base com A4 (14): 7 ganhas e nenhuma perdida (p = 0,016). **Regra de adoção (≥ 26, isto é, T1 + 3): não atendida; P_dev não é adotado
  e o candidato C4 não é avaliado nas 31 tarefas** (as 31 tarefas não foram tocadas por este plano). Nenhuma geração truncada. Leituras possíveis, não testadas aqui: (1) a curva já satura em ≈ 75% dos reais, de modo que
  mais exemplos do mesmo tipo pouco acrescentam; (2) o corpus (chamadas básicas de `nn`, criadores de tensor, distribuições, RPC; 0 das APIs da avaliação) é de distribuição diferente da do dev e da avaliação e pode diluir os exemplos reais
  em 1 época; (3) o orçamento limitou o treino a 1 época sobre a mistura. Não se conclui que corpora maiores, de mais épocas ou focados nas APIs alteradas entre versões não ajudariam.

