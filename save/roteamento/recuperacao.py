"""Recuperação de documentação por BM25 (Parte C do plano de fixação e filtro).

Plano: docs/PLANO-fixacao-e-filtro-2026-10-30.md.

Em vez da documentação exata da API-alvo (melhor caso), recupera-se, da documentação da versão, os
documentos mais parecidos com o fim do contexto à esquerda. Sem gabarito, sem treino.
"""

from __future__ import annotations

import math
import re
from collections import Counter

_PALAVRA = re.compile(r"[A-Za-z]+|\d+")


def tokenizar(texto: str) -> list[str]:
    return [t.lower() for t in _PALAVRA.findall(texto)]


class BM25:
    """BM25 Okapi sobre uma coleção pequena (milhares de documentos)."""

    def __init__(self, documentos: dict[str, str], k1: float = 1.5, b: float = 0.75) -> None:
        self.k1, self.b = k1, b
        self.chaves = list(documentos)
        self.tf = [Counter(tokenizar(documentos[c])) for c in self.chaves]
        self.tamanhos = [sum(t.values()) for t in self.tf]
        self.media = sum(self.tamanhos) / max(len(self.tamanhos), 1)
        df: Counter[str] = Counter()
        for t in self.tf:
            df.update(t.keys())
        n = len(self.chaves)
        self.idf = {w: math.log(1 + (n - d + 0.5) / (d + 0.5)) for w, d in df.items()}

    def melhores(self, consulta: str, k: int = 3) -> list[str]:
        q = Counter(tokenizar(consulta))
        pontos = []
        for i, tf in enumerate(self.tf):
            s = 0.0
            for w in q:
                f = tf.get(w, 0)
                if f:
                    norma = self.k1 * (1 - self.b + self.b * self.tamanhos[i] / self.media)
                    s += self.idf[w] * f * (self.k1 + 1) / (f + norma)
            pontos.append((s, i))
        pontos.sort(key=lambda x: (-x[0], x[1]))
        return [self.chaves[i] for _, i in pontos[:k] if _ > 0]


def consulta_da_tarefa(left_context: str, n: int = 800) -> str:
    return left_context[-n:]


# Configurações de consulta do plano docs/PLANO-recuperacao-treinada-14b-base-2026-10-31.md.
CONFIGURACOES = {
    "a": {"esq": 800, "dir": 0, "k": 3},
    "b": {"esq": 800, "dir": 400, "k": 3},
    "c": {"esq": 400, "dir": 400, "k": 3},
    "d": {"esq": 800, "dir": 400, "k": 5},
}


def consulta_da_configuracao(left_context: str, right_context: str, cfg: dict) -> str:
    esq = left_context[-cfg["esq"] :] if cfg["esq"] else ""
    return f"{esq} {right_context[: cfg['dir']]}".strip()


CONFIGURACAO_ESCOLHIDA = (
    "b"  # escolhida por recall@3 no dev (resultados/recuperacao_treinada_2026-10)
)


def documentos_recuperados(tarefas: list, cache, cfg_nome: str = CONFIGURACAO_ESCOLHIDA) -> list:
    """Documentos recuperados (350 caracteres) por tarefa, na documentação da sua versão."""
    from save.corpus.construir import carregar_docs

    cfg = CONFIGURACOES[cfg_nome]
    indices: dict[str, tuple[BM25, dict[str, str]]] = {}
    saida = []
    for t in tarefas:
        if t.versao_alvo not in indices:
            docs = carregar_docs(cache, t.versao_alvo)
            indices[t.versao_alvo] = (BM25({a: f"{a} {x}" for a, x in docs.items()}), docs)
        indice, docs = indices[t.versao_alvo]
        consulta = consulta_da_configuracao(t.left_context, t.right_context, cfg)
        saida.append([docs[a][:350] for a in indice.melhores(consulta, cfg["k"])])
    return saida
