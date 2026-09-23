# 6. Ambiente

> **Este documento descreve máquinas individuais de desenvolvimento, não um ambiente único.**
> A equipe tem mais de um desenvolvedor e não há exigência de hardware ou sistema
> operacional idêntico. O que precisa ser igual está em *Requisitos do projeto*;
> o resto é anotação de quem configurou o quê, para ninguém repetir depuração já feita.

## Requisitos do projeto

Vale para todo mundo, em qualquer máquina.

| | |
|---|---|
| Python | 3.11 ou superior |
| Gerenciador | `uv` — o `uv.lock` é versionado e fixa todas as versões |
| Aceleração | GPU NVIDIA recomendada. **Não obrigatória** para a Etapa A |
| VRAM | Ver a tabela de portes abaixo |

Reproduzir o ambiente é `uv sync --extra dev`. Se o resultado divergir entre duas
máquinas, o `uv.lock` é a fonte da verdade e a divergência é bug.

**Sem GPU também dá para contribuir.** A Etapa A roda em CPU — mais lento, cerca de
8 tok/s contra 24 tok/s num modelo de 0,5B, mas funcional. Escrever tarefas (A3),
verificador (A4) e telemetria (A2) não exige GPU nenhuma.

### O que cabe por VRAM

| Porte | Precisão | VRAM aproximada |
|---|---|---|
| 0,5B | bf16 | ~1 GB |
| 1,5B | bf16 | ~3 GB |
| 3B | bf16 | ~6 GB |
| 3B | 4 bits | ~2 GB |
| 7B | 4 bits | ~4,5 GB |

> Quantizar para **inferência local** é decisão de máquina, não do trabalho. A decisão
> registrada em `05-decisoes-e-riscos.md` de usar LoRA em bf16 e não QLoRA vale para o
> **treino**, que acontece no DGX Spark. Não há conflito: cada desenvolvedor usa a
> precisão que couber na máquina dele para rodar a Etapa A.

## Onde o passo zero roda

**Em qualquer laptop com GPU modesta. Não precisa do DGX Spark.**

A pergunta eliminatória é sobre *fixação de versão*, não sobre porte de modelo. Um modelo
de 0,5B a 3B responde a ela. Consequência estratégica: **o risco de ARM e `sm_121a` sai do
caminho crítico** e só volta na Etapa C, quando forem necessários vários modelos residentes
e os primitivos `sleep()`/`wake_up()` do vLLM.

O Spark continua necessário para treinar os adaptadores (Etapa B) e para o experimento de
residência (Etapa C).

## Máquinas da equipe

Cada pessoa anota a sua ao configurar. Serve para saber quem consegue rodar o quê e para
não repetir depuração de ambiente.

### Lucas — laptop, NixOS

| | |
|---|---|
| Arquitetura | x86_64 |
| GPU | RTX 3060 Laptop, **5,7 GB de VRAM utilizáveis**, capacidade 8.6 |
| RAM | 14 GB |
| Driver | NVIDIA 595.71.05 |
| Sistema | NixOS — **exige os dois ajustes da seção seguinte** |
| Medição | `Qwen2.5-0.5B-Instruct` bf16: 0,94 GB de VRAM, 2.327 ms de carga, 23,7 tok/s |

Teto prático: 1,5B em bf16 ou 3B em 4 bits.

### *(demais desenvolvedores: preencham ao configurar)*

| | |
|---|---|
| Arquitetura | |
| GPU / VRAM | |
| Sistema | |
| Medição do spike | |

### DGX Spark — Etapas B e C

GB10, ARM aarch64, `sm_121a`, 128 GB de memória unificada. Ainda não configurado.
Os riscos conhecidos estão em `05-decisoes-e-riscos.md`.

## Ajustes por sistema operacional

### Ubuntu, Fedora, Debian, WSL

Nada. `uv sync --extra dev` e pronto. Basta ter driver NVIDIA instalado.

### NixOS — dois ajustes obrigatórios

Só se aplica a quem usa NixOS. O `torch` do PyPI não funciona sem eles. Ambos já estão
no `.envrc` do repositório, que é inofensivo nos outros sistemas porque os caminhos
simplesmente não existem lá.

**1. O driver não é encontrado.** `torch.cuda.is_available()` devolve `False` e tudo roda
na CPU, três vezes mais lento. O driver vive em `/run/opengl-driver/lib`, fora do caminho
padrão do linker.

```
export LD_LIBRARY_PATH="/run/opengl-driver/lib:${LD_LIBRARY_PATH:-}"
```

**2. O Triton procura `/sbin/ldconfig`.** Com o ajuste anterior, a geração falha com
`FileNotFoundError: [Errno 2] No such file or directory: '/sbin/ldconfig'`. O Triton
descobre a `libcuda` executando `ldconfig -p`, binário que não existe no NixOS.

```
export TRITON_LIBCUDA_PATH="/run/opengl-driver/lib"
```

> Nenhum dos dois é problema do projeto. São atritos entre pacotes pré-compilados do PyPI
> e a estrutura de diretórios do NixOS.

### macOS

Não testado. O `torch` usa Metal via MPS; a Etapa A provavelmente roda, com ajustes no
`device` e no `dtype` do `Backend`. Quem testar, anote aqui.

## Preparação

```
uv sync --extra dev
direnv allow          # só quem usa direnv; aplica o .envrc automaticamente
python spikes/01_gera_texto.py
```

O spike deve concluir a geração. Em máquina com GPU, `cuda disponível` deve sair `True`
— se sair `False` e você estiver no NixOS, é o ajuste 1. Se falhar em `ldconfig`, é o 2.

Sem GPU, o spike roda em CPU e imprime `cuda disponível: False`. Isso é esperado e não
é erro.

## Risco a observar

Um modelo de 0,5B a 1,5B pode ser fraco demais para produzir código executável nas tarefas
reais. Se **todos** os braços falharem em quase tudo, o experimento não distingue nada e o
resultado é inconclusivo, não negativo.

Mitigação: começar com as dez tarefas manuais do passo A3 e conferir se o braço local
acerta ao menos algumas. Se não acertar nenhuma, subir o porte antes de investir no
conjunto completo — e, se nenhuma máquina da equipe aguentar o porte necessário, a Etapa A
migra para o Spark.

## Versões instaladas

`torch` 2.14.0+cu130 · `transformers` 5.17.0 · `accelerate` · Python 3.11

Fixadas no `uv.lock`, que é versionado.
