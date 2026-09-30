# harness-save

Bancada de avaliação do **SAVE — Sistema de Agentes Versionados Especialistas**, trabalho de conclusão de curso em Engenharia de Software (UCSAL, 2026).

Este repositório contém o código. O texto acadêmico vive em outro lugar e **não** deve ser versionado aqui.

## Por que este repositório existe

O SAVE propõe que agentes pequenos, auto-hospedados e **fixados em versões específicas** de bibliotecas podem atender parte da carga de assistência a código mais barato que um modelo de fronteira, sem perder qualidade.

Antes de construir esse sistema, é preciso saber se a premissa se sustenta. Este repositório começa pelo experimento que decide isso — o **passo zero**, descrito em [`docs/01-o-que-estamos-respondendo.md`](docs/01-o-que-estamos-respondendo.md).

> Se o passo zero falhar, o eixo do trabalho muda e a maior parte deste código nunca é escrita. Essa é a intenção. O erro que se quer evitar é o da primeira fase da pesquisa, em que o esforço foi gasto antes de verificar se a variável estudada tinha efeito.

## Estado atual

| | |
|---|---|
| Etapa | **A — A1 a A8 concluídos na branch `homolog`** (ainda não mesclados em `main`) |
| Feito | Ambiente reproduzível (`uv`); interface `Backend`; telemetria JSONL; verificador por execução (execução e correspondência estrutural); os três braços (B1/B2/E); laço de retrabalho; carregador real do LibEvolutionEval (31 tarefas); módulo de análise (compatibilidade por braço, custo por tarefa concluída, distribuição de tentativas). 85+ testes |
| Biblioteca-alvo | **PyTorch 1.x → 2.14.0** — revisada em 28/09/2026 (substitui pandas 1.x → 2.x, que substituiu Pydantic v1 → v2) |
| Próximo passo | **Ponto de decisão** (`docs/04`) — avaliar E vs. B2 contra o critério eliminatório de `docs/01` antes de qualquer linha da Etapa B |

## Preparação

```
uv sync --extra dev
direnv allow
python spikes/01_gera_texto.py
```

O spike deve concluir a geração. Em Ubuntu, Fedora ou WSL não há nada a ajustar.
No NixOS são necessárias duas variáveis de ambiente, já no `.envrc` e explicadas em
[`docs/06-ambiente.md`](docs/06-ambiente.md).

Esta é a bancada de **desenvolvimento do harness**. Treino de adaptadores e execução do
experimento acontecem em outro lugar, então capacidade de GPU quase não importa aqui —
sem GPU o modelo de fumaça roda em CPU. Cada desenvolvedor anota a própria máquina em
[`docs/06-ambiente.md`](docs/06-ambiente.md).

## Documentação

Ler nesta ordem:

1. [`docs/01-o-que-estamos-respondendo.md`](docs/01-o-que-estamos-respondendo.md) — a pergunta, os braços de comparação e o critério de sucesso
2. [`docs/02-arquitetura-do-harness.md`](docs/02-arquitetura-do-harness.md) — as quatro peças e a única abstração que importa
3. [`docs/03-convencoes.md`](docs/03-convencoes.md) — estrutura de pastas, esquema da telemetria e do manifesto
4. [`docs/04-plano-de-construcao.md`](docs/04-plano-de-construcao.md) — o que construir, em que ordem, e quando cada passo está pronto
5. [`docs/05-decisoes-e-riscos.md`](docs/05-decisoes-e-riscos.md) — a stack escolhida, por quê, e o que pode dar errado
6. [`docs/06-ambiente.md`](docs/06-ambiente.md) — o ambiente de desenvolvimento do harness: o que se faz nele, o que não se faz, e ajustes por sistema operacional

## Regras de convívio com o TCC

- O texto do TCC cita este código por **commit hash**, nunca por "disponível no GitHub". Antes da entrega, criar a tag `tcc-entrega-v1` e registrar o hash no texto.
- Pesos de modelo, conjuntos de tarefas baixados e saídas de execução **não entram no repositório**. Só entram os manifestos, que são pequenos e são a prova material da hipótese de fixação por versão.
- Nenhum resultado vai para o texto do TCC sem estar reproduzível a partir de um JSONL versionado aqui.
