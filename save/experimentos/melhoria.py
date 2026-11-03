"""Executor das variantes de prompt do plano de melhoria (A0 a A4) sobre um conjunto de tarefas.

Mesmo verificador, mesmo laço de retrabalho (até ``teto_tentativas``) e mesma telemetria do
estudo de viabilidade; a variante vai no nome da execução. A4 (FIM) é determinística e não tem
histórico de falhas: roda uma única tentativa (declarado no registro de desvios do plano).
"""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path
from typing import TYPE_CHECKING

from save.bracos.variantes import mensagens_variante, prompt_fim
from save.experimentos.passo_zero_versao import extrair_codigo
from save.telemetria.jsonl import Registro, Telemetria
from save.verificadores.correspondencia import pontuar_f1_api, verificar_correspondencia

if TYPE_CHECKING:
    from save.backends.transformers_ import TransformersBackend
    from save.experimentos.passo_zero_versao import Tarefa

EXPERIMENTO = "melhoria_prompt"


def executar_variante(
    tarefas: Sequence[Tarefa],
    backend: TransformersBackend,
    variante: str,
    *,
    diretorio: Path | str,
    execucao: str,
    max_tokens: int = 512,
    teto_tentativas: int = 3,
    limite_direita: int = 1500,
    notas: str | None = None,
) -> Path:
    """Roda uma variante em todas as tarefas e grava a telemetria (uma linha por tentativa)."""
    tentativas_max = 1 if variante == "A4" else teto_tentativas
    with Telemetria(EXPERIMENTO, diretorio=diretorio, execucao=execucao) as telemetria:
        for tarefa in tarefas:
            historico: list[tuple[str, str]] = []
            for tentativa in range(1, tentativas_max + 1):
                if variante == "A4":
                    resposta = backend.gerar_bruto(
                        prompt_fim(tarefa, limite_direita, notas), max_tokens=min(max_tokens, 128)
                    )
                else:
                    resposta = backend.gerar(
                        mensagens_variante(tarefa, variante, historico), max_tokens=max_tokens
                    )
                codigo = extrair_codigo(resposta.texto)
                resultado = verificar_correspondencia(codigo, tarefa.target)
                telemetria.registrar(
                    Registro(
                        experimento=EXPERIMENTO,
                        id_tarefa=tarefa.id_tarefa,
                        braco="e0",
                        modelo=backend.nome,
                        adaptador=getattr(backend, "adaptador_id", None),
                        biblioteca=tarefa.biblioteca,
                        versao_alvo=tarefa.versao_alvo,
                        tentativa=tentativa,
                        tokens_entrada=resposta.tokens_entrada,
                        tokens_saida=resposta.tokens_saida,
                        ms=resposta.ms,
                        ok=resultado.aprovado,
                        temperatura=getattr(backend, "temperatura", 0.0),
                        truncada=resposta.truncada,
                        motivo_falha=None if resultado.aprovado else resultado.motivo,
                        semente=getattr(backend, "semente", None),
                        f1_api=pontuar_f1_api(codigo, tarefa.target),
                        texto_gerado=resposta.texto,
                    )
                )
                if resultado.aprovado:
                    break
                historico.append((codigo, resultado.motivo or ""))
    return telemetria.caminho


def executar_fim_recuperado(
    tarefas: Sequence[Tarefa],
    documentos: Sequence[list[str]],
    backend: TransformersBackend,
    *,
    diretorio: Path | str,
    execucao: str,
    max_tokens: int = 128,
    limite: int = 350,
    limite_direita: int = 1500,
) -> Path:
    """FIM com documentos recuperados (tentativa única), mesma telemetria e verificador."""
    from save.bracos.variantes import prompt_fim_com_documentos

    with Telemetria(EXPERIMENTO, diretorio=diretorio, execucao=execucao) as telemetria:
        for tarefa, docs in zip(tarefas, documentos, strict=True):
            resposta = backend.gerar_bruto(
                prompt_fim_com_documentos(tarefa, docs, limite, limite_direita),
                max_tokens=max_tokens,
            )
            codigo = extrair_codigo(resposta.texto)
            resultado = verificar_correspondencia(codigo, tarefa.target)
            telemetria.registrar(
                Registro(
                    experimento=EXPERIMENTO,
                    id_tarefa=tarefa.id_tarefa,
                    braco="e0",
                    modelo=backend.nome,
                    adaptador=getattr(backend, "adaptador_id", None),
                    biblioteca=tarefa.biblioteca,
                    versao_alvo=tarefa.versao_alvo,
                    tentativa=1,
                    tokens_entrada=resposta.tokens_entrada,
                    tokens_saida=resposta.tokens_saida,
                    ms=resposta.ms,
                    ok=resultado.aprovado,
                    temperatura=getattr(backend, "temperatura", 0.0),
                    truncada=resposta.truncada,
                    motivo_falha=None if resultado.aprovado else resultado.motivo,
                    semente=getattr(backend, "semente", None),
                    f1_api=pontuar_f1_api(codigo, tarefa.target),
                    texto_gerado=resposta.texto,
                )
            )
    return telemetria.caminho
