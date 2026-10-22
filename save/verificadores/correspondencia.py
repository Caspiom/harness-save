"""Verificador por correspondência estrutural (AST).

Para as tarefas do LibEvolutionEval (A7 em diante,
docs/04-plano-de-construcao.md): a completação gerada não é executada — a
chamada de API de referência (``target``) é procurada dentro do código
gerado, comparada estruturalmente. A comparação é sobre a árvore sintática
(``ast``), não sobre texto bruto: ignora diferenças cosméticas (espaços,
estilo de aspas), mas exige a mesma chamada (mesmo nome de API, mesmos
argumentos, mesma ordem).

``ok`` é ``True`` quando o código gerado **contém** uma subexpressão com a
mesma estrutura do ``target``, em qualquer posição — nua, do lado direito de
uma atribuição, dentro de uma expressão maior, ou cercada por outro código.
Isso porque os braços são modelos de *chat* (não completação FIM crua): eles
naturalmente embrulham a resposta em ``x = ...``, comentários ou prosa. O que
o experimento mede é se o modelo usou a API certa da versão-alvo — não o
formato em que a devolveu. Ver docs/DECISIONS.md (30/09/2026).

Princípio de segurança: o código gerado é não confiável (saída de modelo).
Este módulo só faz parse (``ast.parse``) — nunca usa ``eval``/``exec``,
então nenhum código gerado é executado.

``f1_api`` (``pontuar_f1_api``) é métrica de apoio, comparável aos números
publicados do LibEvolutionEval, e não decide aprovação. Ver
docs/03-convencoes.md ("Dois métodos de verificação") e docs/DECISIONS.md.
"""

from __future__ import annotations

import ast
import textwrap

from save.verificadores.base import ResultadoVerificacao

# Tamanho do resumo que entra no detalhe da reprovação.
_LIMITE_RESUMO = 200


def verificar_correspondencia(gerado: str, alvo: str) -> ResultadoVerificacao:
    """Procura a chamada-alvo dentro do código ``gerado``.

    ``alvo`` é sempre uma expressão Python válida (a chamada de API de
    referência). ``gerado`` é o texto extraído da resposta do modelo, que
    pode conter a chamada embrulhada em atribuição, contexto ou prosa.
    Aprovado quando alguma subexpressão de ``gerado`` tem estrutura idêntica
    à do ``alvo`` (mesmo nome pontuado, mesmos argumentos, mesma ordem),
    ignorando só o cosmético (espaço, aspas).
    """
    no_alvo = _parsear_expressao(alvo)
    if no_alvo is None:
        raise ValueError("alvo deve ser uma expressão Python válida.")

    expressoes = _expressoes_do_texto(gerado)
    if expressoes is None:
        # Nada parseável no texto gerado — nem prosa recuperável.
        return ResultadoVerificacao(
            aprovado=False,
            motivo="sem_codigo",
            detalhe="nenhum código parseável encontrado no texto gerado.",
        )

    dump_alvo = _dump(no_alvo)
    if any(_dump(no) == dump_alvo for no in expressoes):
        return ResultadoVerificacao(aprovado=True)

    representante = _representante(expressoes, no_alvo)
    return ResultadoVerificacao(
        aprovado=False,
        motivo="correspondencia_falhou",
        detalhe=f"gerado {representante} != alvo {_resumo(no_alvo)}.",
    )


def pontuar_f1_api(gerado: str, alvo: str) -> float:
    """F1 da sobreposição entre a melhor chamada de ``gerado`` e a do ``alvo``.

    Cada chamada vira um "saco de componentes": o nome pontuado da função
    chamada mais cada argumento — posicionais pela posição, nomeados pelo
    nome, valores normalizados por ``ast.dump``. Entre todas as chamadas do
    código gerado, devolve o maior F1 contra a chamada-alvo. Métrica de
    apoio: não decide aprovação (docs/03-convencoes.md).
    """
    no_alvo = _parsear_expressao(alvo)
    if no_alvo is None:
        return 0.0
    saco_alvo = _componentes_chamada(no_alvo)
    if not saco_alvo:
        return 0.0

    expressoes = _expressoes_do_texto(gerado)
    if expressoes is None:
        return 0.0

    melhor = 0.0
    for no in expressoes:
        saco = _componentes_chamada(no)
        if not saco:
            continue
        intersecao = len(saco & saco_alvo)
        if intersecao == 0:
            continue
        precisao = intersecao / len(saco)
        revocacao = intersecao / len(saco_alvo)
        f1 = 2 * precisao * revocacao / (precisao + revocacao)
        if f1 > melhor:
            melhor = f1
    return melhor


def _expressoes_do_texto(texto: str) -> list[ast.expr] | None:
    """Todas as subexpressões parseáveis do ``texto`` gerado.

    Junta as expressões de cada fonte candidata (o texto, sem cercas de
    markdown, e — se nenhuma dessas parsear — a maior fatia recuperável
    depois de descartar linhas de prosa do começo). Devolve ``None`` se nada
    for parseável: aí não há código, e quem chama reprova com ``sem_codigo``.
    """
    nos: list[ast.expr] = []
    achou = False
    for codigo in _fontes_candidatas(texto):
        arvore = _parsear_programa(codigo)
        if arvore is None:
            continue
        achou = True
        for no in ast.walk(arvore):
            if isinstance(no, ast.expr):
                nos.append(no)
    return nos if achou else None


def _fontes_candidatas(texto: str) -> list[str]:
    """Fontes de código a tentar parsear, sem duplicatas.

    Ordem: o texto cru, o texto sem cercas de markdown, e — para cada um que
    não parseie inteiro — fatias recuperáveis, todas opcionais e só incluídas
    se de fato parseiam:

    * a maior fatia depois de descartar linhas do começo (recupera
      "Claro! Use:\\n<código>");
    * a 1ª linha mais o resto reindentado: um modelo que completa no ``<CURSOR>``
      põe a 1ª linha na posição do cursor e as seguintes no nível do bloco, o
      que dá "unexpected indent" no texto inteiro (falso negativo medido em
      21/10/2026, tarefas 20 e 25);
    * a maior fatia depois de descartar linhas do fim;
    * cada linha isolada (a chamada pode estar numa linha própria de um bloco
      incompleto, como ``finally:`` sem ``try``).

    Como a aprovação é "existe uma subexpressão com a estrutura do alvo",
    candidatas a mais só podem aprovar quando a chamada literal está no texto
    gerado; nunca aprovam uma chamada com argumento ou nome diferente.
    """
    candidatas: list[str] = []

    def adicionar(fonte: str) -> None:
        fonte = fonte.strip()
        if fonte and fonte not in candidatas:
            candidatas.append(fonte)

    for base in (texto, _sem_cercas(texto)):
        base = base.strip()
        if not base:
            continue
        if _parsear_programa(base) is not None:
            adicionar(base)
            continue
        # Não parseia inteiro: tenta recuperar uma fatia que parseie.
        linhas = base.splitlines()
        # (a) descarta linhas do começo até parsear.
        for i in range(1, len(linhas)):
            fatia = "\n".join(linhas[i:]).strip()
            if fatia and _parsear_programa(fatia) is not None:
                adicionar(fatia)
                break
        # (b) 1ª linha + resto reindentado (completação no meio de um bloco).
        if len(linhas) > 1:
            resto = textwrap.dedent("\n".join(linhas[1:]))
            reindentado = f"{linhas[0].strip()}\n{resto}".strip()
            if _parsear_programa(reindentado) is not None:
                adicionar(reindentado)
        # (c) descarta linhas do fim até parsear.
        for j in range(len(linhas) - 1, 0, -1):
            fatia = textwrap.dedent("\n".join(linhas[:j])).strip()
            if fatia and _parsear_programa(fatia) is not None:
                adicionar(fatia)
                break
        # (d) cada linha isolada que parseie sozinha.
        for linha in linhas:
            if linha.strip() and _parsear_programa(linha.strip()) is not None:
                adicionar(linha)
    return candidatas


def _parsear_programa(codigo: str) -> ast.Module | None:
    """Parseia ``codigo`` como programa (modo exec). ``None`` se não parsear.

    Entrada não confiável: qualquer falha de parse — ``SyntaxError`` (texto
    malformado), ``ValueError`` (byte nulo) ou ``RecursionError``
    (aninhamento profundo) — vira ``None``, nunca uma exceção propagada. Por
    isso o ``except`` é amplo.
    """
    if not codigo.strip():
        return None
    try:
        return ast.parse(codigo, mode="exec")
    except Exception:
        return None


def _parsear_expressao(texto: str) -> ast.expr | None:
    """Extrai a primeira expressão parseável de ``texto`` (usado no alvo).

    O ``alvo`` é sempre uma expressão limpa; esta função tolera, ainda
    assim, que venha como statement. Cercas de markdown são removidas se
    presentes. Devolve ``None`` se não houver nada parseável.
    """
    for candidato in (texto, _sem_cercas(texto)):
        if not candidato.strip():
            continue
        try:
            return ast.parse(candidato, mode="eval").body
        except Exception:
            pass
        arvore = _parsear_programa(candidato)
        if arvore is None:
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


def _representante(expressoes: list[ast.expr], no_alvo: ast.expr) -> str:
    """Escolhe a expressão gerada mais parecida com o alvo, para o detalhe.

    Prefere a chamada de API com maior sobreposição de componentes; se não
    houver nenhuma chamada, usa a primeira expressão. Serve só para a
    mensagem de reprovação ser legível — não influencia ``ok``.
    """
    saco_alvo = _componentes_chamada(no_alvo)
    melhor_no: ast.expr | None = None
    melhor_pontos = -1
    for no in expressoes:
        saco = _componentes_chamada(no)
        if not saco:
            continue
        pontos = len(saco & saco_alvo)
        if pontos > melhor_pontos:
            melhor_pontos = pontos
            melhor_no = no
    if melhor_no is None:
        melhor_no = expressoes[0] if expressoes else no_alvo
    return _resumo(melhor_no)


def _dump(no: ast.AST) -> str:
    """Representação estrutural do nó (ignora espaços e estilo de aspas)."""
    return ast.dump(no, annotate_fields=False)


def _resumo(no: ast.AST, limite: int = _LIMITE_RESUMO) -> str:
    """Resumo legível do nó, truncado a ``limite`` caracteres."""
    texto = ast.unparse(no)
    return texto if len(texto) <= limite else texto[:limite] + "..."
