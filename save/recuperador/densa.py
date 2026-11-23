"""Recuperador denso (bi-encoder) para a documentação das APIs.

Plano: docs/PLANO-recuperador-treinado-2026-10-31.md. Encoders BERT padrão (sem
``trust_remote_code``), pooling no token [CLS], similaridade por cosseno; treino com InfoNCE,
negativos intra-lote e um negativo difícil (BM25) por exemplo.
"""

from __future__ import annotations

import json
import os
import random
import tarfile
from collections.abc import Callable, Sequence
from pathlib import Path

import torch
import torch.nn.functional as F
from transformers import AutoModel, AutoTokenizer

from save.roteamento.recuperacao import BM25, CONFIGURACOES, consulta_da_configuracao

LIMITE_DOC = 2000  # caracteres de assinatura + descrição indexados pelo recuperador denso
MAX_TOKENS = 512


def docs_completos(cache: Path, versao: str) -> dict[str, str]:
    """API -> texto (assinatura + descrição, até LIMITE_DOC caracteres) da versão."""
    nome = f"torch/v_{versao.replace('.', '_')}.jsonl"
    with tarfile.open(cache / "package_apis.tar.gz") as tar:
        membro = tar.extractfile(nome)
        assert membro is not None
        linhas = membro.read().decode("utf-8").splitlines()
    docs: dict[str, str] = {}
    for linha in linhas:
        if not linha.strip():
            continue
        d = json.loads(linha)
        chave = d.get("API_Usage") or d.get("API_Call")
        if chave:
            texto = f"{chave} {d.get('Signature', '')}\n\n{d.get('Detailed_Description', '')}"
            docs[chave] = texto[:LIMITE_DOC]
    return docs


def consulta(left: str, right: str) -> str:
    """Consulta do plano: esquerda 800 + direita 400 caracteres (configuração b)."""
    return consulta_da_configuracao(left, right, CONFIGURACOES["b"])


class Codificador:
    """Encoder + tokenizador, com pooling [CLS] e normalização L2."""

    def __init__(
        self,
        caminho: str,
        device: str = "cuda",
        *,
        ultimo_token: bool = False,
        prefixo_consulta: str = "",
        lora: bool = False,
    ) -> None:
        """``ultimo_token``: pooling do último token (Qwen3-Embedding) em vez de [CLS];
        ``prefixo_consulta``: instrução prefixada só às consultas; ``lora``: r=16, alpha 32."""
        self.device = device
        self.ultimo = ultimo_token
        self.prefixo = prefixo_consulta
        self.tok = AutoTokenizer.from_pretrained(caminho)
        if ultimo_token:
            self.tok.padding_side = "left"
            self.modelo = AutoModel.from_pretrained(caminho, dtype=torch.bfloat16).to(device)
        else:
            self.modelo = AutoModel.from_pretrained(caminho).to(device)
        if lora and os.environ.get("RECUP_CKPT") == "1":
            # Recomputa as ativações na volta: mesma perda e mesmos gradientes, bem menos memória
            # (sem isso o treino com 80 documentos por passo passou de 117 GB e foi morto por OOM).
            self.modelo.gradient_checkpointing_enable(
                gradient_checkpointing_kwargs={"use_reentrant": False}
            )
            self.modelo.enable_input_require_grads()
        if lora:
            from peft import LoraConfig, get_peft_model

            cfg = LoraConfig(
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
            )
            self.modelo = get_peft_model(self.modelo, cfg)

    def _forward(self, textos: Sequence[str], consulta: bool = False) -> torch.Tensor:
        textos = [(self.prefixo + t) if consulta else t for t in textos]
        if (
            self.ultimo
        ):  # trunca em MAX_TOKENS - 1 e termina com <|endoftext|>, como o modelo original
            ids = self.tok(
                textos, truncation=True, max_length=MAX_TOKENS - 1, add_special_tokens=False
            )["input_ids"]
            lote = self.tok.pad(
                {"input_ids": [x + [self.tok.eos_token_id] for x in ids]}, return_tensors="pt"
            ).to(self.device)
        else:
            lote = self.tok(
                list(textos),
                padding=True,
                truncation=True,
                max_length=MAX_TOKENS,
                return_tensors="pt",
            ).to(self.device)
        with torch.autocast(self.device, dtype=torch.bfloat16):
            oculto = self.modelo(**lote).last_hidden_state
        saida = oculto[:, -1] if self.ultimo else oculto[:, 0]
        return F.normalize(saida.float(), dim=-1)

    @torch.inference_mode()
    def codificar(
        self, textos: Sequence[str], lote: int = 32, consulta: bool = False
    ) -> torch.Tensor:
        self.modelo.eval()
        return torch.cat(
            [self._forward(textos[i : i + lote], consulta) for i in range(0, len(textos), lote)]
        )

    def treinar(
        self,
        pares: list[dict],
        docs: dict[str, dict[str, str]],
        bm25: dict[str, BM25],
        *,
        epocas: int = 3,
        lote: int = 32,
        lr: float = 2e-5,
        temperatura: float = 0.05,
        semente: int = 0,
        irmaos: bool = False,
        apos_epoca: Callable[[int], None] | None = None,
    ) -> list[float]:
        """InfoNCE com negativos intra-lote e um negativo difícil; devolve a perda por época."""
        random.seed(semente)
        torch.manual_seed(semente)
        otim = torch.optim.AdamW(
            [p for p in self.modelo.parameters() if p.requires_grad], lr=lr, weight_decay=0.01
        )
        perdas = []
        prefixo = (
            {  # pacote (três primeiros segmentos) -> chaves, por versão, para o negativo irmão
                v: _por_pacote(d) for v, d in docs.items()
            }
            if irmaos
            else {}
        )
        total = epocas * (len(pares) // lote)
        feitos = 0
        for ep in range(epocas):
            self.modelo.train()
            random.shuffle(pares)
            soma, n = 0.0, 0
            for i in range(0, len(pares) - lote + 1, lote):
                grupo = pares[i : i + lote]
                consultas = [p["consulta"] for p in grupo]
                positivos = [docs[p["versao"]][p["api"]] for p in grupo]
                negativos, apis_neg = [], []
                for p in grupo:
                    cand = [
                        a for a in bm25[p["versao"]].melhores(p["consulta"], 4) if a != p["api"]
                    ]
                    api_n = cand[0] if cand else random.choice(list(docs[p["versao"]]))
                    negativos.append(docs[p["versao"]][api_n])
                    apis_neg.append(api_n)
                    if irmaos:
                        viz = [
                            a
                            for a in prefixo[p["versao"]].get(_pacote(p["api"]), [])
                            if a not in (p["api"], api_n)
                        ]
                        api_i = (
                            random.choice(viz) if viz else random.choice(list(docs[p["versao"]]))
                        )
                        negativos.append(docs[p["versao"]][api_i])
                        apis_neg.append(api_i)
                    for api_m in p.get("neg_minerados", ()):  # negativos difíceis minerados
                        negativos.append(docs[p["versao"]][api_m])
                        apis_neg.append(api_m)
                q = self._forward(consultas, True)
                d = self._forward(positivos + negativos)
                score = q @ d.T / temperatura
                apis_doc = [p["api"] for p in grupo] + apis_neg
                for a, p in enumerate(grupo):  # mesmo documento repetido no lote não é negativo
                    for b, api_d in enumerate(apis_doc):
                        if b != a and api_d == p["api"]:
                            score[a, b] = -1e4
                perda = F.cross_entropy(score, torch.arange(len(grupo), device=score.device))
                otim.zero_grad()
                perda.backward()
                otim.step()
                soma += float(perda)
                n += 1
                feitos += 1
                if feitos % 25 == 0:
                    print(f"passo {feitos}/{total} perda {soma / n:.4f}", flush=True)
            perdas.append(round(soma / max(n, 1), 4))
            if apos_epoca is not None:
                apos_epoca(ep + 1)
        return perdas


def _pacote(api: str) -> str:
    return ".".join(api.split(".")[:3])


def _por_pacote(docs: dict[str, str]) -> dict[str, list[str]]:
    grupos: dict[str, list[str]] = {}
    for a in docs:
        grupos.setdefault(_pacote(a), []).append(a)
    return grupos


def ranking(cod: Codificador, consultas: Sequence[str], chaves: list[str], textos: list[str]):
    """Ranking completo das chaves por similaridade de cosseno para cada consulta."""
    d = cod.codificar(textos)
    q = cod.codificar(list(consultas), consulta=True)
    ordem = (q @ d.T).argsort(dim=-1, descending=True).cpu().tolist()
    return [[chaves[j] for j in linha] for linha in ordem]


def rrf(listas: list[list[str]], k: int = 60, topo: int = 3) -> list[str]:
    """Fusão por ordem recíproca de várias listas ordenadas."""
    pontos: dict[str, float] = {}
    for lista in listas:
        for pos, chave in enumerate(lista, 1):
            pontos[chave] = pontos.get(chave, 0.0) + 1.0 / (k + pos)
    return [c for c, _ in sorted(pontos.items(), key=lambda x: (-x[1], x[0]))[:topo]]
