# Plano pré-registrado: fechamento experimental (04/11/2026)

**Status:** registrado ANTES de qualquer execução deste plano; o hash do commit é a prova de que as regras precedem os resultados.
Desvios entram em "Registro de desvios", em commits novos. **Pedido do usuário (04/11):** tentar todos os caminhos experimentais listados no relatório final e **depois fechar os experimentos**; apenas o treinamento por reforço fica como trabalho futuro. A Etapa C (servidor de agentes, triagem, cinco especialistas) é construção, não experimento, e segue como trabalho futuro (escopo A acordado). **Regras permanentes:** modelos pequenos e locais; só acréscimos ao TCC; todas as tarefas na fila com proteções contra queda; nenhuma tarefa nova depois de **08/11/2026 22:00**.
**Calibração (plano da variação entre sementes):** a semente de treino faz o resultado variar **de 1 a 4 tarefas** nas 31; por isso, **toda comparação de adaptadores usa a média de várias sementes** e exige margem acima da variação.

## 1. Tarefa `sementes-2` (caminho 3): mais sementes nos resultados centrais

- **Adaptadores:** 1,5B e 7B base com as sementes **3 e 4** (total de cinco: 0 a 4) e 14B com as sementes **1 e 2** (total de três), mesma receita dos adaptadores finais; cenários A (exata, direita 1.500), B (exata, 8.000) e C (recuperador V1@4, 8.000), 31 tarefas.
- **Medidas:** por modelo e cenário, média, desvio-padrão, mínimo, máximo e amplitude; soma dos três modelos. Descritivo (sem regra de melhora); serve de **linha de base** das tarefas 2 a 4.
- Estimativa ≈ 6 h de GPU (14B ≈ 75 min por treino).

## 2. Tarefa `distratores` (caminho 4): adaptador robusto a documentos recuperados imperfeitos

- **Ideia:** o recuperador de 0,55 de *recall* entrega o documento certo em ≈ 55% das tarefas e distratores nas demais; os adaptadores foram treinados com um único documento exato. Treinar com listas de três documentos que **simulam a recuperação** (documento exato presente com probabilidade 0,55, em posição aleatória; os demais são os vizinhos do BM25, sem o exato) pode ensinar a ignorar distratores. Não usa o recuperador treinado (que já viu os exemplos).
- **Desenho:** 1,5B e 7B base, **sementes 0 e 1**, receita idêntica (FIM, 3 épocas, LoRA r = 16, 258 exemplos, direita 1.500) exceto o *prompt* de treino: três documentos de 350 caracteres como na inferência (`prompt_fim_com_documentos`). Avaliação nos cenários A e C (31 tarefas).
- **Regra:** "**melhora no cenário real**" se, **nos dois modelos**, a média das duas sementes no cenário C for **≥ a média das sementes da linha de base (tarefa 1) + 3** e o cenário A não piorar mais que 2. Qualquer resultado é reportado.
- Estimativa ≈ 3,5 h.

## 3. Tarefa `recuperador-2` (caminho 5): segunda rodada do recuperador com negativos difíceis minerados

- **Ideia:** treinar o Qwen3-Embedding + LoRA com negativos difíceis **minerados por um codificador distinto**: para cada par de treino, os documentos mais bem ranqueados (posições 1 a 10) que não sejam o positivo, segundo o **Qwen3-Embedding sem treino** (P2 do plano do recuperador), três por exemplo, somados ao negativo do BM25 (como no V1@4). Não usa o recuperador treinado, para não vazar o dev (o recuperador final viu os exemplos reais da 1.10.0).
- **Desenho:** receita do V1@4 (4 épocas, lote 16, lr 1e-4, mesmos pares), **uma execução no dev** (sem a 1.10.0) **e uma nas 31 tarefas**; *recall*@1/3/5/10 e MRR; jusante com os 4 adaptadores existentes (direita 8.000, k = 3).
- **Regra:** "**melhor**" se *recall*@3 nas 31 **≥ 0,548 + 0,065 (≥ 0,613, +2 tarefas)** **e** no dev **≥ 0,488 + 0,047 (≥ 0,535)** (reprodução), e no jusante a soma dos 4 adaptadores **≥ 79 (75 + 4)** com mais ganhas que perdidas. Estimativa ≈ 8 h.

## 4. Tarefa `qwen35-fla` (caminho 6): ajuste fino do Qwen3.5-9B com os núcleos da atenção linear

- **Contexto:** o treino do 9B falhou por falta de memória com ≈ 104 s por passo sem os núcleos `fla` e `causal_conv1d`. **Autorização do usuário (04/11, "tentar todas")** para instalar o `flash-linear-attention` **em ambiente isolado** (`uv run --with`), sem tocar no ambiente principal; `causal-conv1d` exige compilação com `nvcc` (ausente) e **não** é instalado.
- **Desenho:** mesmo plano `PLANO-qwen35-9b-rag-e-ajuste-2026-11-04.md` (P2: adaptadores dev e final em chat A1; avaliação exata e recuperada), executado com o `fla`. **Guarda de tempo:** se o passo 5 do treino não for atingido em 10 min ou se a memória estourar, a etapa é encerrada e registrada como inviável (não se insiste). Regras do P2 inalteradas ("melhora confirmada": 31 >= 27 e dev >= 21).
- Estimativa ≈ 4 h se viável; 10 min se não.

## 5. Revisão independente (caminho 2)

Um agente revisor, independente, recalcula os números do cap. 6a acrescentados desde 30/10 contra os arquivos de resultado e aponta divergências (sem editar). Sem GPU.

## 6. Ordem, orçamento e proteções

Ordem na fila: `sementes-2` → `distratores` → `recuperador-2` → `qwen35-fla` (≈ 22 h de GPU). Cada tarefa: etapas retomáveis (*checkpoint*, arquivo por etapa), `modellease`, não inicia com o Qwen3.8 residente, relatório automático, *heartbeat* de 5 min. Ao terminar tudo: relatório final do fechamento e **congelamento dos experimentos**.

## 7. Ameaças à validade

Variação de semente de até 4 tarefas (por isso as médias e as margens); 31 tarefas usadas em muitos planos; no `distratores` a simulação da recuperação difere da real; no `recuperador-2` o minerador é um codificador sem treino (negativos podem ser falsos negativos); o `fla` pode não funcionar na GB10.

## 8. Registro de desvios

(vazio)
- **04/11/2026, caminho 2 concluído (revisão independente do cap. 6a; agente revisor sem acesso de escrita):** **nenhum número errado**; os valores do recuperador próprio, categorizador, janela de contexto, contexto longo, modelos recentes, *skills* e sementes foram recalculados dos arquivos brutos (teste dos sinais bicaudal exato) e conferem; a contagem "dezenove planos (o protocolo e dezoito extensões)" bate. **Cinco ajustes de coerência de redação**, já aplicados sem alterar nenhum número (commit `7e942c9` do repositório do texto): (1) a frase "os três melhores resultados locais ... a três tarefas de B2" ganhou o escopo (família Qwen2.5-Coder e 27B) e a remissão às medições de referência do 9B; (2) "diferenças de uma a três tarefas estão no ruído" passou a "uma a quatro" (variação medida entre sementes); (3) a mediana de 2.211 caracteres é do contexto à direita das 31 tarefas, não só das 19 afetadas, e o maior *prompt* de 9.700 *tokens* é o máximo das três configurações; (4) "62, sem nenhuma ganha e com 13 perdidas" ganhou a referência (os 75 do mesmo cenário com os adaptadores antigos); (5) a conclusão "71 contra 75 não distinguíveis" ganhou a ressalva de extrapolação (a variação foi medida em dois adaptadores, não na soma dos quatro). **Não verificados pelo revisor:** detalhes de protocolo que só existem nos planos e trechos do capítulo anteriores a 30/10.
- **04/11/2026, tarefas enfileiradas** (todas com plano acima, relatório automático e proteções contra queda): `sementes-2` (em execução), `distratores`, `recuperador-2`, `qwen35-fla`. Implementações: `scripts/sementes.py` (modelo 14B incluído), formato de treino `fimsim` e `documentos_simulados` (distratores), `scripts/recuperador_negativos_executar.py` (negativos minerados pelo Qwen3-Embedding sem treino; `neg_minerados` no treino contrastivo; jusante por `scripts/imp_jusante.py` parametrizado), `tarefas/qwen35_fla.sh` (`uv run --with flash-linear-attention`, guarda: passo 5 em 15 min, senão encerra e registra inviável). Verificado antes de enfileirar: o `flash-linear-attention` 0.6.0 instala em ambiente isolado, mantém o PyTorch principal (2.14) e o `transformers` 5.17 o reconhece; o funcionamento do Triton na GB10 só se confirma na GPU.
- **05/11/2026, tarefa `sementes-2` (parte do 1,5B e do 7B base; relatório `docs/relatorios/sementes-2.md`; sementes 3 e 4 concluídas em 04/11, 12 avaliações):** com **cinco sementes (0 a 4)**, média (desvio-padrão; mín a máx) nas 31 tarefas: **1,5B** exata/direita 1.500 **17,2 (2,0; 15 a 19)**, exata/8.000 **18,4 (1,8; 16 a 20)**, recuperador/8.000 **14,6 (1,1; 13 a 16)**; **7B base** **22,4 (0,5; 22 a 23)**, **22,6 (1,1; 21 a 24)** e **19,2 (0,8; 18 a 20)**. **Amplitude máxima: 4** (1,5B nos dois cenários exatos); 7B base de 1 a 3.
  **Leitura:** (1) **a variação de até 4 tarefas se mantém com cinco sementes**; (2) **a janela de 8.000 caracteres não se distingue da de 1.500** (7B base: 22,6 contra 22,4, diferença de 0,2 tarefa; 1,5B: 18,4 contra 17,2, diferença de 1,2, abaixo de um desvio-padrão); (3) **a semente 0 está acima da média das cinco no cenário real** (1,5B 16 contra 14,6; 7B base 20 contra 19,2), de modo que os valores do cenário real usados nos planos anteriores (soma 75 com a semente 0) tendem a ser **otimistas**; (4) a média das sementes da **soma dos dois modelos no cenário real é 33,8**, contra 36 da semente 0. **Ressalva:** sementes do 14B (1 e 2) **não concluídas** (ver abaixo); a soma dos três modelos do relatório usa só a semente 0 do 14B.
- **05/11/2026, superaquecimento da DGX e reordenação da fila (incidente):** relato do usuário de que a DGX esquenta e desliga; **7 reinícios em 11 dias, 4 em 36 h**, todos **durante o treino do 14B** (04/11 20:04 e 20:48; 05/11 10:23), sem log térmico (corte pelo firmware). Foi implementada uma **guarda térmica** no executor (registro a cada 30 s em `fila/logs/termico.csv`; pausa da tarefa acima de um limite e retomada ao resfriar, sem contar tentativa; testada com temperatura simulada). **Achado:** a 14B leva a GPU a 96% e as zonas térmicas a **80 a 85 °C em ≈ 90 s** (GPU 70 a 75 °C, 65 W), caindo a 63 °C **15 s após parar**; com limites de 80/66 °C a guarda entrou em **ciclo pausa/recarga sem progresso** (o 14B leva ≈ 44 s por passo e salva *checkpoint* a cada 5), então foi relaxada para 90/72 °C. **Decisão:** a parte do 14B de `sementes-2` foi separada na tarefa `sementes-14b`, **por último** na fila; a tarefa `sementes-2` foi concluída com o 1,5B e o 7B base. Ordem atual: `distratores` → `recuperador-2` → `qwen35-fla` → `sementes-14b`. **Se os reinícios continuarem**, o 14B será trabalho futuro.

### Desvio de 06/11/2026: limite de memória no treino do recuperador-2 (rn-treino)

Após a reinicialização da DGX, a etapa `rn-treino` (recuperador com negativos minerados, lote 16, 80 documentos por passo) usou 117 GB de memória de GPU e foi morta por falta de memória (rc=137) duas vezes, com reinício automático em laço. A pedido do usuário, o treino foi interrompido, limitado e relançado: `RECUP_CKPT=1` ativa *gradient checkpointing* (`save/recuperador/densa.py`, só quando a variável está ligada; mesma perda e mesmos gradientes, hiperparâmetros inalterados). Uso medido depois: cerca de 9,5 GB. A mudança é de execução, não de método; os números da etapa ficam comparáveis.

### Fechamento de 08/11/2026

Fila concluída (`sementes-2`, `distratores`, `recuperador-2`, `sementes-14b` prontas; `qwen35-lora` e `qwen35-fla` inviáveis). Resultados e leitura em `docs/RELATORIO-FINAL-fechamento-2026-11.md`. **Experimentos congelados.** Sementes do 14B: A 22, 22, 22; B 23, 23, 23; C 20, 20, 18 (estável). `recuperador-2`: recall@3 0,558 (dev) e 0,548 (31), jusante 65 contra 71; regra não atendida. `distratores`: sem melhora.
