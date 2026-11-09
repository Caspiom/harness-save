"""Painel do SAVE: ``uv run --with textual python -m save.interface --demo`` (ou --agente V=URL)."""

from __future__ import annotations

import argparse

from save.servidor.a2a import AgenteA2A, ClienteA2A
from save.servidor.conversador import Conversador


class _EspecialistaDemo:
    """Backend de demonstração: confiante só para os pedidos que conhece."""

    nome = "demo"
    _CONHECIDOS = ("relu", "softmax", "permute")

    def gerar_bruto(self, prompt: str, max_tokens: int = 128):
        from save.backends.base import Resposta

        palavra = next((p for p in self._CONHECIDOS if p in prompt), "compile")
        texto = f"torch.{palavra}(x)"
        return Resposta(texto, len(prompt.split()), 3, 0, self.nome, False)

    def pontuar_resposta(self, prompt: str, resposta: str) -> float:
        return -0.005 if any(p in prompt for p in self._CONHECIDOS) else -0.6

    def descarregar(self) -> None:
        pass


def main() -> None:
    from save.interface.tui import PainelSAVE

    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--demo", action="store_true", help="especialistas de demonstração, sem GPU")
    ap.add_argument("--agente", action="append", default=[], help="VERSAO=URL de um agente A2A")
    ap.add_argument("--limiar", type=float, default=-0.05)
    args = ap.parse_args()
    clientes: dict[str, ClienteA2A] = {}
    agentes: list[AgenteA2A] = []
    if args.demo:
        for v in ("2.0.0", "1.10.0"):
            a = AgenteA2A(_EspecialistaDemo(), nome=f"pytorch-{v}", descricao="demo", versao=v)
            a.iniciar()
            agentes.append(a)
            clientes[v] = ClienteA2A(a.url)
    for item in args.agente:
        v, url = item.split("=", 1)
        clientes[v] = ClienteA2A(url)
    if not clientes:
        ap.error("informe --demo ou --agente VERSAO=URL")
    conv = Conversador(
        clientes, lambda texto, meta: f"[fronteira] resposta para: {texto}", limiar=args.limiar
    )
    versoes = list(clientes)
    app = PainelSAVE(lambda t, v: conv.atender(t, versao=v), versao=versoes[0], versoes=versoes)
    try:
        app.run()
    finally:
        for a in agentes:
            a.parar()


if __name__ == "__main__":
    main()
