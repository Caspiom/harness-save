# ruff: noqa: E501
"""Relatório por tarefa da fila: números calculados dos arquivos e regras pré-registradas aplicadas.

Uso: uv run python -m scripts.relatorios <id_da_tarefa>   (grava docs/relatorios/<id>.md)
"""

import json
import re
import sys
from math import comb
from pathlib import Path

LOGS = Path.home() / "Projetos/TRM-Experimentos/logs"
FILA = Path.home() / "Projetos/TRM-Experimentos/fila/fila.json"
M = Path("resultados/melhoria_2026-10")
ADS = ["1_5b", "7b-instruct", "7b-base", "14b"]


def ok_de(p: str | Path) -> dict[str, bool]:
    d: dict[str, bool] = {}
    for x in Path(p).read_text().splitlines():
        r = json.loads(x)
        d[r["id_tarefa"]] = d.get(r["id_tarefa"], False) or r["ok"]
    return d


def sinais(g: int, p: int) -> float:
    n = g + p
    return 1.0 if n == 0 else min(1.0, 2 * sum(comb(n, i) for i in range(min(g, p) + 1)) / 2**n)


def par(a: dict[str, bool], b: dict[str, bool]) -> tuple[int, int]:
    return sum(a[t] and not b[t] for t in a), sum(b[t] and not a[t] for t in a)


def log_resultados(arq: Path, prefixo: str) -> dict[str, tuple[int, str]]:
    """{chave: (acertos, telemetria)} das linhas 'RESULTADO <prefixo><chave>: final N/31 | ... | caminho'."""
    saida: dict[str, tuple[int, str]] = {}
    if not arq.exists():
        return saida
    for m in re.finditer(
        rf"^RESULTADO {re.escape(prefixo)}(\S+): final (\d+)/\d+ .*?(\S+\.jsonl)\s*$",
        arq.read_text(errors="ignore"),
        re.M,
    ):
        saida[m[1]] = (int(m[2]), m[3])
    return saida


def tabela(cab: list[str], linhas: list[list]) -> str:
    s = "| " + " | ".join(cab) + " |\n|" + "---|" * len(cab) + "\n"
    return s + "\n".join("| " + " | ".join(str(c) for c in ln) + " |" for ln in linhas) + "\n"


def execucao(tid: str) -> str:
    fila = json.loads(FILA.read_text())
    t = next((x for x in fila["tarefas"] if x["id"] == tid), {})
    h = "\n".join(f"- {x}" for x in t.get("historico", [])) or "- (sem eventos)"
    return f"""## Execução e proteções contra queda
- Início: {t.get("inicio", "?")} · fim: {t.get("fim", "?")} · tentativas por queda: {t.get("tentativas", 0)} (máx. {t.get("max_tentativas", "?")})
- Plano pré-registrado: `{t.get("plano", "?")}` · log: `{t.get("log", "?")}`
- Proteções: estado em `fila.json` (gravação atômica); tarefa retomável por etapa/*checkpoint*; serviço `tcc-fila` sobe sozinho após reinício; sem `qwen38-down` automático; *heartbeat* de 5 min.
- Eventos:\n{h}
"""


def rel_contexto_longo() -> str:
    a = log_resultados(LOGS / "lng.log", "final-lng-a-")
    b = log_resultados(LOGS / "lng.log", "final-lng-b-")
    w2 = log_resultados(LOGS / "jan.log", "final-jan-W2-")
    w1r = log_resultados(LOGS / "jan.log", "final-jan-W1r-")
    imp = log_resultados(LOGS / "lng.log", "final-imp-")
    linhas, sa, sb, ga, pa, gb, pb = [], 0, 0, 0, 0, 0, 0
    for n in ADS:
        if n in a and n in w2 and n in b and n in w1r:
            ga_, pa_ = par(ok_de(a[n][1]), ok_de(w2[n][1]))
            gb_, pb_ = par(ok_de(b[n][1]), ok_de(w1r[n][1]))
            sa += a[n][0]
            sb += b[n][0]
            ga += ga_
            pa += pa_
            gb += gb_
            pb += pb_
            linhas.append(
                [n, f"{a[n][0]} ({ga_}/{pa_})", w2[n][0], f"{b[n][0]} ({gb_}/{pb_})", w1r[n][0]]
            )
        else:
            linhas.append([n, "pendente", w2.get(n, ("?",))[0], "pendente", w1r.get(n, ("?",))[0]])
    completo = all(n in a and n in b for n in ADS)
    txt = "## Fase A: adaptadores retreinados com contexto longo (direita 8.000, esquerda 32.000)\n"
    txt += tabela(
        [
            "Adaptador",
            "(a) exata, novo (ganhas/perdidas vs antigo)",
            "(a) antigo (W2)",
            "(b) recuperador, novo (g/p)",
            "(b) antigo (W1r)",
        ],
        linhas,
    )
    if completo:
        melhora_b = sb >= 78 and gb > pb
        txt += f"\n- **Soma (a): {sa}** (antigo 84; regra de melhora: ≥ 87) → {'MELHORA' if sa >= 87 else 'sem melhora (dentro do ruído ou pior)'}; ganhas/perdidas {ga}/{pa}, p = {sinais(ga, pa):.2f}.\n- **Soma (b): {sb}** (antigo 75; regra de melhora: ≥ 78 e mais ganhas que perdidas) → {'MELHORA' if melhora_b else 'sem melhora'}; ganhas/perdidas {gb}/{pb}, p = {sinais(gb, pb):.2f}.\n"
    else:
        txt += "\n- Fase A incompleta nesta data.\n"
    txt += "\n## Fase B: recuperador com os *imports* do arquivo na consulta\n"
    rb = {}
    for c in ("dev", "final"):
        p = Path(f"resultados/recuperador_proprio_2026-10/imp_{c}.json")
        if p.exists():
            rb[c] = json.loads(p.read_text())["4"]
    if rb:
        txt += tabela(
            [
                "Conjunto",
                "recall@1",
                "recall@3",
                "recall@5",
                "recall@10",
                "MRR",
                "referência V1@4 (recall@3)",
            ],
            [
                [
                    c,
                    r.get("recall@1"),
                    r["recall@3"],
                    r.get("recall@5", "-"),
                    r.get("recall@10", "-"),
                    r.get("mrr", "-"),
                    "0,488" if c == "dev" else "0,548",
                ]
                for c, r in rb.items()
            ],
        )
        if "dev" in rb and "final" in rb:
            txt += f"\n- Regra ('melhor'): recall@3 nas 31 ≥ 0,648 e no dev ≥ 0,538 → {'MELHOR' if rb['final']['recall@3'] >= 0.648 and rb['dev']['recall@3'] >= 0.538 else 'não atende'} (dev {rb['dev']['recall@3']}; 31: {rb['final']['recall@3']}).\n"
    else:
        txt += "\n- Recuperador com *imports* ainda não terminou.\n"
    if imp:
        sj = sum(v[0] for v in imp.values())
        g = p_ = 0
        for n in imp:
            if n in w1r:
                x, y = par(ok_de(imp[n][1]), ok_de(w1r[n][1]))
                g += x
                p_ += y
        txt += (
            "\n**Jusante (adaptadores antigos, recuperador com *imports*, direita 8.000):** "
            + ", ".join(f"{n} {v[0]}" for n, v in imp.items())
            + f" → soma **{sj}** (referência W1r 75; regra: ≥ 78 e mais ganhas que perdidas) · ganhas/perdidas {g}/{p_} (p = {sinais(g, p_):.2f}) → {'MELHORA' if sj >= 78 and g > p_ else 'sem melhora'}.\n"
        )
    return txt


def rel_modelos_recentes() -> str:
    S = Path("resultados/modelos_recentes_2026-11")
    base14 = ok_de(M / "2026-10-31_melhoria_prompt_18.jsonl")
    nomes = {
        "N1": "Qwen3.5-9B (chat, sem raciocínio)",
        "N2": "Qwen3.5-9B-Base (FIM)",
        "N3": "Mellum2.1-12B-A2.5B-Thinking (chat, raciocínio)",
    }
    linhas = []
    for c, nome in nomes.items():
        d = (
            json.loads((S / f"{c}_dev.json").read_text())
            if (S / f"{c}_dev.json").exists()
            else None
        )
        f = (
            json.loads((S / f"{c}_final.json").read_text())
            if (S / f"{c}_final.json").exists()
            else None
        )
        if f and f.get("acertos") is not None:
            g, p = par(f["por_tarefa"], base14)
            leitura = (
                "supera todos os locais (≥ 23)"
                if f["acertos"] >= 23
                else "iguala os melhores locais (≥ 22)"
                if f["acertos"] >= 22
                else "abaixo do 14B sem treino (< 21)"
                if f["acertos"] < 21
                else "entre 21 e 22"
            )
            linhas.append(
                [
                    c,
                    nome,
                    f"{d['acertos']}/{d['n']}" if d else "?",
                    f"{f['acertos']}/{f['n']}",
                    f"{g}/{p}",
                    f["truncadas"],
                    f["maior_prompt"],
                    leitura,
                ]
            )
        else:
            linhas.append(
                [
                    c,
                    nome,
                    f"{d['acertos']}/{d['n']}" if d else "?",
                    (f or {}).get("pulado", "pendente"),
                    "-",
                    "-",
                    "-",
                    "-",
                ]
            )
    return (
        "## Resultados (zero-shot, documentação exata, 31 tarefas)\nReferências: 14B sem treino 21; melhores locais 22; B2 25. Os modelos recentes são **medições de referência** (não substituem a base Qwen2.5-Coder do SAVE).\n"
        + tabela(
            [
                "Id",
                "Modelo",
                "Dev",
                "31 tarefas",
                "g/p vs 14B sem treino",
                "Truncadas",
                "Maior prompt (tokens)",
                "Leitura pela regra",
            ],
            linhas,
        )
    )


def rel_skills() -> str:
    S = Path("resultados/skills_2026-11")
    base = {
        "M14": (ok_de(M / "2026-10-31_melhoria_prompt_18.jsonl"), 21, 26),
        "M7": (ok_de(M / "2026-10-31_melhoria_prompt_14.jsonl"), 12, 9),
    }
    txt = "## Evolução das notas\n"
    for m in ("M14", "M7"):
        p = S / f"evolucao_{m}.json"
        if p.exists():
            e = json.loads(p.read_text())
            txt += (
                f"\n**{m}** — {e['n_evolucao']} tarefas de evolução, {e['n_validacao']} de validação:\n"
                + tabela(
                    ["Iteração", "Falhas", "Validação antes", "Com notas", "Porta"],
                    [
                        [
                            x["iteracao"],
                            x["falhas"],
                            x["val_antes"],
                            x["val_com_notas"],
                            "aceita" if x["aceita"] else "rejeitada",
                        ]
                        for x in e["log"]
                    ],
                )
            )
            nt = (S / f"notas_{m}.txt").read_text()
            txt += f"\nNotas finais ({len(nt)} caracteres):\n```\n{nt}\n```\n"
    txt += "\n## Avaliação (31 tarefas; dev entre parênteses)\n"
    linhas, leituras = [], []
    for m in ("M14", "M7"):
        b31, ref31, refdev = base[m]
        res = {}
        for k in ("K1", "K2", "K3"):
            for c in ("dev", "final"):
                p = S / f"res_{m}_{k}_{c}.json"
                res[(k, c)] = json.loads(p.read_text()) if p.exists() else None
        for k, nome in (
            ("K1", "notas evoluídas do próprio modelo"),
            ("K2", "controle: notas gerais"),
            ("K3", "transferência: notas do outro modelo"),
        ):
            r, rd = res[(k, "final")], res[(k, "dev")]
            if r and r.get("acertos") is not None:
                g, p_ = par(r["por_tarefa"], b31)
                linhas.append(
                    [
                        m,
                        k,
                        nome,
                        f"{r['acertos']} ({rd['acertos'] if rd and rd.get('acertos') is not None else '?'})",
                        ref31,
                        f"{g}/{p_}",
                        f"{sinais(g, p_):.2f}",
                    ]
                )
            else:
                linhas.append([m, k, nome, (r or {}).get("pulado", "pendente"), ref31, "-", "-"])
        k1, k2, k3 = (res[(k, "final")] for k in ("K1", "K2", "K3"))
        if k1 and k1.get("acertos") is not None:
            ajuda = (
                k1["acertos"] >= ref31 + 3
                and par(k1["por_tarefa"], b31)[0] > par(k1["por_tarefa"], b31)[1]
            )
            alem = bool(k2 and k2.get("acertos") is not None and k1["acertos"] >= k2["acertos"] + 2)
            leituras.append(
                f"- {m}: notas **{'AJUDAM' if ajuda else 'não ajudam'}** (K1 {k1['acertos']} contra K0 {ref31}; regra ≥ {ref31 + 3}); {'além do controle' if alem else 'não além do controle'}."
            )
        if k3 and k3.get("acertos") is not None:
            leituras.append(
                f"- {m}: transferência K3 = {k3['acertos']} ({'transfere' if k3['acertos'] >= ref31 + 3 else 'não transfere'})."
            )
    txt += (
        tabela(["Modelo", "Cond.", "Notas", "31 (dev)", "K0 (sem notas)", "g/p vs K0", "p"], linhas)
        + "\n"
        + "\n".join(leituras)
        + "\n"
    )
    return txt


RELS = {
    "contexto-longo": rel_contexto_longo,
    "modelos-recentes": rel_modelos_recentes,
    "skills": rel_skills,
}


def main() -> None:
    tid = sys.argv[1]
    corpo = (
        RELS[tid]()
        if tid in RELS
        else "## Resultados\n(sem gerador específico para esta tarefa; ver o plano e os logs)\n"
    )
    fila = json.loads(FILA.read_text())
    t = next((x for x in fila["tarefas"] if x["id"] == tid), {})
    texto = f"# Relatório da tarefa `{tid}`\n\n**{t.get('titulo', '')}**\n\n_Gerado automaticamente a partir dos arquivos de resultado; as regras são as do plano pré-registrado. A interpretação (hipóteses, ressalvas) é feita depois pelo assistente e registrada no plano._\n\n{corpo}\n{execucao(tid)}"
    Path("docs/relatorios").mkdir(parents=True, exist_ok=True)
    Path(f"docs/relatorios/{tid}.md").write_text(texto)
    print("RELATORIO", tid, flush=True)


if __name__ == "__main__":
    main()
