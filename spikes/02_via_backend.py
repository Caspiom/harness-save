"""Aceitação do passo A1: pedir texto ao modelo pela interface, não direto.

Compara a mesma pergunta sem e com um prompt de sistema declarando a versão
alvo. Não é o experimento — é só a demonstração de que a conversa chega ao
modelo e de que a Resposta traz tudo que a telemetria precisa.

    python spikes/02_via_backend.py [modelo]
"""

import sys

from save.backends import sistema, usuario
from save.backends.transformers_ import TransformersBackend

MODELO_PADRAO = "Qwen/Qwen2.5-0.5B-Instruct"
PERGUNTA = "Em uma frase: como se valida um campo obrigatório no Pydantic?"


def mostrar(titulo, resposta):
    print(f"\n== {titulo} ==")
    print(f"  modelo   : {resposta.modelo}")
    print(f"  tokens   : {resposta.tokens_entrada} entrada / {resposta.tokens_saida} saída")
    print(f"  tempo    : {resposta.ms} ms")
    print(f"  truncada : {resposta.truncada}")
    print(f"  texto    : {resposta.texto.strip()[:300]}")


def main() -> int:
    modelo_id = sys.argv[1] if len(sys.argv) > 1 else MODELO_PADRAO
    backend = TransformersBackend(modelo_id, semente=0)
    print(f"backend: {backend.nome}  ({backend.device}, {backend.dtype})")

    try:
        mostrar("sem fixação", backend.gerar([usuario(PERGUNTA)], max_tokens=96))
        mostrar(
            "fixado na versão 1",
            backend.gerar(
                [
                    sistema("Você responde exclusivamente para o Pydantic 1.10."),
                    usuario(PERGUNTA),
                ],
                max_tokens=96,
            ),
        )
        mostrar(
            "fixado na versão 2",
            backend.gerar(
                [
                    sistema("Você responde exclusivamente para o Pydantic 2.9."),
                    usuario(PERGUNTA),
                ],
                max_tokens=96,
            ),
        )
    finally:
        backend.descarregar()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
