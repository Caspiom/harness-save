"""Etapa 1 (validação free): pipeline no dado REAL do A7 + estimativa de custo.

NÃO faz chamada paga. Roda o experimento ponta a ponta contra as 31 tarefas
reais do LibEvolutionEval com BackendFalso nos braços B1/B2 e mede os tokens de
CADA prompt que realmente foi montado e enviado ao backend (capturados por
``BackendFalso.chamadas``), incluindo as reapresentações do laço de retrabalho.
Assim a contagem é a real do harness, não uma reconstrução.

Contagem de tokens via tiktoken (cl100k_base) — proxy; o número exato virá do
campo ``usage`` da resposta da Anthropic na execução paga. Preços de
docs/DECISIONS.md (Claude Sonnet 5: US$2/1M entrada, US$10/1M saída).
"""

from __future__ import annotations

import tiktoken

from save.backends.falso import BackendFalso
from save.experimentos.passo_zero_versao import executar
from save.tarefas.libevolution import carregar_tarefas_libevolution

TETO_TENTATIVAS = 3
MAX_TOKENS_SAIDA = 512  # teto de saída que o harness passa por chamada
USD_ENTRADA = 2.0 / 1_000_000  # Claude Sonnet 5
USD_SAIDA = 10.0 / 1_000_000
CAMBIO = 5.40  # R$/US$

enc = tiktoken.get_encoding("cl100k_base")


def toks(mensagens) -> int:
    return sum(len(enc.encode(m.conteudo)) for m in mensagens)


def main() -> None:
    tarefas = carregar_tarefas_libevolution(versao="2_0_0", baixar=True)
    modos = {t.modo for t in tarefas}
    print(f"tarefas reais carregadas: {len(tarefas)} (modo {modos})")

    # BackendFalso que registra cada conversa recebida (self.chamadas). A função
    # devolve o target correto -> força o verificador a APROVAR na 1a tentativa,
    # o que dá o piso de chamadas; o pior caso (falha sempre, 3 tentativas) é
    # calculado à parte, já que o nº de tokens por tentativa extra é conhecido.
    falso_b1 = BackendFalso(funcao=lambda ms: "")  # vazio -> reprova -> retrabalha
    falso_b2 = BackendFalso(funcao=lambda ms: "")

    caminho = executar(
        tarefas,
        {"b1": falso_b1, "b2": falso_b2},
        execucao="etapa1_a7_validacao",
        teto_tentativas=TETO_TENTATIVAS,
    )
    print(f"pipeline rodou no dado real; telemetria: {caminho}")

    # --- tokens REAIS de entrada, somando todas as tentativas efetivadas ---
    ent_b1 = [toks(ms) for ms in falso_b1.chamadas]
    ent_b2 = [toks(ms) for ms in falso_b2.chamadas]
    n_chamadas = len(ent_b1) + len(ent_b2)

    print(f"\n=== chamadas efetivadas (resposta vazia => reprova => 3 tentativas) ===")
    print(f"B1: {len(ent_b1)} chamadas | B2: {len(ent_b2)} chamadas | total {n_chamadas}")

    tot_ent = sum(ent_b1) + sum(ent_b2)
    # Saída: não temos a saída real (é falsa). Para o teto de custo usamos o
    # MAX_TOKENS_SAIDA por chamada — o pior caso de saída que a API cobraria.
    tot_sai_pior = n_chamadas * MAX_TOKENS_SAIDA

    print(f"\n=== tokens (proxy tiktoken) ===")
    print(f"entrada B1: {sum(ent_b1):>7} tok (média {sum(ent_b1)/len(ent_b1):.0f}/chamada)")
    print(f"entrada B2: {sum(ent_b2):>7} tok (média {sum(ent_b2)/len(ent_b2):.0f}/chamada)")
    print(f"entrada total: {tot_ent:>7} tok")
    print(f"saída (pior caso, {MAX_TOKENS_SAIDA}/chamada): {tot_sai_pior:>7} tok")

    custo_usd = tot_ent * USD_ENTRADA + tot_sai_pior * USD_SAIDA
    print(f"\n=== custo estimado — Claude Sonnet 5 (US$2 in / US$10 out por 1M) ===")
    print(f"PIOR CASO (todas as tarefas falham as {TETO_TENTATIVAS} tentativas):")
    print(f"  entrada: US$ {tot_ent*USD_ENTRADA:.4f} | saída: US$ {tot_sai_pior*USD_SAIDA:.4f}")
    print(f"  TOTAL: US$ {custo_usd:.4f}  ≈  R$ {custo_usd*CAMBIO:.2f}")

    # Caso realista: se todas passassem na 1a tentativa, seria 1/3 das chamadas
    # de entrada e a saída real é tipicamente << 512 (uma expressão de código).
    # Caso realista: o custo real será menor (ver observação abaixo).
    print(f"\nObservação: o PIOR CASO acima assume reprovação total e saída no teto.")
    print(f"O custo real será MENOR (tarefas que passam na 1a tentativa não")
    print(f"retrabalham, e a saída real de uma completação é dezenas de tokens,")
    print(f"não {MAX_TOKENS_SAIDA}). O número exato sai do 'usage' da API na rodada paga.")


if __name__ == "__main__":
    main()
