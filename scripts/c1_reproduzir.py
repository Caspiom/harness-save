# ruff: noqa: E501
"""C1 (Etapa C): as 31 tarefas passam pelo servidor e reproduzem a contagem do harness.

Sobe o servidor com o 7B base + adaptador final (cenário A do plano de sementes: formato FIM, direita de 1.500,
tentativa única, 128 tokens), envia cada prompt por HTTP e verifica pela correspondência. Compara com a execução
de referência do harness (22 de 31) tarefa a tarefa.

Uso: modellease run c1-reproducao --provider none --timeout 3600 -- uv run python -m scripts.c1_reproduzir
"""

import json
import time
import urllib.request
from pathlib import Path

from save.backends.transformers_ import TransformersBackend
from save.bracos.variantes import prompt_fim
from save.experimentos.passo_zero_versao import extrair_codigo
from save.servidor.api import Servidor
from save.tarefas.libevolution import carregar_tarefas_libevolution
from save.telemetria.jsonl import Telemetria
from save.verificadores.correspondencia import verificar_correspondencia
from scripts.sementes import ADAPT, modelo_de

REFERENCIA = Path("resultados/melhoria_2026-10/2026-10-31_melhoria_prompt_16.jsonl")
SAIDA = Path("resultados/etapa_c_2026-11")


def referencia() -> dict[str, bool]:
    ok: dict[str, bool] = {}
    for linha in REFERENCIA.read_text().splitlines():
        r = json.loads(linha)
        if r["versao_alvo"] == "2.0.0" and r["adaptador"] == "base-7b-final":
            ok[r["id_tarefa"]] = str(r["ok"]).lower() == "true"
    return ok


def post(porta: int, rota: str, corpo: dict) -> dict:
    req = urllib.request.Request(
        f"http://127.0.0.1:{porta}{rota}",
        data=json.dumps(corpo).encode(),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=600) as r:
        return json.loads(r.read())


def main() -> None:
    SAIDA.mkdir(parents=True, exist_ok=True)
    tarefas = carregar_tarefas_libevolution(versao="2_0_0", baixar=False, limite_observacao=500)
    backend = TransformersBackend(
        modelo_de("7b-base"), semente=0, adaptador=str(ADAPT / "base-7b-final")
    )
    backend.carregar()
    ref = referencia()
    resultados: dict[str, dict] = {}
    with Telemetria("servidor", diretorio=SAIDA / "telemetria", execucao="c1-reproducao") as tel:
        servidor = Servidor(backend, telemetria=tel)
        porta = servidor.iniciar()
        try:
            for t in tarefas:
                inicio = time.perf_counter()
                r = post(
                    porta,
                    "/v1/gerar_bruto",
                    {"prompt": prompt_fim(t, 1500, None), "max_tokens": 128, "id": t.id_tarefa},
                )
                total_ms = round((time.perf_counter() - inicio) * 1000)
                ok = verificar_correspondencia(extrair_codigo(r["texto"]), t.target).aprovado
                resultados[t.id_tarefa] = {
                    "ok": ok,
                    "ref": ref.get(t.id_tarefa),
                    "ms_backend": r["ms"],
                    "ms_total": total_ms,
                }
                print(t.id_tarefa, ok, ref.get(t.id_tarefa), r["ms"], total_ms, flush=True)
        finally:
            servidor.parar()
            backend.descarregar()
    n_ok = sum(v["ok"] for v in resultados.values())
    n_ref = sum(bool(v["ref"]) for v in resultados.values())
    difs = [i for i, v in resultados.items() if v["ok"] != v["ref"]]
    sobrecarga = [v["ms_total"] - v["ms_backend"] for v in resultados.values()]
    saida = {
        "servidor_ok": n_ok,
        "referencia_ok": n_ref,
        "n": len(resultados),
        "tarefas_diferentes": difs,
        "sobrecarga_http_ms_mediana": sorted(sobrecarga)[len(sobrecarga) // 2],
        "por_tarefa": resultados,
    }
    (SAIDA / "c1_reproducao.json").write_text(json.dumps(saida, ensure_ascii=False, indent=1))
    print(f"RESULTADO C1: servidor {n_ok}/31 | referência {n_ref}/31 | diferentes: {difs}", flush=True)
    print("PRONTO", flush=True)


if __name__ == "__main__":
    main()
