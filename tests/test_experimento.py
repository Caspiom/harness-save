"""Testes do experimento passo_zero_versao (passo A5).

Prova, sem rede e sem chave de API, o critério de pronto de docs/04:

- 7 tarefas x 3 braços = 21 linhas de telemetria no JSONL;
- B1/B2 com BackendFalso configurado para devolver o código "correto" da
  própria tarefa → todos os acertos;
- B1/B2 com BackendFalso configurado para devolver código "incorreto" →
  todos os erros;
- E com o TransformersBackend real e o modelo de fumaça (teste de
  integração, marcado ``integracao`` — roda com ``pytest -m integracao``).

Contar acertos por braço é um comando de terminal sobre o JSONL (docs/04)::

    jq -r 'select(.ok) | .braco' dados/saida/*.jsonl | sort | uniq -c
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from save.backends.falso import BackendFalso
from save.experimentos.passo_zero_versao import (
    BRAÇOS,
    IDS_VALIDOS,
    Tarefa,
    executar,
    extrair_codigo,
    ler_tarefas,
)

# Código que erra de propósito: produz um resultado diferente do gabarito.
CODIGO_INCORRETO = "resultado = 999"

CAMPOS_LINHA = {
    "ts",
    "execucao",
    "experimento",
    "id_tarefa",
    "braco",
    "modelo",
    "adaptador",
    "biblioteca",
    "versao_alvo",
    "tentativa",
    "tokens_entrada",
    "tokens_saida",
    "ms",
    "ok",
    "truncada",
    "motivo_falha",
    "temperatura",
    "semente",
}


def _tarefas() -> list[Tarefa]:
    return ler_tarefas()


def _linhas(caminho: Path) -> list[dict]:
    texto = caminho.read_text(encoding="utf-8")
    return [json.loads(linha) for linha in texto.splitlines() if linha]


def _responder_correto(tarefas_por_id: dict[str, Tarefa], mensagens) -> str:
    """Mapeia a conversa para o código correto da tarefa correspondente.

    O enunciado de cada tarefa é único no conjunto, então dá para achar a
    tarefa pelo enunciado presente na mensagem.
    """
    conteudo = " ".join(m.conteudo for m in mensagens)
    for tarefa in tarefas_por_id.values():
        if tarefa.enunciado in conteudo:
            return f"```python\n{tarefa.codigo_correto}\n```"
    raise AssertionError(f"nenhuma tarefa corresponde à conversa: {conteudo[:80]!r}")


def test_ler_tarefas_retorna_as_sete_validas():
    tarefas = _tarefas()
    assert [t.id_tarefa for t in tarefas] == list(IDS_VALIDOS)
    assert all(t.biblioteca == "pandas" for t in tarefas)
    assert all(t.versao_alvo == "2.2.3" for t in tarefas)
    assert all(t.enunciado for t in tarefas)
    assert all(t.observacao for t in tarefas)
    assert all(t.codigo_correto for t in tarefas)
    assert all(t.resultado_esperado for t in tarefas)


def test_extrair_codigo_de_bloco_e_de_texto_livre():
    assert extrair_codigo("```python\nx = 1\n```") == "x = 1"
    assert extrair_codigo("x = 1") == "x = 1"
    assert extrair_codigo("```py\nx = 1\n```\nexplicação") == "x = 1"


def test_executar_grava_21_linhas_com_b1_b2_acertando(tmp_path):
    """Critério de pronto: 7 tarefas x 3 braços = 21 linhas no JSONL.

    B1 e B2 usam BackendFalso devolvendo o código correto de cada tarefa
    (simula um modelo que acerta); E usa um BackendFalso qualquer — a prova
    de que o braço E funciona de verdade com um backend real está no teste
    de integração abaixo.
    """
    tarefas = _tarefas()
    por_id = {t.id_tarefa: t for t in tarefas}
    backends = {
        "b1": BackendFalso(funcao=lambda msgs: _responder_correto(por_id, msgs)),
        "b2": BackendFalso(funcao=lambda msgs: _responder_correto(por_id, msgs)),
        "e": BackendFalso(resposta="resultado = 1"),
    }
    caminho = executar(tarefas, backends, diretorio=tmp_path, execucao="teste")
    linhas = _linhas(caminho)

    assert len(linhas) == 21
    # Cada (tarefa, braço) aparece exatamente uma vez.
    combinacoes = {(linha["id_tarefa"], linha["braco"]) for linha in linhas}
    assert len(combinacoes) == 21
    assert {linha["braco"] for linha in linhas} == set(BRAÇOS)
    assert {linha["id_tarefa"] for linha in linhas} == set(IDS_VALIDOS)

    # B1 e B2 acertaram (o fake devolve o gabarito).
    b1_b2 = [linha for linha in linhas if linha["braco"] in ("b1", "b2")]
    assert all(linha["ok"] for linha in b1_b2)
    assert all(linha["motivo_falha"] is None for linha in b1_b2)
    e_linhas = [linha for linha in linhas if linha["braco"] == "e"]
    assert len(e_linhas) == 7

    # Schema oficial de docs/03 em todas as linhas.
    for linha in linhas:
        assert set(linha) == CAMPOS_LINHA
        assert linha["experimento"] == "passo_zero_versao"
        assert linha["execucao"] == "teste"
        assert linha["adaptador"] is None
        assert linha["biblioteca"] == "pandas"
        assert linha["tentativa"] == 1
        assert linha["temperatura"] == 0.0
        assert linha["semente"] is None


def test_executar_com_b1_b2_errando_grava_falhas(tmp_path):
    """BackendFalso devolvendo código incorreto: B1, B2 e E erram todos."""
    tarefas = _tarefas()
    backends = {
        "b1": BackendFalso(resposta=f"```python\n{CODIGO_INCORRETO}\n```"),
        "b2": BackendFalso(resposta=f"```python\n{CODIGO_INCORRETO}\n```"),
        "e": BackendFalso(resposta=f"```python\n{CODIGO_INCORRETO}\n```"),
    }
    caminho = executar(tarefas, backends, diretorio=tmp_path, execucao="teste")
    linhas = _linhas(caminho)

    assert len(linhas) == 21
    assert not any(linha["ok"] for linha in linhas)
    assert all(linha["motivo_falha"] for linha in linhas)


def test_executar_somente_os_bracos_fornecidos(tmp_path):
    """Sem backend para um braço, ele não roda: só sai linha dos braços dados."""
    tarefas = _tarefas()
    caminho = executar(
        tarefas[:1], {"b1": BackendFalso()}, diretorio=tmp_path, execucao="teste"
    )
    linhas = _linhas(caminho)
    assert len(linhas) == 1
    assert linhas[0]["braco"] == "b1"


def test_executar_rejeita_braco_desconhecido(tmp_path):
    tarefas = _tarefas()
    with pytest.raises(ValueError, match="desconhecidos"):
        executar(tarefas, {"b1": BackendFalso(), "b3": BackendFalso()}, diretorio=tmp_path)


def test_acertos_por_braco_contaveis_no_jsonl(tmp_path):
    """O JSONL permite contar acertos por braço com um comando simples (docs/04).

    Simula o one-liner ``jq -r 'select(.ok) | .braco' ... | sort | uniq -c``
    em Python, para não depender de jq no ambiente de teste.
    """
    tarefas = _tarefas()
    por_id = {t.id_tarefa: t for t in tarefas}
    backends = {
        "b1": BackendFalso(funcao=lambda msgs: _responder_correto(por_id, msgs)),
        "b2": BackendFalso(funcao=lambda msgs: _responder_correto(por_id, msgs)),
        "e": BackendFalso(resposta=f"```python\n{CODIGO_INCORRETO}\n```"),
    }
    caminho = executar(tarefas, backends, diretorio=tmp_path, execucao="teste")
    linhas = _linhas(caminho)

    acertos: dict[str, int] = {}
    for linha in linhas:
        if linha["ok"]:
            acertos[linha["braco"]] = acertos.get(linha["braco"], 0) + 1
    assert acertos == {"b1": 7, "b2": 7}


@pytest.mark.integracao
def test_braco_e_com_backend_real_de_fumaca(tmp_path):
    """O braço E funciona de verdade com um backend real (TransformersBackend).

    Carrega o modelo de fumaça e roda o braço E em uma tarefa: a resposta tem
    que vir do modelo (texto não vazio, tokens contados, nome do modelo
    certo) e a linha de telemetria tem que sair com o schema oficial.
    """
    from save.backends.transformers_ import MODELO_FUMACA, TransformersBackend

    tarefas = _tarefas()
    backend = TransformersBackend(MODELO_FUMACA, semente=0)
    try:
        caminho = executar(
            tarefas[:1],
            {"e": backend},
            diretorio=tmp_path,
            execucao="teste-integracao",
        )
        linhas = _linhas(caminho)
        assert len(linhas) == 1
        linha = linhas[0]
        assert set(linha) == CAMPOS_LINHA
        assert linha["braco"] == "e"
        assert linha["modelo"] == MODELO_FUMACA
        assert linha["id_tarefa"] == tarefas[0].id_tarefa
        assert linha["tokens_entrada"] > 0
        assert linha["tokens_saida"] > 0
        assert linha["ms"] > 0
    finally:
        backend.descarregar()
