# 6. Ambiente

Verificado em 23/09/2026 pelo spike `spikes/01_gera_texto.py`.

## Onde o passo zero roda

**No laptop, não no DGX Spark.**

A pergunta eliminatória é sobre *fixação de versão*, não sobre porte de modelo. Um modelo de 0,5B a 3B responde a ela. Consequência estratégica: **todo o risco de ARM / `sm_121a` sai do caminho crítico** e só volta na Etapa C, quando forem necessários vários modelos residentes e os primitivos `sleep()`/`wake_up()` do vLLM.

## Máquina de desenvolvimento

| | |
|---|---|
| Arquitetura | x86_64 |
| GPU | NVIDIA GeForce RTX 3060 Laptop, **5,7 GB de VRAM utilizáveis** |
| Capacidade de computação | 8.6 |
| RAM | 14 GB |
| Driver | 595.71.05 |
| Sistema | NixOS |

### Medição de referência

`Qwen2.5-0.5B-Instruct`, bf16, geração gulosa:

| | |
|---|---|
| VRAM ocupada | 0,94 GB |
| Carga do modelo | 2.327 ms |
| Vazão | 23,7 tok/s (inclui aquecimento de kernel na primeira geração) |

### O que cabe em 5,7 GB

| Porte | Precisão | VRAM aproximada | Veredito |
|---|---|---|---|
| 0,5B | bf16 | ~1 GB | Folgado |
| 1,5B | bf16 | ~3 GB | Confortável |
| 3B | bf16 | ~6 GB | **Não cabe** com cache de atenção |
| 3B | 4 bits | ~2 GB | Cabe |
| 7B | 4 bits | ~4,5 GB | Apertado, mas cabe |

> Atenção: quantizar para **inferência no laptop** é diferente de quantizar para **treino**. A decisão registrada em `05-decisoes-e-riscos.md` de usar LoRA em bf16 e não QLoRA vale para o treino, que acontece no Spark com 128 GB. Não há conflito.

### Risco a observar

Um modelo de 0,5B a 1,5B pode ser fraco demais para produzir código executável nas tarefas reais. Se **todos** os braços falharem em quase tudo, o experimento não distingue nada e o resultado é inconclusivo, não negativo.

Mitigação: começar com as dez tarefas manuais do passo A3 e conferir se o braço local acerta ao menos algumas. Se não acertar nenhuma, subir o porte — 3B em 4 bits — antes de investir no conjunto completo.

## NixOS: dois ajustes obrigatórios

O `torch` instalado via pip não funciona nesta máquina sem eles. Ambos estão no `.envrc`.

### 1. O driver não é encontrado

`torch.cuda.is_available()` devolve `False` e o modelo roda na CPU a 8,2 tok/s, três vezes mais lento.

Causa: no NixOS o driver vive em `/run/opengl-driver/lib`, fora do caminho padrão do linker, e `LD_LIBRARY_PATH` vem vazio.

```
export LD_LIBRARY_PATH="/run/opengl-driver/lib:${LD_LIBRARY_PATH:-}"
```

### 2. O Triton procura `/sbin/ldconfig`

Com o ajuste anterior, a geração passa a falhar com:

```
FileNotFoundError: [Errno 2] No such file or directory: '/sbin/ldconfig'
```

Causa: o Triton descobre a `libcuda` executando `ldconfig -p`, binário que não existe no NixOS. A variável abaixo faz ele pular a descoberta.

```
export TRITON_LIBCUDA_PATH="/run/opengl-driver/lib"
```

> Nenhum dos dois é problema do projeto; são atritos entre pacotes pré-compilados do PyPI e a estrutura de diretórios do NixOS. Quem estiver em Ubuntu ou Fedora não precisa deles — e o `.envrc` é inofensivo nesses sistemas, porque os caminhos simplesmente não existem.

## Preparação

```
uv sync --extra dev
direnv allow          # aplica o .envrc automaticamente ao entrar na pasta
```

Sem `direnv`, exporte as duas variáveis manualmente antes de cada sessão.

Verificação:

```
python spikes/01_gera_texto.py
```

Deve imprimir `cuda disponível: True` e concluir a geração. Se imprimir `False`, o ajuste 1 não está ativo. Se falhar em `ldconfig`, é o ajuste 2.

## Versões instaladas

`torch` 2.14.0+cu130 · `transformers` 5.17.0 · `accelerate` · Python 3.11

O `uv.lock` é versionado e fixa tudo. Reproduzir o ambiente é `uv sync`.
