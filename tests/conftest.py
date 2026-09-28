"""Fixtures compartilhadas dos testes.

Os gabaritos das 7 tarefas (código correto, esperado e incorreto) vivem em
``test_verificadores`` — fonte única de verdade. Reaproveitá-los aqui evita
que um gabarito mude num arquivo e fique desatualizado no outro.
"""

import pytest

from tests.test_verificadores import TAREFAS


@pytest.fixture(scope="session")
def tarefas() -> list[dict]:
    """As 7 tarefas de docs/07, com gabarito correto, esperado e incorreto."""
    return TAREFAS
