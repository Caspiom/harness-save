# ruff: noqa: E501
"""Plano reranker/rascunho, estratégia 1: R1 (Qwen3-Reranker sem treino) e R2 (com LoRA) sobre o top-10 do V1@4.

Uso: HF_HOME=... uv run python -m scripts.reranker_executar
Saída: resultados/recuperador_proprio_2026-10/rr_*.json (retomável: R2 só treina se não existir rr_r2_*.json).
"""

import json
import random

import torch
import torch.nn.functional as F
from transformers import AutoModelForCausalLM, AutoTokenizer

from save.corpus.construir import carregar_docs
from save.especializacao.dados import carregar_exemplos_treino
from save.recuperador.densa import _pacote, _por_pacote, consulta, docs_completos
from save.roteamento.recuperacao import BM25
from scripts.recuperador_proprio_executar import (
    CACHE,
    CORPUS_FIXADO,
    SAIDA,
    VERSAO,
    lerjsonl,
    tarefas_e_apis,
)

RERANK = "/home/mavigo/models/hf_cache/hub/models--Qwen--Qwen3-Reranker-0.6B/snapshots/e61197ed45024b0ed8a2d74b80b4d909f1255473"
PREFIXO = '<|im_start|>system\nJudge whether the Document meets the requirements based on the Query and the Instruct provided. Note that the answer can only be "yes" or "no".<|im_end|>\n<|im_start|>user\n'
SUFIXO = "<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n"
INSTR = "Given the code around a cursor, judge whether the document describes the PyTorch API called at the cursor"


def texto(q: str, d: str) -> str:
    return f"{PREFIXO}<Instruct>: {INSTR}\n<Query>: {q[:1200]}\n<Document>: {d[:2000]}{SUFIXO}"


class Reranker:
    def __init__(self, lora: bool = False) -> None:
        self.tok = AutoTokenizer.from_pretrained(RERANK, padding_side="left")
        self.modelo = AutoModelForCausalLM.from_pretrained(RERANK, dtype=torch.bfloat16).to("cuda")
        self.no, self.sim = (
            self.tok.convert_tokens_to_ids("no"),
            self.tok.convert_tokens_to_ids("yes"),
        )
        if lora:
            from peft import LoraConfig, get_peft_model

            self.modelo = get_peft_model(
                self.modelo,
                LoraConfig(
                    r=16,
                    lora_alpha=32,
                    lora_dropout=0.05,
                    target_modules=[
                        "q_proj",
                        "k_proj",
                        "v_proj",
                        "o_proj",
                        "gate_proj",
                        "up_proj",
                        "down_proj",
                    ],
                ),
            )

    def _logit(self, textos: list[str]) -> torch.Tensor:
        lote = self.tok(
            textos, return_tensors="pt", padding=True, truncation=True, max_length=1400
        ).to("cuda")
        with torch.autocast("cuda", dtype=torch.bfloat16):
            lg = self.modelo(**lote).logits[:, -1, :]
        return (lg[:, self.sim] - lg[:, self.no]).float()

    @torch.inference_mode()
    def pontuar(self, q: str, docs: list[str]) -> list[float]:
        self.modelo.eval()
        return torch.sigmoid(self._logit([texto(q, d) for d in docs])).tolist()

    def treinar(
        self, grupos: list[tuple[str, list[str], list[int]]], lr: float = 1e-4, por_passo: int = 2
    ) -> list[float]:
        random.seed(0)
        torch.manual_seed(0)
        otim = torch.optim.AdamW([p for p in self.modelo.parameters() if p.requires_grad], lr=lr)
        random.shuffle(grupos)
        perdas, soma, n = [], 0.0, 0
        total = len(grupos) // por_passo
        self.modelo.train()
        for i in range(0, len(grupos) - por_passo + 1, por_passo):
            ts, ys = [], []
            for q, docs, rot in grupos[i : i + por_passo]:
                ts += [texto(q, d) for d in docs]
                ys += rot
            perda = F.binary_cross_entropy_with_logits(
                self._logit(ts), torch.tensor(ys, dtype=torch.float, device="cuda")
            )
            otim.zero_grad()
            perda.backward()
            otim.step()
            soma += float(perda.detach())
            n += 1
            if n % 25 == 0:
                print(f"passo {n}/{total} perda {soma / n:.4f}", flush=True)
        perdas.append(round(soma / max(n, 1), 4))
        return perdas


def metricas_lista(listas: list[list[str]], apis: list[str]) -> dict:
    pos = [(r.index(a) + 1) if a in r else None for r, a in zip(listas, apis, strict=True)]
    n = len(apis)
    return {
        **{f"recall@{k}": round(sum(1 for p in pos if p and p <= k) / n, 3) for k in (1, 3, 5, 10)},
        "mrr": round(sum(1 / p for p in pos if p) / n, 3),
        "acertos@3": sum(1 for p in pos if p and p <= 3),
        "n": n,
    }


def main() -> None:
    dev = json.loads((SAIDA / "v2_dev.json").read_text())["V1"]["4_top10"]
    fin = json.loads((SAIDA / "v2_top10_final.json").read_text())
    conj = {}
    for c in ("dev", "final"):
        tarefas, apis = tarefas_e_apis(c)
        d = docs_completos(CACHE, VERSAO[c])
        conj[c] = {"tarefas": tarefas, "apis": apis, "docs": d, "top10": dev if c == "dev" else fin}
        conj[c]["q"] = [consulta(t.left_context, t.right_context) or "#" for t in tarefas]
    metr = {
        "V1@4": {
            c: metricas_lista(
                [conj[c]["top10"][t.id_tarefa] for t in conj[c]["tarefas"]], conj[c]["apis"]
            )
            for c in conj
        }
    }
    print("V1@4", metr["V1@4"], flush=True)

    def reordenar(rr: Reranker, c: str) -> dict:
        out = {}
        for t, q in zip(conj[c]["tarefas"], conj[c]["q"], strict=True):
            lista = conj[c]["top10"][t.id_tarefa]
            p = rr.pontuar(q, [conj[c]["docs"][a] for a in lista])
            out[t.id_tarefa] = [
                a for a, _ in sorted(zip(lista, p, strict=True), key=lambda x: -x[1])
            ]
        return out

    saidas: dict[str, dict] = {}
    rr = Reranker()
    saidas["R1"] = {c: reordenar(rr, c) for c in conj}
    del rr
    for c in conj:
        metr.setdefault("R1", {})[c] = metricas_lista(
            [saidas["R1"][c][t.id_tarefa] for t in conj[c]["tarefas"]], conj[c]["apis"]
        )
    print("R1", metr["R1"], flush=True)
    # R2: LoRA; positivos 5.000 com 3 negativos; dev sem a 1.10.0 real, final sem a 2.0.0 real
    for c in ("dev", "final"):
        arq = SAIDA / f"rr_r2_{c}.json"
        if arq.exists():
            saidas.setdefault("R2", {})[c] = json.loads(arq.read_text())
            continue
        v = VERSAO[c]
        reais = [e for e in carregar_exemplos_treino() if c == "final" or e["versao"] != "1.10.0"]
        n = v.replace(".", "_")
        s3 = [
            {**e, "versao": v}
            for suf in ("", "p2_", "p3_")
            for e in lerjsonl(SAIDA / f"sintetico_{suf}{n}.jsonl")
        ]
        brutos = reais + lerjsonl(CORPUS_FIXADO[c]) + s3
        vers = sorted({e["versao"] for e in brutos} | {v})
        docs_v = {x: docs_completos(CACHE, x) for x in vers}
        bm_v = {x: BM25({a: f"{a} {t}" for a, t in carregar_docs(CACHE, x).items()}) for x in vers}
        irm = {x: _por_pacote(docs_v[x]) for x in vers}
        rnd = random.Random(0)
        pos = [e for e in brutos if e.get("api") in docs_v.get(e["versao"], {})]
        rnd.shuffle(pos)
        grupos = []
        for e in pos[:5000]:
            q = consulta(e["left_context"], e["right_context"]) or "#"
            dv = docs_v[e["versao"]]
            neg = [a for a in bm_v[e["versao"]].melhores(q, 6) if a != e["api"]][:2]
            viz = [
                a
                for a in irm[e["versao"]].get(_pacote(e["api"]), [])
                if a != e["api"] and a not in neg
            ]
            neg.append(rnd.choice(viz) if viz else rnd.choice(list(dv)))
            docs_g = [dv[e["api"]]] + [dv[a] for a in neg]
            grupos.append((q, docs_g, [1] + [0] * (len(docs_g) - 1)))
        rr = Reranker(lora=True)
        perdas = rr.treinar(grupos)
        saidas.setdefault("R2", {})[c] = reordenar(rr, c)
        arq.write_text(json.dumps(saidas["R2"][c]))
        metr.setdefault("R2", {})["perdas_" + c] = perdas
        del rr
        torch.cuda.empty_cache()
    for c in conj:
        metr.setdefault("R2", {})[c] = metricas_lista(
            [saidas["R2"][c][t.id_tarefa] for t in conj[c]["tarefas"]], conj[c]["apis"]
        )
    print("R2", {k: v for k, v in metr["R2"].items()}, flush=True)
    escolhido = max(("R1", "R2"), key=lambda r: (metr[r]["dev"]["acertos@3"], r == "R1"))
    metr["escolhido"] = escolhido
    for c in conj:
        (SAIDA / f"rr_top10_{c}.json").write_text(json.dumps(saidas[escolhido][c]))
    (SAIDA / "rr_metricas.json").write_text(json.dumps(metr, indent=1))
    print("ESCOLHIDO", escolhido, metr[escolhido], flush=True)
    print("PRONTO", flush=True)


if __name__ == "__main__":
    main()
