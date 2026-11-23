"""Painel de terminal (Textual) para o conversador do SAVE.

Mostra a conversa (pedido, resposta, origem local ou fronteira, confiança, tempo) e, ao lado, o
estado do sistema: versão ativa, pedidos atendidos, fração local, escaladas por motivo e
sobrecarga mediana. A interface não decide nada: recebe uma função
``atender(texto, versao) -> Resultado`` (o conversador).

Visual segue ``mockups/save-tui.html``: logo SAVE em blocos com degradê verde, bordas verdes
sobre fundo quase preto.

Comandos: ``/v <versão>`` troca a versão do especialista; ``/help`` lista os comandos;
``/sair`` encerra. Requer ``textual`` (``uv run --with textual``).
"""

from __future__ import annotations

import os
import statistics as st
from collections.abc import Callable

from rich.console import Group
from rich.markup import escape
from rich.panel import Panel
from rich.text import Text
from textual.app import App, ComposeResult
from textual.containers import Horizontal
from textual.widgets import Input, RichLog, Static

from save.servidor.conversador import Resultado

Atender = Callable[[str, str], Resultado]

# Paleta do mockup.
VERDES = ["#C8F7C5", "#9BE59A", "#6FD37A", "#43C065", "#22A559", "#148A4B"]
VERDE = "#43C065"
TEXTO = "#D8E4DC"
APAGADO = "#6E8577"
BORDA = "#2E6B45"
FUNDO = "#0E1411"
FRONTEIRA = "#B8C7BE"

LOGO = [
    "███████╗ █████╗ ██╗   ██╗███████╗",
    "██╔════╝██╔══██╗██║   ██║██╔════╝",
    "███████╗███████║██║   ██║█████╗  ",
    "╚════██║██╔══██║╚██╗ ██╔╝██╔══╝  ",
    "███████║██║  ██║ ╚████╔╝ ███████╗",
    "╚══════╝╚═╝  ╚═╝  ╚═══╝  ╚══════╝",
]

AJUDA = [
    ("/v <versão>", "troca a versão do especialista"),
    ("/help", "mostra estes comandos"),
    ("/sair", "encerra"),
]


def _cwd() -> str:
    casa = os.path.expanduser("~")
    cwd = os.getcwd()
    return "~" + cwd[len(casa) :] if cwd.startswith(casa) else cwd


class PainelSAVE(App):
    TITLE = "SAVE — especialistas versionados"
    ENABLE_COMMAND_PALETTE = False
    BINDINGS = [("ctrl+c", "quit", "Sair")]
    CSS = f"""
    Screen {{ background: {FUNDO}; color: {TEXTO}; }}
    Horizontal {{ height: 1fr; }}
    #conversa {{
        width: 2fr; background: {FUNDO}; padding: 0 1;
        border: round {BORDA}; overflow-x: hidden; scrollbar-size-vertical: 1;
        scrollbar-color: {BORDA}; scrollbar-background: {FUNDO};
    }}
    #painel {{ width: 1fr; background: {FUNDO}; padding: 0 1; border: round {BORDA}; }}
    Input {{
        background: {FUNDO}; color: {TEXTO}; border: round {BORDA}; padding: 0 1;
    }}
    Input:focus {{ border: round {VERDE}; }}
    Input > .input--placeholder {{ color: {APAGADO}; }}
    Input > .input--cursor {{ background: {VERDE}; color: {FUNDO}; }}
    #rodape {{ height: 1; padding: 0 2; color: {APAGADO}; background: {FUNDO}; }}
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
        with Horizontal():
            yield RichLog(id="conversa", wrap=True, markup=True, min_width=20)
            yield Static(id="painel")
        yield Input(placeholder="> Descreva o pedido ou digite / para comandos")
        yield Static(id="rodape")

    def on_mount(self) -> None:
        log = self.query_one("#conversa", RichLog)
        log.write(self._boas_vindas())
        log.write("")
        log.write(f"[{APAGADO}] Dicas para começar:[/]")
        log.write(f"[{APAGADO}] 1. Descreva o pedido; o SAVE escolhe o especialista da versão[/]")
        log.write(
            f"[{APAGADO}] 2. [/][{VERDE}]/v <versão>[/][{APAGADO}] troca a versão ativa "
            f"([/][{VERDE}]{self.versao}[/][{APAGADO}])[/]"
        )
        log.write(f"[{APAGADO}] 3. [/][{VERDE}]/help[/][{APAGADO}] mostra todos os comandos[/]")
        log.write("")
        self.query_one(Input).focus()
        self._painel()

    def _boas_vindas(self) -> Panel:
        logo = Text("\n").join(
            Text(linha, style=f"bold {cor}") for cor, linha in zip(VERDES, LOGO, strict=True)
        )
        corpo = Group(
            Text(""),
            logo,
            Text(""),
            Text.assemble(
                ("Sistema de Agentes Versionados Especialistas", f"bold {TEXTO}"),
                ("  v0.1.0", APAGADO),
            ),
            Text(""),
            Text(f"cwd: {_cwd()}", style=APAGADO),
        )
        titulo = Text.assemble(("✻", f"bold {VERDE}"), (" Bem-vindo ao SAVE ", TEXTO))
        return Panel(
            corpo,
            title=titulo,
            title_align="left",
            border_style=BORDA,
            padding=(0, 2),
            expand=False,
        )

    def on_input_submitted(self, ev: Input.Submitted) -> None:
        texto = ev.value.strip()
        ev.input.value = ""
        if not texto:
            return
        log = self.query_one("#conversa", RichLog)
        if texto == "/sair":
            self.exit()
            return
        if texto == "/help":
            for cmd, desc in AJUDA:
                log.write(f"  [{VERDE}]{escape(cmd)}[/]  [{APAGADO}]{desc}[/]")
            return
        if texto.startswith("/v "):
            self.versao = texto[3:].strip()
            log.write(f"[{VERDE}]●[/] Versão ativa: [bold {VERDE}]{escape(self.versao)}[/]")
            log.write("")
            self._painel()
            return
        log.write(f"[{TEXTO}]> {escape(texto)}[/]")
        log.write("")
        self.run_worker(lambda: self._rodar(texto), thread=True)

    def _rodar(self, texto: str) -> None:
        r = self._atender(texto, self.versao)
        self.call_from_thread(self._mostrar, r)

    def _mostrar(self, r: Resultado) -> None:
        self.resultados.append(r)
        local = r.origem == "local"
        cor = VERDE if local else FRONTEIRA
        conf = "sem confiança" if r.confianca is None else f"confiança {r.confianca:.3f}"
        motivo = f" · escalada por {r.motivo_escalada}" if r.motivo_escalada else ""
        quem = f" · especialista {self.versao}" if local else ""
        log = self.query_one("#conversa", RichLog)
        log.write(f"[{cor}]●[/] [{TEXTO}]{escape(r.texto)}[/]")
        log.write(
            f"[{APAGADO}]  ⎿ [/][bold {cor}]{r.origem}[/][{APAGADO}]{quem} · {conf} · "
            f"{r.ms_total:.0f} ms{motivo}[/]"
        )
        log.write("")
        self._painel()

    def _painel(self) -> None:
        n = len(self.resultados)
        locais = [r for r in self.resultados if r.origem == "local"]
        motivos: dict[str, int] = {}
        for r in self.resultados:
            if r.motivo_escalada:
                motivos[r.motivo_escalada] = motivos.get(r.motivo_escalada, 0) + 1
        orq = [r.ms_orquestracao for r in locais]

        def titulo(t: str) -> str:
            return f"[bold {VERDE}]{t}[/]"

        def item(rotulo: str, valor: str) -> str:
            return f"[{APAGADO}]{rotulo}:[/] [{TEXTO}]{valor}[/]"

        linhas = [
            "",
            titulo("Sistema"),
            item("Versão ativa", escape(self.versao)),
            item("Especialistas", escape(", ".join(self.versoes))),
            "",
            titulo("Sessão"),
            item("Pedidos", str(n)),
            item(
                "Atendidos localmente",
                f"{len(locais)}" + (f" ({100 * len(locais) / n:.0f}%)" if n else ""),
            ),
            item("Escalados", str(n - len(locais))),
        ]
        linhas += [f"[{APAGADO}]  por {m}: {c}[/]" for m, c in motivos.items()]
        if orq:
            linhas += [
                "",
                titulo("Sobrecarga"),
                item("Orquestração (mediana)", f"{st.median(orq):.1f} ms"),
            ]
        self.query_one("#painel", Static).update("\n".join(linhas))
        self.query_one("#rodape", Static).update(
            f"? /help · ctrl+c sai    [{VERDE}]⏵[/] especialista {escape(self.versao)}"
        )
