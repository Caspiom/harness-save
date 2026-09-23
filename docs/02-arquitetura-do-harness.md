# 2. Arquitetura do harness

## Quatro peças, e só

Tudo o que não está nesta tabela é distração até a etapa 4 do plano de construção.

| Peça | Responsabilidade | Não é responsabilidade dela |
|---|---|---|
| **Backend** | Receber um prompt e devolver texto, contagem de tokens e tempo | Decidir qual modelo usar; gerenciar memória; manter estado |
| **Tarefa** | Enunciado, versão-alvo e como verificar o resultado | Saber qual modelo vai atendê-la |
| **Verificador** | Executar e devolver certo ou errado | Julgar qualidade subjetiva, estilo ou elegância |
| **Telemetria** | Gravar uma linha por tentativa | Analisar, agregar ou plotar |

A análise é feita depois, em notebook, lendo o JSONL. O harness não calcula médias.

## A única decisão de arquitetura que importa hoje

O `Backend` é uma interface com **uma** operação:

```
gerar(prompt: str, max_tokens: int) -> Resposta
```

onde `Resposta` carrega `texto`, `tokens_entrada`, `tokens_saida` e `ms`.

Implementações previstas:

| Implementação | Quando entra | Para quê |
|---|---|---|
| `TransformersBackend` | **Agora** | Passo zero. Um modelo por vez, sem concorrência |
| `ApiBackend` | Agora | Braços B1 e B2, modelo de fronteira |
| `LlamaCppBackend` | Contingência | Se o vLLM não compilar em aarch64 |
| `VLLMBackend` | Etapa 3 | Quando `sleep()`/`wake_up()` forem necessários |

### Por que `transformers` e não vLLM desde o começo

O vLLM é a escolha definitiva do projeto e está justificado no documento de stack do TCC: `sleep()` e `wake_up()` são os primitivos que a contribuição principal instrumenta, e nenhum outro runtime os expõe.

Mas o passo zero **não precisa deles**. Ele roda um modelo por vez, sequencialmente, sem residência e sem concorrência.

E há risco concreto: o DGX Spark é GB10 / `sm_121a`, arquitetura recente o bastante para que imagens pré-construídas do vLLM em geral não existam ou fiquem atrasadas, com relato de falha de modelos NVFP4 em ARM64 registrado como issue no repositório do projeto. Começar por aí pode consumir duas semanas antes de se saber se o trabalho existe.

**A interface `Backend` é o seguro contra esse risco.** Trocar de runtime não deve tocar em tarefa, verificador nem telemetria.

## Como as peças se encaixam

```
experimento
   |
   +-- carrega N tarefas (enunciado + versão-alvo + teste)
   |
   +-- para cada tarefa, para cada braço (B1, B2, E):
   |      |
   |      +-- monta o prompt          (o braço decide o que vai no contexto)
   |      +-- Backend.gerar(...)      (o braço decide qual backend)
   |      +-- Verificador.verificar() (executa o teste contra a versão-alvo)
   |      +-- Telemetria.registrar()  (uma linha, sempre, inclusive em falha)
   |      |
   |      +-- se falhou e tentativa < teto: realimenta o erro e repete
   |
   +-- fim. A análise é outro programa.
```

O laço de repetição é o que produz a medida de **retrabalho**. Sem ele não há defesa contra o resultado adverso de arXiv:2607.13080.

## Princípios

**Uma linha de telemetria por tentativa, sempre.** Inclusive quando o modelo falha, estoura o tempo ou devolve lixo. Ausência de linha é dado perdido; linha com `ok: false` é dado.

**Verificação por execução, nunca por juiz LLM.** Um juiz baseado em modelo de linguagem reintroduz a incerteza que o experimento existe para eliminar, e inviabiliza a defesa metodológica.

**O harness não sabe o que é um especialista.** Ele conhece braços. Se um braço usa LoRA, RAG, prompt ou uma API externa é detalhe de configuração do braço, não do harness. É isso que permite reaproveitá-lo no experimento de domínio sem reescrita.

**Nada de estado global.** Cada execução recebe configuração explícita e escreve num arquivo novo, nomeado por data e identificador do experimento. Reproduzir é reexecutar com o mesmo arquivo de configuração.

**Determinismo onde for possível.** Semente fixa, temperatura registrada, versões de biblioteca travadas. Se um resultado não puder ser reproduzido, ele não entra no texto do TCC.
