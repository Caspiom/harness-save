"""Pool de especialistas com memória finita (Etapa C, C2).

Cada especialista é um backend (modelo-base + adaptador) com um tamanho em GB. O pool mantém um
conjunto residente dentro de um orçamento de memória: ``obter`` devolve o backend (hit) ou
carrega o pedido (miss), removendo antes os residentes que a política escolher até caber. Cada
carga e descarga tem o tempo medido, que é o custo central da política de residência.

Só biblioteca padrão; nenhum modelo é carregado aqui, quem cria o backend é a ``fabrica``.
"""

from __future__ import annotations

import threading
import time
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import Protocol

from save.backends.base import Backend


@dataclass(frozen=True, slots=True)
class Especialista:
    """Um especialista versionado: nome, tamanho em memória e como criar o backend."""

    nome: str
    tamanho_gb: float
    fabrica: Callable[[], Backend]
    """Devolve um backend ainda não carregado."""


@dataclass(slots=True)
class EstadoResidente:
    especialista: Especialista
    backend: Backend
    ultimo_uso: float
    usos: int
    custo_carga_ms: float
    """Tempo medido da última carga."""


class Politica(Protocol):
    def escolher_vitima(
        self, residentes: Mapping[str, EstadoResidente], necessario_gb: float
    ) -> str:
        """Nome de UM residente a remover."""
        ...


class LRU:
    """Remove o residente usado há mais tempo (desempate pelo nome)."""

    def escolher_vitima(
        self, residentes: Mapping[str, EstadoResidente], necessario_gb: float
    ) -> str:
        return min(residentes, key=lambda n: (residentes[n].ultimo_uso, n))


class Pool:
    """Residência de especialistas sob um orçamento de memória, com tempos de carga medidos."""

    def __init__(
        self,
        especialistas: Sequence[Especialista],
        *,
        orcamento_gb: float,
        politica: Politica | None = None,
        relogio: Callable[[], float] = time.perf_counter,
        registrar: Callable[[dict], None] | None = None,
    ) -> None:
        self._especialistas = {e.nome: e for e in especialistas}
        self.orcamento_gb = orcamento_gb
        self._politica = politica or LRU()
        self._relogio = relogio
        self._registrar = registrar
        self._residentes: dict[str, EstadoResidente] = {}
        self._trava = threading.RLock()
        self._hits = 0
        self._misses = 0
        self._remocoes = 0
        self._ms_carga = 0.0
        self._ms_descarga = 0.0

    @property
    def residentes(self) -> list[str]:
        with self._trava:
            return list(self._residentes)

    @property
    def memoria_usada_gb(self) -> float:
        with self._trava:
            return sum(r.especialista.tamanho_gb for r in self._residentes.values())

    def obter(self, nome: str) -> Backend:
        """Devolve o backend do especialista, carregando-o (e removendo outros) se preciso."""
        with self._trava:
            if nome not in self._especialistas:
                raise KeyError(nome)
            if nome in self._residentes:
                estado = self._residentes[nome]
                estado.ultimo_uso = self._relogio()
                estado.usos += 1
                self._hits += 1
                self._evento("hit", nome, 0.0, None, self._relogio())
                return estado.backend
            esp = self._especialistas[nome]
            if esp.tamanho_gb > self.orcamento_gb:
                raise ValueError(
                    f"{nome} ({esp.tamanho_gb} GB) não cabe no orçamento de {self.orcamento_gb} GB."
                )
            self._misses += 1
            while self.memoria_usada_gb + esp.tamanho_gb > self.orcamento_gb:
                vitima = self._politica.escolher_vitima(self._residentes, esp.tamanho_gb)
                self._descarregar(vitima, "remocao")
                self._remocoes += 1
            inicio = self._relogio()
            backend = esp.fabrica()
            carregar = getattr(backend, "carregar", None)
            if carregar is not None:
                carregar()
            ms = (self._relogio() - inicio) * 1000
            self._ms_carga += ms
            self._residentes[nome] = EstadoResidente(esp, backend, self._relogio(), 1, ms)
            self._evento("carga", nome, ms, None, inicio)
            return backend

    def descarregar(self, nome: str) -> None:
        """Descarrega um especialista residente; idempotente."""
        with self._trava:
            if nome in self._residentes:
                self._descarregar(nome, "manual")

    def descarregar_todos(self) -> None:
        with self._trava:
            for nome in list(self._residentes):
                self._descarregar(nome, "manual")

    def estatisticas(self) -> dict:
        with self._trava:
            return {
                "hits": self._hits,
                "misses": self._misses,
                "remocoes": self._remocoes,
                "ms_carga_total": self._ms_carga,
                "ms_descarga_total": self._ms_descarga,
            }

    def _descarregar(self, nome: str, motivo: str) -> None:
        estado = self._residentes[nome]
        inicio = self._relogio()
        estado.backend.descarregar()
        ms = (self._relogio() - inicio) * 1000
        self._ms_descarga += ms
        del self._residentes[nome]
        self._evento("descarga", nome, ms, motivo, inicio)

    def _evento(self, evento: str, nome: str, ms: float, motivo: str | None, ts: float) -> None:
        if self._registrar is None:
            return
        self._registrar(
            {
                "evento": evento,
                "especialista": nome,
                "ms": ms,
                "motivo": motivo,
                "residentes": list(self._residentes),
                "memoria_gb": self.memoria_usada_gb,
                "ts": ts,
            }
        )


def medir_trocas(pool: Pool, sequencia: Sequence[str]) -> list[dict]:
    """Percorre a sequência de pedidos e mede o tempo de cada passo (carga + remoções)."""
    saida = []
    for i, nome in enumerate(sequencia):
        hits_antes = pool.estatisticas()["hits"]
        inicio = pool._relogio()
        pool.obter(nome)
        ms = (pool._relogio() - inicio) * 1000
        saida.append(
            {
                "passo": i,
                "especialista": nome,
                "hit": pool.estatisticas()["hits"] > hits_antes,
                "ms": ms,
            }
        )
    return saida
