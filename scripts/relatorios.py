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


def _n1(conj: str) -> tuple[dict[str, bool], int]:
    d = json.loads(Path(f"resultados/modelos_recentes_2026-11/N1_{conj}.json").read_text())
    return d["por_tarefa"], d["acertos"]


def _carrega_q35(chave: str) -> dict | None:
    p = Path(f"resultados/qwen35_2026-11/{chave}.json")
    return json.loads(p.read_text()) if p.exists() else None


def rel_qwen35_rag() -> str:
    linhas, leitura = [], []
    for conj, ref_exata, ref_loc in (
        ("dev", 18, "n/a"),
        ("final", 24, "14B e 7B base: 20 cada (W1r)"),
    ):
        r = _carrega_q35(f"p1_{conj}")
        base, _ = _n1(conj)
        if r:
            g, p = par(r["por_tarefa"], base)
            linhas.append(
                [
                    conj,
                    f"{r['acertos']}/{r['n']}",
                    r["primeira_tentativa"],
                    r["truncadas"],
                    r["maior_prompt"],
                    f"{ref_exata} (g/p {g}/{p})",
                    ref_loc,
                ]
            )
            if conj == "final":
                leitura.append(
                    f"- Regra: ≥ 22 nas 31 = iguala ou supera os melhores locais com recuperação (20) → **{'ATENDE' if r['acertos'] >= 22 else 'não atende'}** ({r['acertos']})."
                )
        else:
            linhas.append([conj, "pendente", "-", "-", "-", ref_exata, ref_loc])
    return (
        "## P1: Qwen3.5-9B sem treino com documentos recuperados (V1@4, top 3)\n"
        + tabela(
            [
                "Conjunto",
                "Resolvidas",
                "1ª tentativa",
                "Truncadas",
                "Maior prompt",
                "N1 exata (g/p)",
                "Melhores locais com recuperação",
            ],
            linhas,
        )
        + "\n"
        + "\n".join(leitura)
        + "\n"
    )


def rel_qwen35_lora() -> str:
    b_dev, a_dev = _n1("dev")
    b_fin, a_fin = _n1("final")
    linhas = []
    res = {}
    for conj, base, ref in (("dev", b_dev, a_dev), ("final", b_fin, a_fin)):
        for s in ("exata", "rag"):
            r = _carrega_q35(f"p2_{conj}_{s}")
            res[(conj, s)] = r
            if r:
                refv = (
                    ref if s == "exata" else (_carrega_q35(f"p1_{conj}") or {}).get("acertos", "?")
                )
                refb = (
                    base if s == "exata" else (_carrega_q35(f"p1_{conj}") or {}).get("por_tarefa")
                )
                g, p = par(r["por_tarefa"], refb) if refb else ("?", "?")
                linhas.append(
                    [
                        conj,
                        s,
                        f"{r['acertos']}/{r['n']}",
                        r["primeira_tentativa"],
                        r["truncadas"],
                        f"{refv} ({'N1 exata' if s == 'exata' else 'P1'}; g/p {g}/{p})",
                    ]
                )
            else:
                linhas.append([conj, s, "pendente", "-", "-", "-"])
    txt = "## P2: Qwen3.5-9B + LoRA (chat A1)\n" + tabela(
        ["Conjunto", "Documentação", "Resolvidas", "1ª tentativa", "Truncadas", "Referência"],
        linhas,
    )
    leit = []
    f, d = res[("final", "exata")], res[("dev", "exata")]
    if f and d:
        g, p = par(f["por_tarefa"], b_fin)
        conf = f["acertos"] >= 27 and g > p and d["acertos"] >= 21
        leit.append(
            f"- **Melhora confirmada** (31 ≥ 27 e mais ganhas que perdidas contra o N1 e dev ≥ 21): **{'SIM' if conf else 'NÃO'}** (31: {f['acertos']}, g/p {g}/{p}; dev: {d['acertos']})."
        )
        if f["acertos"] >= 27 and not d["acertos"] >= 21:
            leit.append("- Melhorou nas 31, mas **não se reproduziu no dev**.")
    fr, p1 = res[("final", "rag")], _carrega_q35("p1_final")
    if fr and p1:
        g, p = par(fr["por_tarefa"], p1["por_tarefa"])
        leit.append(
            f"- Cenário real: (d) = {fr['acertos']} contra P1 {p1['acertos']} (regra ≥ P1 + 3 e mais ganhas que perdidas, g/p {g}/{p}) → **{'MELHORA' if fr['acertos'] >= p1['acertos'] + 3 and g > p else 'sem melhora'}**."
        )
    return txt + "\n" + "\n".join(leit) + "\n"


def rel_sementes() -> str:
    S = Path("resultados/sementes_2026-11")
    ref0 = {
        ("1_5b", "A"): M / "2026-10-30_melhoria_prompt_23.jsonl",
        ("7b-base", "A"): M / "2026-10-31_melhoria_prompt_16.jsonl",
    }
    w2, w1r = (
        log_resultados(LOGS / "jan.log", "final-jan-W2-"),
        log_resultados(LOGS / "jan.log", "final-jan-W1r-"),
    )
    for n in ("1_5b", "7b-base"):
        ref0[(n, "B")] = Path(w2[n][1])
        ref0[(n, "C")] = Path(w1r[n][1])
    nomes = {
        "A": "exata, direita 1.500",
        "B": "exata, direita 8.000",
        "C": "recuperador V1@4, direita 8.000",
    }
    linhas, amps = [], []
    for n in ("1_5b", "7b-base"):
        for c in ("A", "B", "C"):
            base = ok_de(ref0[(n, c)])
            vals, por = [sum(base.values())], [base]
            for sem in (1, 2):
                p = S / f"{n}_s{sem}_{c}.json"
                if p.exists():
                    r = json.loads(p.read_text())
                    vals.append(r["acertos"])
                    por.append(r["por_tarefa"])
            if len(vals) == 3:
                g1, p1 = par(por[1], por[0])
                g2, p2 = par(por[2], por[0])
                amp = max(vals) - min(vals)
                amps.append(amp)
                linhas.append(
                    [
                        n,
                        nomes[c],
                        vals[0],
                        vals[1],
                        vals[2],
                        f"{sum(vals) / 3:.1f}",
                        amp,
                        f"{g1}/{p1} e {g2}/{p2}",
                    ]
                )
            else:
                linhas.append([n, nomes[c], vals[0], "pendente", "pendente", "-", "-", "-"])
    txt = "## Tarefas resolvidas (31) por semente de treino\n" + tabela(
        [
            "Modelo",
            "Cenário",
            "semente 0",
            "semente 1",
            "semente 2",
            "média",
            "amplitude",
            "g/p das sementes 1 e 2 contra a 0",
        ],
        linhas,
    )
    if len(amps) == 6:
        txt += f"\n- **Maior amplitude observada: {max(amps)} tarefas**; amplitudes: {amps}. Regra: variação 'ocorre ≥ 3' se alguma amplitude ≥ 3 → **{'SIM' if max(amps) >= 3 else 'NÃO'}**.\n"
        for c in ("A", "B", "C"):
            tot = []
            for sem in (0, 1, 2):
                v = 0
                for n in ("1_5b", "7b-base"):
                    v += (
                        sum(ok_de(ref0[(n, c)]).values())
                        if sem == 0
                        else json.loads((S / f"{n}_s{sem}_{c}.json").read_text())["acertos"]
                    )
                tot.append(v)
            txt += f"- Soma dos dois modelos no cenário {c} por semente: {tot} (amplitude {max(tot) - min(tot)}).\n"
    return txt


def rel_sementes2() -> str:
    import statistics as st

    S = Path("resultados/sementes_2026-11")
    w2, w1r = (
        log_resultados(LOGS / "jan.log", "final-jan-W2-"),
        log_resultados(LOGS / "jan.log", "final-jan-W1r-"),
    )
    ref0 = {
        ("1_5b", "A"): M / "2026-10-30_melhoria_prompt_23.jsonl",
        ("7b-base", "A"): M / "2026-10-31_melhoria_prompt_16.jsonl",
        ("14b", "A"): M / "2026-10-31_melhoria_prompt_20.jsonl",
    }
    for n in ("1_5b", "7b-base", "14b"):
        ref0[(n, "B")] = Path(w2[n][1])
        ref0[(n, "C")] = Path(w1r[n][1])
    nomes = {
        "A": "exata, direita 1.500",
        "B": "exata, direita 8.000",
        "C": "recuperador V1@4, direita 8.000",
    }
    linhas, medias = [], {}
    for n in ("1_5b", "7b-base", "14b"):
        for c in ("A", "B", "C"):
            vals = {0: sum(ok_de(ref0[(n, c)]).values())}
            for sem in range(1, 5):
                p = S / f"{n}_s{sem}_{c}.json"
                if p.exists():
                    vals[sem] = json.loads(p.read_text())["acertos"]
            v = list(vals.values())
            sd = st.stdev(v) if len(v) > 1 else 0.0
            medias[(n, c)] = st.mean(v)
            linhas.append(
                [
                    n,
                    nomes[c],
                    " ".join(f"{k}:{x}" for k, x in vals.items()),
                    len(v),
                    f"{st.mean(v):.1f}",
                    f"{sd:.1f}",
                    min(v),
                    max(v),
                    max(v) - min(v),
                ]
            )
    txt = "## Tarefas resolvidas (31) por semente de treino (semente:valor)\n" + tabela(
        ["Modelo", "Cenário", "Valores", "n", "média", "dp", "mín", "máx", "amplitude"], linhas
    )
    for c in ("A", "B", "C"):
        txt += f"\n- Soma das médias dos três modelos, cenário {c}: **{sum(medias[(n, c)] for n in ('1_5b', '7b-base', '14b')):.1f}**."
    return txt + "\n"


def _valores_sementes(n: str, c: str) -> list[int]:
    """Valores (31 tarefas) do adaptador padrão por semente: semente 0 (execução original) e as medidas."""
    S = Path("resultados/sementes_2026-11")
    w2, w1r = (
        log_resultados(LOGS / "jan.log", "final-jan-W2-"),
        log_resultados(LOGS / "jan.log", "final-jan-W1r-"),
    )
    ref0 = {
        ("1_5b", "A"): M / "2026-10-30_melhoria_prompt_23.jsonl",
        ("7b-base", "A"): M / "2026-10-31_melhoria_prompt_16.jsonl",
        ("14b", "A"): M / "2026-10-31_melhoria_prompt_20.jsonl",
        (n, "B"): Path(w2[n][1]),
        (n, "C"): Path(w1r[n][1]),
    }
    vals = [sum(ok_de(ref0[(n, c)]).values())]
    for sem in range(1, 5):
        p = S / f"{n}_s{sem}_{c}.json"
        if p.exists():
            vals.append(json.loads(p.read_text())["acertos"])
    return vals


def rel_distratores() -> str:
    import statistics as st

    D = Path("resultados/distratores_2026-11")
    linhas, regra = [], []
    for n in ("1_5b", "7b-base"):
        for c, nome in (("A", "exata, direita 1.500"), ("C", "recuperador V1@4, direita 8.000")):
            base = _valores_sementes(n, c)
            novos = []
            for sem in (0, 1):
                p = D / f"{n}_s{sem}_{c}.json"
                if p.exists():
                    novos.append(json.loads(p.read_text())["acertos"])
            mb = st.mean(base)
            mn = st.mean(novos) if novos else None
            linhas.append(
                [
                    n,
                    nome,
                    f"{mb:.1f} ({len(base)} sem.: {base})",
                    f"{mn:.1f} ({novos})" if novos else "pendente",
                    f"{mn - mb:+.1f}" if novos else "-",
                ]
            )
            regra.append((n, c, mb, mn, len(novos)))
    txt = "## Adaptadores treinados com listas simuladas de documentos (distratores)\n" + tabela(
        [
            "Modelo",
            "Cenário",
            "Padrão (média das sementes)",
            "Distratores (sementes 0, 1)",
            "Diferença das médias",
        ],
        linhas,
    )
    ok = all(r[4] == 2 for r in regra)
    if ok:
        melhora = all(r[3] >= r[2] + 3 for r in regra if r[1] == "C") and all(
            r[3] >= r[2] - 2 for r in regra if r[1] == "A"
        )
        txt += f"\n- **Regra** (média das duas sementes no cenário C >= padrão + 3 nos dois modelos, e cenário A sem piorar mais que 2): **{'MELHORA no cenário real' if melhora else 'sem melhora'}**.\n"
    return txt


def rel_recuperador2() -> str:
    txt = "## Recuperador-2: negativos difíceis minerados pelo Qwen3-Embedding sem treino\n"
    rb = {}
    for c in ("dev", "final"):
        p = Path(f"resultados/recuperador_proprio_2026-10/rn_{c}.json")
        if p.exists():
            rb[c] = json.loads(p.read_text())["4"]
    refs = {"dev": 0.488, "final": 0.548}
    if rb:
        txt += tabela(
            ["Conjunto", "recall@3", "recall@5", "MRR", "referência V1@4 (recall@3)"],
            [
                [c, r["recall@3"], r.get("recall@5", "-"), r.get("mrr", "-"), refs[c]]
                for c, r in rb.items()
            ],
        )
        if len(rb) == 2:
            melhor = rb["final"]["recall@3"] >= 0.613 and rb["dev"]["recall@3"] >= 0.535
            txt += f"\n- Regra de recuperação ('melhor': 31 >= 0,613 e dev >= 0,535): **{'ATENDE' if melhor else 'não atende'}** (dev {rb['dev']['recall@3']}; 31: {rb['final']['recall@3']}).\n"
    else:
        txt += "\n- Treino ainda não concluído.\n"
    w1r = log_resultados(LOGS / "jan.log", "final-jan-W1r-")
    arq = Path("/home/mavigo/Projetos/TRM-Experimentos/fila/logs/recuperador-2.log")
    jus = log_resultados(arq, "final-rn-")
    if jus:
        sj, g, p_ = sum(v[0] for v in jus.values()), 0, 0
        for n in jus:
            x, y = par(ok_de(jus[n][1]), ok_de(w1r[n][1]))
            g, p_ = g + x, p_ + y
        txt += (
            f"\n**Jusante (4 adaptadores antigos, direita 8.000):** "
            + ", ".join(f"{n} {v[0]}" for n, v in jus.items())
            + f" → soma **{sj}** (referência 75; regra: >= 79 e mais ganhas que perdidas) · ganhas/perdidas {g}/{p_} (p = {sinais(g, p_):.2f}) → **{'MELHORA' if sj >= 79 and g > p_ else 'sem melhora'}**.\n"
        )
    return txt


def rel_qwen35_fla() -> str:
    if Path("resultados/qwen35_2026-11/p2_INVIAVEL_fla.json").exists():
        return "## Qwen3.5-9B com fla\n\n**Inviável:** o treino não atingiu o passo 5 no tempo da guarda (ou estourou a memória) mesmo com o `flash-linear-attention`. Encerrado sem resultado, como previsto no plano.\n"
    return rel_qwen35_lora()


RELS = {
    "contexto-longo": rel_contexto_longo,
    "modelos-recentes": rel_modelos_recentes,
    "skills": rel_skills,
    "qwen35-rag": rel_qwen35_rag,
    "qwen35-lora": rel_qwen35_lora,
    "variacao-sementes": rel_sementes,
    "sementes-2": rel_sementes2,
    "distratores": rel_distratores,
    "recuperador-2": rel_recuperador2,
    "qwen35-fla": rel_qwen35_fla,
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
