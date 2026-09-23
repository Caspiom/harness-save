"""Mockup visual da TUI do SAVE — só para mostrar a ideia à equipe.

Não faz parte do harness: a interface de terminal é a última peça da Etapa C
(ver docs/04-plano-de-construcao.md). Sem dependências; precisa de um
terminal com cor de 24 bits.

    python mockups/tui_preview.py
"""

import re
import sys
import time

# Paleta "cédula": verdes de dinheiro sobre um fundo quase preto esverdeado,
# com dourado de moeda reservado ao que foi economizado.
VERDES = ["#C8F7C5", "#9BE59A", "#6FD37A", "#43C065", "#22A559", "#148A4B"]
VERDE = "#43C065"
DOURADO = "#F2C94C"
TEXTO = "#D8E4DC"
APAGADO = "#6E8577"
BORDA = "#2E6B45"

LOGO = [
    "███████╗ █████╗ ██╗   ██╗███████╗",
    "██╔════╝██╔══██╗██║   ██║██╔════╝",
    "███████╗███████║██║   ██║█████╗  ",
    "╚════██║██╔══██║╚██╗ ██╔╝██╔══╝  ",
    "███████║██║  ██║ ╚████╔╝ ███████╗",
    "╚══════╝╚═╝  ╚═╝  ╚═══╝  ╚══════╝",
]

LARGURA = 76
RESET = "\x1b[0m"
ANSI = re.compile(r"\x1b\[[0-9;]*m")


def cor(hexa, texto, negrito=False):
    r, g, b = (int(hexa[i : i + 2], 16) for i in (1, 3, 5))
    return f"\x1b[{'1;' if negrito else ''}38;2;{r};{g};{b}m{texto}{RESET}"


def visivel(texto):
    return len(ANSI.sub("", texto))


def caixa(linhas, titulo=""):
    topo = "─" * (LARGURA - 2)
    if titulo:
        rotulo = f" {titulo} "
        topo = "─" + rotulo + "─" * (LARGURA - 3 - visivel(rotulo))
    saida = [cor(BORDA, "╭" + topo + "╮")]
    for linha in linhas:
        folga = LARGURA - 4 - visivel(linha)
        saida.append(cor(BORDA, "│") + " " + linha + " " * folga + " " + cor(BORDA, "│"))
    saida.append(cor(BORDA, "╰" + "─" * (LARGURA - 2) + "╯"))
    return "\n".join(saida)


def tela():
    logo = ["  " + cor(v, l, negrito=True) for v, l in zip(VERDES, LOGO)]
    boas_vindas = caixa(
        [
            "",
            *logo,
            "",
            "  " + cor(TEXTO, "Sistema de Agentes Versionados Especialistas", negrito=True)
            + cor(APAGADO, "  v0.1.0"),
            "  " + cor(APAGADO, "o agente certo, na versão certa, pelo menor custo"),
            "",
            "  " + cor(APAGADO, "cwd: ~/projetos/api-pagamentos"),
            "",
        ],
        titulo=cor(VERDE, "$ ", negrito=True) + cor(TEXTO, "Bem-vindo ao SAVE"),
    )

    dicas = "\n".join(
        [
            cor(APAGADO, " Dicas para começar:"),
            cor(APAGADO, " 1. Descreva a tarefa; o SAVE escolhe o especialista fixado na sua versão"),
            cor(APAGADO, " 2. ") + cor(VERDE, "/versoes") + cor(APAGADO, " lista as bibliotecas travadas deste projeto"),
            cor(APAGADO, " 3. ") + cor(VERDE, "/economia") + cor(APAGADO, " mostra quanto você já deixou de gastar"),
        ]
    )

    conversa = "\n".join(
        [
            cor(TEXTO, " > migre o model User para pydantic 2.9"),
            "",
            " " + cor(VERDE, "●") + cor(TEXTO, " Triagem → ") + cor(VERDE, "pydantic@2.9.2", negrito=True)
            + cor(APAGADO, "  local · Qwen3-8B + LoRA · manifesto a1b2c3d"),
            " " + cor(VERDE, "●") + cor(TEXTO, " Editou ") + cor(TEXTO, "app/models/user.py", negrito=True)
            + cor(APAGADO, "  +14 −9"),
            " " + cor(VERDE, "●") + cor(TEXTO, " Verificado por execução ") + cor(VERDE, "✓ passou na 1ª tentativa"),
            cor(APAGADO, "   ⎿ 1.840 tokens · 2,1 s · ") + cor(DOURADO, "R$ 0,00 de API", negrito=True),
        ]
    )

    entrada = caixa([cor(VERDE, ">", negrito=True) + " " + cor(APAGADO, "Pergunte algo ou digite / para comandos")])

    esquerda = cor(VERDE, " ⏵ ") + cor(APAGADO, "pydantic@2.9.2 · local")
    direita = cor(DOURADO, "R$ 12,40 economizados hoje", negrito=True) + cor(APAGADO, " (−83% vs fronteira) ")
    rodape = esquerda + " " * max(1, LARGURA - visivel(esquerda) - visivel(direita)) + direita

    return "\n\n".join([boas_vindas, dicas, conversa, entrada]) + "\n" + rodape


def girar(segundos=2.4):
    # O "pensando..." do Claude Code, com verbos de quem está poupando.
    verbos = ["Economizando…", "Poupando tokens…", "Guardando no cofrinho…", "Conferindo o troco…"]
    quadros = "⣾⣽⣻⢿⡿⣟⣯⣷"
    fim = time.time() + segundos
    i = 0
    while time.time() < fim:
        verbo = verbos[(i // 8) % len(verbos)]
        sys.stdout.write("\r " + cor(DOURADO, quadros[i % len(quadros)]) + " " + cor(VERDE, verbo) + " " * 10)
        sys.stdout.flush()
        time.sleep(0.08)
        i += 1
    sys.stdout.write("\r" + " " * 40 + "\r")


if __name__ == "__main__":
    print()
    if sys.stdout.isatty():
        girar()
    print(tela())
    print()
