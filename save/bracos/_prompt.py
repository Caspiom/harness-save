"""Abertura do prompt, comum a todos os braços, conforme o modo da tarefa.

Tarefas de execução (A3-A6) pedem um programa que resolva o enunciado. Tarefas de
completação (A7, LibEvolutionEval) pedem só a expressão que falta no ``<CURSOR>``.
Com a abertura de execução, um modelo de fronteira tende a reescrever o arquivo
inteiro, estoura ``max_tokens`` e a resposta vira ``sem_codigo``: artefato de
formato, não incapacidade do modelo (medido em 21/10/2026: 10 das 31 primeiras
tentativas de B2 truncadas). A instrução é a mesma em todos os braços, para não
favorecer nenhum.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from save.experimentos.passo_zero_versao import Tarefa

ABERTURA_EXECUCAO = "Escreva código Python que resolva a tarefa a seguir.\n\nTarefa: "

INSTRUCAO_COMPLETACAO = (
    "Responda APENAS com a expressão que substitui <CURSOR>, em um único bloco "
    "```python. Não repita o contexto, não inclua imports nem explicações."
)


def apresentacao(tarefa: Tarefa) -> str:
    """Texto inicial do prompt: enunciado mais a instrução de formato do modo."""
    if tarefa.modo == "correspondencia":
        return f"{tarefa.enunciado}\n\n{INSTRUCAO_COMPLETACAO}"
    return f"{ABERTURA_EXECUCAO}{tarefa.enunciado}"
