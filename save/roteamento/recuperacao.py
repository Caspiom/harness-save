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
