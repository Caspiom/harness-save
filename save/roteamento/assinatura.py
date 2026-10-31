"""Validade de uma resposta pela assinatura da API.

Plano: docs/PLANO-fixacao-e-filtro-2026-10-30.md.

Sem gabarito: usa só a assinatura que vem na documentação. Uma resposta é inválida se a primeira
chamada usa outro nome de API, um argumento nomeado que a assinatura não aceita ou mais argumentos
posicionais do que a assinatura comporta. Assinaturas truncadas ou respostas que não são chamadas
analisáveis ficam sem filtro (aceitas).
"""

from __future__ import annotations

import ast
from dataclasses import dataclass


@dataclass
class Assinatura:
    nome: str
    posicionais: list[str]
    nomeados: set[str]
    aceita_args: bool
    aceita_kwargs: bool


def _par_aberto(texto: str, ini: int) -> int | None:
    pilha = 0
    for i in range(ini, len(texto)):
        if texto[i] in "([{":
            pilha += 1
        elif texto[i] in ")]}":
            pilha -= 1
            if pilha == 0:
                return i
    return None


def _dividir(parametros: str) -> list[str]:
    partes, atual, pilha = [], "", 0
    for ch in parametros:
        if ch in "([{":
            pilha += 1
        elif ch in ")]}":
            pilha -= 1
        if ch == "," and pilha == 0:
            partes.append(atual.strip())
            atual = ""
        else:
            atual += ch
    if atual.strip():
        partes.append(atual.strip())
    return partes


def ler_assinatura(observacao: str) -> Assinatura | None:
    """Assinatura no início da observação (assinatura + descrição); None se truncada ou ilegível."""
    ini = observacao.find("(")
    if ini < 0:
        return None
    fim = _par_aberto(observacao, ini)
    if fim is None:
        return None
    nome = observacao[:ini].strip().rsplit(".", 1)[-1]
    if not nome.isidentifier():
        return None
    posicionais: list[str] = []
    nomeados: set[str] = set()
    aceita_args = aceita_kwargs = False
    so_nomeados = False
    for p in _dividir(observacao[ini + 1 : fim]):
        if p == "/":
            continue
        if p == "*":
            so_nomeados = True
            continue
        if p.startswith("**"):
            aceita_kwargs = True
            continue
        if p.startswith("*"):
            aceita_args = True
            so_nomeados = True
            continue
        n = p.split("=")[0].split(":")[0].strip()
        if not n.isidentifier():
            return None
        nomeados.add(n)
        if not so_nomeados:
            posicionais.append(n)
    return Assinatura(nome, posicionais, nomeados, aceita_args, aceita_kwargs)


def valida(resposta: str, observacao: str) -> bool | None:
    """True/False pela assinatura; None quando o filtro não se aplica (a resposta é aceita)."""
    assinatura = ler_assinatura(observacao)
    if assinatura is None:
        return None
    try:
        arvore = ast.parse(resposta.strip(), mode="eval").body
    except (SyntaxError, ValueError):
        return None
    if not isinstance(arvore, ast.Call):
        return None
    f = arvore.func
    chamador = f.attr if isinstance(f, ast.Attribute) else f.id if isinstance(f, ast.Name) else None
    if chamador is None:
        return None
    if chamador != assinatura.nome:
        return False
    for k in arvore.keywords:
        if k.arg is not None and k.arg not in assinatura.nomeados and not assinatura.aceita_kwargs:
            return False
    n_pos = sum(not isinstance(a, ast.Starred) for a in arvore.args)
    return not (n_pos > len(assinatura.posicionais) and not assinatura.aceita_args)


def escolher(gulosa: str, amostras: list[tuple[str, float]], observacao: str) -> str:
    """Entre as respostas válidas, a de maior autopontuação; se nenhuma for válida, a gulosa.

    ``amostras`` deve incluir a resposta gulosa (com a sua autopontuação) além das amostradas.
    """
    validas = [(r, s) for r, s in amostras if valida(r, observacao) is not False]
    if not validas:
        return gulosa
    return max(validas, key=lambda rs: rs[1])[0]
