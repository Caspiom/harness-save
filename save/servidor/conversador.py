"""Conversador (Etapa C, C6): delega ao especialista por A2A, revisa e escala à fronteira.

O conversador não gera texto: é determinístico. Escolhe o especialista pela versão do pedido,
delega por A2A, **revisa** a resposta (Python que passa em ``ast.parse``) e escala ao modelo de
fronteira quando a confiança do especialista fica abaixo do limiar ou a revisão reprova. Registra,
por pedido, a origem da resposta e a sobrecarga de orquestração (tempo fora do especialista e
bytes trocados).
"""

from __future__ import annotations

import ast
import re
import time
from collections.abc import Callable
from dataclasses import dataclass

from save.servidor.a2a import ClienteA2A

_CERCA = re.compile(r"```(?:python)?\n(.*?)```", re.DOTALL)


def codigo_valido(texto: str) -> bool:
    """Revisão determinística: o texto (ou o bloco cercado) tem de ser Python válido."""
    m = _CERCA.search(texto)
    fonte = (m.group(1) if m else texto).strip()
    if not fonte:
        return False
    try:
        ast.parse(fonte)
    except SyntaxError:
        return False
    return True


@dataclass(frozen=True, slots=True)
class Resultado:
    texto: str
    origem: str  # "local" | "fronteira"
    motivo_escalada: str | None  # None | "confianca" | "revisao" | "sem_especialista" | "erro_a2a"
    confianca: float | None
    ms_total: float
    ms_especialista: float
    ms_confianca: float
    ms_orquestracao: float
    bytes_enviados: int
    bytes_recebidos: int


class Conversador:
    def __init__(
        self,
        especialistas: dict[str, ClienteA2A],
        fronteira: Callable[[str, dict], str],
        *,
        limiar: float,
        revisar: Callable[[str], bool] = codigo_valido,
    ) -> None:
        self.especialistas, self.fronteira, self.limiar, self.revisar = (
            especialistas,
            fronteira,
            limiar,
            revisar,
        )

    def atender(self, texto: str, *, versao: str, metadata: dict | None = None) -> Resultado:
        meta = metadata or {}
        t0 = time.perf_counter()
        cliente = self.especialistas.get(versao)
        if cliente is None:
            return self._escalar(texto, meta, "sem_especialista", None, t0, 0.0, 0.0, 0, 0)
        try:
            resp, env, rec = cliente.enviar(texto, meta)
        except Exception:  # noqa: BLE001
            return self._escalar(texto, meta, "erro_a2a", None, t0, 0.0, 0.0, 0, 0)
        if "error" in resp:
            return self._escalar(texto, meta, "erro_a2a", None, t0, 0.0, 0.0, env, rec)
        res = resp["result"]
        local = res["parts"][0]["text"]
        md = res.get("metadata", {})
        confianca = md.get("confianca")
        ms_esp, ms_conf = float(md.get("ms_geracao", 0)), float(md.get("ms_confianca", 0))
        if confianca is None or confianca < self.limiar:
            return self._escalar(texto, meta, "confianca", confianca, t0, ms_esp, ms_conf, env, rec)
        if not self.revisar(local):
            return self._escalar(texto, meta, "revisao", confianca, t0, ms_esp, ms_conf, env, rec)
        total = (time.perf_counter() - t0) * 1000
        return Resultado(
            local,
            "local",
            None,
            confianca,
            total,
            ms_esp,
            ms_conf,
            total - ms_esp - ms_conf,
            env,
            rec,
        )

    def _escalar(self, texto, meta, motivo, confianca, t0, ms_esp, ms_conf, env, rec) -> Resultado:
        antes = (time.perf_counter() - t0) * 1000
        t1 = time.perf_counter()
        saida = self.fronteira(texto, meta)
        ms_front = (time.perf_counter() - t1) * 1000
        total = antes + ms_front
        return Resultado(
            saida,
            "fronteira",
            motivo,
            confianca,
            total,
            ms_esp,
            ms_conf,
            antes - ms_esp - ms_conf,
            env,
            rec,
        )
