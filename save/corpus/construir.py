"""Construção do corpus piloto versionado (plano docs/PLANO-corpus-piloto-2026-10-30.md).

Fontes: S1 (exemplos ``>>>`` dos docstrings de ``torch/`` numa marca de versão) e S2
(chamadas de API no código de ``torch/``). Cada candidato é uma chamada de API documentada
naquela versão, mascarada: ``left_context``, ``target``, ``right_context`` e a documentação
(assinatura + descrição) do arquivo de API da versão. A decontaminação remove tudo que
compartilhe trechos de 30 tokens com o dev (1.10.0) ou a avaliação (2.0.0).
"""

from __future__ import annotations

import ast
import json
import random
import re
import tarfile
from collections import Counter, defaultdict
from collections.abc import Iterator
from pathlib import Path

VERSOES = ("0.4.0", "1.1.0", "1.2.0", "1.4.0", "1.6.0", "1.8.0", "1.12.0", "1.13.0")
ALIAS_PADRAO = {
    "torch": "torch",
    "nn": "torch.nn",
    "F": "torch.nn.functional",
    "optim": "torch.optim",
}
MAX_ESQ, MAX_DIR = 6000, 1500
MAX_POR_API, POR_VERSAO_FONTE = 5, 250
LIMITE_DOC = 500
_TOKEN = re.compile(r"\w+|[^\w\s]")


def tokens(texto: str) -> list[str]:
    return _TOKEN.findall(texto)


def carregar_docs(cache: Path, versao: str, limite: int = LIMITE_DOC) -> dict[str, str]:
    """API -> documentação (assinatura + descrição, truncada), da versão."""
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
            texto = f"{d.get('Signature', '')}\n\n{d.get('Detailed_Description', '')}"
            docs[chave] = texto[:limite]
    return docs


def mapa_imports(arvore: ast.AST) -> dict[str, str]:
    mapa: dict[str, str] = {}
    for n in ast.walk(arvore):
        if isinstance(n, ast.Import):
            for a in n.names:
                mapa[a.asname or a.name.split(".")[0]] = (
                    a.name if a.asname else a.name.split(".")[0]
                )
        elif isinstance(n, ast.ImportFrom) and n.module and n.level == 0:
            for a in n.names:
                mapa[a.asname or a.name] = f"{n.module}.{a.name}"
    return mapa


def nome_pontilhado(no: ast.expr, mapa: dict[str, str]) -> str | None:
    partes: list[str] = []
    while isinstance(no, ast.Attribute):
        partes.append(no.attr)
        no = no.value
    if not isinstance(no, ast.Name):
        return None
    base = mapa.get(no.id)
    if base is None:
        return None
    return ".".join([base, *reversed(partes)])


def _deslocamentos(codigo: str) -> list[int]:
    acumulado, total = [], 0
    for linha in codigo.splitlines(keepends=True):
        acumulado.append(total)
        total += len(linha)
    return acumulado


def _offset(codigo: str, desloc: list[int], linha: int, col_bytes: int) -> int:
    texto = codigo.splitlines(keepends=True)[linha - 1]
    return desloc[linha - 1] + len(texto.encode("utf-8")[:col_bytes].decode("utf-8", "ignore"))


def candidatos_do_codigo(
    codigo: str, docs: dict[str, str], mapa_extra: dict[str, str] | None = None
) -> Iterator[dict]:
    """Chamadas de API documentadas no código: (esquerda, alvo, direita, api, doc)."""
    try:
        arvore = ast.parse(codigo)
    except (SyntaxError, ValueError, RecursionError):
        return
    mapa = {**(mapa_extra or {}), **mapa_imports(arvore)}
    desloc = _deslocamentos(codigo)
    for no in ast.walk(arvore):
        if not isinstance(no, ast.Call) or no.end_lineno is None or no.end_col_offset is None:
            continue
        api = nome_pontilhado(no.func, mapa)
        if api is None or api not in docs:
            continue
        ini = _offset(codigo, desloc, no.lineno, no.col_offset)
        fim = _offset(codigo, desloc, no.end_lineno, no.end_col_offset)
        alvo = codigo[ini:fim]
        if not 8 <= len(alvo) <= 200 or alvo.count("\n") > 2:
            continue
        yield {
            "left_context": codigo[max(0, ini - MAX_ESQ) : ini],
            "target": alvo,
            "right_context": codigo[fim : fim + MAX_DIR],
            "api": api,
            "observacao": docs[api],
        }


def exemplos_de_docstrings(arvore: ast.AST) -> Iterator[str]:
    """Trechos de código dos blocos ``>>>`` dos docstrings."""
    for no in ast.walk(arvore):
        if not isinstance(no, ast.FunctionDef | ast.ClassDef | ast.AsyncFunctionDef | ast.Module):
            continue
        doc = ast.get_docstring(no, clean=True)
        if not doc or ">>>" not in doc:
            continue
        bloco: list[str] = []
        for linha in [*doc.splitlines(), ""]:
            s = linha.strip()
            if s.startswith(">>>") or s.startswith("..."):
                bloco.append(s[4:] if len(s) > 3 else "")
            else:
                if bloco:
                    yield "\n".join(bloco) + "\n"
                bloco = []


def arquivos_torch(tarball: Path) -> Iterator[tuple[str, str]]:
    """(caminho, texto) dos .py sob ``torch/`` do tarball, sem diretórios de testes."""
    with tarfile.open(tarball) as tar:
        for m in tar:
            if not m.isfile() or not m.name.endswith(".py"):
                continue
            rel = m.name.split("/", 1)[1] if "/" in m.name else m.name
            segmentos = rel.split("/")
            if segmentos[0] != "torch" or any(x in ("test", "tests") for x in segmentos):
                continue
            f = tar.extractfile(m)
            if f is not None:
                yield m.name, f.read().decode("utf-8", "ignore")


def candidatos_da_versao(versao: str, cache: Path, tarball: Path) -> tuple[list[dict], list[dict]]:
    docs = carregar_docs(cache, versao)
    s1: list[dict] = []
    s2: list[dict] = []
    for caminho, texto in arquivos_torch(tarball):
        try:
            arvore = ast.parse(texto)
        except (SyntaxError, ValueError, RecursionError):
            continue
        for c in candidatos_do_codigo(texto, docs):
            s2.append({**c, "fonte": "S2", "versao": versao, "arquivo": caminho})
        for trecho in exemplos_de_docstrings(arvore):
            for c in candidatos_do_codigo(trecho, docs, ALIAS_PADRAO):
                s1.append({**c, "fonte": "S1", "versao": versao, "arquivo": caminho})
    return s1, s2


def amostrar(candidatos: list[dict], semente: str, limite: int = POR_VERSAO_FONTE) -> list[dict]:
    """Sem duplicatas, no máximo MAX_POR_API por API e POR_VERSAO_FONTE por versão e fonte."""
    rng = random.Random(semente)
    rng.shuffle(candidatos)
    vistos: set[tuple[str, str]] = set()
    por_api: Counter[str] = Counter()
    saida: list[dict] = []
    for c in candidatos:
        chave = (c["target"], c["left_context"][-200:])
        if chave in vistos or por_api[c["api"]] >= MAX_POR_API:
            continue
        vistos.add(chave)
        por_api[c["api"]] += 1
        saida.append(c)
        if len(saida) >= limite:
            break
    return saida


def conjunto_de_contaminacao(cache: Path) -> tuple[set[int], set[int], set[str]]:
    """Trechos de 30 e de 15 tokens e alvos normalizados do dev (1.10.0) e da avaliação (2.0.0)."""
    g30: set[int] = set()
    g15: set[int] = set()
    alvos: set[str] = set()
    with tarfile.open(cache / "pytorch_eval_examples.tar.gz") as tar:
        for versao in ("1_10_0", "2_0_0"):
            membro = tar.extractfile(f"torch_hard_introduced_or_deprecated/v_{versao}.jsonl")
            assert membro is not None
            for linha in membro.read().decode("utf-8").splitlines():
                if not linha.strip():
                    continue
                e = json.loads(linha)
                tk = tokens(e["left_context"] + e["target"] + e["right_context"])
                for i in range(len(tk) - 29):
                    g30.add(hash(tuple(tk[i : i + 30])))
                for i in range(len(tk) - 14):
                    g15.add(hash(tuple(tk[i : i + 15])))
                alvos.add(" ".join(tokens(e["target"])))
    return g30, g15, alvos


def contaminado(c: dict, g30: set[int], g15: set[int], alvos: set[str]) -> str | None:
    esq, alvo, dire = (
        tokens(c["left_context"][-400:])[-20:],
        tokens(c["target"]),
        tokens(c["right_context"][:300])[:20],
    )
    janela = esq + alvo + dire
    if any(hash(tuple(janela[i : i + 30])) in g30 for i in range(len(janela) - 29)):
        return "trecho_30"
    if " ".join(alvo) in alvos and any(
        hash(tuple(janela[i : i + 15])) in g15 for i in range(len(janela) - 14)
    ):
        return "alvo_igual_com_contexto_15"
    return None


def construir(cache: Path, brutos: Path, saida: Path) -> dict:
    g30, g15, alvos = conjunto_de_contaminacao(cache)
    finais: list[dict] = []
    manifesto: dict = {
        "versoes": list(VERSOES),
        "por_versao_fonte": {},
        "removidos": defaultdict(int),
    }
    removidos: list[dict] = []
    for versao in VERSOES:
        s1, s2 = candidatos_da_versao(versao, cache, brutos / f"pytorch-v{versao}.tar.gz")
        for fonte, cands in (("S1", s1), ("S2", s2)):
            limpos = []
            for c in cands:
                motivo = contaminado(c, g30, g15, alvos)
                if motivo:
                    manifesto["removidos"][f"{fonte}/{motivo}"] += 1
                    removidos.append(
                        {
                            "fonte": fonte,
                            "versao": versao,
                            "api": c["api"],
                            "arquivo": c["arquivo"],
                            "motivo": motivo,
                        }
                    )
                else:
                    limpos.append(c)
            escolhidos = amostrar(limpos, f"{fonte}-{versao}")
            manifesto["por_versao_fonte"][f"{versao}/{fonte}"] = {
                "candidatos": len(cands),
                "apos_decontaminacao": len(limpos),
                "escolhidos": len(escolhidos),
            }
            finais.extend(escolhidos)
    saida.mkdir(parents=True, exist_ok=True)
    (saida / "corpus.jsonl").write_text(
        "\n".join(json.dumps(c, ensure_ascii=False) for c in finais) + "\n"
    )
    (saida / "removidos.jsonl").write_text(
        "\n".join(json.dumps(r, ensure_ascii=False) for r in removidos) + "\n"
    )
    manifesto["total"] = len(finais)
    manifesto["removidos"] = dict(manifesto["removidos"])
    (saida / "manifesto.json").write_text(json.dumps(manifesto, ensure_ascii=False, indent=1))
    return manifesto


def tarefas_do_corpus(caminho: str | Path) -> list:
    """Linhas do corpus como ``Tarefa`` (formato FIM com documentação), para o treino."""
    from save.experimentos.passo_zero_versao import Tarefa

    tarefas = []
    for i, linha in enumerate(Path(caminho).read_text().splitlines()):
        if not linha.strip():
            continue
        r = json.loads(linha)
        tarefas.append(
            Tarefa(
                id_tarefa=f"corpus-{i:05d}",
                biblioteca="torch",
                versao_alvo=r["versao"],
                enunciado="",
                observacao=r["observacao"],
                left_context=r["left_context"],
                right_context=r["right_context"],
                target=r["target"],
            )
        )
    return tarefas


def construir_fixado(
    cache: Path, brutos: Path, versao: str, saida: Path, limite: int = 1000
) -> dict:
    """Corpus fixado numa única versão (plano docs/PLANO-fixacao-e-filtro-2026-10-30.md).

    Até ``limite`` exemplos por fonte (S1 e S2), no máximo MAX_POR_API por API, decontaminado
    contra o dev (1.10.0) e a avaliação (2.0.0). A documentação usada é a da própria versão.
    """
    g30, g15, alvos = conjunto_de_contaminacao(cache)
    s1, s2 = candidatos_da_versao(versao, cache, brutos / f"pytorch-v{versao}.tar.gz")
    finais: list[dict] = []
    manifesto: dict = {"versao": versao, "fontes": {}, "removidos": defaultdict(int)}
    for fonte, cands in (("S1", s1), ("S2", s2)):
        limpos = []
        for c in cands:
            motivo = contaminado(c, g30, g15, alvos)
            if motivo:
                manifesto["removidos"][f"{fonte}/{motivo}"] += 1
            else:
                limpos.append(c)
        escolhidos = amostrar(limpos, f"fix-{fonte}-{versao}", limite)
        manifesto["fontes"][fonte] = {
            "candidatos": len(cands),
            "apos_decontaminacao": len(limpos),
            "escolhidos": len(escolhidos),
        }
        finais.extend(escolhidos)
    saida.mkdir(parents=True, exist_ok=True)
    nome = f"corpus_fixado_{versao.replace('.', '_')}"
    (saida / f"{nome}.jsonl").write_text(
        "\n".join(json.dumps(c, ensure_ascii=False) for c in finais) + "\n"
    )
    manifesto["total"] = len(finais)
    manifesto["apis_distintas"] = len({c["api"] for c in finais})
    manifesto["removidos"] = dict(manifesto["removidos"])
    (saida / f"{nome}_manifesto.json").write_text(
        json.dumps(manifesto, ensure_ascii=False, indent=1)
    )
    return manifesto
