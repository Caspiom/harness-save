"""Testes do carregador do LibEvolutionEval (passo A7).

Sem rede: os dois .tar.gz (exemplos + documentação) são montados em
``tmp_path`` com ``tarfile`` a partir de dados reais coletados do
LibEvolutionEval de verdade (``torch_hard_introduced_or_deprecated`` e
``torch`` da v_2_0_0), e ``carregar_tarefas_libevolution`` é chamada com
``baixar=False`` apontando para o cache local.
"""

import io
import json
import tarfile

import pytest

from save.tarefas.libevolution import (
    _extrair_membro,
    baixar_se_ausente,
    carregar_tarefas_libevolution,
)

# Dois exemplos reais de torch_hard_introduced_or_deprecated/v_2_0_0.jsonl
# (dados coletados do LibEvolutionEval de verdade nesta sessão).
EXEMPLO_1 = {
    "api": "torch.compile",
    "left_context": (
        "import os\nimport sys\n\nimport torch\nimport torch_xla\n"
        "import torch_xla.core.xla_model as xm\nimport torch_xla.utils.utils as xu\n"
        "import torch_xla.debug.metrics as met\nimport torch._dynamo as dynamo\n"
        "import torchvision\nimport unittest\n\n\n"
        "class DynamoInferenceBasicTest(unittest.TestCase):\n\n"
        "  def fn_simple(self, x, y):\n    a = torch.cos(x)\n    b = torch.sin(y)\n"
        "    return a + b\n\n  @"
    ),
    "target": "torch.compile(backend='torchxla_trace_once')",
    "right_context": "\n  def fn_simple_dynamo(self, x, y):\n    return self.fn_simple(x, y)\n",
}
EXEMPLO_2 = {
    "api": "torch.mps.empty_cache",
    "left_context": (
        "import torch\n\n\ndef empty_cache(device: torch.device):\n"
        "    if device.type == 'cuda':\n        torch.cuda.empty_cache()\n"
        "    elif device.type == 'mps':\n        from torch import mps\n        "
    ),
    "target": "mps.empty_cache()",
    "right_context": "\n    else:\n        pass\n",
}
# Exemplo SEM documentação correspondente: deve ser descartado.
EXEMPLO_SEM_DOC = {
    "api": "torch.algo.inventado.sem.doc",
    "left_context": "import torch\n\nx = torch.tensor(1.0)\n",
    "target": "torch.algo.inventado.sem.doc(x)",
    "right_context": "\n",
}

DOC_COMPILE = {
    "API_Usage": "torch.compile",
    "Signature": (
        "torch.compile(model=None,*,fullgraph=False,dynamic=False,"
        "backend='inductor',mode=None,options=None,disable=False)[source]"
    ),
    "Detailed_Description": (
        "Optimizes given model/function using TorchDynamo and specified backend."
    ),
}
DOC_MPS = {
    "API_Usage": "torch.mps.empty_cache",
    "Signature": "torch.mps.empty_cache()[source]",
    "Detailed_Description": (
        "Releases all unoccupied cached memory currently held by the caching "
        "allocator so that those can be used in other GPU applications."
    ),
}


def _montar_tar(caminho, membros: dict[str, str]) -> None:
    """Monta um .tar.gz com as entradas ``nome -> conteúdo`` (texto)."""
    with tarfile.open(caminho, "w:gz") as tar:
        for nome, conteudo in membros.items():
            dados = conteudo.encode("utf-8")
            info = tarfile.TarInfo(nome)
            info.size = len(dados)
            tar.addfile(info, io.BytesIO(dados))


@pytest.fixture()
def cache(tmp_path):
    """Cache local com os dois .tar.gz do LibEvolutionEval (fixtures reais).

    O tar de exemplos inclui também uma entrada ``._`` (metadado do macOS)
    para provar que só o membro exato é lido.
    """
    exemplos = "\n".join(json.dumps(e) for e in (EXEMPLO_1, EXEMPLO_2, EXEMPLO_SEM_DOC))
    docs = "\n".join(json.dumps(d) for d in (DOC_COMPILE, DOC_MPS))
    _montar_tar(
        tmp_path / "pytorch_eval_examples.tar.gz",
        {
            "torch_hard_introduced_or_deprecated/v_2_0_0.jsonl": exemplos,
            "torch_hard_introduced_or_deprecated/._v_2_0_0.jsonl": "lixo-macOS",
        },
    )
    _montar_tar(
        tmp_path / "package_apis.tar.gz",
        {"torch/v_2_0_0.jsonl": docs},
    )
    return tmp_path


def test_carrega_2_tarefas_descartando_o_sem_documentacao(cache):
    tarefas = carregar_tarefas_libevolution(diretorio_cache=cache, baixar=False)
    # 3 exemplos no tar, mas 1 sem documentação real: sobram 2.
    assert [t.id_tarefa for t in tarefas] == ["libevo-torch-01", "libevo-torch-02"]
    assert all(t.modo == "correspondencia" for t in tarefas)


def test_campos_da_primeira_tarefa(cache):
    (tarefa,) = [
        t
        for t in carregar_tarefas_libevolution(diretorio_cache=cache, baixar=False)
        if t.id_tarefa == "libevo-torch-01"
    ]
    assert tarefa.biblioteca == "torch"
    assert tarefa.versao_alvo == "2.0.0"
    assert tarefa.left_context == EXEMPLO_1["left_context"]
    assert tarefa.right_context == EXEMPLO_1["right_context"]
    assert tarefa.target == EXEMPLO_1["target"]
    assert tarefa.codigo_correto == ""
    assert tarefa.resultado_esperado == ""
    assert tarefa.enunciado == (
        "Complete a expressão de código Python que falta no ponto marcado "
        "<CURSOR>, dado o contexto anterior:\n\n"
        f"{EXEMPLO_1['left_context']}<CURSOR>"
    )
    esperada = f"{DOC_COMPILE['Signature']}\n\n{DOC_COMPILE['Detailed_Description']}"
    assert tarefa.observacao == esperada


def test_campos_da_segunda_tarefa(cache):
    (tarefa,) = [
        t
        for t in carregar_tarefas_libevolution(diretorio_cache=cache, baixar=False)
        if t.id_tarefa == "libevo-torch-02"
    ]
    assert tarefa.target == EXEMPLO_2["target"]
    assert tarefa.left_context == EXEMPLO_2["left_context"]
    assert tarefa.observacao == f"{DOC_MPS['Signature']}\n\n{DOC_MPS['Detailed_Description']}"


def test_exemplo_sem_documentacao_nao_vira_tarefa(cache):
    tarefas = carregar_tarefas_libevolution(diretorio_cache=cache, baixar=False)
    assert all(t.target != EXEMPLO_SEM_DOC["target"] for t in tarefas)
    assert all("inventado" not in t.observacao for t in tarefas)


def test_observacao_truncada_a_500_caracteres(tmp_path):
    doc_longa = {
        "API_Usage": "torch.api.longa",
        "Signature": "torch.api.longa()[source]",
        "Detailed_Description": "x" * 600,
    }
    exemplo = {
        "api": "torch.api.longa",
        "left_context": "import torch\n",
        "target": "torch.api.longa()",
        "right_context": "\n",
    }
    _montar_tar(
        tmp_path / "pytorch_eval_examples.tar.gz",
        {"torch_hard_introduced_or_deprecated/v_2_0_0.jsonl": json.dumps(exemplo)},
    )
    _montar_tar(
        tmp_path / "package_apis.tar.gz",
        {"torch/v_2_0_0.jsonl": json.dumps(doc_longa)},
    )
    (tarefa,) = carregar_tarefas_libevolution(diretorio_cache=tmp_path, baixar=False)
    assert len(tarefa.observacao) == 500
    assert tarefa.observacao.startswith("torch.api.longa()[source]")


def test_versao_sem_membro_no_tar_levanta_erro(cache):
    with pytest.raises(FileNotFoundError, match="v_9_9_9"):
        carregar_tarefas_libevolution(
            diretorio_cache=cache, versao="9_9_9", baixar=False
        )


def test_extrair_membro_ignora_entradas_macos(cache):
    linhas = _extrair_membro(
        cache / "pytorch_eval_examples.tar.gz",
        "torch_hard_introduced_or_deprecated/v_2_0_0.jsonl",
    )
    assert [linha["api"] for linha in linhas] == [
        "torch.compile",
        "torch.mps.empty_cache",
        "torch.algo.inventado.sem.doc",
    ]


def test_baixar_se_ausente_e_idempotente(tmp_path, monkeypatch):
    destino = tmp_path / "sub" / "arquivo.tar.gz"
    destino.parent.mkdir(parents=True)
    destino.write_bytes(b"cache")

    def _nao_deve_baixar(*args, **kwargs):
        raise AssertionError("não deve baixar: o cache já existe.")

    monkeypatch.setattr("urllib.request.urlopen", _nao_deve_baixar)
    assert baixar_se_ausente("https://exemplo.invalido/x.tar.gz", destino) == destino
    assert destino.read_bytes() == b"cache"
