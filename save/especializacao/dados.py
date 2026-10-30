"""Conjunto de treino do adaptador LoRA (Etapa B).

Fonte: o recorte curado ``torch_hard_introduced_or_deprecated`` do LibEvolutionEval nas
versões 1.1.0, 1.2.0, 1.4.0, 1.6.0, 1.8.0 e 1.10.0 do PyTorch. A versão 2.0.0 é reservada
para a avaliação (``save.tarefas.libevolution``), de modo que não há vazamento exato nem
sobreposição de API entre treino e avaliação (regra de não vazamento do projeto).

Exclusões: exemplos cuja API é da família das dez tarefas manuais (``torch.linalg.*``,
``torch.use_deterministic_algorithms``, ``torch.stft``), para não enviesar aquela parte da
avaliação. Seleção aprovada em 29/09/2026: 280 exemplos, 262 após a exclusão.

Cada exemplo vira uma conversa no MESMO formato do braço E (papel de sistema fixando a
biblioteca e a versão do exemplo + instrução de completação), com a resposta esperada em um
bloco de código. Sem documentação no contexto: o adaptador deve internalizar o conhecimento.
"""

from __future__ import annotations

import json
import tarfile
from pathlib import Path

from save.backends.base import Mensagem, assistente, sistema, usuario
from save.bracos._prompt import INSTRUCAO_COMPLETACAO

VERSOES_TREINO = ("1_1_0", "1_2_0", "1_4_0", "1_6_0", "1_8_0", "1_10_0")
VERSAO_AVALIACAO = "2_0_0"
ARQUIVO_EXEMPLOS = "pytorch_eval_examples.tar.gz"
_RECORTE = "torch_hard_introduced_or_deprecated"
_PREFIXOS_EXCLUIDOS = ("torch.linalg.",)
_APIS_EXCLUIDAS = {"torch.use_deterministic_algorithms", "torch.stft"}


def _ler_versao(cache: Path, versao: str) -> list[dict]:
    with tarfile.open(cache / ARQUIVO_EXEMPLOS) as tar:
        membro = tar.extractfile(f"{_RECORTE}/v_{versao}.jsonl")
        assert membro is not None, f"arquivo da versão {versao} ausente"
        linhas = membro.read().decode("utf-8").splitlines()
    return [json.loads(linha) for linha in linhas if linha.strip()]


def _excluido(api: str) -> bool:
    return api in _APIS_EXCLUIDAS or api.startswith(_PREFIXOS_EXCLUIDOS)


def carregar_exemplos_treino(cache: Path | str = "dados/tarefas") -> list[dict]:
    """Exemplos de treino: ``left_context``, ``right_context``, ``target``, ``api`` e ``versao``."""
    cache = Path(cache)
    exemplos: list[dict] = []
    for versao in VERSOES_TREINO:
        for e in _ler_versao(cache, versao):
            if _excluido(e.get("api") or ""):
                continue
            exemplos.append({**e, "versao": versao.replace("_", ".")})
    return exemplos


def carregar_exemplos_avaliacao(cache: Path | str = "dados/tarefas") -> list[dict]:
    return _ler_versao(Path(cache), VERSAO_AVALIACAO)


def conversa_de_treino(exemplo: dict) -> list[Mensagem]:
    """Conversa (sistema, usuário, assistente) de um exemplo, no formato do braço E."""
    enunciado = (
        "Complete a expressão de código Python que falta no ponto marcado <CURSOR>, "
        "dado o contexto anterior:\n\n"
        f"{exemplo['left_context']}<CURSOR>"
    )
    return [
        sistema(
            f"Você é um especialista em torch {exemplo['versao']}. Responda apenas com "
            "código compatível com essa versão."
        ),
        usuario(f"{enunciado}\n\n{INSTRUCAO_COMPLETACAO}"),
        assistente(f"```python\n{exemplo['target']}\n```"),
    ]


def carregar_tarefas_treino(
    cache: Path | str = "dados/tarefas", reter: str | None = None, limite_observacao: int = 500
):
    """Exemplos de treino como ``Tarefa`` com documentação da versão (para o formato FIM).

    Exemplos sem documentação correspondente são descartados (4 de 262). ``reter`` exclui uma
    versão (por exemplo, ``"1.10.0"``), usada como conjunto de desenvolvimento.
    """
    from save.tarefas.libevolution import carregar_tarefas_libevolution

    tarefas = []
    for versao in VERSOES_TREINO:
        if reter is not None and versao.replace("_", ".") == reter:
            continue
        tarefas.extend(
            carregar_tarefas_libevolution(
                cache,
                versao=versao,
                baixar=False,
                limite_observacao=limite_observacao,
                excluir_api=_excluido,
            )
        )
    return tarefas
