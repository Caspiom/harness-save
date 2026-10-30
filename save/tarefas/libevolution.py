"""Carregador dos dados reais do LibEvolutionEval (passo A7).

Substitui as tarefas manuais de A3-A6 pelo benchmark de verdade
(docs/07-tarefas-a3-rascunho.md, seção final; recorte
``torch_hard_introduced_or_deprecated`` confirmado em docs/DECISIONS.md,
29/09/2026).

Os dados vêm de dois arquivos públicos do repositório
``amazon-science/LibEvolutionEval``:

- ``pytorch_eval_examples.tar.gz`` — os exemplos de completação de código
  (``torch_hard_introduced_or_deprecated/v_{versao}.jsonl``);
- ``package_apis.tar.gz`` — a documentação real de API
  (``torch/v_{versao}.jsonl``).

O download usa ``urllib`` (biblioteca padrão — sem dependência nova,
docs/05-decisoes-e-riscos.md) e os arquivos ficam em cache em
``dados/tarefas/`` (docs/03-convencoes.md: conjuntos baixados, ignorados
pelo git). A ``observacao`` de cada tarefa é a documentação REAL da
API-alvo — é ela que o braço B2 injeta como "documentação da versão-alvo"
(``save/bracos/b2_fronteira_rag.py``).
"""

from __future__ import annotations

import json
import tarfile
import urllib.request
from collections.abc import Callable
from pathlib import Path

from save.experimentos.passo_zero_versao import Tarefa

URL_EXEMPLOS = (
    "https://raw.githubusercontent.com/amazon-science/LibEvolutionEval/main/"
    "data/pytorch_eval_examples.tar.gz"
)
URL_DOCUMENTACAO = (
    "https://raw.githubusercontent.com/amazon-science/LibEvolutionEval/main/"
    "data/package_apis.tar.gz"
)

# Tamanho máximo da observação (documentação) que entra no prompt do braço B2.
_LIMITE_OBSERVACAO = 500


def baixar_se_ausente(url: str, destino: Path) -> Path:
    """Baixa ``url`` para ``destino`` — idempotente.

    Se ``destino`` já existe, devolve o caminho sem baixar de novo. Senão,
    baixa com ``urllib.request`` (biblioteca padrão), criando os diretórios
    pai se necessário. Levanta ``RuntimeError`` com a causa se o download
    falhar — nunca mascara o erro; um arquivo parcial é removido.
    """
    if destino.exists():
        return destino
    destino.parent.mkdir(parents=True, exist_ok=True)
    try:
        with urllib.request.urlopen(url) as resposta, destino.open("wb") as arquivo:
            for bloco in iter(lambda: resposta.read(1024 * 1024), b""):
                arquivo.write(bloco)
    except OSError as erro:
        destino.unlink(missing_ok=True)
        raise RuntimeError(f"falha ao baixar {url} para {destino}: {erro}") from erro
    return destino


def _extrair_membro(caminho_tar_gz: Path, membro: str) -> list[dict]:
    """Extrai um único membro JSONL de um .tar.gz para a memória.

    Lê só a entrada exata ``membro`` (ex.:
    ``"torch_hard_introduced_or_deprecated/v_2_0_0.jsonl"``), sem extrair o
    arquivo inteiro para o disco. As entradas duplicadas com prefixo ``._``
    (metadados do macOS) são ignoradas por construção: só o nome exato
    pedido é lido. Devolve um dict por linha do JSONL.
    """
    with tarfile.open(caminho_tar_gz, "r:gz") as tar:
        try:
            entrada = tar.extractfile(membro)
        except KeyError as erro:
            raise FileNotFoundError(f"membro {membro!r} não está em {caminho_tar_gz}.") from erro
        if entrada is None:
            raise FileNotFoundError(
                f"membro {membro!r} não é um arquivo regular em {caminho_tar_gz}."
            )
        texto = entrada.read().decode("utf-8")
    return [json.loads(linha) for linha in texto.splitlines() if linha.strip()]


def carregar_tarefas_libevolution(
    diretorio_cache: Path | str = "dados/tarefas",
    versao: str = "2_0_0",
    baixar: bool = True,
    limite_observacao: int = _LIMITE_OBSERVACAO,
    excluir_api: Callable[[str], bool] | None = None,
) -> list[Tarefa]:
    """Carrega as tarefas reais do LibEvolutionEval (passo A7).

    Baixa (se ``baixar`` e ainda não houver cache) os dois arquivos
    públicos para ``diretorio_cache`` e extrai, de cada um, só o JSONL da
    versão pedida: os exemplos
    (``torch_hard_introduced_or_deprecated/v_{versao}.jsonl``) e a
    documentação (``torch/v_{versao}.jsonl``).

    Cada exemplo é juntado à sua documentação pelo nome da API
    (``api`` == ``API_Usage``). Exemplo sem documentação correspondente é
    DESCARTADO — decisão deliberada: o braço B2 precisa de documentação
    real da versão-alvo, não de um fallback pobre. Para os que sobram,
    monta uma ``Tarefa`` em modo correspondência: ``left_context``/
    ``right_context``/``target`` vêm do exemplo; ``codigo_correto`` e
    ``resultado_esperado`` ficam vazios (o ``__post_init__`` da ``Tarefa``
    deriva o modo); ``observacao`` é a documentação real
    (Signature + Detailed_Description, truncada).

    ``baixar=False`` usa apenas o cache — é o modo dos testes, que montam
    fixtures locais e não tocam a rede.
    """
    cache = Path(diretorio_cache)
    if baixar:
        baixar_se_ausente(URL_EXEMPLOS, cache / "pytorch_eval_examples.tar.gz")
        baixar_se_ausente(URL_DOCUMENTACAO, cache / "package_apis.tar.gz")

    exemplos = _extrair_membro(
        cache / "pytorch_eval_examples.tar.gz",
        f"torch_hard_introduced_or_deprecated/v_{versao}.jsonl",
    )
    documentacao = _extrair_membro(
        cache / "package_apis.tar.gz",
        f"torch/v_{versao}.jsonl",
    )
    # O arquivo real de documentação tem esquema heterogêneo: 1.821 das 4.018
    # entradas de torch/v_2_0_0.jsonl não têm "API_Usage" — só "API_Call"
    # (medido nesta sessão). Os fixtures de teste, sintéticos, não reproduziam
    # essa heterogeneidade — só apareceu rodando contra o download de verdade.
    # "API_Call" nem sempre é idêntico a "API_Usage" quando os dois existem
    # (~21% divergem), mas é o melhor substituto disponível quando falta um.
    docs_por_api = {
        chave: doc
        for doc in documentacao
        for chave in (doc.get("API_Usage") or doc.get("API_Call"),)
        if chave is not None
    }

    versao_alvo = versao.replace("_", ".")
    tarefas: list[Tarefa] = []
    for exemplo in exemplos:
        if excluir_api is not None and excluir_api(exemplo.get("api") or ""):
            continue
        doc = docs_por_api.get(exemplo.get("api"))
        if doc is None:
            continue
        observacao = f"{doc.get('Signature', '')}\n\n{doc.get('Detailed_Description', '')}"
        if len(observacao) > limite_observacao:
            observacao = observacao[:limite_observacao]
        tarefas.append(
            Tarefa(
                id_tarefa=f"libevo-torch-{len(tarefas) + 1:02d}",
                biblioteca="torch",
                versao_alvo=versao_alvo,
                enunciado=(
                    "Complete a expressão de código Python que falta no ponto "
                    "marcado <CURSOR>, dado o contexto anterior:\n\n"
                    f"{exemplo['left_context']}<CURSOR>"
                ),
                observacao=observacao,
                left_context=exemplo["left_context"],
                right_context=exemplo["right_context"],
                target=exemplo["target"],
            )
        )
    return tarefas
