# ruff: noqa: E501
"""Plano dos modelos recentes: N1 (Qwen3.5-9B chat), N2 (Qwen3.5-9B-Base FIM), N3 (Mellum2.1-Thinking chat).

Uso: HF_HOME=... uv run python -m scripts.modelos_recentes <N1|N2|N3>
Retomável: cada (candidato, conjunto) grava resultados/modelos_recentes_2026-11/<id>_<conj>.json ao terminar.
Dev primeiro (só compatibilidade; N2 com menos de 5 acertos no dev não vai às 31).
"""

import json
import sys
from pathlib import Path

from huggingface_hub import snapshot_download

from save.backends.transformers_ import TransformersBackend
from save.especializacao.dados import _excluido
from save.experimentos.melhoria import executar_variante
from save.tarefas.libevolution import carregar_tarefas_libevolution

SAIDA = Path("resultados/modelos_recentes_2026-11")
D = Path("resultados/melhoria_2026-10")
CAND = {
    "N1": dict(
        repo="Qwen/Qwen3.5-9B",
        variante="A1",
        max_tokens=512,
        classe="image_text",
        chat_kwargs={"enable_thinking": False},
        raciocinio=False,
    ),
    "N2": dict(
        repo="Qwen/Qwen3.5-9B-Base",
        variante="A4",
        max_tokens=128,
        classe="image_text",
        chat_kwargs={},
        raciocinio=False,
    ),
    "N3": dict(
        repo="JetBrains/Mellum2.1-12B-A2.5B-Thinking",
        variante="A1",
        max_tokens=4096,
        classe=None,
        chat_kwargs={},
        raciocinio=True,
    ),
}


def main() -> None:
    cid = sys.argv[1]
    c = CAND[cid]
    SAIDA.mkdir(parents=True, exist_ok=True)
    caminho_modelo = snapshot_download(c["repo"])
    backend = TransformersBackend(
        caminho_modelo,
        semente=0,
        chat_kwargs=c["chat_kwargs"],
        classe_modelo=c["classe"],
        remover_raciocinio=c["raciocinio"],
    )
    for conj in ("dev", "final"):
        arq = SAIDA / f"{cid}_{conj}.json"
        if arq.exists():
            print("JA_EXISTE", arq, flush=True)
            continue
        if conj == "final" and cid == "N2":
            dev = json.loads((SAIDA / "N2_dev.json").read_text())
            if dev["acertos"] < 5:
                arq.write_text(
                    json.dumps({"pulado": "FIM não funcional (dev < 5)", "acertos": None, "n": 0})
                )
                print("RESULTADO N2 final: PULADO (FIM não funcional)", flush=True)
                continue
        if conj == "dev":
            tarefas = carregar_tarefas_libevolution(
                versao="1_10_0", baixar=False, limite_observacao=500, excluir_api=_excluido
            )
        else:
            tarefas = carregar_tarefas_libevolution(
                versao="2_0_0", baixar=False, limite_observacao=500
            )
        caminho = executar_variante(
            tarefas,
            backend,
            c["variante"],
            diretorio=D,
            execucao=f"mr-{cid}-{conj}",
            max_tokens=c["max_tokens"],
        )
        ok: dict[str, bool] = {}
        trunc = tok_max = 0
        for linha in caminho.read_text().splitlines():
            x = json.loads(linha)
            ok[x["id_tarefa"]] = ok.get(x["id_tarefa"], False) or x["ok"]
            trunc += bool(x.get("truncada"))
            tok_max = max(tok_max, x.get("tokens_entrada") or 0)
        res = {
            "acertos": sum(ok.values()),
            "n": len(ok),
            "truncadas": trunc,
            "maior_prompt": tok_max,
            "telemetria": str(caminho),
            "por_tarefa": ok,
        }
        arq.write_text(json.dumps(res))
        print(
            f"RESULTADO {cid} {conj}: {res['acertos']}/{res['n']} | truncadas {trunc} | maior_prompt {tok_max} | {caminho}",
            flush=True,
        )
    backend.descarregar()
    print("PRONTO", cid, flush=True)


if __name__ == "__main__":
    main()
