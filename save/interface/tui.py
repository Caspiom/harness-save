"""Painel de terminal (Textual) para o conversador do SAVE.

Mostra a conversa (pedido, resposta, origem local ou fronteira, confiança, tempo) e, ao lado, o
estado do sistema: versão ativa, pedidos atendidos, fração local, escaladas por motivo e
sobrecarga mediana. A interface não decide nada: recebe uma função
``atender(texto, versao) -> Resultado`` (o conversador).

Comandos: ``/v <versão>`` troca a versão do especialista; ``/sair`` encerra.
Requer ``textual`` (``uv run --with textual``).
"""

from __future__ import annotations

import statistics as st
from collections.abc import Callable

from rich.markup import escape
from textual.app import App, ComposeResult
from textual.containers import Horizontal
from textual.widgets import Footer, Header, Input, RichLog, Static

from save.servidor.conversador import Resultado

Atender = Callable[[str, str], Resultado]


class PainelSAVE(App):
    TITLE = "SAVE — especialistas versionados"
    BINDINGS = [("ctrl+c", "quit", "Sair")]
    CSS = """
    #conversa { width: 2fr; border: round $primary; padding: 0 1; }
    #painel { width: 1fr; border: round $secondary; padding: 0 1; }
    Input { dock: bottom; }
    """

    def __init__(
        self, atender: Atender, *, versao: str = "2.0.0", versoes: list[str] | None = None
    ):
        super().__init__()
        self._atender = atender
        self.versao = versao
        self.versoes = versoes or [versao]
        self.resultados: list[Resultado] = []

    def compose(self) -> ComposeResult:
        yield Header()
        with Horizontal():
            yield RichLog(id="conversa", wrap=True, markup=True)
            yield Static(id="painel")
        yield Input(placeholder="pedido  (/v <versão> troca a versão, /sair encerra)")
        yield Footer()

    def on_mount(self) -> None:
        self.query_one("#conversa", RichLog).write(
            f"[b]Pronto.[/b] Versão ativa: [cyan]{self.versao}[/cyan]. Digite um pedido."
        )
        self._painel()

    def on_input_submitted(self, ev: Input.Submitted) -> None:
        texto = ev.value.strip()
        ev.input.value = ""
        if not texto:
            return
        if texto == "/sair":
            self.exit()
            return
        if texto.startswith("/v "):
            self.versao = texto[3:].strip()
            self.query_one("#conversa", RichLog).write(f"Versão ativa: [cyan]{self.versao}[/cyan]")
            self._painel()
            return
        self.query_one("#conversa", RichLog).write(f"[b]> {escape(texto)}[/b]")
        self.run_worker(lambda: self._rodar(texto), thread=True)

    def _rodar(self, texto: str) -> None:
        r = self._atender(texto, self.versao)
        self.call_from_thread(self._mostrar, r)

    def _mostrar(self, r: Resultado) -> None:
        self.resultados.append(r)
        cor = "green" if r.origem == "local" else "yellow"
        conf = "sem confiança" if r.confianca is None else f"confiança {r.confianca:.3f}"
        motivo = f", escalada por {r.motivo_escalada}" if r.motivo_escalada else ""
        log = self.query_one("#conversa", RichLog)
        log.write(escape(r.texto))
        log.write(f"[{cor}]{r.origem}[/{cor}] · {conf} · {r.ms_total:.0f} ms{motivo}")
        self._painel()

    def _painel(self) -> None:
        n = len(self.resultados)
        locais = [r for r in self.resultados if r.origem == "local"]
        motivos: dict[str, int] = {}
        for r in self.resultados:
            if r.motivo_escalada:
                motivos[r.motivo_escalada] = motivos.get(r.motivo_escalada, 0) + 1
        orq = [r.ms_orquestracao for r in locais]
        linhas = [
            "[b]Sistema[/b]",
            f"Versão ativa: {self.versao}",
            f"Especialistas: {', '.join(self.versoes)}",
            "",
            "[b]Sessão[/b]",
            f"Pedidos: {n}",
            f"Atendidos localmente: {len(locais)}"
            + (f" ({100 * len(locais) / n:.0f}%)" if n else ""),
            f"Escalados: {n - len(locais)}",
        ]
        linhas += [f"  por {m}: {c}" for m, c in motivos.items()]
        if orq:
            linhas += ["", "[b]Sobrecarga[/b]", f"Orquestração (mediana): {st.median(orq):.1f} ms"]
        self.query_one("#painel", Static).update("\n".join(linhas))
