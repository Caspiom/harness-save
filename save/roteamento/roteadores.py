"""Roteadores sem gabarito (plano docs/PLANO-roteador-2026-10-30.md).

Todos decidem só pelas respostas e pelas pontuações dos modelos; o desfecho no verificador
é consultado apenas depois, para medir. Estruturas: ``cand[modelo][tarefa]`` (resposta normalizada),
``auto[modelo][tarefa]`` (autopontuação), ``cruz[modelo_pontuador][tarefa][modelo_autor]``.
"""

from __future__ import annotations

from collections import Counter

PRIORIDADE = (
    "7b",
    "3b",
    "1_5b",
    "0_5b",
)  # decrescente por tarefas resolvidas no dev (23, 22, 19, 13)
ORDEM_CASCATA = ("0_5b", "1_5b", "3b", "7b")
GRADE_TAU = (-0.05, -0.1, -0.2, -0.3, -0.5, -1.0)


def normalizar(codigo: str) -> str:
    """Primeira expressão (até fechar o primeiro delimitador aberto) com espaços colapsados."""
    s = codigo.strip()
    abre, fecha, pilha, iniciou = "([{", ")]}", 0, False
    for i, ch in enumerate(s):
        if ch in abre:
            pilha += 1
            iniciou = True
        elif ch in fecha:
            pilha -= 1
        if iniciou and pilha <= 0:
            s = s[: i + 1]
            break
    else:
        s = s.splitlines()[0] if s else s
    return " ".join(s.split())


def _prioridade(m: str) -> int:
    return PRIORIDADE.index(m)


def r1_voto(tarefa: str, cand: dict) -> str:
    contagem = Counter(cand[m][tarefa] for m in PRIORIDADE)
    melhor = max(contagem.values())
    for m in PRIORIDADE:  # empate: o de maior prioridade entre os que têm a maior contagem
        if contagem[cand[m][tarefa]] == melhor:
            return m
    raise AssertionError


def r2_confianca(tarefa: str, auto: dict) -> str:
    return max(PRIORIDADE, key=lambda m: (auto[m][tarefa], -_prioridade(m)))


def r3_cascata(tarefa: str, auto: dict, tau: float) -> tuple[str, list[str]]:
    rodaram: list[str] = []
    for m in ORDEM_CASCATA:
        rodaram.append(m)
        if auto[m][tarefa] >= tau:
            return m, rodaram
    return "7b", rodaram


def r4_cruzada(tarefa: str, cand: dict, cruz: dict) -> str:
    por_resposta: dict[str, list[float]] = {}
    autor: dict[str, str] = {}
    for m in (
        PRIORIDADE
    ):  # percorre por prioridade: o primeiro autor de cada resposta é o de maior prioridade
        r = cand[m][tarefa]
        if r not in autor:
            autor[r] = m
            por_resposta[r] = [cruz[mp][tarefa][m] for mp in PRIORIDADE]
    melhor = max(por_resposta, key=lambda r: (sum(por_resposta[r]) / 4, -_prioridade(autor[r])))
    return autor[melhor]


def escolher_tau(tarefas: list[str], auto: dict, ok: dict) -> float:
    """τ do dev: mais tarefas resolvidas; empate, o menor τ (menor custo)."""
    melhor_tau, melhor = None, -1
    for tau in GRADE_TAU:
        acertos = sum(ok[r3_cascata(t, auto, tau)[0]][t] for t in tarefas)
        if acertos > melhor or (acertos == melhor and tau < melhor_tau):
            melhor, melhor_tau = acertos, tau
    assert melhor_tau is not None
    return melhor_tau


def auroc(pontuacoes: list[float], acertos: list[bool]) -> float | None:
    """Área sob a curva ROC (probabilidade de um acerto ter pontuação maior que um erro)."""
    pos = [p for p, a in zip(pontuacoes, acertos, strict=True) if a]
    neg = [p for p, a in zip(pontuacoes, acertos, strict=True) if not a]
    if not pos or not neg:
        return None
    ganhos = sum((p > n) + 0.5 * (p == n) for p in pos for n in neg)
    return ganhos / (len(pos) * len(neg))
