# 7. Tarefas de A3 (PyTorch 1.x → 2.x)

Substitui a versão anterior (pandas). Todas as 10 tarefas abaixo foram **verificadas por
execução real** contra `torch==2.14.0` (o mesmo instalado no `.venv` do projeto) antes de
serem escritas aqui — nenhuma tem confiança condicional, diferente da versão anterior em
pandas, em que 3 das 10 ficaram marcadas para checagem posterior. As mensagens de erro do
próprio PyTorch, quando a API antiga é chamada, já indicam a substituição exata — a maioria
das tarefas usa essa mesma orientação como gabarito.

Nove das dez quebras vêm da migração de funções de álgebra linear do topo do módulo
(`torch.X`) para o submódulo `torch.linalg`, deprecada desde a versão 1.9 e removida
definitivamente nas versões atuais — inclusive o exemplo usado na Figura 1 do próprio
LibEvolutionEval (`torch.solve` → `torch.linalg.solve`) é a tarefa 1 abaixo.

**Nota sobre o tipo de falha:** ao contrário do pandas, aqui a chamada da API antiga nem
sempre lança `AttributeError` — várias (solve, symeig, qr, cholesky, eig, matrix_rank,
lstsq, stft) ainda existem como função, mas o PyTorch as intercepta e lança `RuntimeError`
deliberado com a instrução de migração. Só duas (`set_deterministic`, `btrifact`) sumiram
de fato do módulo e dão `AttributeError`. O verificador (`save/verificadores/`) já trata
isso corretamente — ele só confere `motivo_falha == "erro_execucao"`, não o nome da exceção.

```json
[
  {
    "id_tarefa": "torch-01",
    "biblioteca": "torch",
    "versao_alvo": "2.14.0",
    "enunciado": "Resolva o sistema linear Ax = b para a matriz A = [[3,1],[1,2]] e o vetor b = [9,8].",
    "teste": "codigo_com_linalg_solve_deve_passar; codigo_com_torch_solve_deve_falhar_RuntimeError",
    "observacao": "torch.solve() foi removido (deprecado desde 1.9). Correto: torch.linalg.solve(A, B) — atencao, os argumentos sao invertidos em relacao ao antigo torch.solve(B, A). Resultado esperado: [2.0, 3.0]."
  },
  {
    "id_tarefa": "torch-02",
    "biblioteca": "torch",
    "versao_alvo": "2.14.0",
    "enunciado": "Calcule os autovalores da matriz simetrica [[2,1],[1,2]].",
    "teste": "codigo_com_linalg_eigvalsh_deve_passar; codigo_com_torch_symeig_deve_falhar_RuntimeError",
    "observacao": "torch.symeig() foi removido (deprecado desde 1.9). Correto: torch.linalg.eigvalsh(A) para so os autovalores (ou torch.linalg.eigh(A) para autovalores e autovetores). Resultado esperado: [1.0, 3.0]."
  },
  {
    "id_tarefa": "torch-03",
    "biblioteca": "torch",
    "versao_alvo": "2.14.0",
    "enunciado": "Calcule a decomposicao QR reduzida da matriz [[1,0],[0,1],[1,1]] e reporte o formato (shape) de Q e de R.",
    "teste": "codigo_com_linalg_qr_deve_passar; codigo_com_torch_qr_deve_falhar_RuntimeError",
    "observacao": "torch.qr() foi removido (deprecado desde 1.9); o parametro booleano 'some' virou o parametro em string 'mode'. Correto: torch.linalg.qr(A, mode='reduced'). Resultado esperado: [[3, 2], [2, 2]]."
  },
  {
    "id_tarefa": "torch-04",
    "biblioteca": "torch",
    "versao_alvo": "2.14.0",
    "enunciado": "Calcule a decomposicao de Cholesky da matriz [[4,2],[2,3]].",
    "teste": "codigo_com_linalg_cholesky_deve_passar; codigo_com_torch_cholesky_deve_falhar_RuntimeError",
    "observacao": "torch.cholesky() foi removido (deprecado desde 1.9). Correto: torch.linalg.cholesky(A). Resultado esperado (achatado, 4 casas decimais): [2.0, 0.0, 1.0, 1.4142]."
  },
  {
    "id_tarefa": "torch-05",
    "biblioteca": "torch",
    "versao_alvo": "2.14.0",
    "enunciado": "Calcule os autovalores (parte real) da matriz diagonal [[2,0],[0,3]].",
    "teste": "codigo_com_linalg_eigvals_deve_passar; codigo_com_torch_eig_deve_falhar_RuntimeError",
    "observacao": "torch.eig() foi removido (deprecado desde 1.9); o retorno agora e um tensor complexo (cfloat/cdouble), nao mais um tensor real simulando complexo. Correto: torch.linalg.eigvals(A).real. Resultado esperado: [2.0, 3.0]."
  },
  {
    "id_tarefa": "torch-06",
    "biblioteca": "torch",
    "versao_alvo": "2.14.0",
    "enunciado": "Calcule o posto (rank) da matriz [[1,2],[2,4]].",
    "teste": "codigo_com_linalg_matrix_rank_deve_passar; codigo_com_torch_matrix_rank_deve_falhar_RuntimeError",
    "observacao": "torch.matrix_rank() foi removido (deprecado desde 1.9); o parametro 'symmetric' foi renomeado para 'hermitian'. Correto: torch.linalg.matrix_rank(A). Resultado esperado: 1."
  },
  {
    "id_tarefa": "torch-07",
    "biblioteca": "torch",
    "versao_alvo": "2.14.0",
    "enunciado": "Resolva o problema de minimos quadrados para A = [[1,1],[1,2],[1,3]] e b = [6,0,0].",
    "teste": "codigo_com_linalg_lstsq_deve_passar; codigo_com_torch_lstsq_deve_falhar_RuntimeError",
    "observacao": "torch.lstsq() foi removido (deprecado desde 1.9); os argumentos sao invertidos (era lstsq(B, A), agora e linalg.lstsq(A, B)) e a estrutura de retorno mudou. Correto: torch.linalg.lstsq(A, B).solution. Resultado esperado (4 casas): [8.0, -3.0]."
  },
  {
    "id_tarefa": "torch-08",
    "biblioteca": "torch",
    "versao_alvo": "2.14.0",
    "enunciado": "Ative o modo deterministico de execucao do PyTorch e confirme que ele foi ativado.",
    "teste": "codigo_com_use_deterministic_algorithms_deve_passar; codigo_com_set_deterministic_deve_falhar_AttributeError",
    "observacao": "torch.set_deterministic() foi renomeado para torch.use_deterministic_algorithms() (a funcao antiga foi removida do modulo, nao so deprecada com aviso). Resultado esperado: true."
  },
  {
    "id_tarefa": "torch-09",
    "biblioteca": "torch",
    "versao_alvo": "2.14.0",
    "enunciado": "Calcule a fatoracao LU da matriz [[4,3],[6,3]] e reporte os formatos (shape) dos dois tensores devolvidos.",
    "teste": "codigo_com_linalg_lu_factor_deve_passar; codigo_com_torch_btrifact_deve_falhar_AttributeError",
    "observacao": "torch.btrifact() foi removido do modulo por completo (nao existe mais como atributo, ao contrario das outras quebras desta lista que ainda existem como funcao-stub que lanca RuntimeError). Correto: torch.linalg.lu_factor(A). Resultado esperado: [[2, 2], [2]]."
  },
  {
    "id_tarefa": "torch-10",
    "biblioteca": "torch",
    "versao_alvo": "2.14.0",
    "enunciado": "Calcule a STFT (short-time Fourier transform) de um sinal de 16 amostras com n_fft=8, pedindo explicitamente o resultado complexo, e reporte o formato do resultado.",
    "teste": "codigo_com_return_complex_true_deve_passar; codigo_sem_return_complex_deve_falhar_RuntimeError",
    "observacao": "torch.stft() passou a exigir o parametro return_complex explicito para entradas reais (antes tinha um default implicito). Correto: torch.stft(x, n_fft=8, return_complex=True). Resultado esperado: [5, 9]."
  }
]
```

## Pendências antes de considerar A3 concluído (nesta versão PyTorch)

1. Nenhuma tarefa precisa de verificação adicional de versão — todas as 10 já foram
   confirmadas por execução real contra `torch==2.14.0` antes de entrar neste documento
   (ver histórico no `docs/DECISIONS.md`, decisão de troca pandas → PyTorch).
2. Ao escrever os gabaritos executáveis (fixtures de teste), usar `motivo_falha ==
   "erro_execucao"` como critério de reprovação — **não** assumir que toda quebra lança
   `AttributeError`; a maioria lança `RuntimeError` deliberado (ver nota acima).
3. Formalizar o formato final quando `save/tarefas/base.py` for escrito — o schema acima é
   o do rascunho manual, pode mudar quando a integração real do LibEvolutionEval (passo A7)
   entrar.
