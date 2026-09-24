# 6. Ambiente de desenvolvimento

> **Este é o ambiente para construir o harness, não para treinar modelos nem para
> rodar o experimento final.** A equipe tem mais de um desenvolvedor e não há exigência
> de hardware ou sistema idêntico. O que precisa ser igual está em *Requisitos*; o resto
> é anotação de quem configurou o quê, para ninguém repetir depuração já feita.

## O que se faz aqui, e o que não se faz

| | |
|---|---|
| **Aqui** | Escrever e testar o harness: `Backend`, tarefas, verificador, telemetria, braços, análise |
| | Rodar a suíte de testes |
| | Exercitar o caminho completo com um modelo mínimo, só para provar que a tubulação funciona |
| **Não aqui** | Treinar adaptadores LoRA — acontece no DGX Spark, Etapa B |
| | Rodar o experimento final — acontece onde os modelos avaliados estiverem |
| | Experimento de residência com vários modelos carregados — Etapa C, no Spark |

Consequência prática: **capacidade de GPU quase não importa nesta máquina.** O que importa
é conseguir exercitar o código ponta a ponta. Por isso a interface `Backend` descrita em
`02-arquitetura-do-harness.md` é a peça central — ela é o que permite desenvolver aqui com
um modelo de brinquedo e executar de verdade em outro lugar, sem tocar em tarefa,
verificador ou telemetria.

## Requisitos

Vale para todo mundo, em qualquer máquina.

| | |
|---|---|
| Python | 3.11 ou superior |
| Gerenciador | `uv` — o `uv.lock` é versionado e fixa todas as versões |
| GPU | **Opcional.** Sem ela o modelo de fumaça roda em CPU, mais devagar |

Reproduzir o ambiente é `uv sync --extra dev`. Se o resultado divergir entre duas máquinas,
o `uv.lock` é a fonte da verdade e a divergência é bug.

**Dá para contribuir sem GPU.** Telemetria (A2), tarefas (A3), verificador (A4) e o
notebook de análise (A8) não tocam em modelo nenhum. Só o `TransformersBackend` e os braços
precisam gerar texto, e para desenvolvê-los um modelo de 0,5B em CPU basta.

### Modelo de fumaça

Para exercitar o código, não para avaliar nada. O padrão é `Qwen2.5-0.5B-Instruct`:
pequeno, baixa rápido, cabe em qualquer lugar, roda até sem GPU.

**Não confunda com o modelo do experimento.** A escolha de porte, precisão e base dos
especialistas é decisão da Etapa B e não tem relação com o que cabe na máquina de quem
está escrevendo o harness.

## Máquinas da equipe

Cada pessoa anota a sua ao configurar.

### Lucas — laptop, NixOS

| | |
|---|---|
| Arquitetura | x86_64 |
| GPU | RTX 3060 Laptop, 5,7 GB de VRAM, capacidade 8.6 |
| RAM | 14 GB |
| Sistema | NixOS — **exige os dois ajustes abaixo** |
| Modelo de fumaça | `Qwen2.5-0.5B-Instruct` bf16: 0,94 GB, 2.327 ms de carga, 23,7 tok/s |

### Yuri — laptop ASUS, Windows nativo

| | |
|---|---|
| Arquitetura | x86_64 |
| GPU / VRAM | RTX 4050 Laptop, 6 GB de VRAM, capacidade 8.9, driver 610.88 (CUDA 13.3) — **não usada**: torch do PyPI no Windows é só CPU |
| RAM | <preencher> |
| Sistema | Windows, sem WSL |
| Modelo de fumaça | `Qwen2.5-0.5B-Instruct` fp32 em CPU: 988 MB, 21,7 tok/s |

### Windows nativo — três observações

- `uv sync` instala `torch 2.14.0+cpu`. Para usar a GPU seria preciso apontar o
  `pyproject.toml` para o índice cu130 do PyTorch, o que altera o `uv.lock`. Não é
  necessário na Etapa A.
- Definir `PYTHONUTF8=1` e sempre abrir arquivos com `encoding="utf-8"`. Sem isso o
  Python grava em cp1252 e quebra acentos na telemetria.
- O aviso de symlinks do Hugging Face é inofensivo; some ativando o Modo de
  Desenvolvedor do Windows.

### *(demais desenvolvedores: preencham ao configurar)*

| | |
|---|---|
| Arquitetura | |
| GPU / VRAM | |
| Sistema | |
| Modelo de fumaça | |

## Ajustes por sistema operacional

### Ubuntu, Fedora, Debian, WSL

Nada. `uv sync --extra dev` e pronto.

### NixOS — dois ajustes obrigatórios

Só para quem usa NixOS. O `torch` do PyPI não funciona sem eles. Ambos já estão no `.envrc`
do repositório, inofensivo nos outros sistemas porque os caminhos não existem lá.

**1. O driver não é encontrado.** `torch.cuda.is_available()` devolve `False` e tudo roda
na CPU. O driver vive em `/run/opengl-driver/lib`, fora do caminho padrão do linker.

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

Não testado. O `torch` usa Metal via MPS; provavelmente roda com ajuste no `device` e no
`dtype` do `Backend`. Quem testar, anote aqui.

## Preparação

```
uv sync --extra dev
direnv allow          # só quem usa direnv
python spikes/01_gera_texto.py
```

O spike deve concluir a geração. Em máquina sem GPU ele imprime `cuda disponível: False`
e roda em CPU — isso é esperado e não é erro. No NixOS, se imprimir `False` com GPU
presente é o ajuste 1; se falhar em `ldconfig`, é o 2.

## Versões instaladas

`torch` 2.14.0+cu130 · `transformers` 5.17.0 · `accelerate` · Python 3.11

Fixadas no `uv.lock`, que é versionado.
