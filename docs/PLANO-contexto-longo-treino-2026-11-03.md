# Plano pré-registrado: retreino com contexto longo (adaptadores e recuperador) (03/11/2026)

**Status:** registrado ANTES de qualquer execução deste plano; o hash do commit é a prova de que as regras precedem os resultados.
Desvios entram em "Registro de desvios", em commits novos. Continua `PLANO-janela-completa-2026-11-03.md` (contexto à direita de 8.000 caracteres só na inferência: recuperador V1@4 71 → **75**, 4 ganhas e 0 perdidas, não significativo; exata 82 → 84).

## 1. Pergunta

Os adaptadores foram treinados com contexto à direita de **1.500** caracteres (e à esquerda de 12.000) e o recuperador com consulta de **800 + 400**. Usar 8.000 à direita na inferência já elevou a soma de 71 para 75. **Pergunta:** treinar os adaptadores **no mesmo formato longo em que serão usados** (e dar ao recuperador os *imports* do arquivo) eleva ainda mais o resultado? Sugestão do usuário (03/11): "devemos usar o máximo de tokens de entrada".

## 2. Fase A: adaptadores com contexto longo

- **Receita idêntica à dos adaptadores finais anteriores** (FIM + documentação exata de 500 caracteres, 258 exemplos reais com a 2.0.0 retida, LoRA r = 16, alpha 32, 3 épocas, lr 2e-4, acumulação 8, semente 0), exceto: **contexto à direita 8.000 caracteres** (antes 1.500) e **contexto à esquerda 32.000 caracteres** (antes 12.000; cobre as 31 tarefas e os exemplos de treino sem corte).
- **Quatro adaptadores:** 1,5B Instruct, 7B Instruct, 7B base e 14B Instruct. **Sem dev e sem seleção:** a configuração é única e fixada (como no plano dos modelos pequenos); só os adaptadores finais são treinados. Treino com *checkpoint*, `os.sync` e retomada.
- **Estimativa** (a partir de 15, 38 e 74 min, mais longos pelo contexto maior; o 1,5B é treinado primeiro e o tempo medido ajusta a estimativa): 1,5B ≈ 25 min, 7B Instruct ≈ 1 h, 7B base ≈ 1 h, 14B ≈ 2 a 2,5 h: **≈ 5 h**.
- **Avaliação (inferência, 31 tarefas, 8 execuções):** cada adaptador novo, com contexto à direita de 8.000, em dois cenários: **(a) exata** (A4, observação até 1.000; referência: mesmos adaptadores antigos = **84**) e **(b) recuperador V1@4** (k = 3, documentos de 350; referência: antigos = **75**).

## 3. Fase B: recuperador com os *imports* do arquivo na consulta

- **Mudança única:** a consulta passa a ser **bloco de *imports* do topo do arquivo (até 600 caracteres) + 800 à esquerda + 400 à direita** (antes só os 800 e 400). Os *imports* revelam apelidos como `F.` e `nn.`, que apontam o módulo. Não se testam consultas mais longas (custo de 3 vezes o treino; fora do plano).
- **Treino:** receita V1@4 (Qwen3-Embedding-0,6B + LoRA, 4 épocas, mesmos pares, com os *imports* acrescentados à consulta de cada par e ao **banco sintético**, que já tem o código gerado), **uma execução no dev e uma na avaliação**; reprodução no dev exigida (como na regra anterior). Estimativa ≈ 2,5 h por conjunto: **≈ 5 h**.
- **Avaliação:** *recall*@1/3/5/10 e MRR no dev e nas 31; jusante com os 4 adaptadores **antigos** com contexto à direita de 8.000 (referência 75) e, se a Fase A mostrar ganho, com os **novos** (referência: o resultado do cenário (b) da Fase A).

## 4. Regras (fixadas antes)

- **Fase A, "melhora":** soma do cenário (b) ≥ **78** (75 + 3, o ruído de ≈ 3 tarefas) **e** mais ganhas que perdidas contra 75; cenário (a): soma ≥ **87** (84 + 3). Soma de 76 a 77 (ou 85 a 86): "dentro do ruído". Reporta-se por adaptador.
- **Fase B, "melhor":** *recall*@3 nas 31 ≥ 0,548 + 0,10 = **0,648** **e** no dev ≥ 0,488 + 0,05 = **0,538** (reprodução); jusante: soma ≥ 78 (cenário (b) com adaptadores antigos) e mais ganhas que perdidas.
- Qualquer resultado, inclusive nulo, é reportado. Nenhuma variante depois de ver as 31 tarefas.

## 5. Orçamento e execução

≈ **11 h de GPU em sequência** (A ≈ 5 h + avaliações ≈ 40 min; B ≈ 5 h + jusante ≈ 40 min), via `modellease`, uma etapa por vez, com `nvidia-smi`/`docker ps` antes de cada etapa (se o Qwen3.8 estiver residente, **parar e pedir autorização** para `qwen38-down`), *heartbeat* de 5 min com porcentagem, *checkpoint* a cada 5 passos, sem repetição automática após falha de recurso. Ordem: A (1,5B, 7B Instruct, 7B base, 14B) → avaliações da A → B. Cabe antes do congelamento do texto (10/11) se começar hoje.

## 6. Ameaças à validade

31 tarefas usadas em catorze planos; uma execução e uma semente por candidato; ruído de ≈ 3 tarefas; os 258 exemplos de treino têm contexto à esquerda e à direita de distribuição diferente da dos 31 (a maioria é mais curta); com contexto de até ≈ 12 mil *tokens* o 14B pode precisar de menor lote ou mais memória (ajuste feito por acumulação, sem mudar a receita); a Fase B depende do fato de a consulta com *imports* caber em 512 *tokens* (os *imports* são cortados a 600 caracteres e a consulta passa a ≈ 550 *tokens*; o limite do recuperador sobe para 768).

## 7. Registro de desvios

(vazio)
- **04/11/2026, resultados (fila, tarefa `contexto-longo`; relatório `docs/relatorios/contexto-longo.md`; log `lng.log`; maior *prompt* de treino 11.445 *tokens*):**
  **Fase A (adaptadores retreinados; 31 tarefas):** cenário (a) exata: 1,5B **18**, 7B Instruct **21**, 7B base **24**, 14B **23**, soma **86** (antigos 84; regra de melhora ≥ 87; ganhas/perdidas 4/2, p = 0,69). Cenário (b) recuperador V1@4: **15, 18, 19, 19**, soma **71** (antigos 75; regra ≥ 78 e mais ganhas que perdidas; ganhas/perdidas **2/6**, p = 0,29). **Leitura pela regra: nenhuma melhora**; no cenário real o retreino ficou 4 abaixo do adaptador antigo com a mesma janela na inferência.
  **Fase B (recuperador com os *imports* na consulta):** *recall*@3 **0,442 no dev** e **0,581 nas 31** (V1@4: 0,488 e 0,548), MRR 0,423 e 0,550. **Regra "melhor" (≥ 0,648 nas 31 e ≥ 0,538 no dev): não atende; o ganho nas 31 (+1 tarefa) não se reproduz no dev (−2 tarefas).** **Jusante com os adaptadores antigos (direita 8.000):** 13, 15, 16, 18, soma **62** (referência 75; **0 ganhas e 13 perdidas**, p < 0,001): nenhuma melhora e piora clara.
  **Verificação antes de concluir (a queda a jusante com *recall* maior era suspeita):** os identificadores batem (31 de 31) e a API-alvo está no topo 3 em 18 tarefas (novo) contra 17 (antigo); apenas 4 dos 31 topos 3 são idênticos. **Hipótese (não testada):** o recuperador antigo trazia vizinhos relacionados (ex.: `prepare`, `quantize_per_tensor`), enquanto o novo traz documentos sem relação (`torch.save`, `skip_init`); com os adaptadores treinados em um documento exato, distratores sem relação atrapalham mais que vizinhos. Não foi encontrado erro de dados.
  **Conclusão:** treinar com contexto longo **não** supera usar o contexto longo só na inferência (75, plano da janela completa), e *imports* na consulta não melhoram o recuperador de forma reprodutível. **A melhor configuração local continua sendo a do plano da janela completa.** Ressalvas: 31 tarefas usadas em dezessete planos; uma semente; ruído de ≈ 3 tarefas.
