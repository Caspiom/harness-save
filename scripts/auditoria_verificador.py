# ruff: noqa: E501
"""Auditoria do verificador e da leitura da resposta em TODAS as execuções nas 31 tarefas (2.0.0) e no dev (1.10.0).

Cada arquivo de telemetria é separado em grupos (braço, adaptador, conjunto), porque um mesmo arquivo do passo zero
reúne vários braços. Por grupo: acertos originais, 1ª tentativa, reverificação com o verificador atual, três
critérios alternativos sobre a 1ª tentativa (alvo na 1ª instrução; expressão idêntica; só o nome da API), truncamento
e acertos fora da 1ª instrução.

Uso: uv run python -m scripts.auditoria_verificador
Saída: resultados/auditoria_2026-11/auditoria_por_execucao.csv e auditoria_resumo.json
"""

import ast
import csv
import glob
import json
import textwrap
from collections import defaultdict
from pathlib import Path

from save.especializacao.dados import _excluido
from save.experimentos.passo_zero_versao import extrair_codigo
from save.tarefas.libevolution import carregar_tarefas_libevolution
from save.verificadores.correspondencia import (
    _dump,
    _nome_pontuado,
    _parsear_expressao,
    _parsear_programa,
    verificar_correspondencia,
)

SAIDA = Path("resultados/auditoria_2026-11")
IGNORAR = ("sintetico", "tentados", "rejeicoes", "corpus", "afirmacoes", "amostra", "categorizador")


def alvos() -> dict[tuple[str, str], str]:
    saida: dict[tuple[str, str], str] = {}
    for t in carregar_tarefas_libevolution(versao="2_0_0", baixar=False, limite_observacao=500):
        saida[("2.0.0", t.id_tarefa)] = t.target
    for t in carregar_tarefas_libevolution(
        versao="1_10_0", baixar=False, limite_observacao=500, excluir_api=_excluido
    ):
        saida[("1.10.0", t.id_tarefa)] = t.target
    return saida


def primeira_instrucao(codigo: str):
    """Primeira instrução do MAIOR PREFIXO (a partir da linha 1) que parseia: onde a resposta realmente começa."""
    linhas = codigo.splitlines()
    for j in range(len(linhas), 0, -1):
        fonte = "\n".join(linhas[:j]).strip()
        if not fonte:
            continue
        for tentativa in (fonte, textwrap.dedent(fonte)):
            arvore = _parsear_programa(tentativa)
            if arvore is not None and arvore.body:
                return arvore.body[0], arvore
    if len(linhas) > 1:  # 1ª linha + resto reindentado (completação no meio de um bloco)
        reind = linhas[0].strip() + "\n" + textwrap.dedent("\n".join(linhas[1:]))
        arvore = _parsear_programa(reind)
        if arvore is not None and arvore.body:
            return arvore.body[0], arvore
    return None, None


def valor_da_instrucao(no: ast.stmt):
    if isinstance(no, ast.Expr | ast.Assign | ast.AnnAssign | ast.AugAssign | ast.Return):
        return getattr(no, "value", None)
    return None


def criterios(texto: str, alvo: str) -> dict:
    no_alvo = _parsear_expressao(alvo)
    instr, arvore = primeira_instrucao(extrair_codigo(texto))
    if instr is None:
        return {"head": False, "exata": False, "api": False, "n_instr": 0}
    alvo_dump = _dump(no_alvo)
    nos = [n for n in ast.walk(instr) if isinstance(n, ast.expr)]
    v = valor_da_instrucao(instr)
    nome_alvo = _nome_pontuado(no_alvo.func) if isinstance(no_alvo, ast.Call) else None
    primeira_chamada = next((n for n in nos if isinstance(n, ast.Call)), None)
    return {
        "head": any(_dump(n) == alvo_dump for n in nos),
        "exata": v is not None and _dump(v) == alvo_dump,
        "api": bool(
            nome_alvo
            and primeira_chamada is not None
            and _nome_pontuado(primeira_chamada.func) == nome_alvo
        ),
        "n_instr": len(arvore.body),
    }


def ficha(
    arq: str, rows: list[dict], braco: str | None, adaptador: str | None, conj: str, mapa: dict
) -> dict:
    por: dict[str, list[dict]] = defaultdict(list)
    for r in rows:
        por[r["id_tarefa"]].append(r)
    n = len(por)
    primeiras = {i: sorted(v, key=lambda x: x["tentativa"])[0] for i, v in por.items()}
    tem_texto = all(p.get("texto_gerado") is not None for p in primeiras.values())
    f = {
        "arquivo": arq.split("resultados/")[-1] + f"#{braco}",
        "braco": braco,
        "modelo": str(rows[0].get("modelo")).split("/")[-1][:40],
        "adaptador": adaptador,
        "conjunto": conj,
        "n": n,
        "ok_qualquer": sum(any(x["ok"] for x in v) for v in por.values()),
        "ok_1a": sum(bool(p["ok"]) for p in primeiras.values()),
        "tentativas_medias": round(len(rows) / n, 2),
        "truncadas_pct": round(100 * sum(bool(r.get("truncada")) for r in rows) / len(rows), 1),
        "tokens_saida_medio": round(sum(r.get("tokens_saida") or 0 for r in rows) / len(rows), 1),
        "tem_texto": tem_texto,
    }
    if tem_texto:
        rec = head = exata = api = multi = fora = trunc_ok = 0
        for i, p in primeiras.items():
            alvo = mapa[(conj, i)]
            texto = p["texto_gerado"] or ""
            c = criterios(texto, alvo)
            try:
                rec += verificar_correspondencia(extrair_codigo(texto), alvo).aprovado
            except Exception:
                pass
            head += c["head"]
            exata += c["exata"]
            api += c["api"]
            multi += c["n_instr"] > 1
            fora += bool(p["ok"]) and not c["head"]
            trunc_ok += bool(p["ok"]) and bool(p.get("truncada"))
        f.update(
            {
                "ok_1a_reverif": rec,
                "head_1a": head,
                "exata_1a": exata,
                "api_1a": api,
                "multi_instr_pct": round(100 * multi / n, 1),
                "aprovadas_fora_da_1a_instrucao": fora,
                "aprovadas_truncadas": trunc_ok,
            }
        )
    return f


def main() -> None:
    SAIDA.mkdir(parents=True, exist_ok=True)
    mapa = alvos()
    linhas: list[dict] = []
    for arq in sorted(glob.glob("resultados/**/*.jsonl", recursive=True)):
        if any(k in arq for k in IGNORAR):
            continue
        try:
            rows = [json.loads(x) for x in Path(arq).read_text().splitlines() if x.strip()]
        except Exception:
            continue
        rows = [r for r in rows if (r.get("versao_alvo"), r.get("id_tarefa")) in mapa]
        grupos: dict[tuple, list[dict]] = defaultdict(list)
        for r in rows:
            grupos[(r.get("braco"), r.get("adaptador"), r["versao_alvo"])].append(r)
        for (braco, adaptador, conj), rows_g in grupos.items():
            linhas.append(ficha(arq, rows_g, braco, adaptador, conj, mapa))
    campos = sorted(
        {k for f in linhas for k in f},
        key=lambda k: (
            k
            not in (
                "arquivo",
                "braco",
                "modelo",
                "adaptador",
                "conjunto",
                "n",
                "ok_qualquer",
                "ok_1a",
            ),
            k,
        ),
    )
    with open(SAIDA / "auditoria_por_execucao.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=campos)
        w.writeheader()
        w.writerows(linhas)
    (SAIDA / "auditoria_resumo.json").write_text(json.dumps(linhas, ensure_ascii=False))
    print(
        "GRUPOS", len(linhas), "| com texto", sum(1 for x in linhas if x["tem_texto"]), flush=True
    )


if __name__ == "__main__":
    main()
