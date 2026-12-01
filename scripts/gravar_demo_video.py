# ruff: noqa: E501
"""Grava a demonstração do SAVE para vídeo: painel de terminal real (versão atual da main) com o especialista real.

Sobe o 7B base + adaptador final (PyTorch 2.0.0) como agente A2A, o conversador (fronteira reproduzida do registro do B2)
e o painel Textual; envia pedidos reais (tarefas do LibEvolutionEval) e salva uma captura SVG a cada passo.

Uso: .venv/bin/python -m scripts.gravar_demo_video --saida /caminho/quadros
"""

import argparse
import asyncio
import json
import re
from pathlib import Path

from save.backends.transformers_ import TransformersBackend
from save.bracos.variantes import prompt_fim
from save.interface.tui import PainelSAVE
from save.servidor.a2a import AgenteA2A, ClienteA2A
from save.servidor.conversador import Conversador
from save.tarefas.libevolution import carregar_tarefas_libevolution
from scripts.c6_conversador import b2_registro, norm
from scripts.sementes import ADAPT, modelo_de

SEQUENCIA = ["libevo-torch-01", "libevo-torch-05", "libevo-torch-04", "libevo-torch-11", "libevo-torch-07", "libevo-torch-19"]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--saida", required=True)
    args = ap.parse_args()
    saida = Path(args.saida)
    saida.mkdir(parents=True, exist_ok=True)
    tau = json.loads(Path("resultados/etapa_c_2026-11/c6_conversador.json").read_text())["tau_dev"]
    tarefas = {t.id_tarefa: t for t in carregar_tarefas_libevolution(versao="2_0_0", baixar=False, limite_observacao=500)}
    b2 = b2_registro()
    backend = TransformersBackend(modelo_de("7b-base"), semente=0, adaptador=str(ADAPT / "base-7b-final"))
    backend.carregar()
    agente = AgenteA2A(backend, nome="pytorch-2.0.0", descricao="Especialista PyTorch 2.0.0 (7B base + LoRA)", versao="2.0.0", normalizar=norm)
    agente.iniciar()
    conv = Conversador({"2.0.0": ClienteA2A(agente.url)}, lambda texto, meta: b2[meta["id"]], limiar=tau)

    def atender(texto: str, versao: str):
        tid = re.search(r"libevo-torch-\d+", texto).group(0)
        return conv.atender(prompt_fim(tarefas[tid], 1500, None), versao=versao, metadata={"id": tid})

    app = PainelSAVE(atender, versao="2.0.0", versoes=["2.0.0"])
    registro = []

    async def sessao() -> None:
        async with app.run_test(size=(124, 38)) as pilot:
            app.save_screenshot(str(saida / "q00_inicio.svg"))
            await digitar(pilot, "/help")
            app.save_screenshot(str(saida / "q01_help.svg"))
            for i, tid in enumerate(SEQUENCIA, start=1):
                texto = f"Completar a chamada de API da tarefa {tid}"
                # digitação progressiva: uma captura a cada 6 caracteres, para animar no vídeo
                for k in range(0, len(texto), 6):
                    pilot.app.query_one("Input").value = texto[: k + 6] if k + 6 < len(texto) else texto
                    await pilot.pause(0.05)
                    app.save_screenshot(str(saida / f"q{i + 1:02d}d{k // 6:02d}.svg"))
                pilot.app.query_one("Input").value = texto
                await pilot.pause(0.2)
                app.save_screenshot(str(saida / f"q{i + 1:02d}a_digitado.svg"))
                antes = len(app.resultados)
                await pilot.press("enter")
                await pilot.pause(0.15)
                app.save_screenshot(str(saida / f"q{i + 1:02d}p_processando.svg"))
                for _ in range(600):
                    await pilot.pause(0.2)
                    if len(app.resultados) > antes:
                        break
                r = app.resultados[-1]
                registro.append({"id": tid, "origem": r.origem, "motivo": r.motivo_escalada, "confianca": r.confianca, "ms_total": round(r.ms_total), "ms_orq": round(r.ms_orquestracao, 1), "ms_conf": r.ms_confianca, "texto": r.texto})
                print("PEDIDO", registro[-1], flush=True)
                await pilot.pause(0.3)
                app.save_screenshot(str(saida / f"q{i + 1:02d}b_resposta.svg"))

    async def digitar(pilot, t: str) -> None:
        pilot.app.query_one("Input").value = t
        await pilot.press("enter")
        await pilot.pause(0.3)

    try:
        asyncio.run(sessao())
    finally:
        agente.parar()
        backend.descarregar()
    (saida / "sessao.json").write_text(json.dumps({"tau": tau, "pedidos": registro}, ensure_ascii=False, indent=1))
    print("PRONTO", len(registro), "pedidos", flush=True)


if __name__ == "__main__":
    main()
