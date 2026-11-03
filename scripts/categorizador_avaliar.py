# ruff: noqa: E501
"""Plano do categorizador: treina C1/C2/C3 nos rótulos do corpus, escolhe por AUROC na validação,
fixa τ e avalia a política nas 31 tarefas com as saídas existentes de S1 e S2.

Uso: HF_HOME=... uv run python -m scripts.categorizador_avaliar
"""

import json
import random
import re
from pathlib import Path

import numpy as np
import torch
from scipy.sparse import hstack
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score

from save.recuperador.densa import Codificador, consulta
from save.tarefas.libevolution import carregar_tarefas_libevolution

SAIDA = Path("resultados/categorizador_2026-11")
M = Path("resultados/melhoria_2026-10")
LOGS = Path.home() / "Projetos/TRM-Experimentos/logs"
QWEN3 = "/home/mavigo/models/hf_cache/hub/models--Qwen--Qwen3-Embedding-0.6B/snapshots/97b0c614be4d77ee51c0cef4e5f07c00f9eb65b3"
INSTRUCAO = "Instruct: Given the code around a cursor, predict whether a small code model can complete the PyTorch API call\nQuery:"
P1, P2 = 1.5, 14.0  # bilhões de parâmetros


def ok_de(caminho: Path) -> dict[str, bool]:
    d: dict[str, bool] = {}
    for x in caminho.read_text().splitlines():
        r = json.loads(x)
        d[r["id_tarefa"]] = d.get(r["id_tarefa"], False) or r["ok"]
    return d


def c3_prever(treino: list[tuple[str, int]], alvo_textos: list[list[str]]) -> list[np.ndarray]:
    """Qwen2.5-Coder-0,5B + LoRA como classificador (3 épocas, semente 0); devolve P(S1 basta) por conjunto."""
    from peft import LoraConfig, get_peft_model
    from transformers import AutoModelForSequenceClassification, AutoTokenizer

    caminho = re.search(
        r"PRONTO 0.5B (\S+)", (LOGS / "baixar_pequenos.log").read_text(errors="ignore")
    ).group(1)  # type: ignore[union-attr]
    torch.manual_seed(0)
    random.seed(0)
    tok = AutoTokenizer.from_pretrained(caminho)
    tok.padding_side = "left"
    modelo = AutoModelForSequenceClassification.from_pretrained(
        caminho, num_labels=2, dtype=torch.bfloat16
    )
    modelo.config.pad_token_id = tok.pad_token_id or tok.eos_token_id
    modelo = get_peft_model(
        modelo,
        LoraConfig(
            r=16,
            lora_alpha=32,
            lora_dropout=0.05,
            task_type="SEQ_CLS",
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
    ).to("cuda")
    otim = torch.optim.AdamW([p for p in modelo.parameters() if p.requires_grad], lr=2e-4)

    def lote(textos: list[str]):
        return tok(textos, return_tensors="pt", padding=True, truncation=True, max_length=768).to(
            "cuda"
        )

    for _ in range(3):
        modelo.train()
        random.shuffle(treino)
        for i in range(0, len(treino), 8):
            g = treino[i : i + 8]
            sai = modelo(
                **lote([t for t, _ in g]), labels=torch.tensor([y for _, y in g], device="cuda")
            )
            otim.zero_grad()
            sai.loss.backward()
            otim.step()
    modelo.eval()
    saidas = []
    for textos in alvo_textos:
        ps = []
        with torch.inference_mode():
            for i in range(0, len(textos), 16):
                lg = modelo(**lote(textos[i : i + 16])).logits.float()
                ps += torch.softmax(lg, -1)[:, 1].cpu().tolist()
        saidas.append(np.array(ps))
    return saidas


def politica(p: np.ndarray, ok1: np.ndarray, ok2: np.ndarray, tau: float) -> tuple[int, float]:
    """Tarefas resolvidas pela política e fração enviada a S2."""
    para_s2 = p < tau
    return int(np.where(para_s2, ok2, ok1).sum()), float(para_s2.mean())


def main() -> None:
    amostra = [
        json.loads(x) for x in (SAIDA / "amostra.jsonl").read_text().splitlines() if x.strip()
    ]
    r1 = json.loads((SAIDA / "rotulos_S1.json").read_text())
    r2 = json.loads((SAIDA / "rotulos_S2.json").read_text())
    ids = [f"corpus-{i:05d}" for i in range(len(amostra))]
    ok1 = np.array([r1[i] for i in ids])
    ok2 = np.array([r2[i] for i in ids])
    val = np.array([e["split"] == "val" for e in amostra])
    txt = [
        consulta(e["left_context"], e["right_context"]) or "#" for e in amostra
    ]  # 19 exemplos sem contexto: marcador, para não gerar zero tokens
    tarefas = carregar_tarefas_libevolution(versao="2_0_0", baixar=False, limite_observacao=500)
    txt31 = [consulta(t.left_context, t.right_context) or "#" for t in tarefas]
    o1 = ok_de(M / "2026-10-30_melhoria_prompt_23.jsonl")
    o2 = ok_de(M / "2026-10-31_melhoria_prompt_20.jsonl")
    k1 = np.array([o1[t.id_tarefa] for t in tarefas])
    k2 = np.array([o2[t.id_tarefa] for t in tarefas])
    y = ok1.astype(int)
    out: dict = {
        "corpus": {
            "S1": int(ok1.sum()),
            "S2": int(ok2.sum()),
            "n": len(ids),
            "so_S2": int((ok2 & ~ok1).sum()),
            "nenhum": int((~ok1 & ~ok2).sum()),
            "val_n": int(val.sum()),
        },
        "tarefas31": {"S1": int(k1.sum()), "S2": int(k2.sum()), "uniao": int((k1 | k2).sum())},
        "candidatos": {},
    }
    print("ROTULOS", out["corpus"], out["tarefas31"], flush=True)
    tr = ~val
    pv: dict[str, np.ndarray] = {}
    p31: dict[str, np.ndarray] = {}
    # C1: TF-IDF palavras + caracteres + regressão logística
    v1, v2 = (
        TfidfVectorizer(token_pattern=r"\w+", ngram_range=(1, 2), min_df=2, sublinear_tf=True),
        TfidfVectorizer(
            analyzer="char_wb", ngram_range=(3, 5), min_df=3, sublinear_tf=True, max_features=50000
        ),
    )
    xt = hstack(
        [
            v1.fit_transform([t for t, m in zip(txt, tr, strict=True) if m]),
            v2.fit_transform([t for t, m in zip(txt, tr, strict=True) if m]),
        ]
    ).tocsr()
    lr = LogisticRegression(max_iter=2000, C=1.0).fit(xt, y[tr])
    mk = lambda ts: hstack([v1.transform(ts), v2.transform(ts)]).tocsr()  # noqa: E731
    pv["C1"] = lr.predict_proba(mk([t for t, m in zip(txt, val, strict=True) if m]))[:, 1]
    p31["C1"] = lr.predict_proba(mk(txt31))[:, 1]
    # C2: embeddings do Qwen3-Embedding congelado + regressão logística
    cod = Codificador(QWEN3, ultimo_token=True, prefixo_consulta=INSTRUCAO)
    e_all = cod.codificar(txt, consulta=True).cpu().numpy()
    e31 = cod.codificar(txt31, consulta=True).cpu().numpy()
    del cod
    lr2 = LogisticRegression(max_iter=2000, C=1.0).fit(e_all[tr], y[tr])
    pv["C2"] = lr2.predict_proba(e_all[val])[:, 1]
    p31["C2"] = lr2.predict_proba(e31)[:, 1]
    # C3: 0,5B + LoRA
    treino3 = [(t, int(yy)) for t, yy, m in zip(txt, y, tr, strict=True) if m]
    c3v, c3_31 = c3_prever(treino3, [[t for t, m in zip(txt, val, strict=True) if m], txt31])
    pv["C3"], p31["C3"] = c3v, c3_31
    yv, o1v, o2v = y[val], ok1[val], ok2[val]
    for c in ("C1", "C2", "C3"):
        out["candidatos"][c] = {
            "auroc_val": round(float(roc_auc_score(yv, pv[c])), 3) if len(set(yv)) > 1 else None
        }
        print(c, out["candidatos"][c], flush=True)
    melhor = max(
        ("C1", "C2", "C3"), key=lambda c: (out["candidatos"][c]["auroc_val"] or 0, c == "C1")
    )
    out["escolhido"] = melhor
    # τ: menor fração a S2 com taxa da política na validação ≥ 98% da de sempre-S2
    meta = 0.98 * o2v.mean()
    taus = sorted(set(pv[melhor].tolist()) | {0.0, 1.01})
    cand = [(politica(pv[melhor], o1v, o2v, t), t) for t in taus]
    viaveis = [(f, t) for ((n, f), t) in cand if n / len(yv) >= meta]
    f_v, tau = min(viaveis) if viaveis else (1.0, 1.01)
    out["tau"] = {
        "valor": tau,
        "fracao_S2_val": f_v,
        "meta_acerto_val": round(float(meta), 3),
        "acerto_S2_val": round(float(o2v.mean()), 3),
        "acerto_S1_val": round(float(o1v.mean()), 3),
    }
    n31, f31 = politica(p31[melhor], k1, k2, tau)
    rnd = np.random.default_rng(0)
    alea = []
    k = int(round(f31 * len(k1)))
    for _ in range(1000):
        idx = rnd.permutation(len(k1))[:k]
        alea.append(int(np.where(np.isin(np.arange(len(k1)), idx), k2, k1).sum()))
    out["tarefas31"].update(
        {
            "politica": n31,
            "fracao_S2": round(f31, 3),
            "custo_B": round(P1 + f31 * P2, 2),
            "aleatorio_mesma_fracao": round(float(np.mean(alea)), 2),
            "auroc_31": round(float(roc_auc_score(k1.astype(int), p31[melhor])), 3)
            if len(set(k1)) > 1
            else None,
            "curva": [
                {
                    "tau": round(t, 3),
                    "resolvidas": politica(p31[melhor], k1, k2, t)[0],
                    "fracao_S2": round(politica(p31[melhor], k1, k2, t)[1], 3),
                }
                for t in sorted(set(p31[melhor].tolist()) | {0.0, 1.01})
            ],
        }
    )
    out["leitura"] = {
        "funciona": bool(
            n31 >= 21 and f31 <= 0.6 and n31 - out["tarefas31"]["aleatorio_mesma_fracao"] >= 1
        ),
        "economiza_sem_perder": bool(n31 >= 22 and f31 <= 0.6),
    }
    (SAIDA / "resultado.json").write_text(json.dumps(out, indent=1))
    print(
        "FINAL",
        out["escolhido"],
        out["tau"],
        {k: v for k, v in out["tarefas31"].items() if k != "curva"},
        out["leitura"],
        flush=True,
    )
    print("PRONTO", flush=True)


if __name__ == "__main__":
    main()
