# Plano pré-registrado: ajuste fino de modelos pequenos da mesma família (30/10/2026)

**Status:** registrado ANTES de qualquer execução deste plano; o hash do commit é a prova de que as regras precedem os resultados.
Desvios entram na seção "Registro de desvios", em commits novos.

## 1. Pergunta e posição

**Pergunta.** Como o ajuste fino (LoRA, mesma receita do melhor adaptador de 7B) se comporta quando o modelo diminui? Um modelo de 0,5B, 1,5B ou 3B
ajustado chega perto do 7B ajustado (19 de 31) e do 27B sem treino (22 de 31)? Isto responde à ideia de modelos "minúsculos" especializados.

É uma **extensão exploratória posterior à decisão** do estudo de viabilidade (que permanece como aplicada: E perde para B2). Mesmo protocolo dos planos anteriores
(`PLANO-melhoria-qualidade-2026-10-29.md`, `PLANO-corpus-piloto-2026-10-30.md`): verificador de correspondência estrutural, execução determinística, dev na versão 1.10.0 (43 tarefas),
avaliação final nas 31 tarefas (v2.0.0).

## 2. Modelos e receita

- **Modelos (mesma família, para isolar o tamanho):** Qwen2.5-Coder-0.5B-Instruct (Apache-2.0), Qwen2.5-Coder-1.5B-Instruct (Apache-2.0) e Qwen2.5-Coder-3B-Instruct
  (licença de pesquisa da Qwen, não Apache-2.0; declarada no texto). Referências já medidas: 7B (C2 = 19 nas 31; T1 = 23 no dev), 27B sem treino (C3 = 22) e B2 (25).
- **Receita (idêntica à do 7B, sem ajuste):** formato FIM com documentação de 500 caracteres (variante A4), resposta terminada por `<|endoftext|>`, perda só na resposta, LoRA r=16, alpha 32, dropout 0,05,
  todas as projeções lineares, 3 épocas, lr 2e-4, acumulação 8, contexto à esquerda cortado em 12.000 caracteres, semente 0, bf16.
- **Dados:** os mesmos exemplos reais do 7B (215 com a 1.10.0 retida para o dev; 258 para a avaliação final, como em C2). **Fora do escopo:** ajuste fino completo (sem LoRA), outros formatos de prompt e o corpus piloto.

## 3. Desenho (a pergunta é a curva de escala; não há seleção entre candidatos)

Para cada tamanho S em {0,5B, 1,5B, 3B}, quatro execuções determinísticas, todas **pré-registradas** (nenhuma é escolhida pelo resultado):
1. **Base no dev:** modelo sem adaptador com A4, 43 tarefas.
2. **Adaptador de dev:** treinado nos 215 exemplos (1.10.0 retida), avaliado no dev com A4.
3. **Base nas 31 tarefas:** modelo sem adaptador com A4.
4. **Adaptador final:** treinado nos 258 exemplos, avaliado nas 31 tarefas com A4.

Total: 12 execuções, uma por configuração. O dev serve para relatar o efeito do ajuste e checar o descasamento dev/avaliação; nenhuma escolha de hiperparâmetros é feita nele.

## 4. Medidas e leituras (fixadas antes)

- **Métrica primária:** tarefas resolvidas (final, com A4 de tentativa única). Secundárias: truncamentos e F1 de API.
- **Efeito do ajuste em cada tamanho:** adaptador final contra o base de mesmo tamanho nas 31 (ganhas, perdidas, teste dos sinais, sem e com correção para as comparações).
- **"Competitivo":** modelo pequeno ajustado com **16 ou mais** tarefas nas 31 (a até 3 de C2 = 19). **"Dentro de ruído do 27B":** 19 ou mais.
- **Curva de escala:** reportam-se 0,5B, 1,5B, 3B, 7B (C2) e 27B (C3, outra família) juntos; o 27B não é da mesma família e entra apenas como referência.
- **Análise descritiva do conjunto (pré-registrada, não é seleção):** nas 31 tarefas, a união das tarefas resolvidas pelos adaptadores finais de 0,5B, 1,5B, 3B e 7B, comparada ao melhor isolado; mede a complementaridade
  (teto de um roteador perfeito entre modelos pequenos) e a sobreposição das falhas. Sem roteador construído.
- Qualquer resultado, inclusive nulo, é reportado. Não se executam variantes adicionais depois de ver as 31 tarefas.

## 5. Orçamento e ordem

Download de ≈ 10 GB; treino por modelo estimado a partir de ≈ 3 s por amostra no 7B (≈ 0,3 s no 0,5B, ≈ 0,7 s no 1,5B, ≈ 1,3 s no 3B): ≈ 40 a 50 min de treino no total (dois treinos por tamanho) e ≈ 15 min de avaliações.
Sequencial, um trabalho de GPU por vez, via `modellease`; `nvidia-smi` e `free` antes do lançamento (servidor do 27B está derrubado); sem repetição automática após falha de recurso;
treino com *checkpoint* e sincronização em disco.

## 6. Ameaças à validade (declaradas)

- **Uma semente e uma execução por configuração;** diferenças de uma a três tarefas estão no ruído (31 e 43 tarefas).
- **O formato FIM é nativo do Qwen2.5-Coder:** modelos Instruct pequenos podem não segui-lo bem sem ajuste, o que tende a exagerar o efeito do ajuste nos menores.
- **Mesma receita para todos os tamanhos:** r=16 e lr 2e-4 podem não ser ótimos para os menores; não se ajusta por tamanho.
- **Um domínio, 258 exemplos reais, versões antigas** (limitações herdadas).
- **Licença do 3B** (pesquisa): adequada ao trabalho acadêmico, não a uso comercial.

## 7. Entregas

Telemetria em `resultados/melhoria_2026-10/`; manifestos dos adaptadores; texto no Cap. 6a (extensões) e nas Conclusões; registro no `decisionlog`.

## 8. Registro de desvios

- **30/10/2026, resultado das 12 execuções pré-registradas (execuções 16 a 27 em `resultados/melhoria_2026-10/`):**
  **31 tarefas (base → ajustado):** 0,5B 5 → **14** (10 ganhas e 1 perdida, p = 0,012), 1,5B 9 → **19** (11 ganhas e 1 perdida, p = 0,006), 3B 15 → **17** (4 ganhas e 2 perdidas, p = 0,69).
  Com correção de Bonferroni para as três comparações dos tamanhos pequenos, 0,5B (p = 0,036) e 1,5B (p = 0,018) continuam significativos; o 7B, com a mesma receita (C1 11 → C2 19: 8 ganhas, 0 perdidas, p = 0,008), também.
  **Dev (43), base → ajustado:** 0,5B 2 → 13, 1,5B 9 → 19, 3B 11 → 22 (7B: T1 23). Nenhuma geração truncada nos adaptadores finais. Treino: 0,5B 6 min, 1,5B 12 min, 3B 20 min (dev, 215 exemplos).
  **Leituras pré-registradas:** "competitivo" (16 ou mais nas 31): **1,5B (19) e 3B (17) sim, 0,5B (14) não**; "dentro de ruído do 27B" (19 ou mais): **1,5B sim** (e o 7B ajustado, 19). Contra C2 (7B, 19): 0,5B 1 ganha e 6 perdidas (p = 0,13), 1,5B 2 e 2 (p = 1), 3B 2 e 4 (p = 0,69).
  Contra o 27B (22): 0,5B 2 e 10 (p = 0,039), 1,5B 2 e 5 (p = 0,45), 3B 1 e 6 (p = 0,13).
  **Análise de união (descritiva, sem roteador):** a união das tarefas resolvidas pelos quatro adaptadores finais (0,5B, 1,5B, 3B, 7B) é **22**, contra 19 do melhor isolado; qualquer par chega a 18 a 21 e o trio 1,5B + 3B + 7B a 22.
  Das 31 tarefas, 9 não são resolvidas por nenhum dos quatro, 12 são resolvidas pelos quatro, e as 10 restantes por um a três (complementaridade real, mas pequena). Com o 27B, a união vai a 24.
  **Ressalvas:** uma semente e uma execução por configuração; o 3B base (15) é mais forte que o 7B base com FIM (11), de modo que o efeito do ajuste não é monótono no tamanho; a união é um teto que supõe saber qual modelo acertará, o que um orquestrador real não sabe.
- **30/10/2026, esclarecimento da correção de Bonferroni (após revisão independente dos números):** no registro acima, a correção citada era para três comparações (tamanhos pequenos). No texto final
  adota-se a base mais conservadora de **quatro comparações** (um modelo por tamanho, incluindo o 7B): p corrigidos 0,048 (0,5B), 0,024 (1,5B) e 0,032 (7B); o 3B (p = 0,69) não é significativo. Nenhum resultado muda de classificação.

