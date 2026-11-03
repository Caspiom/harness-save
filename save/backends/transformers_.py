"""Backend que carrega o modelo na própria máquina, via ``transformers``.

É o backend de desenvolvimento: simples, sem servidor, um modelo por vez.
Não é o motor do experimento final — ver docs/06-ambiente.md.

O nome do módulo termina em ``_`` para não colidir com o pacote instalado.
"""

from __future__ import annotations

import json
import time
from collections.abc import Sequence
from pathlib import Path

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
        adaptador: str | None = None,
        chat_kwargs: dict | None = None,
        classe_modelo: str | None = None,
        remover_raciocinio: bool = False,
    ) -> None:
        self.modelo_id = modelo_id
        # Diretório de um adaptador LoRA (Etapa B), fundido ao modelo ao carregar. O
        # identificador do manifesto vai para a telemetria (campo ``adaptador``).
        self.adaptador = adaptador
        # modelos novos: argumentos do gabarito de chat (ex.: enable_thinking), classe de carga
        # (``image_text`` para checkpoints multimodais) e remoção do bloco de raciocínio da resposta
        self.chat_kwargs = chat_kwargs or {}
        self.classe_modelo = classe_modelo
        self.remover_raciocinio = remover_raciocinio
        self.adaptador_id = self._ler_id_adaptador(adaptador)
        self.revisao = revisao
        self.device = device or ("cuda" if torch.cuda.is_available() else "cpu")
        self.dtype = dtype or (torch.bfloat16 if self.device == "cuda" else torch.float32)
        self.temperatura = temperatura
        self.semente = semente
        self._tokenizer = None
        self._modelo = None

    @staticmethod
    def _ler_id_adaptador(diretorio: str | None) -> str | None:
        """Identificador do adaptador no manifesto; sem manifesto, o nome do diretório."""
        if not diretorio:
            return None
        manifesto = Path(diretorio) / "manifesto.json"
        if manifesto.is_file():
            return (
                json.loads(manifesto.read_text(encoding="utf-8")).get("id") or Path(diretorio).name
            )
        return Path(diretorio).name

    @property
    def nome(self) -> str:
        return f"{self.modelo_id}@{self.revisao}" if self.revisao else self.modelo_id

    def carregar(self) -> None:
        """Baixa e carrega o modelo. Chamado sozinho na primeira geração."""
        if self._modelo is not None:
            return
        kwargs = {"revision": self.revisao} if self.revisao else {}
        self._tokenizer = AutoTokenizer.from_pretrained(self.modelo_id, **kwargs)
        if self.classe_modelo == "image_text":
            from transformers import AutoModelForImageTextToText

            classe = AutoModelForImageTextToText
        else:
            classe = AutoModelForCausalLM
        self._modelo = classe.from_pretrained(self.modelo_id, dtype=self.dtype, **kwargs).to(
            self.device
        )
        if self.adaptador:
            from peft import PeftModel

            adaptado = PeftModel.from_pretrained(self._modelo, self.adaptador)
            self._modelo = adaptado.merge_and_unload()
        self._modelo.eval()

    def descarregar(self) -> None:
        self._modelo = None
        self._tokenizer = None
        if self.device == "cuda":
            torch.cuda.empty_cache()

    def gerar(self, mensagens: Sequence[Mensagem], max_tokens: int = 512) -> Resposta:
        if not mensagens:
            raise ValueError("A conversa não pode estar vazia.")
        return self.gerar_bruto(self._montar_prompt_de(mensagens), max_tokens)

    def amostrar(
        self,
        prompt: str,
        k: int,
        max_tokens: int = 128,
        temperatura: float = 0.7,
        top_p: float = 0.95,
        semente: int = 0,
    ) -> list[str]:
        """``k`` respostas amostradas de um prompt bruto (filtro por assinatura)."""
        self.carregar()
        assert self._tokenizer is not None and self._modelo is not None
        entradas = self._tokenizer(prompt, return_tensors="pt").to(self.device)
        torch.manual_seed(semente)
        with torch.inference_mode():
            saida = self._modelo.generate(
                **entradas,
                max_new_tokens=max_tokens,
                do_sample=True,
                temperature=temperatura,
                top_p=top_p,
                num_return_sequences=k,
                pad_token_id=self._tokenizer.eos_token_id,
            )
        n = int(entradas["input_ids"].shape[-1])
        return [self._tokenizer.decode(x[n:], skip_special_tokens=True) for x in saida]

    def pontuar_resposta(self, prompt: str, resposta: str) -> float:
        """Média do log-probabilidade por token de ``resposta`` seguida de ``<|endoftext|>``.

        Usada pelo roteador (plano docs/PLANO-roteador-2026-10-30.md): mede a confiança do modelo
        numa resposta, sem gerar nada e sem usar o gabarito.
        """
        self.carregar()
        assert self._tokenizer is not None and self._modelo is not None
        ids_prompt = self._tokenizer(prompt, add_special_tokens=False)["input_ids"]
        ids_resp = self._tokenizer(resposta + "<|endoftext|>", add_special_tokens=False)[
            "input_ids"
        ]
        ids = torch.tensor([ids_prompt + ids_resp], device=self.device)
        with torch.inference_mode():
            logits = self._modelo(input_ids=ids).logits[0].float()
        n0 = len(ids_prompt)
        alvo = ids[0, n0:]
        logp = torch.log_softmax(logits[n0 - 1 : -1], dim=-1)
        return float(logp.gather(1, alvo[:, None]).mean())

    def _montar_prompt_de(self, mensagens: Sequence[Mensagem]) -> str:
        self.carregar()
        return self._montar_prompt(mensagens)

    def gerar_bruto(self, prompt: str, max_tokens: int = 512) -> Resposta:
        """Gera a partir de um prompt já montado, sem gabarito de conversa (formato FIM)."""
        self.carregar()
        assert self._tokenizer is not None and self._modelo is not None

        entradas = self._tokenizer(prompt, return_tensors="pt").to(self.device)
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
        texto = self._tokenizer.decode(gerados, skip_special_tokens=True)
        if self.remover_raciocinio:
            texto = texto.split("</think>")[-1] if "</think>" in texto else ""
        return Resposta(
            texto=texto,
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
        turnos = [{"role": PAPEL_PARA_CHAT[m.papel], "content": m.conteudo} for m in mensagens]
        if getattr(self._tokenizer, "chat_template", None):
            return self._tokenizer.apply_chat_template(
                turnos, tokenize=False, add_generation_prompt=True, **self.chat_kwargs
            )
        corpo = "\n\n".join(f"{t['role']}: {t['content']}" for t in turnos)
        return f"{corpo}\n\nassistant:"
