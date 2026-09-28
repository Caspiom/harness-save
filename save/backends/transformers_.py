"""Backend que carrega o modelo na própria máquina, via ``transformers``.

É o backend de desenvolvimento: simples, sem servidor, um modelo por vez.
Não é o motor do experimento final — ver docs/06-ambiente.md.

O nome do módulo termina em ``_`` para não colidir com o pacote instalado.
"""

from __future__ import annotations

import time
from collections.abc import Sequence

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

from save.backends.base import Mensagem, Resposta

PAPEL_PARA_CHAT = {
    "sistema": "system",
    "usuario": "user",
    "assistente": "assistant",
}

# Modelo de fumaça (docs/06-ambiente.md): pequeno, baixa rápido, roda em CPU.
# Para exercitar o código, não para avaliar nada.
MODELO_FUMACA = "Qwen/Qwen2.5-0.5B-Instruct"


class TransformersBackend:
    """Carrega um modelo do Hugging Face e gera localmente.

    O modelo é carregado na primeira geração, não na construção, para que
    instanciar um backend seja barato e vários possam coexistir apontando
    para modelos diferentes sem ocupar memória à toa.
    """

    def __init__(
        self,
        modelo_id: str,
        *,
        revisao: str | None = None,
        device: str | None = None,
        dtype: torch.dtype | None = None,
        temperatura: float = 0.0,
        semente: int | None = None,
    ) -> None:
        self.modelo_id = modelo_id
        self.revisao = revisao
        self.device = device or ("cuda" if torch.cuda.is_available() else "cpu")
        self.dtype = dtype or (torch.bfloat16 if self.device == "cuda" else torch.float32)
        self.temperatura = temperatura
        self.semente = semente
        self._tokenizer = None
        self._modelo = None

    @property
    def nome(self) -> str:
        return f"{self.modelo_id}@{self.revisao}" if self.revisao else self.modelo_id

    def carregar(self) -> None:
        """Baixa e carrega o modelo. Chamado sozinho na primeira geração."""
        if self._modelo is not None:
            return
        kwargs = {"revision": self.revisao} if self.revisao else {}
        self._tokenizer = AutoTokenizer.from_pretrained(self.modelo_id, **kwargs)
        self._modelo = AutoModelForCausalLM.from_pretrained(
            self.modelo_id, dtype=self.dtype, **kwargs
        ).to(self.device)
        self._modelo.eval()

    def descarregar(self) -> None:
        self._modelo = None
        self._tokenizer = None
        if self.device == "cuda":
            torch.cuda.empty_cache()

    def gerar(self, mensagens: Sequence[Mensagem], max_tokens: int = 512) -> Resposta:
        if not mensagens:
            raise ValueError("A conversa não pode estar vazia.")
        self.carregar()
        assert self._tokenizer is not None and self._modelo is not None

        entradas = self._tokenizer(
            self._montar_prompt(mensagens), return_tensors="pt"
        ).to(self.device)
        n_entrada = int(entradas["input_ids"].shape[-1])

        if self.semente is not None:
            torch.manual_seed(self.semente)

        amostrar = self.temperatura > 0.0
        inicio = time.perf_counter()
        with torch.inference_mode():
            saida = self._modelo.generate(
                **entradas,
                max_new_tokens=max_tokens,
                do_sample=amostrar,
                temperature=self.temperatura if amostrar else None,
                pad_token_id=self._tokenizer.eos_token_id,
            )
        if self.device == "cuda":
            torch.cuda.synchronize()
        ms = round((time.perf_counter() - inicio) * 1000)

        gerados = saida[0][n_entrada:]
        n_saida = int(gerados.shape[-1])
        return Resposta(
            texto=self._tokenizer.decode(gerados, skip_special_tokens=True),
            tokens_entrada=n_entrada,
            tokens_saida=n_saida,
            ms=ms,
            modelo=self.nome,
            truncada=n_saida >= max_tokens,
        )

    def _montar_prompt(self, mensagens: Sequence[Mensagem]) -> str:
        """Aplica o gabarito de conversa do modelo, com recuo para modelos
        sem gabarito definido."""
        assert self._tokenizer is not None
        turnos = [
            {"role": PAPEL_PARA_CHAT[m.papel], "content": m.conteudo} for m in mensagens
        ]
        if getattr(self._tokenizer, "chat_template", None):
            return self._tokenizer.apply_chat_template(
                turnos, tokenize=False, add_generation_prompt=True
            )
        corpo = "\n\n".join(f"{t['role']}: {t['content']}" for t in turnos)
        return f"{corpo}\n\nassistant:"
