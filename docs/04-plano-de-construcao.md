# 4. Plano de construção

Cada passo tem um critério de pronto verificável. Não avance sem ele.

A ordem é deliberada: os cinco primeiros passos produzem um resultado defensável **mesmo que o resultado seja negativo**, e nenhum deles depende de vLLM, ARM ou treino.

## Etapa A — o passo zero de versão

### A1. Esqueleto, `Backend` e `TransformersBackend` — CONCLUÍDO em 23/09/2026
**Pronto quando:** um script envia "olá" a um modelo pequeno e imprime texto, tokens de entrada, tokens de saída e milissegundos.

Entregue em `save/backends/`. A interface recebe uma **conversa**, não texto solto, porque o papel `sistema` é onde a fixação de versão é declarada. `Resposta` carrega ainda `modelo` e `truncada`. Aceitação em `spikes/02_via_backend.py`.

Não generalize antes da hora. Uma operação, quatro campos de retorno.

### A2. Telemetria JSONL — CONCLUÍDO em 23/09/2026
**Pronto quando:** a chamada de A1 grava uma linha em `dados/saida/` com todos os campos do esquema de `03-convencoes.md`.

Entregue em `save/telemetria/`. Não importa torch: escrever telemetria não exige GPU. Três invariantes garantidas por teste — reprovação sem `motivo_falha` é erro, arquivo de saída nunca é sobrescrito, e cada linha é descarregada em disco na hora. Aceitação em `spikes/03_gera_e_registra.py`.

Escreva e feche a cada linha. Perder um arquivo de saída por buffer não descarregado depois de horas de execução é um erro caro e evitável.

### A3. Dez tarefas de versão, à mão
**Tamanho:** nenhuma linha de código
**Pronto quando:** existem 10 tarefas com enunciado, versão-alvo explícita e um teste que distingue passar de falhar.

Escreva-as manualmente antes de integrar o LibEvolutionEval. Dez tarefas conhecidas de cor valem mais, no começo, que mil desconhecidas: elas revelam problemas do verificador que um conjunto grande esconde.

### A4. Verificador por execução
**Tamanho:** ~150 linhas
**Pronto quando:** roda as 10 tarefas com o gabarito correto e obtém 10 de 10; e com um gabarito propositalmente errado obtém 0 de 10.

O segundo teste importa tanto quanto o primeiro. Verificador que nunca reprova não é verificador.

Isolamento por subprocesso, ambiente virtual próprio por versão-alvo, tempo-limite obrigatório. Modelo de linguagem gera código arbitrário: trate a saída como não confiável.

### A5. Os três braços
**Tamanho:** ~200 linhas
**Pronto quando:** sai um JSONL com 30 linhas — 10 tarefas × 3 braços — e é possível contar acertos por braço com um comando de terminal.

B2 (fronteira **com** documentação da versão no contexto) é obrigatório. Sem ele o experimento não responde à pergunta.

### A6. Laço de retrabalho
**Tamanho:** ~50 linhas
**Pronto quando:** uma tarefa que falha na primeira tentativa é reapresentada com a mensagem de erro, até um teto configurável, e cada tentativa gera sua própria linha.

É o que produz a defesa contra arXiv:2607.13080.

### A7. LibEvolutionEval
**Pronto quando:** o conjunto real substitui as 10 tarefas manuais sem alterar braços, verificador ou telemetria.

Se exigir mudança fora de `tarefas/`, a abstração de A3 estava errada — conserte-a antes de seguir.

### A8. Notebook de análise
**Pronto quando:** lê o JSONL e produz compatibilidade por braço, custo por tarefa concluída e distribuição de tentativas.

---

> ## Ponto de decisão
>
> Ao fim de A8 existe resposta para a pergunta eliminatória. **Pare e avalie** contra o critério de `01-o-que-estamos-respondendo.md` antes de escrever qualquer linha da Etapa B.
>
> Este é o ponto que a primeira fase da pesquisa não teve.

---

## Etapa B — especialização e domínio

### B1. Pipeline de ajuste LoRA
Adaptador em bf16 sobre base de 3B a 8B. **Não QLoRA** — a justificativa está em `05-decisoes-e-riscos.md`.
**Pronto quando:** um adaptador é treinado, salvo, e seu manifesto é gerado automaticamente com todos os campos obrigatórios.

### B2. Braço `E` com adaptador
**Pronto quando:** o braço local passa a carregar o adaptador e o passo zero roda de novo, comparável linha a linha com a execução anterior.

### B3. Passo zero de domínio
A matriz de acurácia domínio × modelo descrita no caderno do projeto. Reaproveita todo o harness; muda o conjunto de tarefas e os braços.
**Pronto quando:** existe a matriz, e dela saem os valores de acurácia que a política de residência consome.

## Etapa C — o sistema

Só começa depois de A e B. Em ordem: servidor com um modelo e telemetria ponta a ponta; pool com carga e descarga e tempo de troca medido; varredura da razão de memória; política de residência; camada de triagem; protocolo entre agentes; interface de terminal.

Aqui entram vLLM, A2A e Textual. Nenhum deles antes.

## O que **não** construir na Etapa A

vLLM · A2A · interface de terminal · roteador · política de residência · conversador · registro de modelos com servidor.

Nenhum ajuda a responder se o trabalho existe.
