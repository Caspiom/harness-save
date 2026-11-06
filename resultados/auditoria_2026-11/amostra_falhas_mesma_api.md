# Revisão manual das falhas de "mesma API, argumentos diferentes" (05/11/2026)

Escopo: 31 tarefas finais, 1ª tentativa, falhas com `f1_api` ≥ 0,5 em B2 (rodada 22-01), 7B base+LoRA, 14B+LoRA e Qwen3.5-9B (15 casos, todos revistos). Avaliador único (o assistente, sem execução de código); deve ser conferido por uma pessoa.

| # | Braço | Tarefa | Alvo | Gerado | Veredito | Motivo |
|---|---|---|---|---|---|---|
| 1 | B2 (1ª tent.) | libevo-torch-04 | `torch._dynamo.optimize(compiler, nopython=False)` | `torch._dynamo.optimize(compiler, nopython=True)` | errada | nopython=True muda o comportamento (o padrão é False) |
| 2 | B2 (1ª tent.) | libevo-torch-15 | `MixedPrecision( param_dtype=torch.float32, reduce_dtype=cast_dtype, # gradient communication buffer_dtype=cast_dtype, )` | `MixedPrecision( param_dtype=cast_dtype, reduce_dtype=cast_dtype, buffer_dtype=cast_dtype, )` | errada | param_dtype=cast_dtype em vez de float32 |
| 3 | B2 (1ª tent.) | libevo-torch-23 | `quantize_dynamic(model, qconfig_spec={torch.nn.Linear}, dtype=get_dtype_mapping_for_quantization(dtype))` | `quantize_dynamic(model, dtype=get_dtype_mapping_for_quantization()[dtype])` | errada | faltam qconfig_spec e a chamada do mapeamento difere |
| 4 | B2 (1ª tent.) | libevo-torch-27 | `torch.set_default_device(device)` | `if device == "cuda": torch.set_default_device("cuda")` | errada | fixa "cuda" dentro de if; não cobre outros dispositivos |
| 5 | B2 (1ª tent.) | libevo-torch-30 | `torch.mps.manual_seed(seed)` | `torch.cuda.manual_seed(seed) torch.cuda.manual_seed_all(seed) random.seed(seed) torch.backends.cudnn.deterministic = True torch.backends.cud` | errada | outra API (cuda em vez de mps) |
| 6 | B2 (1ª tent.) | libevo-torch-31 | `torch.ao.quantization.observer.HistogramObserver(dtype=dtype, qscheme=qscheme, reduce_range=reduce_range, quant_min=quant_min, quant_max=qua` | `torch.quantization.observer.HistogramObserver(dtype=dtype, qscheme=qscheme, reduce_range=reduce_range, quant_min=quant_min, quant_max=quant_` | equivalente | torch.quantization é alias de torch.ao.quantization; argumentos idênticos |
| 7 | 7B base+LoRA | libevo-torch-04 | `torch._dynamo.optimize(compiler, nopython=False)` | `torch._dynamo.optimize(compiler)` | equivalente | nopython=False é o padrão; omitir dá o mesmo |
| 8 | 7B base+LoRA | libevo-torch-07 | `torch.compile(backend='torchxla_trace_once')` | `torch.compile()` | errada | falta o backend torchxla_trace_once |
| 9 | 7B base+LoRA | libevo-torch-10 | `torch.softmax(up_mask, dim=2)` | `F.softmax(up_mask, dim=2)` | equivalente | F.softmax = torch.softmax; F já é usado no arquivo |
| 10 | 14B+LoRA | libevo-torch-04 | `torch._dynamo.optimize(compiler, nopython=False)` | `torch._dynamo.optimize(compiler, nopython=True)` | errada | nopython=True muda o comportamento |
| 11 | 14B+LoRA | libevo-torch-10 | `torch.softmax(up_mask, dim=2)` | `F.softmax(up_mask, dim=2)` | equivalente | F.softmax = torch.softmax; F já é usado no arquivo |
| 12 | 14B+LoRA | libevo-torch-15 | `MixedPrecision( param_dtype=torch.float32, reduce_dtype=cast_dtype, # gradient communication buffer_dtype=cast_dtype, )` | `MixedPrecision( param_dtype=cast_dtype, reduce_dtype=cast_dtype, buffer_dtype=cast_dtype, )` | errada | param_dtype=cast_dtype em vez de float32 |
| 13 | 14B+LoRA | libevo-torch-17 | `torch.backends.cuda.enable_mem_efficient_sdp(False)` | `torch.backends.cuda.enable_mem_efficient_sdp(True)` | errada | True em vez de False inverte o efeito |
| 14 | 14B+LoRA | libevo-torch-31 | `torch.ao.quantization.observer.HistogramObserver(dtype=dtype, qscheme=qscheme, reduce_range=reduce_range, quant_min=quant_min, quant_max=qua` | `torch.ao.quantization.observer.HistogramObserver(bins=2048, upsample_rate=128, dtype=dtype, qscheme=qscheme, reduce_range=reduce_range, quan` | incerta | bins e upsample_rate são o padrão, mas factory_kwargs pode não existir no escopo |
| 15 | Qwen3.5-9B | libevo-torch-09 | `torch.softmax(dots, dim=2)` | `torch.softmax(dots, dim=-1)` | incerta | dim=-1 equivale a dim=2 só se o tensor tiver 3 dimensões |

## Resumo

- Equivalentes: 4 de 15 (#6, #7, #9, #11). Incertas: 2 (#14, #15). Erradas de verdade: 9.
- Por braço (falhas de mesma API → equivalentes): B2 6 → 1; 7B base+LoRA 3 → 2; 14B+LoRA 5 → 1 (+1 incerta); Qwen3.5-9B 1 → 0 (+1 incerta).
- Contagem com critério mais leve (só equivalentes): B2 21→22; 7B base+LoRA 22→24; 14B+LoRA 22→23 (24 se a incerta valer); Qwen3.5-9B 24 (25 se a incerta valer).

## Leitura

1. A maioria das falhas de mesma API (9 de 15) é erro real, como inverter um sinalizador (True/False), trocar o dtype ou omitir o backend. O número de 15% (742 casos) é um teto de falsos negativos; só cerca de um quarto dos casos revistos (4/15) seria aceito.
2. O rigor do critério **não favorece o B2**: sob um critério mais leve os locais ganham mais (até +2) que o B2 (+1). A distância a B2 na 1ª tentativa diminui ou se inverte; a ordem qualitativa não piora para os locais.
3. Limites: 15 casos, um avaliador, sem execução, 1ª tentativa apenas (o B2 com 3 tentativas pode já ter corrigido alguns), diferença de 1 a 2 tarefas dentro do ruído.
