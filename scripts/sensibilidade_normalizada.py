# ruff: noqa: E501
"""Teste de sensibilidade: verificador com normalização sintática, em todas as execuções com texto gerado.

N0: verificador oficial (reverificação). N1: normaliza só diferenças sintáticas — ordem de argumentos nomeados,
lista contra tupla em literais, alias de módulo (``torch.nn.X`` = ``nn.X``, ``torch.nn.functional.X`` = ``F.X``,
``torch.quantization`` = ``torch.ao.quantization``). N2 (exploratório, derivado da revisão manual, risco de
sobreajuste): N1 mais remoção de argumentos nomeados iguais ao valor padrão conhecido. A comparação continua a mesma
do oficial: alguma subexpressão do código gerado com dump igual ao do alvo. O verificador oficial não é alterado.

Uso: uv run python -m scripts.sensibilidade_normalizada
Saída: resultados/auditoria_2026-11/sensibilidade_normalizada.csv e .md
"""

import ast
import csv
import glob
import json
from collections import defaultdict
from pathlib import Path

from save.experimentos.passo_zero_versao import extrair_codigo
from save.verificadores.correspondencia import (
    _expressoes_do_texto,
    _parsear_expressao,
    verificar_correspondencia,
)
from scripts.auditoria_verificador import IGNORAR, alvos

SAIDA = Path("resultados/auditoria_2026-11")
PADROES = {"nopython": False, "full": False, "end_factor": 1.0, "verbose": False}
ALIAS = (
    ("torch.nn.functional.", "F."),
    ("torch.nn.", "nn."),
    ("torch.quantization.", "torch.ao.quantization."),
)


def _nome(no: ast.AST) -> str | None:
    if isinstance(no, ast.Name):
        return no.id
    if isinstance(no, ast.Attribute):
        base = _nome(no.value)
        return None if base is None else f"{base}.{no.attr}"
    return None


class _Normaliza(ast.NodeTransformer):
    def __init__(self, padroes: bool) -> None:
        self.padroes = padroes

    def visit_Attribute(self, no: ast.Attribute) -> ast.AST:
        self.generic_visit(no)
        nome = _nome(no)
        if nome:
            for antes, depois in ALIAS:
                if nome.startswith(antes):
                    return ast.parse(depois + nome[len(antes):], mode="eval").body
        return no

    def visit_List(self, no: ast.List) -> ast.AST:
        self.generic_visit(no)
        return ast.Tuple(elts=no.elts, ctx=ast.Load())

    def visit_Call(self, no: ast.Call) -> ast.AST:
        self.generic_visit(no)
        kws = no.keywords
        if self.padroes:
            kws = [
                k
                for k in kws
                if not (
                    k.arg in PADROES
                    and isinstance(k.value, ast.Constant)
                    and k.value.value == PADROES[k.arg]
                    and type(k.value.value) is type(PADROES[k.arg])
                )
            ]
        no.keywords = sorted(kws, key=lambda k: k.arg or "")
        return no


def _dump_norm(no: ast.AST, padroes: bool) -> str:
    copia = ast.parse(ast.unparse(no), mode="eval")
    return ast.dump(_Normaliza(padroes).visit(copia).body, annotate_fields=True, include_attributes=False)


def aprovado(texto: str, alvo: str, padroes: bool) -> bool:
    no_alvo = _parsear_expressao(alvo)
    exprs = _expressoes_do_texto(extrair_codigo(texto))
    if no_alvo is None or exprs is None:
        return False
    d_alvo = _dump_norm(no_alvo, padroes)
    for no in exprs:
        try:
            if _dump_norm(no, padroes) == d_alvo:
                return True
        except Exception:
            continue
    return False


def main() -> None:
    mapa = alvos()
    linhas = []
    for arq in sorted(glob.glob("resultados/**/*.jsonl", recursive=True)):
        if any(k in arq for k in IGNORAR):
            continue
        try:
            rows = [json.loads(x) for x in Path(arq).read_text().splitlines() if x.strip()]
        except Exception:
            continue
        rows = [r for r in rows if (r.get("versao_alvo"), r.get("id_tarefa")) in mapa]
        grupos: dict[tuple, dict[str, dict]] = defaultdict(dict)
        for r in sorted(rows, key=lambda x: int(x.get("tentativa") or 1)):
            grupos[(r.get("braco"), r.get("adaptador"), r["versao_alvo"])].setdefault(r["id_tarefa"], r)
        for (braco, adaptador, conj), prim in grupos.items():
            if not all(p.get("texto_gerado") is not None for p in prim.values()):
                continue
            n0 = n1 = n2 = of = 0
            for i, p in prim.items():
                alvo = mapa[(conj, i)]
                t = p["texto_gerado"] or ""
                try:
                    a0 = verificar_correspondencia(extrair_codigo(t), alvo).aprovado
                except Exception:
                    a0 = False
                a1 = aprovado(t, alvo, False)
                a2 = aprovado(t, alvo, True)
                assert not (a0 and not a1) and not (a1 and not a2), (arq, i)
                n0 += a0
                n1 += a1
                n2 += a2
                of += bool(p["ok"])
            linhas.append(
                {
                    "arquivo": arq.split("resultados/")[-1],
                    "braco": braco,
                    "modelo": str(prim[next(iter(prim))].get("modelo")).split("/")[-1][:30],
                    "adaptador": adaptador,
                    "conjunto": conj,
                    "n": len(prim),
                    "ok_1a_log": of,
                    "N0": n0,
                    "N1": n1,
                    "N2": n2,
                }
            )
    SAIDA.mkdir(parents=True, exist_ok=True)
    with open(SAIDA / "sensibilidade_normalizada.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(linhas[0]))
        w.writeheader()
        w.writerows(linhas)
    d1 = [x["N1"] - x["N0"] for x in linhas]
    d2 = [x["N2"] - x["N0"] for x in linhas]
    print("GRUPOS", len(linhas), "| N1-N0 médio", sum(d1) / len(d1), "máx", max(d1), "| N2-N0 médio", sum(d2) / len(d2), "máx", max(d2))


if __name__ == "__main__":
    main()
