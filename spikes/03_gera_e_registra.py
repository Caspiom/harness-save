"""Aceitação do passo A2: a geração do A1 vira linha de telemetria.

Faz duas tentativas da mesma tarefa de propósito — a primeira marcada como
reprovada — para mostrar que retrabalho aparece como duas linhas, e não como
um campo "tentativas" já somado.

    python spikes/03_gera_e_registra.py
"""

from save.backends import sistema, usuario
from save.backends.transformers_ import TransformersBackend
from save.telemetria import Registro, Telemetria, ler

MODELO = "Qwen/Qwen2.5-0.5B-Instruct"
BIBLIOTECA, VERSAO = "pydantic", "2.9.2"
PERGUNTA = "Em uma frase: como se declara um campo obrigatório?"


def main() -> int:
    backend = TransformersBackend(MODELO, semente=0)
    conversa = [
        sistema(f"Você responde exclusivamente para {BIBLIOTECA} {VERSAO}."),
        usuario(PERGUNTA),
    ]

    try:
        with Telemetria("aceitacao_a2") as t:
            for tentativa, aprovado in ((1, False), (2, True)):
                r = backend.gerar(conversa, max_tokens=64)
                t.registrar(
                    Registro(
                        experimento="aceitacao_a2",
                        id_tarefa="campo_obrigatorio",
                        braco="e",
                        modelo=r.modelo,
                        biblioteca=BIBLIOTECA,
                        versao_alvo=VERSAO,
                        tentativa=tentativa,
                        tokens_entrada=r.tokens_entrada,
                        tokens_saida=r.tokens_saida,
                        ms=r.ms,
                        ok=aprovado,
                        motivo_falha=None if aprovado else "teste_falhou",
                        truncada=r.truncada,
                        temperatura=backend.temperatura,
                        semente=backend.semente,
                    )
                )
            caminho = t.caminho
    finally:
        backend.descarregar()

    print(f"\narquivo: {caminho}")
    for linha in ler(caminho):
        print(
            f"  tentativa {linha['tentativa']}: ok={linha['ok']} "
            f"motivo={linha['motivo_falha']} {linha['ms']}ms "
            f"{linha['tokens_entrada']}/{linha['tokens_saida']} tok "
            f"truncada={linha['truncada']}"
        )
    print(f"\ncampos gravados: {sorted(next(ler(caminho)))}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
