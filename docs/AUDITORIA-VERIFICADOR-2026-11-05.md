# Auditoria do verificador e da leitura das respostas — 05/11/2026

Pergunta do usuário: usar uma árvore sintática (AST) cimenta os resultados? Pode haver leitura errada dos tokens de resposta? Avaliar todas as execuções.

Script: `scripts/auditoria_verificador.py`. Saídas: `resultados/auditoria_2026-11/auditoria_por_execucao.csv` e `auditoria_resumo.json` (211 grupos por braço/adaptador/conjunto; 199 com texto gerado).

## Veredito curto

1. **O verificador não é frouxo e é reprodutível.** Reverificando todas as respostas gravadas: 0 discordâncias em 199 grupos. Só 15 de 3.267 acertos (0,5%) vieram de uma subexpressão fora da primeira instrução gerada.
2. **Não há erro material de leitura de tokens.** A extração do código (primeiro bloco cercado, senão o texto todo) perde o alvo em 0 de 8.069 respostas. Em modelos base sem EOS no FIM, a resposta é truncada em 128 tokens; isso só pode subestimar (limite inferior), nunca inflar.
3. **O AST cimenta comparações dentro do mesmo protocolo, não os níveis absolutos.** Ele mede *reprodução exata da chamada-alvo* (mesmo nome, argumentos e ordem), não correção funcional. Cerca de 15% das falhas (960 de 3.334 falhas de 1ª tentativa, ≈29%, recontagem de 09/11) usam a API certa com argumentos diferentes e talvez funcionassem. Nada foi executado.
4. **Há ressalvas reais**, listadas abaixo. Elas mudam como se lê a tabela principal, não as conclusões qualitativas.

## Ressalvas reais

### R1. Tarefas copiáveis do contexto
6 das 31 tarefas finais (8 das 43 de desenvolvimento) têm o alvo literalmente presente no contexto (esquerdo+direito). Acertar essas exige pouco. Sem elas:

| Execução (31 tarefas) | Total | Sem as 6 copiáveis |
|---|---|---|
| B1 (3 rodadas, qualquer tentativa) | 22 / 24 / 23 | 18 / 19 / 18 |
| B2 (3 rodadas, qualquer tentativa) | 25 / 25 / 25 | 20 / 21 / 20 |
| 7B base+LoRA, FIM, tentativa única | 22 | 16 |
| 14B+LoRA, FIM, tentativa única | 22 | 16 |
| Qwen3.5-9B, 1ª tentativa | 24 | 18 |
| Qwen3.8-27B, 1ª tentativa | 22 | 16 |

A ordem relativa se mantém: o modelo de fronteira (B2) fica ~2–4 tarefas acima dos locais, e todos perdem a mesma quantidade de tarefas “fáceis”.

### R2. Incompatibilidade de protocolo: B1/B2 usam até 3 tentativas
B1/B2 recebem feedback “Isso falhou: correspondencia_falhou” e tentam de novo (média ≈1,5–2,1 tentativas). Os locais FIM são tentativa única. Comparação justa é a 1ª tentativa:

| Rodada | B1 qualquer → 1ª | B2 qualquer → 1ª |
|---|---|---|
| passo zero 04 | 22 → 22 | 25 → 22 |
| passo zero 22-01 | 24 → 22 | 25 → 21 |
| passo zero 22-02 | 23 → 21 | 25 → 22 |

Na 1ª tentativa, B2 fica em 21–22, ou seja, **empata com os locais com documentação exata (22–24)**. A vantagem “B2 25 vs local 22” é em boa parte efeito das retentativas. Isso é uma ressalva que deve constar no texto: a comparação principal deve citar a 1ª tentativa.

### R3. Critério de reprodução exata
Falhas de 1ª tentativa com a API correta e argumentos diferentes (960 de 3.334 nos 199 grupos com texto, ≈29%; recontagem de 09/11, que substitui o valor anterior de 742 casos, não reproduzível) contam como erro. O `f1_api` (superposição de API) mostra o outro lado: B1/B2 ≈0,79–0,82 na 1ª tentativa; E 0,57; E0 0,68. O ranking entre braços é o mesmo nas duas métricas.

### R4. Desenvolvimento vs final
Escolhas foram feitas no conjunto de 43 tarefas e confirmadas uma vez nas 31. Isso foi pré-registrado, mas as 31 são poucas: o ruído entre sementes chegou a 4 tarefas, o que é maior que várias diferenças discutidas (±2–3). Diferenças menores que ~4 tarefas não devem ser lidas como efeito.

### R5. Sem execução
O verificador é estático. Não detecta código equivalente com forma diferente (falso negativo) nem prova funcionamento do que acerta (embora, como a forma é idêntica ao alvo real, falso positivo funcional seja improvável).

## Retratação
Numa verificação intermediária, anunciei que o 14B sem adaptador cairia de 21 para 17 com um critério “head”. **Era erro meu**: o critério usava a ordem de `_fontes_candidatas` de forma incorreta. Com o critério corrigido, no máximo 1 tarefa muda. O alarme está retirado; nenhum resultado publicado muda.

Também corrigi um erro de agrupamento (misturava os braços B1/B2/E0/E por tarefa e inventava “9 tentativas”); a tabela acima usa agrupamento por braço/adaptador/conjunto.

## Efeito sobre as conclusões do TCC
- Conclusões qualitativas mantidas: ajuste fino ajuda os pequenos (E0 14→18; 7B+LoRA ≈ 22), recuperação própria > BM25, local com documentação exata ≈ fronteira na 1ª tentativa, extensões negativas permanecem negativas.
- Reformular com cautela: “B2 25 vs local 22” → informar também 1ª tentativa (21–22) e sem copiáveis (20 vs 16).
- Sugestão de acréscimo (sem reescrita): parágrafo de limitações no capítulo de resultados com R1–R3 e a tabela de sensibilidade acima.

## Adendo: revisão manual das falhas de "mesma API" (05/11)

Os 15 casos de 1ª tentativa com mesma API e argumentos diferentes (B2, 7B+LoRA, 14B+LoRA, Qwen3.5-9B) foram todos revistos (`resultados/auditoria_2026-11/amostra_falhas_mesma_api.md`). Resultado: 4 equivalentes (alias `torch.quantization`, `nopython=False` omitido por ser o padrão, `F.softmax`), 2 incertos e 9 erros reais. O critério exato é mais rigoroso que o ideal, mas não favorece o B2: com critério mais leve, os locais ganhariam até 2 tarefas e o B2 uma. Ressalvas: 15 casos, avaliador único (o assistente), sem execução; precisa de conferência humana.

### Adendo 2: mesma revisão no desenvolvimento (43 tarefas, v1.10.0)

52 casos (7B base+LoRA, 14B+LoRA, Qwen3.8-27B, 7B original+LoRA), todos revistos (`resultados/auditoria_2026-11/amostra_falhas_mesma_api_dev.md`): 14 equivalentes (27%), 3 incertos, 35 erros reais (67%), proporção igual à das 31 tarefas. Contagem com critério mais leve (só equivalentes): 7B base 23→26, 14B 28→32, 27B 22→27, 7B original 23→25. O desenvolvimento não tem braço de fronteira, então não testa se o rigor favorece B2; entre os locais o ganho é parecido (+2 a +5), maior no 27B. A maioria dos equivalentes é **diferença puramente sintática** que o verificador rejeita: lista em vez de tupla (5), `torch.nn.utils` em vez de `nn.utils` (3), ordem de argumentos nomeados (1), argumento omitido ou explicitado por ser o padrão (4). Uma normalização desses quatro casos é um teste de sensibilidade barato (ainda não feito). Ressalvas: avaliador único, sem execução.

### Adendo 3: teste de sensibilidade com verificador normalizado

`scripts/sensibilidade_normalizada.py` (o verificador oficial não foi alterado) refaz a contagem da 1ª tentativa em todos os 199 grupos com texto, com duas normalizações: **N1**, só diferenças sintáticas (ordem de argumentos nomeados, lista contra tupla, alias `torch.nn.X`=`nn.X`, `torch.nn.functional`=`F`, `torch.quantization`=`torch.ao.quantization`); **N2** (exploratório, derivado da revisão manual, com risco de sobreajuste), N1 mais remoção de argumentos nomeados iguais ao padrão (`nopython=False`, `full=False`, `end_factor=1.`, `verbose=False`). Verificação de sanidade: N0 (oficial) reproduz o log em todos os grupos, e N0 ≤ N1 ≤ N2 em todos.

Nas 31 tarefas, 1ª tentativa (N0 → N1 → N2): B2 22→22→23, 21→22→22, 22→23→23; B1 22→22→22, 22→22→22, 21→22→22; 7B base+LoRA 22→22→23; 14B+LoRA 22→22→22; Qwen3.8-27B 22→22→22; Qwen3.5-9B 24→24→24. A variação é de 0 a 1 tarefa, tanto nos braços de fronteira quanto nos locais: **a normalização não muda nenhuma conclusão nas 31 tarefas**, e B2 não é prejudicado em relação aos locais.

No desenvolvimento (43 tarefas) o efeito é maior: 27B 22→26→26, 14B+LoRA 28→31→32, 7B original+LoRA 23→24→25, 7B base+LoRA 23→24→24. Os rankings entre estes não mudam, mas o nível absoluto sobe até 4 tarefas, o que confirma que o critério exato subestima os níveis. O critério oficial permanece o do protocolo pré-registrado; N1 e N2 são apenas sensibilidade.
