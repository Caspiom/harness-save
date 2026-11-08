# ruff: noqa: E501
"""C2 (Etapa C): tempos reais de carga, descarga e troca de especialistas (modelo-base + adaptador).

Seis especialistas (1,5B, 7B base e 14B, cada um nas versões dev e final). Parte 1: por especialista, três
ciclos carga -> uma geração curta -> descarga (memória medida na GPU). Parte 2: sequência de pedidos com
orçamento que cabe um especialista grande por vez, para medir a troca com remoção. Uma carga por vez.

Uso: modellease run c2-trocas --provider none --timeout 7200 -- uv run python -m scripts.c2_medir_trocas
Saída: resultados/etapa_c_2026-11/c2_trocas.json (e eventos em c2_eventos.jsonl)
"""

import gc
import json
import time
from pathlib import Path

import torch

from save.backends.transformers_ import TransformersBackend
from save.servidor.pool import Especialista, Pool, medir_trocas
from scripts.sementes import ADAPT, modelo_de

SAIDA = Path("resultados/etapa_c_2026-11")
MODELOS = {"1_5b": ("1_5b", "peq-1_5b"), "7b-base": ("7b-base", "base-7b"), "14b": ("14b", "g14b")}
REPETICOES = 3


def gb_gpu() -> float:
    torch.cuda.synchronize()
    return torch.cuda.memory_allocated() / 1e9


def fabrica(modelo: str, adaptador: str):
    return lambda: TransformersBackend(modelo_de(modelo), semente=0, adaptador=str(ADAPT / adaptador))


def parte1() -> list[dict]:
    linhas = []
    for rotulo, (modelo, base_ad) in MODELOS.items():
        for versao in ("dev", "final"):
            ad = f"{base_ad}-{versao}"
            for rep in range(1, REPETICOES + 1):
                antes = gb_gpu()
                b = fabrica(modelo, ad)()
                t0 = time.perf_counter()
                b.carregar()
                ms_carga = (time.perf_counter() - t0) * 1000
                mem = gb_gpu() - antes
                r = b.gerar_bruto("def f(x):\n    return", max_tokens=16)
                t1 = time.perf_counter()
                b.descarregar()
                del b
                gc.collect()
                torch.cuda.empty_cache()
                ms_desc = (time.perf_counter() - t1) * 1000
                linhas.append(
                    {"modelo": rotulo, "versao": versao, "rep": rep, "ms_carga": round(ms_carga),
                     "ms_descarga": round(ms_desc), "gb_gpu": round(mem, 2), "ms_geracao_16tok": r.ms}
                )
                print("P1", linhas[-1], flush=True)
    return linhas


def parte2(tamanhos: dict[str, float]) -> dict:
    esps = []
    for rotulo, (modelo, base_ad) in MODELOS.items():
        for versao in ("dev", "final"):
            nome = f"{rotulo}-{versao}"
            esps.append(Especialista(nome, tamanhos[nome], fabrica(modelo, f"{base_ad}-{versao}")))
    eventos: list[dict] = []
    # orçamento: o maior especialista (14B) mais o menor (1,5B); força remoções ao alternar os grandes
    orcamento = max(tamanhos.values()) + min(tamanhos.values()) + 0.5
    pool = Pool(esps, orcamento_gb=orcamento, registrar=eventos.append)
    sequencia = [
        "7b-base-final", "7b-base-dev", "7b-base-final", "1_5b-final", "14b-final",
        "7b-base-final", "14b-dev", "1_5b-dev", "14b-final", "7b-base-dev",
    ]
    passos = medir_trocas(pool, sequencia)
    est = pool.estatisticas()
    pool.descarregar_todos()
    gc.collect()
    torch.cuda.empty_cache()
    for p in passos:
        print("P2", p, flush=True)
    return {"orcamento_gb": round(orcamento, 2), "sequencia": sequencia, "passos": passos, "estatisticas": est, "eventos": len(eventos)}


def main() -> None:
    SAIDA.mkdir(parents=True, exist_ok=True)
    p1 = parte1()
    tamanhos = {}
    for lin in p1:
        tamanhos.setdefault(f"{lin['modelo']}-{lin['versao']}", []).append(lin["gb_gpu"])
    tamanhos = {k: round(sum(v) / len(v), 2) for k, v in tamanhos.items()}
    p2 = parte2(tamanhos)
    (SAIDA / "c2_trocas.json").write_text(
        json.dumps({"tamanhos_gb": tamanhos, "parte1": p1, "parte2": p2}, ensure_ascii=False, indent=1)
    )
    print("RESULTADO C2:", json.dumps(tamanhos), flush=True)
    print("PRONTO", flush=True)


if __name__ == "__main__":
    main()
