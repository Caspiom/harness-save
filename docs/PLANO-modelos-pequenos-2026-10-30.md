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

(vazio na data do registro)
