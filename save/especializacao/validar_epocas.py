"""Validação interna do número de épocas do LoRA (sem tocar nas tarefas de avaliação).

Retém a versão 1.10.0 (a mais próxima da avaliação, 2.0.0) como validação e treina nos
demais exemplos de ``dados.py`` com os mesmos hiperparâmetros de ``treinar.HIPERPARAMETROS``
(cronograma de 3 épocas). Ao fim de cada época mede, na validação, a perda sobre a resposta
e o acerto exato por geração gulosa. Registra também a sobreposição de APIs entre treino e
validação. Critério fixado antes de rodar: a época de menor perda de validação orienta o
número de épocas; nada aqui é ajustado olhando as 31 tarefas de avaliação.

Uso: HF_HOME=... uv run python -m save.especializacao.validar_epocas <modelo_id> <saida.json>
"""

from __future__ import annotations

import json
import math
import random
import sys
import time
from pathlib import Path

import torch
from peft import LoraConfig, get_peft_model
from transformers import AutoModelForCausalLM, AutoTokenizer

from save.especializacao.dados import carregar_exemplos_treino
from save.especializacao.treinar import HIPERPARAMETROS as hp
from save.especializacao.treinar import _tokenizar

VERSAO_VALIDACAO = "1.10.0"


def _perda_validacao(modelo, dados) -> float:
    modelo.eval()
    soma, n = 0.0, 0
    with torch.no_grad():
        for d in dados:
            ids = torch.tensor([d["input_ids"]], device="cuda")
            lab = torch.tensor([d["labels"]], device="cuda")
            soma += modelo(input_ids=ids, labels=lab).loss.item()
            n += 1
    modelo.train()
    return soma / n


def _acerto_exato(modelo, tok, exemplos) -> float:
    modelo.eval()
    certos = 0
    with torch.no_grad():
        for e in exemplos:
            ex = {**e, "left_context": e["left_context"][-hp["max_chars_contexto"] :]}
            from save.especializacao.dados import conversa_de_treino
            from save.especializacao.treinar import PAPEL

            turnos = [
                {"role": PAPEL[m.papel], "content": m.conteudo} for m in conversa_de_treino(ex)
            ]
            prompt = tok.apply_chat_template(
                turnos[:-1], tokenize=False, add_generation_prompt=True
            )
            ids = tok(prompt, return_tensors="pt", add_special_tokens=False).to("cuda")
            saida = modelo.generate(**ids, max_new_tokens=128, do_sample=False)
            texto = tok.decode(saida[0][ids["input_ids"].shape[1] :], skip_special_tokens=True)
            texto = texto.replace("```python", "").replace("```", "").strip()
            certos += texto == e["target"].strip()
    modelo.train()
    return certos / len(exemplos)


def main(modelo_id: str, saida: str) -> None:
    random.seed(hp["semente"])
    torch.manual_seed(hp["semente"])
    tok = AutoTokenizer.from_pretrained(modelo_id)
    todos = carregar_exemplos_treino()
    treino = [e for e in todos if e["versao"] != VERSAO_VALIDACAO]
    valid = [e for e in todos if e["versao"] == VERSAO_VALIDACAO]
    apis_t = {e.get("api") for e in treino}
    sobrepostas = sum(e.get("api") in apis_t for e in valid)
    print(
        f"treino {len(treino)} | validação {len(valid)} | APIs da validação já vistas no treino: "
        f"{sobrepostas}/{len(valid)}",
        flush=True,
    )
    dt = [_tokenizar(tok, e, hp["max_chars_contexto"]) for e in treino]
    dv = [_tokenizar(tok, e, hp["max_chars_contexto"]) for e in valid]

    modelo = AutoModelForCausalLM.from_pretrained(modelo_id, dtype=torch.bfloat16).to("cuda")
    modelo.gradient_checkpointing_enable()
    modelo.enable_input_require_grads()
    modelo = get_peft_model(
        modelo,
        LoraConfig(
            r=hp["r"],
            lora_alpha=hp["alpha"],
            lora_dropout=hp["dropout"],
            target_modules=hp["alvos"],
            task_type="CAUSAL_LM",
        ),
    )
    params = [p for p in modelo.parameters() if p.requires_grad]
    otim = torch.optim.AdamW(params, lr=hp["lr"], weight_decay=0.0)
    total = math.ceil(len(dt) * hp["epocas"] / hp["acumulacao"])
    aquec = max(1, int(hp["aquecimento"] * total))
    sched = torch.optim.lr_scheduler.LambdaLR(
        otim,
        lambda s: (s + 1) / aquec if s < aquec else max(0.0, (total - s) / max(1, total - aquec)),
    )
    modelo.train()
    res = [
        {
            "epoca": 0,
            "perda_validacao": round(_perda_validacao(modelo, dv), 4),
            "acerto_exato_validacao": round(_acerto_exato(modelo, tok, valid), 4),
        }
    ]
    print(res[-1], flush=True)
    inicio = time.time()
    for epoca in range(hp["epocas"]):
        ordem = list(range(len(dt)))
        random.Random(hp["semente"] * 1000 + epoca).shuffle(ordem)
        acum = n = 0
        for k, i in enumerate(ordem, 1):
            d = dt[i]
            perda = modelo(
                input_ids=torch.tensor([d["input_ids"]], device="cuda"),
                labels=torch.tensor([d["labels"]], device="cuda"),
            ).loss
            (perda / hp["acumulacao"]).backward()
            acum += perda.item()
            n += 1
            if k % hp["acumulacao"] == 0 or k == len(ordem):
                torch.nn.utils.clip_grad_norm_(params, 1.0)
                otim.step()
                sched.step()
                otim.zero_grad(set_to_none=True)
        res.append(
            {
                "epoca": epoca + 1,
                "perda_treino_media": round(acum / n, 4),
                "perda_validacao": round(_perda_validacao(modelo, dv), 4),
                "acerto_exato_validacao": round(_acerto_exato(modelo, tok, valid), 4),
                "tempo_s": round(time.time() - inicio),
            }
        )
        print(res[-1], flush=True)
        Path(saida).write_text(
            json.dumps(
                {
                    "hp": hp,
                    "treino": len(dt),
                    "validacao": len(dv),
                    "apis_sobrepostas": sobrepostas,
                    "epocas": res,
                },
                indent=1,
            )
        )
    print("PRONTO", flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:])
