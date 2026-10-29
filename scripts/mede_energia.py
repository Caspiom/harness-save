"""Mede a energia da GPU durante a avaliação local (E e E0 com o adaptador de 3 épocas).
Amostra a potência da GPU (nvidia-smi, 1 Hz) numa thread; mede 60 s de repouso antes, marca o início
e o fim de cada braço e grava tudo em harness-save/resultados/passo_zero_2026-10/energia_gpu.json.
Só a GPU: não inclui CPU, memória, ventoinhas nem perdas da fonte (não há medidor de tomada).
Uso (de dentro de ~/Projetos/harness-save):
    HF_HOME=... uv run python scripts/mede_energia.py <modelo_id> <adaptador_dir>
"""

import json
import subprocess
import sys
import threading
import time
from pathlib import Path

from save.backends.transformers_ import TransformersBackend
from save.experimentos.passo_zero_versao import executar
from save.tarefas.libevolution import carregar_tarefas_libevolution

modelo_id, adaptador = sys.argv[1], sys.argv[2]
amostras: list[tuple[float, float]] = []
parar = threading.Event()


def amostrar():
    while not parar.is_set():
        t = time.time()
        try:
            w = float(
                subprocess.check_output(
                    ["nvidia-smi", "--query-gpu=power.draw", "--format=csv,noheader,nounits"],
                    text=True,
                ).strip()
            )
            amostras.append((t, w))
        except Exception:
            pass
        time.sleep(max(0.0, 1.0 - (time.time() - t)))


threading.Thread(target=amostrar, daemon=True).start()
tarefas = carregar_tarefas_libevolution(versao="2_0_0")
local = TransformersBackend(modelo_id, semente=0, adaptador=adaptador)
marcas = {}
time.sleep(60)  # repouso, com o modelo carregado e sem gerar (referência)
marcas["repouso"] = (amostras[0][0], time.time())
for braco in ("e0", "e"):
    ini = time.time()
    executar(tarefas, {braco: local}, execucao=f"energia-lora-v1-{braco}")
    marcas[braco] = (ini, time.time())
    time.sleep(15)
parar.set()
out = {"marcas": marcas, "amostras": amostras, "n_tarefas": len(tarefas)}
Path("resultados/passo_zero_2026-10/energia_gpu.json").write_text(json.dumps(out))
print("PRONTO", {k: round(v[1] - v[0]) for k, v in marcas.items()}, flush=True)
