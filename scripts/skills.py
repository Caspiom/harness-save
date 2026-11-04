# ruff: noqa: E501
"""Plano das skills (notas aprendidas das falhas): evoluir, notas gerais (controle) e avaliar.

Uso (retomável; cada etapa grava seu resultado e é pulada se já existir):
  uv run python -m scripts.skills evoluir <M14|M7>
  uv run python -m scripts.skills geral
  uv run python -m scripts.skills avaliar <M14|M7> <K1|K2|K3> <dev|final>
"""

import json
import random
import re
import sys
from pathlib import Path

from save.backends.base import usuario
from save.backends.transformers_ import TransformersBackend
from save.especializacao.dados import _excluido, carregar_tarefas_treino
from save.experimentos.melhoria import executar_variante
from save.tarefas.libevolution import carregar_tarefas_libevolution
from scripts.rag_exemplos_jusante import caminho

SAIDA = Path("resultados/skills_2026-11")
TEL = SAIDA / "telemetria"
LIM_CHARS, LOTE, MAX_NOTAS = 2000, 12, 20
MODELOS = {
    "M14": lambda: caminho("baixar_novos.log", "14B"),
    "M7": lambda: caminho("baixar_novos.log", "7B-base"),
}


def chave_api(alvo: str) -> str:
    m = re.match(r"\s*([A-Za-z_][\w\.]*)", alvo)
    return m.group(1) if m else alvo[:40]


def backend_de(m: str) -> TransformersBackend:
    return TransformersBackend(MODELOS[m](), semente=0)


def rodar(backend, tarefas, nome: str, notas: str | None) -> dict[str, dict]:
    """Roda A4 nas tarefas e devolve {id: {ok, gerado, motivo}}."""
    TEL.mkdir(parents=True, exist_ok=True)
    caminho_t = executar_variante(
        tarefas, backend, "A4", diretorio=TEL, execucao=nome, notas=notas or None
    )
    res: dict[str, dict] = {}
    for linha in caminho_t.read_text().splitlines():
        x = json.loads(linha)
        res[f"{x.get('versao_alvo')}|{x['id_tarefa']}"] = {
            "ok": bool(x["ok"]),
            "gerado": x.get("texto_gerado") or "",
            "motivo": x.get("motivo_falha") or "",
        }
    return res


def perguntar(backend, texto: str, max_tokens: int = 1200) -> str:
    return backend.gerar([usuario(texto)], max_tokens=max_tokens).texto.strip()


def propor(proposer, falhas: list[dict], notas_atuais: str) -> str:
    candidatas: list[str] = []
    for i in range(0, len(falhas), LOTE):
        bloco = falhas[i : i + LOTE]
        exemplos = "\n\n".join(
            f"[{j + 1}] Code before the cursor (last 350 chars):\n{f['contexto'][-350:]}\nDocumentation:\n{f['doc'][:300]}\nModel wrote: {f['gerado'].strip()[:200]}\nCorrect: {f['alvo'][:200]}\nWhy it failed: {f['motivo'][:150]}"
            for j, f in enumerate(bloco)
        )
        candidatas.append(
            perguntar(
                proposer,
                f"You review mistakes of a code-completion model on PyTorch API calls. Below are failures. Write 3 to 6 SHORT, GENERAL notes (one line each, no task-specific details, no copied answers) that would help the model avoid these mistakes. Output only the notes, one per line, starting with '- '.\n\n{exemplos}",
                500,
            )
        )
    todas = "\n".join(candidatas)
    atuais = f"Current notes:\n{notas_atuais}\n\n" if notas_atuais else ""
    final = perguntar(
        proposer,
        f"{atuais}Candidate notes from several batches of failures:\n{todas}\n\nMerge them into AT MOST {MAX_NOTAS} short, general, non-redundant notes (one per line, starting with '- '), at most {LIM_CHARS} characters in total. Do not mention specific tasks or copy literal answers. Output only the notes.",
        900,
    )
    linhas = [ln.strip() for ln in final.splitlines() if ln.strip().startswith("-")][:MAX_NOTAS]
    return "\n".join(linhas)[:LIM_CHARS]


def evoluir(m: str) -> None:
    arq = SAIDA / f"notas_{m}.txt"
    if arq.exists():
        print("JA_EXISTE", arq, flush=True)
        return
    SAIDA.mkdir(parents=True, exist_ok=True)
    tarefas = carregar_tarefas_treino(reter="1.10.0")
    apis = sorted({chave_api(t.target) for t in tarefas})
    rnd = random.Random(0)
    rnd.shuffle(apis)
    val_apis = set(apis[int(0.8 * len(apis)) :])
    evo = [t for t in tarefas if chave_api(t.target) not in val_apis]
    val = [t for t in tarefas if chave_api(t.target) in val_apis]
    print(f"EVOLUCAO {m}: {len(evo)} tarefas de evolução, {len(val)} de validação", flush=True)
    alvo = backend_de(m)
    proposer = alvo if m == "M14" else TransformersBackend(MODELOS["M14"](), semente=0)
    por_id = {f"{t.versao_alvo}|{t.id_tarefa}": t for t in tarefas}  # ids se repetem entre versões
    notas = ""
    log: list[dict] = []
    acc_val = sum(r["ok"] for r in rodar(alvo, val, f"ev-{m}-val0", None).values())
    print(f"VALIDACAO sem notas: {acc_val}/{len(val)}", flush=True)
    for it in (1, 2):
        res = rodar(alvo, evo, f"ev-{m}-it{it}", notas or None)
        falhas = [
            {
                "contexto": por_id[i].left_context,
                "doc": por_id[i].observacao,
                "gerado": r["gerado"],
                "alvo": por_id[i].target,
                "motivo": r["motivo"],
            }
            for i, r in res.items()
            if not r["ok"]
        ]
        print(f"ITERACAO {it}: {len(falhas)} falhas em {len(res)} tarefas de evolução", flush=True)
        if not falhas:
            break
        novas = propor(proposer, falhas, notas)
        acc_nova = sum(r["ok"] for r in rodar(alvo, val, f"ev-{m}-val{it}", novas).values())
        aceita = bool(novas) and acc_nova >= acc_val + 1
        print(
            f"PORTA it{it}: validação com notas {acc_nova} contra {acc_val}: {'ACEITA' if aceita else 'REJEITADA'}",
            flush=True,
        )
        log.append(
            {
                "iteracao": it,
                "falhas": len(falhas),
                "val_antes": acc_val,
                "val_com_notas": acc_nova,
                "aceita": aceita,
                "notas_propostas": novas,
            }
        )
        if aceita:
            notas, acc_val = novas, acc_nova
    arq.write_text(notas if notas else "NENHUMA")
    (SAIDA / f"evolucao_{m}.json").write_text(
        json.dumps(
            {"modelo": m, "n_evolucao": len(evo), "n_validacao": len(val), "log": log},
            ensure_ascii=False,
            indent=1,
        )
    )
    print("NOTAS", m, "NENHUMA" if not notas else f"{len(notas)} caracteres", flush=True)
    print("PRONTO evoluir", m, flush=True)


def geral() -> None:
    arq = SAIDA / "notas_geral.txt"
    if arq.exists():
        print("JA_EXISTE", arq, flush=True)
        return
    SAIDA.mkdir(parents=True, exist_ok=True)
    b = backend_de("M14")
    txt = perguntar(
        b,
        f"Write AT MOST {MAX_NOTAS} short, general guidelines for writing correct PyTorch code that completes API calls (naming, deprecated APIs, argument order, common pitfalls between PyTorch versions). One per line, starting with '- ', at most {LIM_CHARS} characters in total. Do not refer to any specific task.",
        900,
    )
    linhas = [ln.strip() for ln in txt.splitlines() if ln.strip().startswith("-")][:MAX_NOTAS]
    arq.write_text("\n".join(linhas)[:LIM_CHARS])
    print("NOTAS geral", len(arq.read_text()), "caracteres", flush=True)
    print("PRONTO geral", flush=True)


def avaliar(m: str, cond: str, conj: str) -> None:
    arq = SAIDA / f"res_{m}_{cond}_{conj}.json"
    if arq.exists():
        print("JA_EXISTE", arq, flush=True)
        return
    outro = "M7" if m == "M14" else "M14"
    fonte = {
        "K1": SAIDA / f"notas_{m}.txt",
        "K2": SAIDA / "notas_geral.txt",
        "K3": SAIDA / f"notas_{outro}.txt",
    }[cond]
    notas = fonte.read_text()
    if notas == "NENHUMA":
        arq.write_text(
            json.dumps({"pulado": "nenhuma nota encontrada na evolução", "acertos": None})
        )
        print(f"RESULTADO {m} {cond} {conj}: PULADO (nenhuma nota)", flush=True)
        return
    if conj == "dev":
        tarefas = carregar_tarefas_libevolution(
            versao="1_10_0", baixar=False, limite_observacao=500, excluir_api=_excluido
        )
    else:
        tarefas = carregar_tarefas_libevolution(versao="2_0_0", baixar=False, limite_observacao=500)
    res = rodar(backend_de(m), tarefas, f"av-{m}-{cond}-{conj}", notas)
    ac = sum(r["ok"] for r in res.values())
    arq.write_text(
        json.dumps(
            {
                "acertos": ac,
                "n": len(res),
                "por_tarefa": {i.split("|")[-1]: r["ok"] for i, r in res.items()},
                "notas_chars": len(notas),
            }
        )
    )
    print(f"RESULTADO {m} {cond} {conj}: {ac}/{len(res)}", flush=True)


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "evoluir":
        evoluir(sys.argv[2])
    elif cmd == "geral":
        geral()
    else:
        avaliar(sys.argv[2], sys.argv[3], sys.argv[4])
