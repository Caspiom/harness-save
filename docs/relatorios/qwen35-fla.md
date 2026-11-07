# Relatório da tarefa `qwen35-fla`

**Ajuste fino do Qwen3.5-9B com flash-linear-attention (guarda de tempo)**

_Gerado automaticamente a partir dos arquivos de resultado; as regras são as do plano pré-registrado. A interpretação (hipóteses, ressalvas) é feita depois pelo assistente e registrada no plano._

## Qwen3.5-9B com fla

**Inviável:** o treino não atingiu o passo 5 no tempo da guarda (ou estourou a memória) mesmo com o `flash-linear-attention`. Encerrado sem resultado, como previsto no plano.

## Execução e proteções contra queda
- Início: 2026-11-07 03:37:27 · fim: 2026-11-07 03:43:52 · tentativas por queda: 0 (máx. 6)
- Plano pré-registrado: `docs/PLANO-fechamento-experimental-2026-11-04.md` · log: `~/Projetos/TRM-Experimentos/fila/logs/qwen35-fla.log`
- Proteções: estado em `fila.json` (gravação atômica); tarefa retomável por etapa/*checkpoint*; serviço `tcc-fila` sobe sozinho após reinício; sem `qwen38-down` automático; *heartbeat* de 5 min.
- Eventos:
- 2026-11-07 03:37:27: iniciada (pid 3422502)
