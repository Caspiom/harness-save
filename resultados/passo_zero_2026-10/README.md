# Telemetria do estudo de viabilidade (passo zero) — outubro de 2026

Arquivos JSONL brutos (uma linha por tentativa; esquema em `docs/03-convencoes.md`), arquivados aqui para
cumprir a regra do projeto de que nenhum número do texto exista sem telemetria versionada. As 31 tarefas
são do LibEvolutionEval (PyTorch 2.0.0, recorte `torch_hard_introduced_or_deprecated`).

| Arquivo | O que é | Válido para resultados? |
|---|---|---|
| `2026-10-21_..._01` a `_03` | Rodadas 1 a 3 (B1/B2 via API `claude-sonnet-5`; E0/E com Qwen2.5-0.5B). Calibração do instrumento: prompt de execução (R1), prompt de completação (R2), + margem de raciocínio (R3). **Sem o campo `texto_gerado`.** | Não: contêm artefatos de medição (relatados no texto) |
| `2026-10-21_..._04`, `2026-10-22_..._01`, `2026-10-22_..._02` | Rodadas 4, 5 e 6 (configuração final: prompt de completação, margem de raciocínio, verificador corrigido, `texto_gerado`). B1/B2 via API; E0/E com Qwen2.5-0.5B. | **Sim** (B1 e B2) |
| `2026-10-27_..._01` | E0 e E com `Qwen/Qwen2.5-Coder-7B-Instruct` (sem adaptador), decodificação determinística (temperatura 0). | **Sim** |
| `2026-10-29_..._01` | **E com adaptador LoRA** (`torch-lora-v1`), sem documentação. | **Sim** |
| `2026-10-29_..._02` | **E0 com adaptador LoRA** (`torch-lora-v1`), com documentação. | **Sim** |
| `2026-10-29_..._03` | **E com adaptador LoRA de 1 época** (`torch-lora-v1-1ep`), sensibilidade a épocas. | **Sim** (9/31; 3 épocas: 11/31) |
| `2026-10-29_..._04` | **E0 com adaptador LoRA de 1 época**, com documentação. | **Sim** (15/31; 3 épocas: 18/31) |
| `validacao_epocas.json` | Validação interna (v1.10.0 retida; treino em 219): perda de validação 0,610 (sem adaptador) → 0,297/0,303/0,311 nas épocas 1/2/3; acerto exato 7/43 nas três. Não usa as 31 tarefas. | — |
| `adaptador_torch-lora-v1-1ep_manifesto.json` | Manifesto do LoRA de 1 época (262 exemplos, demais hiperparâmetros idênticos). | — |
| `classificacao_falhas_locais.json` | Classificação por tarefa dos braços locais (resolvida / API certa, argumento diferente / API diferente), gerada por `scripts/classificar_falhas_locais.py` (usa o alvo do benchmark, que não é arquivado aqui). | — |
| `2026-10-29_..._05` e `_06` | Repetição de E0 e E com o adaptador de 3 épocas durante a medição de energia (mesmos resultados: 18 e 11 tarefas; confirma o determinismo). | **Sim** |
| `energia_gpu.json` | Potência da GPU a 1 Hz (60 s de repouso + janelas de E0 e E), gerada por `scripts/mede_energia.py`. Só GPU; sem medidor de tomada. | — |
| `2026-10-29_..._07` e `_08` | E e E0 com o adaptador **r=4** (alpha 8), sensibilidade ao posto (pré-registrada): 11 e 17 tarefas. | **Sim** |
| `2026-10-29_..._09` e `_10` | E e E0 com o adaptador **r=64** (alpha 128): 11 e 17 tarefas. | **Sim** |
| `adaptador_torch-lora-v1-r4_manifesto.json`, `..-r64_manifesto.json` | Manifestos dos adaptadores de posto 4 e 64 (mesmos dados e demais hiperparâmetros do principal). | — |
| `adaptador_torch-lora-v1_manifesto.json` | Manifesto do treino: modelo-base, hash dos dados (262 exemplos), hiperparâmetros, commit, curva de perda. Os pesos (~160 MB) não são versionados. | — |

## Condições
- **B1/B2** (`claude-sonnet-5`, 21 e 22/10/2026): a API rejeita `temperature`, `top_p` e `seed`; a telemetria registra `temperatura = null`. Os resultados variam entre execuções (por isso, 3 rodadas válidas). O nome do modelo é só o apelido (sem versão datada). O limite de saída é 512 tokens mais uma margem de 4096 para o raciocínio.
- **Modelos locais** (DGX Spark/GB10, bf16): temperatura 0 e semente 0 (determinístico); limite de 512 tokens.
- **Adaptador**: LoRA r=16, alpha=32, 3 épocas, lr 2e-4, hiperparâmetros fixados antes de qualquer avaliação; treinado em 262 exemplos das versões 1.1.0–1.10.0 do mesmo recorte (zero vazamento e zero sobreposição de API com a avaliação, v2.0.0).
- Código: `harness-save`, branch `homolog`. As rodadas 4–6 rodaram em `1437122`; as locais, a partir de `aa493e5` (rodadas locais 7B base em árvore equivalente ao commit anterior à especialização); o manifesto do LoRA de 1 época registra `fa11777`; o estado final desta pasta corresponde a `e8b9799` e posteriores.
- Custo da API por rodada: ~US$ 1,1 (premissa US$ 2 e US$ 10 por milhão de tokens de entrada e saída).
