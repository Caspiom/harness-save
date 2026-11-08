"""Sobe o servidor de geração em primeiro plano.

Uso (de dentro de ~/Projetos/harness-save):
    uv run python -m save.servidor --modelo <id ou caminho> \
        [--adaptador <dir>] [--porta 8080] [--saida dados/saida]

O modelo é carregado ANTES de aceitar requisições: a primeira geração não
deve competir com a carga. A telemetria sai para ``--saida`` com o
experimento ``servidor``.
"""

from __future__ import annotations

import argparse
import signal
import sys
from pathlib import Path

from save.backends.transformers_ import TransformersBackend
from save.servidor.api import Servidor
from save.telemetria import Telemetria


def main() -> None:
    parser = argparse.ArgumentParser(description="Servidor de geração do SAVE (Etapa C).")
    parser.add_argument("--modelo", required=True, help="id do Hugging Face ou caminho local")
    parser.add_argument("--adaptador", default=None, help="diretório de adaptador LoRA (Etapa B)")
    parser.add_argument("--porta", type=int, default=8080)
    parser.add_argument("--saida", default="dados/saida", help="diretório da telemetria")
    args = parser.parse_args()

    backend = TransformersBackend(args.modelo, adaptador=args.adaptador)
    print(f"Carregando {backend.nome}...", flush=True)
    backend.carregar()
    print(f"Modelo {backend.nome} carregado.", flush=True)

    telemetria = Telemetria("servidor", diretorio=Path(args.saida))
    servidor = Servidor(backend, telemetria=telemetria, porta=args.porta)
    porta = servidor.iniciar()
    print(f"Servidor em http://127.0.0.1:{porta} (telemetria em {telemetria.caminho})", flush=True)

    def _parar(_sinal: object, _quadro: object) -> None:
        print("\nEncerrando...", flush=True)
        servidor.parar()
        telemetria.fechar()
        backend.descarregar()
        sys.exit(0)

    signal.signal(signal.SIGINT, _parar)
    signal.signal(signal.SIGTERM, _parar)
    try:
        signal.pause()
    finally:
        servidor.parar()
        telemetria.fechar()
        backend.descarregar()


if __name__ == "__main__":
    main()
