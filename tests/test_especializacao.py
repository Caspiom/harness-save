"""Testes da especialização (Etapa B): dados de treino do LoRA e registro do adaptador."""

import json
from pathlib import Path

import pytest

from save.backends.transformers_ import TransformersBackend
from save.especializacao.dados import (
    VERSOES_TREINO,
    carregar_exemplos_avaliacao,
    carregar_exemplos_treino,
    conversa_de_treino,
)

CACHE = Path("dados/tarefas")
pytestmark = pytest.mark.skipif(
    not (CACHE / "pytorch_eval_examples.tar.gz").is_file(),
    reason="cache do LibEvolutionEval ausente",
)


def test_conjunto_de_treino_tem_262_exemplos_sem_a_familia_excluida():
    exemplos = carregar_exemplos_treino()
    assert len(exemplos) == 262
    assert not any(e["api"].startswith("torch.linalg.") for e in exemplos)
    assert not {e["api"] for e in exemplos} & {"torch.use_deterministic_algorithms", "torch.stft"}
    assert {e["versao"] for e in exemplos} == {v.replace("_", ".") for v in VERSOES_TREINO}


def test_nao_ha_vazamento_entre_treino_e_avaliacao():
    treino = carregar_exemplos_treino()
    avaliacao = carregar_exemplos_avaliacao()
    chaves_treino = {(e["left_context"], e["target"]) for e in treino}
    chaves_avaliacao = {(e["left_context"], e["target"]) for e in avaliacao}
    assert not chaves_treino & chaves_avaliacao
    assert not {e["api"] for e in treino} & {e["api"] for e in avaliacao}


def test_conversa_de_treino_segue_o_formato_do_braco_e():
    exemplo = carregar_exemplos_treino()[0]
    papeis = [m.papel for m in conversa_de_treino(exemplo)]
    assert papeis == ["sistema", "usuario", "assistente"]
    conversa = conversa_de_treino(exemplo)
    assert exemplo["versao"] in conversa[0].conteudo
    assert "<CURSOR>" in conversa[1].conteudo
    assert conversa[2].conteudo == f"```python\n{exemplo['target']}\n```"


def test_backend_sem_adaptador_nao_registra_adaptador():
    backend = TransformersBackend("modelo-qualquer")
    assert backend.adaptador is None and backend.adaptador_id is None


def test_backend_le_o_id_do_adaptador_do_manifesto(tmp_path):
    (tmp_path / "manifesto.json").write_text(json.dumps({"id": "torch-lora-teste"}))
    backend = TransformersBackend("modelo-qualquer", adaptador=str(tmp_path))
    assert backend.adaptador_id == "torch-lora-teste"
    sem_manifesto = tmp_path / "outro"
    sem_manifesto.mkdir()
    assert TransformersBackend("m", adaptador=str(sem_manifesto)).adaptador_id == "outro"


def _modelo_lora_minusculo():
    import torch
    from peft import LoraConfig, get_peft_model
    from transformers import GPT2Config, GPT2LMHeadModel

    torch.manual_seed(0)
    base = GPT2LMHeadModel(
        GPT2Config(n_layer=1, n_embd=16, n_head=2, vocab_size=50, n_positions=16)
    )
    return get_peft_model(
        base, LoraConfig(r=4, lora_alpha=8, target_modules=["c_attn"], task_type="CAUSAL_LM")
    )


def test_checkpoint_de_treino_restaura_os_pesos_e_a_posicao(tmp_path):
    import torch
    from peft import set_peft_model_state_dict
    from safetensors.torch import load_file

    from save.especializacao.treinar import _ler_checkpoint, _salvar_checkpoint

    modelo = _modelo_lora_minusculo()
    params = [p for p in modelo.parameters() if p.requires_grad]
    otim = torch.optim.AdamW(params, lr=1e-3)
    sched = torch.optim.lr_scheduler.LambdaLR(otim, lambda s: 1.0)
    for p in params:  # perturba para o checkpoint não ser o estado inicial
        p.data.add_(0.5)
    esperado = {n: p.detach().clone() for n, p in modelo.named_parameters() if p.requires_grad}
    ck = tmp_path / "checkpoint"
    estado = {"epoca": 1, "k": 16, "passo": 5, "curva": [{"passo": 5, "perda": 0.3}], "tempo": 12.5}
    _salvar_checkpoint(ck, modelo, otim, sched, estado)

    achado = _ler_checkpoint(ck)
    assert achado == ck
    assert json.loads((achado / "estado.json").read_text())["passo"] == 5
    novo = _modelo_lora_minusculo()  # outro modelo, pesos de adaptador diferentes
    set_peft_model_state_dict(novo, load_file(str(achado / "adapter_model.safetensors")))
    for nome, p in novo.named_parameters():
        if p.requires_grad:
            assert torch.allclose(p, esperado[nome]), nome


def test_checkpoint_interrompido_nao_corrompe_o_anterior(tmp_path):
    import torch

    from save.especializacao.treinar import _ler_checkpoint, _salvar_checkpoint

    modelo = _modelo_lora_minusculo()
    params = [p for p in modelo.parameters() if p.requires_grad]
    otim = torch.optim.AdamW(params, lr=1e-3)
    sched = torch.optim.lr_scheduler.LambdaLR(otim, lambda s: 1.0)
    ck = tmp_path / "checkpoint"
    _salvar_checkpoint(
        ck, modelo, otim, sched, {"epoca": 0, "k": 8, "passo": 1, "curva": [], "tempo": 1}
    )
    # simula uma queda no meio da gravação seguinte: sobra o .tmp incompleto, sem estado.json
    tmp = tmp_path / "checkpoint.tmp"
    tmp.mkdir()
    (tmp / "adapter_model.safetensors").write_bytes(b"truncado")
    assert _ler_checkpoint(ck) == ck
    assert json.loads((ck / "estado.json").read_text())["passo"] == 1
    # e, se só restar o .old (queda entre a troca de nomes), ele é aproveitado
    ck.rename(tmp_path / "checkpoint.old")
    assert _ler_checkpoint(ck) == tmp_path / "checkpoint.old"
