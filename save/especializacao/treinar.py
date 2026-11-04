"""Ajuste LoRA do modelo local sobre os exemplos de ``save.especializacao.dados``.

Uso (de dentro de ~/Projetos/harness-save):
    HF_HOME=/home/mavigo/models/hf_cache uv run python -m save.especializacao.treinar \
        <modelo_id> <diretorio_saida> [id_adaptador]

Hiperparâmetros FIXADOS ANTES de qualquer resultado de avaliação (não são ajustados olhando
a avaliação, para não contaminar a comparação): r=16, alpha=32, dropout=0,05 em todas as
projeções lineares; 3 épocas; lr 2e-4 com aquecimento de 5% e decaimento linear; acumulação
de gradiente 8; contexto à esquerda cortado nos últimos 12000 caracteres; semente 0; bf16.
A perda é calculada só sobre a resposta (os tokens do prompt são mascarados).
Grava o adaptador e um manifesto (``manifesto.json``) com tudo o que identifica o treino.
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import random
import shutil
import subprocess
import sys
import time
from pathlib import Path

import torch
from peft import LoraConfig, get_peft_model
from transformers import AutoModelForCausalLM, AutoTokenizer

from save.especializacao.dados import (
    carregar_exemplos_treino,
    carregar_tarefas_treino,
    conversa_de_treino,
)

HIPERPARAMETROS = {
    "r": 16,
    "alpha": 32,
    "dropout": 0.05,
    "alvos": ["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"],
    "epocas": 3,
    "lr": 2e-4,
    "aquecimento": 0.05,
    "acumulacao": 8,
    "max_chars_contexto": 12000,
    "semente": 0,
    "dtype": "bfloat16",
}
PAPEL = {"sistema": "system", "usuario": "user", "assistente": "assistant"}


def _tokenizar(tok, exemplo: dict, max_chars: int) -> dict:
    ex = {**exemplo, "left_context": exemplo["left_context"][-max_chars:]}
    turnos = [{"role": PAPEL[m.papel], "content": m.conteudo} for m in conversa_de_treino(ex)]
    prompt = tok.apply_chat_template(turnos[:-1], tokenize=False, add_generation_prompt=True)
    resposta = turnos[-1]["content"] + "<|im_end|>"
    ids_prompt = tok(prompt, add_special_tokens=False)["input_ids"]
    ids_resp = tok(resposta, add_special_tokens=False)["input_ids"]
    ids = ids_prompt + ids_resp
    labels = [-100] * len(ids_prompt) + ids_resp
    return {"input_ids": ids, "labels": labels}


FIM_FIM_DE_TEXTO = "<|endoftext|>"


def _tokenizar_fim_rec(tok, tarefa, documentos: list[str], max_chars: int) -> dict:
    """Exemplo FIM com documentos recuperados no lugar do exato (plano de recuperação treinada)."""
    from dataclasses import replace

    from save.bracos.variantes import prompt_fim_com_documentos

    t = replace(tarefa, left_context=tarefa.left_context[-max_chars:])
    ids_prompt = tok(prompt_fim_com_documentos(t, documentos), add_special_tokens=False)[
        "input_ids"
    ]
    ids_resp = tok(tarefa.target + FIM_FIM_DE_TEXTO, add_special_tokens=False)["input_ids"]
    return {"input_ids": ids_prompt + ids_resp, "labels": [-100] * len(ids_prompt) + ids_resp}


def _subconjunto_estratificado(tarefas: list, fracao: float, semente: int = 0) -> list:
    """Fração dos exemplos, estratificada por versão e reprodutível (curva de aprendizado)."""
    por_versao: dict[str, list] = {}
    for t in tarefas:
        por_versao.setdefault(t.versao_alvo, []).append(t)
    escolhidas = []
    for versao in sorted(por_versao):
        lote = por_versao[versao]
        n = max(1, round(len(lote) * fracao))
        escolhidas.extend(random.Random(f"{semente}-{versao}").sample(lote, n))
    return escolhidas


def _tokenizar_fim(tok, tarefa, max_chars: int, limite_direita: int = 1500) -> dict:
    """Exemplo no formato FIM com documentação (variante A4 do plano): perda só na resposta."""
    from dataclasses import replace

    from save.bracos.variantes import prompt_fim

    t = replace(tarefa, left_context=tarefa.left_context[-max_chars:])
    ids_prompt = tok(prompt_fim(t, limite_direita), add_special_tokens=False)["input_ids"]
    ids_resp = tok(tarefa.target + FIM_FIM_DE_TEXTO, add_special_tokens=False)["input_ids"]
    return {"input_ids": ids_prompt + ids_resp, "labels": [-100] * len(ids_prompt) + ids_resp}


def _tokenizar_chat_a1(tok, tarefa, max_chars: int, chat_kwargs: dict | None = None) -> dict:
    """Exemplo no formato de chat da variante A1 (direita + documentação); perda só na resposta."""
    from dataclasses import replace

    from save.bracos.variantes import mensagens_variante

    t = replace(tarefa, left_context=tarefa.left_context[-max_chars:])
    turnos = [{"role": PAPEL[m.papel], "content": m.conteudo} for m in mensagens_variante(t, "A1")]
    prompt = tok.apply_chat_template(
        turnos, tokenize=False, add_generation_prompt=True, **(chat_kwargs or {})
    )
    resposta = f"```python\n{tarefa.target}\n```<|im_end|>"
    ids_prompt = tok(prompt, add_special_tokens=False)["input_ids"]
    ids_resp = tok(resposta, add_special_tokens=False)["input_ids"]
    return {"input_ids": ids_prompt + ids_resp, "labels": [-100] * len(ids_prompt) + ids_resp}


CHECKPOINT_A_CADA = 5  # passos de otimização (~2 min); limita a perda se a máquina cair


def _salvar_checkpoint(ck: Path, modelo, otim, sched, estado: dict) -> None:
    """Grava adaptador + otimizador + posição e força a gravação em disco (os.sync).

    Escreve num diretório temporário e só então o troca pelo vigente: uma queda no meio
    não corrompe o checkpoint anterior. O ``os.sync`` existe porque uma queda de energia
    descarta o que ainda estava só no cache do sistema de arquivos (aconteceu em 27/10/2026).
    """
    tmp, antigo = ck.with_name(ck.name + ".tmp"), ck.with_name(ck.name + ".old")
    shutil.rmtree(tmp, ignore_errors=True)
    modelo.save_pretrained(tmp)
    torch.save({"otim": otim.state_dict(), "sched": sched.state_dict()}, tmp / "otim.pt")
    (tmp / "estado.json").write_text(json.dumps(estado))
    shutil.rmtree(antigo, ignore_errors=True)
    if ck.exists():
        ck.rename(antigo)
    tmp.rename(ck)
    shutil.rmtree(antigo, ignore_errors=True)
    os.sync()


def _ler_checkpoint(ck: Path) -> Path | None:
    for cand in (ck, ck.with_name(ck.name + ".old")):
        if (cand / "estado.json").is_file() and (cand / "otim.pt").is_file():
            return cand
    return None


def _commit() -> str:
    try:
        return subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], text=True).strip()
    except Exception:
        return "desconhecido"


def main(
    modelo_id: str,
    saida: str,
    id_adaptador: str = "torch-lora-v1",
    epocas: str | None = None,
    posto: str | None = None,
    formato: str | None = None,
    reter: str | None = None,
    fracao: str | None = None,
    corpus: str | None = None,
    repete: str | None = None,
    contexto_esq: str | None = None,
    contexto_dir: str | None = None,
    classe_modelo: str | None = None,
    sem_raciocinio: str | None = None,
    semente: str | None = None,
) -> None:
    # ``epocas`` e ``posto`` só existem para as sensibilidades (épocas; posto do LoRA, com
    # alpha = 2 * posto, como no padrão r=16/alpha=32); os valores padrão são os fixados a priori.
    hp = {**HIPERPARAMETROS, **({"epocas": int(epocas)} if epocas else {})}
    if posto:
        hp = {**hp, "r": int(posto), "alpha": 2 * int(posto)}
    if contexto_esq:  # plano do contexto longo: janelas de entrada maiores (formato FIM)
        hp = {**hp, "max_chars_contexto": int(contexto_esq)}
    hp = {**hp, "max_chars_direita": int(contexto_dir) if contexto_dir else 1500}
    if semente:  # plano da variação entre sementes: só a semente do treino muda
        hp = {**hp, "semente": int(semente)}
    chat_kwargs = {"enable_thinking": False} if sem_raciocinio else {}
    if (
        classe_modelo == "image_text"
    ):  # modelo híbrido (atenção linear): inclui as projeções dessas camadas
        hp = {**hp, "alvos": [*hp["alvos"], "in_proj_qkv", "in_proj_z", "out_proj"]}
    random.seed(hp["semente"])
    torch.manual_seed(hp["semente"])
    tok = AutoTokenizer.from_pretrained(modelo_id)
    exemplos = carregar_exemplos_treino()
    if reter:
        exemplos = [e for e in exemplos if e["versao"] != reter]
    if formato == "chata1":
        tarefas = carregar_tarefas_treino(reter=reter or None)
        exemplos = [
            {"versao": t.versao_alvo, "left_context": t.left_context, "target": t.target}
            for t in tarefas
        ]
        dados = [_tokenizar_chat_a1(tok, t, hp["max_chars_contexto"], chat_kwargs) for t in tarefas]
    elif formato in ("fim", "fimrec", "fimsim"):
        tarefas = carregar_tarefas_treino(reter=reter or None)
        if fracao:
            tarefas = _subconjunto_estratificado(tarefas, float(fracao))
        if corpus:
            from save.corpus.construir import tarefas_do_corpus

            tarefas = tarefas * int(repete or 1) + tarefas_do_corpus(corpus)
        exemplos = [
            {"versao": t.versao_alvo, "left_context": t.left_context, "target": t.target}
            for t in tarefas
        ]
        if (
            formato == "fimsim"
        ):  # plano dos distratores: listas que simulam a recuperação imperfeita
            from save.roteamento.recuperacao import documentos_simulados

            docs_sim = documentos_simulados(tarefas, Path("dados/tarefas"), semente=hp["semente"])
            dados = [
                _tokenizar_fim_rec(tok, t, d, hp["max_chars_contexto"])
                for t, d in zip(tarefas, docs_sim, strict=True)
            ]
        elif formato == "fimrec":
            from save.roteamento.recuperacao import documentos_recuperados

            docs_rec = documentos_recuperados(tarefas, Path("dados/tarefas"))
            dados = [
                _tokenizar_fim_rec(tok, t, d, hp["max_chars_contexto"])
                for t, d in zip(tarefas, docs_rec, strict=True)
            ]
        else:
            dados = [
                _tokenizar_fim(tok, t, hp["max_chars_contexto"], hp["max_chars_direita"])
                for t in tarefas
            ]
    else:
        dados = [_tokenizar(tok, e, hp["max_chars_contexto"]) for e in exemplos]
    hash_dados = hashlib.sha256(
        json.dumps([(e["versao"], e["left_context"], e["target"]) for e in exemplos]).encode()
    ).hexdigest()[:16]
    print(
        f"{len(dados)} exemplos | tokens por exemplo: mediana "
        f"{sorted(len(d['input_ids']) for d in dados)[len(dados) // 2]}, "
        f"máx {max(len(d['input_ids']) for d in dados)}",
        flush=True,
    )

    if classe_modelo == "image_text":
        from transformers import AutoModelForImageTextToText

        classe = AutoModelForImageTextToText
    else:
        classe = AutoModelForCausalLM
    modelo = classe.from_pretrained(modelo_id, dtype=torch.bfloat16).to("cuda")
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
    modelo.print_trainable_parameters()
    params = [p for p in modelo.parameters() if p.requires_grad]
    otim = torch.optim.AdamW(params, lr=hp["lr"], weight_decay=0.0)
    passos_total = math.ceil(len(dados) * hp["epocas"] / hp["acumulacao"])
    aquec = max(1, int(hp["aquecimento"] * passos_total))
    sched = torch.optim.lr_scheduler.LambdaLR(
        otim,
        lambda s: (
            (s + 1) / aquec
            if s < aquec
            else max(0.0, (passos_total - s) / max(1, passos_total - aquec))
        ),
    )

    modelo.train()
    out = Path(saida)
    out.mkdir(parents=True, exist_ok=True)
    ck = out / "checkpoint"
    curva = []
    passo = 0
    epoca0, k0, anterior = 0, 0, 0.0
    existente = _ler_checkpoint(ck)
    if existente is not None:
        from peft import set_peft_model_state_dict
        from safetensors.torch import load_file

        set_peft_model_state_dict(modelo, load_file(str(existente / "adapter_model.safetensors")))
        estado_otim = torch.load(existente / "otim.pt", map_location="cuda")
        otim.load_state_dict(estado_otim["otim"])
        sched.load_state_dict(estado_otim["sched"])
        est = json.loads((existente / "estado.json").read_text())
        epoca0, k0, passo, curva, anterior = (
            est["epoca"],
            est["k"],
            est["passo"],
            est["curva"],
            est["tempo"],
        )
        print(
            f"RETOMANDO do checkpoint: época {epoca0 + 1}, exemplo {k0}, passo {passo}", flush=True
        )
    inicio = time.time() - anterior
    acum_loss = 0.0
    n_acum = 0
    for epoca in range(epoca0, hp["epocas"]):
        ordem = list(range(len(dados)))
        random.Random(hp["semente"] * 1000 + epoca).shuffle(ordem)  # ordem reprodutível por época
        for k, i in enumerate(ordem, 1):
            if epoca == epoca0 and k <= k0:
                continue  # já processado antes da queda
            d = dados[i]
            ids = torch.tensor([d["input_ids"]], device="cuda")
            lab = torch.tensor([d["labels"]], device="cuda")
            perda = modelo(input_ids=ids, labels=lab).loss
            (perda / hp["acumulacao"]).backward()
            acum_loss += perda.item()
            n_acum += 1
            if k % hp["acumulacao"] == 0 or k == len(ordem):
                torch.nn.utils.clip_grad_norm_(params, 1.0)
                otim.step()
                sched.step()
                otim.zero_grad(set_to_none=True)
                passo += 1
                curva.append(
                    {"passo": passo, "epoca": epoca + 1, "perda": round(acum_loss / n_acum, 4)}
                )
                if passo % 5 == 0 or passo == 1:
                    print(
                        f"época {epoca + 1} passo {passo}/{passos_total} "
                        f"perda {curva[-1]['perda']} "
                        f"({time.time() - inicio:.0f}s)",
                        flush=True,
                    )
                acum_loss = 0.0
                n_acum = 0
                if passo % CHECKPOINT_A_CADA == 0 and passo < passos_total:
                    _salvar_checkpoint(
                        ck,
                        modelo,
                        otim,
                        sched,
                        {
                            "epoca": epoca,
                            "k": k,
                            "passo": passo,
                            "curva": curva,
                            "tempo": time.time() - inicio,
                        },
                    )
    modelo.save_pretrained(out)
    os.sync()
    manifesto = {
        "id": id_adaptador,
        "modelo_base": modelo_id,
        "dados": (
            f"torch_hard_introduced_or_deprecated, formato {formato or 'chat'}, "
            f"{len(dados)} exemplos, versão retida: {reter or 'nenhuma'}"
        ),
        "hash_dados": hash_dados,
        "n_exemplos": len(dados),
        "hiperparametros": hp,
        "commit_harness": _commit(),
        "duracao_s": round(time.time() - inicio),
        "perda_inicial": curva[0]["perda"],
        "perda_final": curva[-1]["perda"],
        "curva_perda": curva,
        "ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
    }
    (out / "manifesto.json").write_text(json.dumps(manifesto, ensure_ascii=False, indent=1))
    print(
        f"PRONTO adaptador em {out} | perda {manifesto['perda_inicial']} -> "
        f"{manifesto['perda_final']} | {manifesto['duracao_s']}s",
        flush=True,
    )


if __name__ == "__main__":
    main(*sys.argv[1:])
