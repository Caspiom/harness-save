"""Testes do experimento passo_zero_versao (passo A5).

Prova, sem rede e sem chave de API, o critério de pronto de docs/04:

- 10 tarefas x 3 braços = 30 linhas de telemetria no JSONL;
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
    "f1_api",
    "texto_gerado",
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


def test_ler_tarefas_retorna_as_dez_validas():
    tarefas = _tarefas()
    assert [t.id_tarefa for t in tarefas] == list(IDS_VALIDOS)
    assert all(t.biblioteca == "torch" for t in tarefas)
    assert all(t.versao_alvo == "2.14.0" for t in tarefas)
    assert all(t.enunciado for t in tarefas)
    assert all(t.observacao for t in tarefas)
    assert all(t.codigo_correto for t in tarefas)
    assert all(t.resultado_esperado for t in tarefas)
    assert all(t.modo == "execucao" for t in tarefas)
    assert all(not t.target for t in tarefas)


def test_tarefa_modo_correspondencia_quando_so_target_preenchido():
    tarefa = Tarefa(
        id_tarefa="torch-libevo-01",
        biblioteca="torch",
        versao_alvo="2.0.0",
        enunciado="Complete a chamada de API.",
        observacao="Exemplo real do LibEvolutionEval (A7).",
        left_context="import torch\nx = torch",
        right_context="\nreturn x",
        target=".linalg.solve(A, B)",
    )
    assert tarefa.modo == "correspondencia"
    assert not tarefa.codigo_correto
    assert not tarefa.resultado_esperado


def test_tarefa_rejeita_os_dois_modos_preenchidos():
    with pytest.raises(ValueError, match="não os dois"):
        Tarefa(
            id_tarefa="x",
            biblioteca="torch",
            versao_alvo="2.0.0",
            enunciado="e",
            observacao="o",
            codigo_correto="resultado = 1\n",
            resultado_esperado="1",
            target=".algo()",
        )


def test_tarefa_rejeita_nenhum_modo_preenchido():
    with pytest.raises(ValueError, match="não nenhum"):
        Tarefa(
            id_tarefa="x",
            biblioteca="torch",
            versao_alvo="2.0.0",
            enunciado="e",
            observacao="o",
        )


def test_extrair_codigo_de_bloco_e_de_texto_livre():
    assert extrair_codigo("```python\nx = 1\n```") == "x = 1"
    assert extrair_codigo("x = 1") == "x = 1"
    assert extrair_codigo("```py\nx = 1\n```\nexplicação") == "x = 1"


def test_executar_grava_30_linhas_com_b1_b2_acertando(tmp_path):
    """Critério de pronto: 10 tarefas x 3 braços = 30 linhas no JSONL.

    B1, B2 e E usam BackendFalso devolvendo o código correto de cada tarefa
    (simula um modelo que acerta na 1ª tentativa) — assim cada (tarefa, braço)
    gera exatamente uma linha (tentativa=1). A prova de que o braço E funciona
    de verdade com um backend real está no teste de integração abaixo.
    """
    tarefas = _tarefas()
    por_id = {t.id_tarefa: t for t in tarefas}
    backends = {
        "b1": BackendFalso(funcao=lambda msgs: _responder_correto(por_id, msgs)),
        "b2": BackendFalso(funcao=lambda msgs: _responder_correto(por_id, msgs)),
        "e0": BackendFalso(funcao=lambda msgs: _responder_correto(por_id, msgs)),
        "e": BackendFalso(funcao=lambda msgs: _responder_correto(por_id, msgs)),
    }
    caminho = executar(tarefas, backends, diretorio=tmp_path, execucao="teste")
    linhas = _linhas(caminho)

    assert len(linhas) == 40
    # Cada (tarefa, braço) aparece exatamente uma vez.
    combinacoes = {(linha["id_tarefa"], linha["braco"]) for linha in linhas}
    assert len(combinacoes) == 40
    assert {linha["braco"] for linha in linhas} == set(BRAÇOS)
    assert {linha["id_tarefa"] for linha in linhas} == set(IDS_VALIDOS)

    # B1 e B2 acertaram (o fake devolve o gabarito).
    b1_b2 = [linha for linha in linhas if linha["braco"] in ("b1", "b2")]
    assert all(linha["ok"] for linha in b1_b2)
    assert all(linha["motivo_falha"] is None for linha in b1_b2)
    e_linhas = [linha for linha in linhas if linha["braco"] == "e"]
    assert len(e_linhas) == 10

    # Schema oficial de docs/03 em todas as linhas.
    for linha in linhas:
        assert set(linha) == CAMPOS_LINHA
        assert linha["experimento"] == "passo_zero_versao"
        assert linha["execucao"] == "teste"
        assert linha["adaptador"] is None
        assert linha["biblioteca"] == "torch"
        assert linha["versao_alvo"] == "2.14.0"
        assert linha["tentativa"] == 1
        assert linha["temperatura"] == 0.0
        assert linha["semente"] is None


def test_executar_com_b1_b2_errando_grava_falhas(tmp_path):
    """BackendFalso devolvendo código incorreto: B1, B2 e E erram todos.

    ``teto_tentativas=1`` isola a reprovação do laço de retrabalho (que é
    coberto pelos testes de A6 abaixo): cada (tarefa, braço) sai com uma
    linha reprovada e ``motivo_falha`` preenchido.
    """
    tarefas = _tarefas()
    backends = {
        "b1": BackendFalso(resposta=f"```python\n{CODIGO_INCORRETO}\n```"),
        "b2": BackendFalso(resposta=f"```python\n{CODIGO_INCORRETO}\n```"),
        "e": BackendFalso(resposta=f"```python\n{CODIGO_INCORRETO}\n```"),
    }
    caminho = executar(
        tarefas, backends, diretorio=tmp_path, execucao="teste", teto_tentativas=1
    )
    linhas = _linhas(caminho)

    assert len(linhas) == 30
    assert not any(linha["ok"] for linha in linhas)
    assert all(linha["motivo_falha"] for linha in linhas)


def test_executar_somente_os_bracos_fornecidos(tmp_path):
    """Sem backend para um braço, ele não roda: só sai linha dos braços dados."""
    tarefas = _tarefas()
    caminho = executar(
        tarefas[:1],
        {"b1": BackendFalso()},
        diretorio=tmp_path,
        execucao="teste",
        teto_tentativas=1,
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
    assert acertos == {"b1": 10, "b2": 10}


def test_retrabalho_reapresenta_erro_e_grava_linha_por_tentativa(tmp_path):
    """A6: a tarefa que erra na 1ª tentativa é reapresentada com o erro.

    BackendFalso configurado com uma FUNÇÃO (não resposta fixa): devolve
    código ERRADO na 1ª chamada e código CORRETO na 2ª. Prova que
    (a) saem duas linhas de telemetria para essa tarefa/braço
    (tentativa=1 reprovada, tentativa=2 aprovada) e (b) a 2ª chamada
    recebeu, no prompt, o motivo da falha da 1ª (via ``chamadas``).
    """
    tarefas = _tarefas()
    tarefa = tarefas[0]

    def responder(msgs):
        # Se a conversa já tem um turno do assistente, é a 2ª tentativa:
        # o erro da 1ª chegou no prompt. Devolve o código correto.
        if any(m.papel == "assistente" for m in msgs):
            return f"```python\n{tarefa.codigo_correto}\n```"
        return f"```python\n{CODIGO_INCORRETO}\n```"

    backends = {"b1": BackendFalso(funcao=responder)}
    caminho = executar(tarefas[:1], backends, diretorio=tmp_path, execucao="teste")
    linhas = _linhas(caminho)

    # (a) Duas linhas para a mesma tarefa/braço, com tentativa 1 e 2.
    assert len(linhas) == 2
    assert [linha["tentativa"] for linha in linhas] == [1, 2]
    assert linhas[0]["ok"] is False
    assert linhas[0]["motivo_falha"] is not None
    assert linhas[1]["ok"] is True
    assert linhas[1]["motivo_falha"] is None

    # (b) A 2ª chamada recebeu, no prompt, o motivo da falha da 1ª e o
    # código gerado nela (o histórico de retrabalho de verdade).
    segunda = backends["b1"].chamadas[1]
    conteudo_segunda = " ".join(m.conteudo for m in segunda)
    assert linhas[0]["motivo_falha"] in conteudo_segunda
    assert CODIGO_INCORRETO in conteudo_segunda


def test_retrabalho_para_no_teto_sem_tentar_para_sempre(tmp_path):
    """A6: a tarefa que nunca acerta para exatamente no teto configurado.

    BackendFalso devolvendo sempre código errado: com ``teto_tentativas=2``,
    saem exatamente 2 linhas (tentativas 1 e 2), todas reprovadas, e o
    backend é chamado exatamente 2 vezes — não tenta pra sempre.
    """
    tarefas = _tarefas()
    backends = {"b1": BackendFalso(resposta=f"```python\n{CODIGO_INCORRETO}\n```")}
    caminho = executar(
        tarefas[:1],
        backends,
        diretorio=tmp_path,
        execucao="teste",
        teto_tentativas=2,
    )
    linhas = _linhas(caminho)

    assert len(linhas) == 2
    assert [linha["tentativa"] for linha in linhas] == [1, 2]
    assert not any(linha["ok"] for linha in linhas)
    assert all(linha["motivo_falha"] for linha in linhas)
    assert len(backends["b1"].chamadas) == 2


def test_retrabalho_teto_padrao_e_3(tmp_path):
    """A6: o teto padrão é 3 tentativas (uma linha por tentativa)."""
    tarefas = _tarefas()
    backends = {"b1": BackendFalso(resposta=f"```python\n{CODIGO_INCORRETO}\n```")}
    caminho = executar(tarefas[:1], backends, diretorio=tmp_path, execucao="teste")
    linhas = _linhas(caminho)

    assert len(linhas) == 3
    assert [linha["tentativa"] for linha in linhas] == [1, 2, 3]
    assert len(backends["b1"].chamadas) == 3


def test_executar_roteia_tarefa_de_correspondencia_pro_verificador_certo(tmp_path):
    """A7: uma tarefa de correspondência usa verificar_correspondencia + f1_api,
    não o verificador de execução — e grava f1_api na telemetria."""
    tarefa = Tarefa(
        id_tarefa="torch-libevo-teste",
        biblioteca="torch",
        versao_alvo="2.0.0",
        enunciado="Complete a chamada de API.",
        observacao="Exemplo de correspondência (A7).",
        left_context="import torch\nx = torch",
        right_context="\nreturn x",
        target="torch.linalg.eig(psd_s)",
    )
    backend_certo = BackendFalso(resposta="```python\ntorch.linalg.eig(psd_s)\n```")
    caminho = executar(
        [tarefa], {"e": backend_certo}, diretorio=tmp_path, execucao="teste-corresp"
    )
    linhas = _linhas(caminho)
    assert len(linhas) == 1
    assert linhas[0]["ok"] is True
    assert linhas[0]["f1_api"] == 1.0
    assert linhas[0]["motivo_falha"] is None

    backend_errado = BackendFalso(resposta="```python\ntorch.eig(psd_s)\n```")
    caminho2 = executar(
        [tarefa], {"e": backend_errado}, diretorio=tmp_path, execucao="teste-corresp-2",
        teto_tentativas=1,
    )
    linha2 = _linhas(caminho2)[0]
    assert linha2["ok"] is False
    assert linha2["motivo_falha"] == "correspondencia_falhou"
    assert 0.0 < linha2["f1_api"] < 1.0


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
            teto_tentativas=1,  # prova a integração básica, não o retrabalho (isso é A6)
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


def test_telemetria_grava_o_texto_bruto_gerado(tmp_path):
    """O texto devolvido pelo backend (com prosa e cercas) vai inteiro para o JSONL."""
    tarefa = _tarefas()[0]
    bruto = f"Claro! Aqui está:\n```python\n{CODIGO_INCORRETO}\n```\nEspero que ajude."
    caminho = executar(
        [tarefa],
        {"e": BackendFalso(resposta=bruto)},
        diretorio=tmp_path,
        execucao="teste-texto",
        teto_tentativas=1,
    )
    (linha,) = _linhas(caminho)
    assert linha["texto_gerado"] == bruto
