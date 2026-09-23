"""Spike descartável: esta máquina carrega um modelo e gera texto?

Não é código de produção e não deve ser importado por nada. Existe só para
responder, antes de qualquer abstração, às perguntas que decidem o passo A1:

  1. torch enxerga a GPU?
  2. Um modelo pequeno cabe nos 6 GB de VRAM?
  3. Quanto tempo leva uma geração curta?
  4. Quantos tokens entram e saem?

Uso:
    python spikes/01_gera_texto.py [modelo]
"""

import sys
import time

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

MODELO_PADRAO = "Qwen/Qwen2.5-0.5B-Instruct"
PROMPT = "Escreva uma função Python que soma dois números. Responda apenas com o código."
MAX_NOVOS_TOKENS = 128


def gb(n_bytes: int) -> float:
    return n_bytes / 1024**3


def main() -> int:
    modelo_id = sys.argv[1] if len(sys.argv) > 1 else MODELO_PADRAO

    print("== ambiente ==")
    print(f"  torch            : {torch.__version__}")
    print(f"  cuda disponível  : {torch.cuda.is_available()}")
    if torch.cuda.is_available():
        props = torch.cuda.get_device_properties(0)
        print(f"  gpu              : {props.name}")
        print(f"  vram total       : {gb(props.total_memory):.1f} GB")
    device = "cuda" if torch.cuda.is_available() else "cpu"
    dtype = torch.bfloat16 if device == "cuda" else torch.float32
    print(f"  device / dtype   : {device} / {dtype}")

    print(f"\n== carregando {modelo_id} ==")
    t0 = time.perf_counter()
    tokenizer = AutoTokenizer.from_pretrained(modelo_id)
    model = AutoModelForCausalLM.from_pretrained(modelo_id, dtype=dtype).to(device)
    model.eval()
    ms_carga = (time.perf_counter() - t0) * 1000
    print(f"  carregado em     : {ms_carga:.0f} ms")
    if device == "cuda":
        print(f"  vram ocupada     : {gb(torch.cuda.memory_allocated()):.2f} GB")

    mensagens = [{"role": "user", "content": PROMPT}]
    texto_entrada = tokenizer.apply_chat_template(
        mensagens, tokenize=False, add_generation_prompt=True
    )
    entradas = tokenizer(texto_entrada, return_tensors="pt").to(device)
    n_entrada = int(entradas["input_ids"].shape[-1])

    print("\n== gerando ==")
    t0 = time.perf_counter()
    with torch.inference_mode():
        saida = model.generate(
            **entradas,
            max_new_tokens=MAX_NOVOS_TOKENS,
            do_sample=False,
            pad_token_id=tokenizer.eos_token_id,
        )
    if device == "cuda":
        torch.cuda.synchronize()
    ms = (time.perf_counter() - t0) * 1000

    gerados = saida[0][n_entrada:]
    n_saida = int(gerados.shape[-1])
    resposta = tokenizer.decode(gerados, skip_special_tokens=True)

    print(f"  tokens entrada   : {n_entrada}")
    print(f"  tokens saída     : {n_saida}")
    print(f"  tempo            : {ms:.0f} ms")
    print(f"  vazão            : {n_saida / (ms / 1000):.1f} tok/s")
    if device == "cuda":
        print(f"  vram pico        : {gb(torch.cuda.max_memory_allocated()):.2f} GB")

    print("\n== resposta ==")
    print(resposta.strip())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
