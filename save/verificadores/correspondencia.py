"""Verificador por correspondência estrutural (AST).

Para as tarefas do LibEvolutionEval (A7 em diante,
docs/04-plano-de-construcao.md): a completação gerada não é executada — é
comparada estruturalmente com o ``target`` de referência. A comparação é
sobre a árvore sintática (``ast``), não sobre texto bruto: ignora
diferenças cosméticas (espaços, estilo de aspas), mas exige a mesma
chamada (mesmo nome de API, mesmos argumentos, mesma ordem).

Princípio de segurança: o código gerado é não confiável (saída de modelo).
Este módulo só faz parse (``ast.parse``) — nunca usa ``eval``/``exec``,
então nenhum código gerado é executado.

``ok`` é decidido pela correspondência estrutural
(``verificar_correspondencia``); ``f1_api`` (``pontuar_f1_api``) é métrica
de apoio, comparável aos números publicados do LibEvolutionEval, e não
decide aprovação. Ver docs/03-convencoes.md ("Dois métodos de
verificação") e docs/DECISIONS.md (29/09/2026).
"""

from __future__ import annotations

import ast

from save.verificadores.base import ResultadoVerificacao

# Tamanho do resumo que entra no detalhe da reprovação.
_LIMITE_RESUMO = 200


def verificar_correspondencia(gerado: str, alvo: str) -> ResultadoVerificacao:
    """Compara a estrutura de ``gerado`` com o ``alvo`` de referência.

    ``alvo`` é sempre uma expressão Python válida (chamada de API).
    ``gerado`` é o texto extraído da resposta do modelo; se não for uma
    expressão válida sozinha, extrai-se a primeira expressão parseável.
    Aprovado somente se as duas árvores sintáticas forem idênticas.
    """
    expressao_alvo = _parsear_expressao(alvo)
    if expressao_alvo is None:
        raise ValueError("alvo deve ser uma expressão Python válida.")
    expressao_gerado = _parsear_expressao(gerado)
    if expressao_gerado is None:
        return ResultadoVerificacao(
            aprovado=False,
            motivo="sem_codigo",
            detalhe="nenhuma expressão parseável encontrada no texto gerado.",
        )
    if _dump(expressao_gerado) == _dump(expressao_alvo):
        return ResultadoVerificacao(aprovado=True)
    return ResultadoVerificacao(
        aprovado=False,
        motivo="correspondencia_falhou",
        detalhe=f"gerado {_resumo(expressao_gerado)} != alvo {_resumo(expressao_alvo)}.",
    )


def pontuar_f1_api(gerado: str, alvo: str) -> float:
    """F1 da sobreposição entre as chamadas de API de ``gerado`` e ``alvo``.

    Cada chamada vira um "saco de componentes": o nome pontuado da função
    chamada mais cada argumento — posicionais pela posição, nomeados pelo
    nome, valores normalizados por ``ast.dump``. Métrica de apoio: não
    decide aprovação (docs/03-convencoes.md).
    """
    expressao_gerado = _parsear_expressao(gerado)
    expressao_alvo = _parsear_expressao(alvo)
    if expressao_gerado is None or expressao_alvo is None:
        return 0.0
    sacos = (_componentes_chamada(expressao_gerado), _componentes_chamada(expressao_alvo))
    if not sacos[0] or not sacos[1]:
        return 0.0
    intersecao = len(sacos[0] & sacos[1])
    if intersecao == 0:
        return 0.0
    precisao = intersecao / len(sacos[0])
    revocacao = intersecao / len(sacos[1])
    return 2 * precisao * revocacao / (precisao + revocacao)


def _parsear_expressao(texto: str) -> ast.expr | None:
    """Extrai a primeira expressão parseável de ``texto``.

    Tenta primeiro parsear o texto inteiro como expressão; se não for,
    parseia como programa e pega a primeira statement que for expressão.
    Cercas de markdown (```...```) são removidas se presentes — quem chama
    normalmente já extrai o texto, mas o modelo às vezes devolve a cerca
    junto. Devolve None se não houver nada parseável.
    """
    for candidato in (texto, _sem_cercas(texto)):
        if not candidato.strip():
            continue
        # ``gerado`` é entrada não confiável: qualquer falha de parse —
        # SyntaxError (texto malformado), ValueError (byte nulo) ou
        # RecursionError (aninhamento profundo) — vira "nada parseável",
        # nunca uma exceção propagada. Por isso o except é amplo.
        try:
            return ast.parse(candidato, mode="eval").body
        except Exception:
            pass
        try:
            arvore = ast.parse(candidato, mode="exec")
        except Exception:
            continue
        for no in arvore.body:
            if isinstance(no, ast.Expr):
                return no.value
    return None


def _sem_cercas(texto: str) -> str:
    """Remove cercas de markdown (```lang ... ```) se presentes."""
    linhas = texto.strip().splitlines()
    if linhas and linhas[0].lstrip().startswith("```"):
        linhas = linhas[1:]
    if linhas and linhas[-1].strip() == "```":
        linhas = linhas[:-1]
    return "\n".join(linhas)


def _componentes_chamada(expressao: ast.expr) -> set[tuple[str, str]]:
    """Saco de componentes de uma chamada de API: nome pontuado + argumentos.

    Posicionais são chaveados pela posição, nomeados pelo nome; os valores
    são normalizados por ``ast.dump``. Vazio se a expressão não for uma
    chamada com nome pontuado resolúvel.
    """
    if not isinstance(expressao, ast.Call):
        return set()
    nome = _nome_pontuado(expressao.func)
    if nome is None:
        return set()
    componentes = {("func", nome)}
    for posicao, argumento in enumerate(expressao.args):
        componentes.add((f"pos:{posicao}", _dump(argumento)))
    for palavra in expressao.keywords:
        # palavra.arg é None só em **kwargs, que não tem nome para chavear.
        if palavra.arg is not None:
            componentes.add((f"kw:{palavra.arg}", _dump(palavra.value)))
    return componentes


def _nome_pontuado(func: ast.expr) -> str | None:
    """Nome pontuado da função/metodo chamado (ex.: ``torch.linalg.eig``)."""
    partes: list[str] = []
    no: ast.expr = func
    while isinstance(no, ast.Attribute):
        partes.append(no.attr)
        no = no.value
    if isinstance(no, ast.Name):
        partes.append(no.id)
        return ".".join(reversed(partes))
    return None


def _dump(no: ast.AST) -> str:
    """Representação estrutural do nó (ignora espaços e estilo de aspas)."""
    return ast.dump(no, annotate_fields=False)


def _resumo(no: ast.AST, limite: int = _LIMITE_RESUMO) -> str:
    """Resumo legível do nó, truncado a ``limite`` caracteres."""
    texto = ast.unparse(no)
    return texto if len(texto) <= limite else texto[:limite] + "..."
