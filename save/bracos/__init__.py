"""Braços de comparação do experimento.

Cada braço é uma função que recebe ``(tarefa, backend)`` e devolve uma
``Resposta``. O backend é injetado — o braço nunca o instancia. É isso que
permite testar os braços com um backend falso, sem chave nem rede. Ver
docs/02-arquitetura-do-harness.md.
"""
