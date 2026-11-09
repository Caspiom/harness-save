# ruff: noqa: E501
"""C6 (Etapa C): conversador + agente A2A com o 7B base real; fronteira reproduzida do registro do B2.

1) Calibra tau no dev (adaptador dev, 43 tarefas) pelo critério do C5 (precisão >= 90% entre as aceitas).
2) Nas 31 tarefas (adaptador final), cada pedido passa pelo conversador: A2A -> confiança -> revisão -> escalada.
Pré-registro: docs/PLANO-etapa-c-2026-11-08.md, seção 12.
Uso: modellease run c6-conversador --provider none --timeout 7200 -- uv run python -m scripts.c6_conversador
Saída: resultados/etapa_c_2026-11/c6_conversador.json
"""

import json
import statistics as st
from pathlib import Path

from save.backends.transformers_ import TransformersBackend
from save.bracos.variantes import prompt_fim
from save.especializacao.dados import _excluido
from save.experimentos.passo_zero_versao import extrair_codigo
from save.roteamento.roteadores import normalizar
from save.servidor.a2a import AgenteA2A, ClienteA2A
from save.servidor.conversador import Conversador
from save.tarefas.libevolution import carregar_tarefas_libevolution
from save.verificadores.correspondencia import verificar_correspondencia
from scripts.c5_triagem import PASSO_ZERO
from scripts.sementes import ADAPT, modelo_de

SAIDA = Path("resultados/etapa_c_2026-11")


def norm(texto: str) -> str:
    return normalizar(extrair_codigo(texto))


def calibrar_tau() -> tuple[float | None, dict]:
    tarefas = carregar_tarefas_libevolution(
        versao="1_10_0", baixar=False, limite_observacao=500, excluir_api=_excluido
    )
    b = TransformersBackend(modelo_de("7b-base"), semente=0, adaptador=str(ADAPT / "base-7b-dev"))
    b.carregar()
    pares = []
    for t in tarefas:
        p = prompt_fim(t, 1500, None)
        r = b.gerar_bruto(p, max_tokens=128)
        ok = verificar_correspondencia(extrair_codigo(r.texto), t.target).aprovado
        pares.append((b.pontuar_resposta(p, norm(r.texto)), ok))
        print("DEV", t.id_tarefa, ok, round(pares[-1][0], 4), flush=True)
    b.descarregar()
    tau = None
    for cand in sorted({s for s, _ in pares}):
        ac = [ok for s, ok in pares if s >= cand]
        if ac and sum(ac) / len(ac) >= 0.90:
            tau = cand
            break
    info = {
        "ok_dev": sum(ok for _, ok in pares),
        "n": len(pares),
        "aceitas_dev": sum(s >= tau for s, _ in pares) if tau is not None else 0,
    }
    return tau, info


def b2_registro() -> dict[str, str]:
    tentativas: dict[str, list[tuple[bool, str]]] = {}
    for linha in PASSO_ZERO.read_text().splitlines():
        r = json.loads(linha)
        if r["braco"] == "b2" and r["versao_alvo"] == "2.0.0":
            tentativas.setdefault(r["id_tarefa"], []).append((bool(r["ok"]), r["texto_gerado"]))
    return {t: next((x for ok, x in v if ok), v[-1][1]) for t, v in tentativas.items()}


def main() -> None:
    SAIDA.mkdir(parents=True, exist_ok=True)
    tau, info = calibrar_tau()
    print("TAU_DEV", tau, info, flush=True)
    if tau is None:
        (SAIDA / "c6_conversador.json").write_text(json.dumps({"tau": None, **info}))
        return
    tarefas = carregar_tarefas_libevolution(versao="2_0_0", baixar=False, limite_observacao=500)
    alvo = {t.id_tarefa: t for t in tarefas}
    b2 = b2_registro()
    backend = TransformersBackend(
        modelo_de("7b-base"), semente=0, adaptador=str(ADAPT / "base-7b-final")
    )
    backend.carregar()
    agente = AgenteA2A(
        backend,
        nome="pytorch-2.0.0",
        descricao="Especialista PyTorch 2.0.0 (7B base + LoRA)",
        versao="2.0.0",
        normalizar=norm,
    )
    agente.iniciar()
    conv = Conversador(
        {"2.0.0": ClienteA2A(agente.url)}, lambda texto, meta: b2[meta["id"]], limiar=tau
    )
    linhas = []
    try:
        for t in tarefas:
            r = conv.atender(
                prompt_fim(t, 1500, None), versao="2.0.0", metadata={"id": t.id_tarefa}
            )
            ok = verificar_correspondencia(
                extrair_codigo(r.texto), alvo[t.id_tarefa].target
            ).aprovado
            linhas.append(
                {
                    "id": t.id_tarefa,
                    "ok": ok,
                    "origem": r.origem,
                    "motivo": r.motivo_escalada,
                    "confianca": r.confianca,
                    "ms_total": round(r.ms_total),
                    "ms_especialista": r.ms_especialista,
                    "ms_confianca": r.ms_confianca,
                    "ms_orquestracao": round(r.ms_orquestracao, 1),
                    "bytes_env": r.bytes_enviados,
                    "bytes_rec": r.bytes_recebidos,
                }
            )
            print("C6", linhas[-1], flush=True)
    finally:
        agente.parar()
        backend.descarregar()
    loc = [x for x in linhas if x["origem"] == "local"]
    saida = {
        "tau_dev": tau,
        **info,
        "acertos_sistema": sum(x["ok"] for x in linhas),
        "n": len(linhas),
        "atendidas_localmente": len(loc),
        "cobertura_pct": round(100 * len(loc) / len(linhas), 1),
        "acertos_locais_entre_aceitos": sum(x["ok"] for x in loc),
        "escaladas_por": {
            m: sum(x["motivo"] == m for x in linhas)
            for m in ("confianca", "revisao", "sem_especialista", "erro_a2a")
        },
        "sobrecarga": {
            "ms_orquestracao_mediana": st.median(
                x["ms_orquestracao"] for x in linhas if x["origem"] == "local"
            )
            if loc
            else None,
            "ms_confianca_mediana": st.median(x["ms_confianca"] for x in linhas),
            "ms_especialista_mediana": st.median(x["ms_especialista"] for x in linhas),
            "bytes_env_mediana": st.median(x["bytes_env"] for x in linhas),
            "bytes_rec_mediana": st.median(x["bytes_rec"] for x in linhas),
        },
        "por_tarefa": linhas,
    }
    (SAIDA / "c6_conversador.json").write_text(json.dumps(saida, ensure_ascii=False, indent=1))
    print(
        "RESULTADO C6:",
        json.dumps({k: v for k, v in saida.items() if k != "por_tarefa"}, ensure_ascii=False),
        flush=True,
    )
    print("PRONTO", flush=True)


if __name__ == "__main__":
    main()
