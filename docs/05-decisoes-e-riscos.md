# 5. Decisões e riscos

Resumo autocontido do que foi decidido no planejamento do TCC, com a justificativa e a fonte de cada escolha. O documento completo está no repositório do texto acadêmico, em `Projeto/Stack técnica.md`.

## Decisões fechadas

| Frente | Decisão | Contra o que ganhou |
|---|---|---|
| Linguagem | **Python em tudo** | Go ou Rust no runtime |
| Treino | **LoRA em bf16**, base de 3B a 8B | Ajuste completo; QLoRA |
| Inferência | **vLLM**, com llama.cpp como contingência | Ollama; llama.cpp como principal |
| Roteamento | **Classificador leve**, com regras e LLM medidos como piso e teto | Regras apenas; LLM roteando |
| Versionamento | **Manifesto JSON com hashes** | MLflow; Hugging Face Hub privado |
| Interface | **Textual** | Rich puro; Bubble Tea; ratatui |

### Python em tudo

A primeira fase da pesquisa mediu que, mantidos constantes motor de inferência, modelo e hardware, **a latência variou menos de 0,6% entre C, Java, Python e Rust** — dentro do desvio entre repetições. Usar outra linguagem no runtime contradiria o resultado que o próprio trabalho publica.

Reforço técnico: o orquestrador é limitado por entrada e saída. A linguagem do lado que aguarda a GPU não move o custo.

### LoRA em bf16, não QLoRA

QLoRA existe para escassez de memória: Dettmers et al. ajustam um modelo de 65 bilhões de parâmetros em um único GPU de 48 GB (arXiv:2305.14314). O hardware deste trabalho tem **128 GB unificados** e o problema oposto — a folga é tanta que precisa ser limitada de propósito por cgroups, senão o experimento de residência se torna nulo.

Aplicar QLoRA aqui adicionaria ruído de quantização ao treino e um fator de confusão ao experimento, para resolver uma restrição inexistente. Volta a fazer sentido apenas acima de ~14B, o que contraria a tese de modelos pequenos.

**Fontes:** Hu et al., *LoRA*, ICLR 2022; Dettmers et al., arXiv:2305.14314.

### vLLM, mas não agora

`sleep()` e `wake_up()` são os primitivos que a contribuição principal instrumenta, e nenhum outro runtime os expõe. Mas o passo zero não precisa deles. Ver `02-arquitetura-do-harness.md`.

**Fontes:** Kwon et al., *PagedAttention*, SOSP 2023; vLLM, *vLLM on the DGX Spark*, 01/06/2026.

### Não competir no eixo do roteamento

Três resultados sustentam a decisão de declarar que o algoritmo de roteamento **não** é a contribuição:

- **LLMRouterBench** (arXiv:2601.07206) avaliou dez roteadores; vários métodos recentes, inclusive comerciais, não superam baselines simples de forma confiável.
- **Teto de co-falha** (arXiv:2606.27288) argumenta que nenhuma estratégia de roteamento ultrapassa acurácia `1 − β`; um roteador aprendido sobre quinze modelos capturou cerca de 9% do ganho do oráculo, com intervalo de confiança cruzando zero. *Preprint de autor único, sem revisão por pares.*
- **T2MO** (arXiv:2608.08528) mostra que otimizar custo esperado de conclusão domina minimizar custo por token.

Consequência prática: reportar a **fração do ganho do oráculo capturada**, e não o ganho absoluto.

---

## Riscos

### 1. O achado adverso — o mais sério

**Peng, Lin e Lee**, *Inference Economics of Enterprise Coding Agents: A Case Study of Cloud vs. On-Premise LLMs*, arXiv:2607.13080. Em produção, dois períodos de 28 dias:

- cache de prompt com 99,3% de acerto derrubou o custo efetivo da API para **US$ 0,57 por milhão de tokens**, **abaixo** dos US$ 2,83 do local amortizado;
- o local exigiu muito mais correção: *Fix Commit Ratio* de **74,9% contra 45,9%**;
- a economia de 40,1% em custo total de propriedade depende de GPU compartilhada;
- roteamento híbrido troca taxa de defeito por economia de infraestrutura, em vez de superar a linha de base via API.

**Resposta adotada:** atacar pelo eixo da versão, não pelo custo por token. O estudo compara modelo local **genérico** contra API; o SAVE propõe modelo local **fixado em versão**, atacando exatamente a variável em que o local perdeu.

**Consequência para este repositório:** o campo `tentativa` na telemetria e o laço de retrabalho (passo A6) não são opcionais. Sem eles, a defesa não tem dado.

### 2. Plataforma — ARM64 e `sm_121a`

O DGX Spark é GB10, arquitetura recente o bastante para que imagens pré-construídas do vLLM em geral não existam ou fiquem atrasadas. Há relato de falha de modelos NVFP4 em ARM64 registrado como issue no repositório do vLLM.

> A issue foi localizada por índice de busca e **não foi aberta diretamente**. Confirmar antes de citar no texto acadêmico.

**Mitigação:** a interface `Backend`. O passo zero roda em `transformers`. **Gatilho declarado:** se a compilação do vLLM em aarch64 não estiver funcional em duas semanas de tentativa, migrar para llama.cpp e implementar residência sobre carga e descarga de processos.

### 3. Originalidade da métrica

T2MO (arXiv:2608.08528) já propõe custo esperado de conclusão como objetivo de otimização — a mesma métrica principal declarada no projeto. **A métrica precisa ser creditada**, e o diferencial deslocado para residência e fixação por versão.

### 4. Residência pode ser um não-problema no regime LoRA

S-LoRA (Sheng et al., arXiv:2311.03285) serve **milhares de adaptadores concorrentes em um único GPU**, com até quatro vezes a vazão do PEFT e do vLLM. Se os especialistas forem adaptadores sobre uma base comum, o custo de residência é quase nulo e a política de residência perde objeto.

A arquitetura já prevê isso — o regime principal é o de **modelos distintos**, não o de base mais adaptador. Mas o texto acadêmico precisa dizer isso explicitamente, antes que a banca descubra sozinha.

### 5. Deriva de escopo

Orçamento declarado: 2.000 a 4.000 linhas de Python. Interface de terminal, protocolo entre agentes e registro de modelos com servidor são os três candidatos mais prováveis a consumir esse orçamento sem responder a nenhuma pergunta de pesquisa.

**Mitigação:** a ordem da Etapa A, e o ponto de decisão ao fim dela.

### 6. Resultado inconclusivo por porte insuficiente

Se o modelo usado no braço local for fraco demais para produzir código executável, **todos**
os braços falham em quase tudo e o experimento não distingue nada. O resultado não é
negativo — é inconclusivo, e inconclusivo não sustenta decisão nenhuma.

É um risco de validade do experimento, não de ambiente: a máquina de quem escreve o harness
não tem relação com o porte do modelo avaliado, conforme `06-ambiente.md`.

**Mitigação:** rodar primeiro as dez tarefas manuais do passo A3 e conferir que o braço
local acerta ao menos algumas. Se acertar zero, subir o porte antes de investir no conjunto
completo. A varredura de porte é barata comparada a descobrir isso depois da execução
principal.


---

## Referências citadas aqui

Todas conferidas na fonte primária, salvo indicação em contrário. O mapa completo de conferência está no repositório do texto acadêmico, em `Projeto/10 Mapa de conferência das referências.md`.

| Identificador | Trabalho |
|---|---|
| ICLR 2022 | Hu et al. *LoRA: Low-Rank Adaptation of Large Language Models* |
| arXiv:2305.14314 | Dettmers, Pagnoni, Holtzman e Zettlemoyer. *QLoRA* |
| arXiv:2311.03285 | Sheng et al. *S-LoRA: Serving Thousands of Concurrent LoRA Adapters* |
| SOSP 2023 | Kwon et al. *Efficient Memory Management for LLM Serving with PagedAttention* |
| NAACL 2025 | Kuhar et al. *LibEvolutionEval* |
| arXiv:2601.07206 | Hao Li et al. *LLMRouterBench* |
| arXiv:2606.27288 | Josef Chen. *A Co-Failure Ceiling on Routing, Voting, and Mixture-of-Agents* |
| arXiv:2607.13080 | Peng, Lin e Lee. *Inference Economics of Enterprise Coding Agents* |
| arXiv:2608.08528 | Manoharan et al. *Task-to-Model Optimization for Enterprise LLM Coding Assistants* |
