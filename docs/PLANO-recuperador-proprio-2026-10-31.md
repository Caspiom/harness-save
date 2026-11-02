# Plano pré-registrado: recuperador próprio com dados sintéticos de cobertura total (31/10/2026)

**Status:** registrado ANTES de qualquer execução deste plano; o hash do commit é a prova de que as regras precedem os resultados.
Desvios entram na seção "Registro de desvios", em commits novos.

## 1. Pergunta e hipótese

O recuperador treinado do plano anterior (`PLANO-recuperador-treinado-2026-10-31.md`, bge-small, ≈4 mil pares) não superou o BM25. O diagnóstico registrado ali: o R2 teve **0 das 23 APIs da avaliação** como positivos
de treino (e o R2p, 9), logo precisava generalizar para documentos nunca vistos. O índice tem ≈3,5 mil documentos por versão e os pares reais/do corpus cobrem poucas centenas de APIs.
**Hipótese:** o gargalo é a *cobertura* do treino, não a capacidade do modelo. **Pergunta:** um recuperador treinado com pares sintéticos que cobrem **todas** as APIs do índice da versão-alvo supera o BM25 e se aproxima da documentação exata a jusante?

Extensão exploratória posterior à decisão (a decisão "E perde para B2" não é reaberta). Mesmo protocolo: dev na 1.10.0 (43 tarefas), avaliação nas 31 tarefas (2.0.0), verificador de correspondência estrutural, execução determinística, uma execução por candidato.

## 2. Dados sintéticos (S3)

- **Geração:** para cada documento do índice da versão-alvo (1.10.0 para o dev; 2.0.0 para a avaliação), o Qwen2.5-Coder-7B-Instruct (sem adaptador, via `modellease`) escreve **2 trechos curtos de código** que usam a API (T = 0,7, top-p 0,95, semente 0), a partir **só do texto da documentação** (nome, assinatura, descrição). **Nenhuma tarefa de dev ou de avaliação, nem seu contexto, entra no prompt.**
- **Rótulo verificado:** o trecho só vale se a AST contém a chamada e ela resolve (pelo mapa de imports, como em `save/corpus/construir.py`) para a chave do documento. O ponto da chamada define a consulta: esquerda = texto antes da chamada (até 800 caracteres), direita = depois (até 400), como nas tarefas. Rótulo errado é descartado, nunca corrigido.
- **Decontaminação:** trechos com sequência de 30 *tokens* idêntica a qualquer tarefa do dev ou da avaliação são descartados (mesma regra dos corpora).
- **Declaração de premissa:** a geração usa a documentação das APIs da versão-alvo, inclusive as APIs que as tarefas usam. Isso é legítimo porque o índice de documentação existe em implantação (é o que se recupera); não usa nenhuma tarefa, nem a resposta. O texto do TCC declara a premissa.
- **Cobertura reportada antes de treinar:** nº de pares, nº de documentos cobertos (esperado: ≥ 90% do índice) e quantas das 32 (dev) e 23 (avaliação) APIs-alvo têm ao menos 1 par.
- **Pares de treino finais:** S3 + os pares reais e do corpus fixado do plano anterior (para o dev: sem a 1.10.0 real; para a avaliação: sem a 2.0.0 real).

## 3. Candidatos (todos pré-registrados)

| Id | Descrição |
|---|---|
| P0 | **BM25** consulta (b), k = 3: referência (dev 0,233; 31 tarefas 0,258). |
| P1 | **bge-small** (33 M, MIT) treinado completo em S3 + pares reais/corpus. |
| P2 | **Qwen3-Embedding-0.6B** (Apache-2.0, `Qwen3ForCausalLM` padrão, sem `trust_remote_code`) **sem treino** (diagnóstico). |
| P3 | **Qwen3-Embedding-0.6B + LoRA** (r = 16, alpha 32, todas as projeções) treinado em S3 + pares reais/corpus; pooling do último *token* como no modelo original. |
| P4 | **RRF (k = 60)** entre P0 e o melhor entre P1 e P3 **por *recall*@3 no dev**. |

Só se usam modelos de arquitetura padrão, **sem `trust_remote_code`**. Perda: InfoNCE com negativos intra-lote e **um negativo difícil por exemplo** (melhor documento do BM25 ≠ positivo), temperatura 0,05, AdamW, lr 2e-5 (P1) e 1e-4 (LoRA, P3), lote 32 (P1) e 16 com acumulação 2 (P3), 3 épocas, semente 0, bf16, *checkpoint* e `os.sync`.
Dev: treina sem a 1.10.0; avaliação: treina sem a 2.0.0 real (S3 da 2.0.0 entra: é documentação).

## 4. Medidas e regras (fixadas antes)

- **Recuperação:** *recall*@3, @5 e MRR da API-alvo no dev (43) e nas 31 tarefas, para P0 a P4.
- **"Recuperador próprio melhor":** *recall*@3 nas 31 ≥ P0 + 0,15 **e** ≥ 0,45 absoluto **e** no dev ≥ P0 + 0,05 (a reprodução no dev é exigida: no plano anterior o ganho nas 31 não se reproduziu).
- **Jusante (inferência apenas):** só para o recuperador com maior *recall*@3 no dev entre P1, P3 e P4, com os 4 adaptadores finais existentes (1,5B, 7B Instruct, 7B base, 14B), mesmo *prompt* da Parte C (3 documentos de 350 caracteres). Referências: exata (19, 19, 22, 22), BM25 (b).
  "**Recupera**": soma sobre os 4 adaptadores ≥ BM25 + 8 **e** mais ganhas que perdidas; "**próximo do teto**": soma ≥ 82 − 8 (exata = 82).
- Qualquer resultado, inclusive nulo, é reportado. Não se executam variantes adicionais depois de ver as 31 tarefas.

## 5. Orçamento e ordem

Geração: ≈ 7,1 mil documentos × 2 trechos com o 7B em lote ≈ algumas horas (estimativa; mede-se em amostra de 100 documentos antes, e o ritmo é registrado). Treino: P1 minutos; P3 ≈ 30 a 60 min por versão. Jusante: 16 execuções.
Sequencial, um trabalho de GPU por vez, via `modellease`; `nvidia-smi`, `free` e `docker ps` antes (se o servidor do Qwen3.8 estiver residente, **pedir autorização para `qwen38-down`**; sem repetição automática após falha de recurso);
retomável (arquivo por documento), *heartbeat* de 5 min no Telegram.

## 6. Ameaças à validade (declaradas)

- **Sintético ≠ real:** trechos escritos por um 7B a partir da documentação têm distribuição diferente do código real das tarefas; a reprodução no dev é a salvaguarda.
- **Premissa de índice:** a geração enxerga as APIs-alvo (documentação, não tarefas); declarada.
- **Uma semente, uma execução por candidato; 31 tarefas;** um domínio.
- **Teto:** mesmo com *recall* alto, a exata continua o melhor caso; o recuperador só recupera o que o *recall* permite.

## 7. Entregas

Resultados em `resultados/recuperador_proprio_2026-10/`; telemetria a jusante em `resultados/melhoria_2026-10/`; texto no Cap. 6a; `decisionlog`.

## 8. Registro de desvios

(vazio)
- **01/11/2026, resultado da geração (passada 1; `sintetico_<versão>.jsonl`, `rejeicoes_*.json`):** 2.308 trechos aceitos na 1.10.0 e 2.943 na 2.0.0 (0,82 a 0,9 s por trecho; 59% aceitos). **Cobertura:** 1.229 de 2.987 documentos (41%) na 1.10.0 e 1.586 de 3.557 (45%) na 2.0.0, abaixo dos ≥ 90% esperados; APIs-alvo cobertas: **30 de 32** (dev) e **20 de 23** (avaliação), contra 0 e 0 do recuperador anterior.
  **Causa da cobertura baixa:** os documentos descobertos são em boa parte métodos e atributos de instância (536 de `torch.Tensor`, 472 de `torch.distributions`, Storage etc.), que não resolvem por caminho de módulo no verificador; os trechos corretos eram rejeitados. Não é falha de qualidade do gerador.
  **Passada 2 (por sugestão do usuário, meta ≈ 95%; antes de ver qualquer métrica de recuperação):** só para documentos sem trecho aceito, até 3 tentativas cada; métodos/atributos (chave `Classe.método` ou `torch.Tensor.*`) usam prompt próprio e rótulo por **nome do método/atributo na AST + classe presente no trecho** (para `Tensor`, só o nome), rótulo mais frouxo que o da passada 1 (declarado: o mesmo nome pode existir em outra classe). Decontaminação idêntica. Amostra de 120: 78% aceitos.
  **Não reprodutibilidade da semente:** a semente de cada lote usa `hash((versão, índice))`, que varia entre execuções do Python; a geração não é bit a bit reproduzível (os arquivos gerados são a fonte da verdade e estão versionados).
- **01/11/2026, resultado da geração com a passada 2 (`sintetico_p2_<versão>.jsonl`):** pares sintéticos aceitos **6.965** (1.10.0) e **8.061** (2.0.0); documentos cobertos **2.846 de 2.987 (95,3%)** e **3.379 de 3.557 (95,0%)**; APIs-alvo cobertas **31 de 32** (dev) e **23 de 23** (avaliação). Meta de ≈95% atingida.
  **Desvios de implementação (antes de qualquer métrica de recuperação):** (1) lote do P3 = 16 sem acumulação (o plano dizia 16 com acumulação 2); (2) P1 e P3 usam, por conjunto, apenas o S3 da versão do conjunto (S3 da 1.10.0 no dev, da 2.0.0 na avaliação) mais os pares reais e o corpus fixado do plano anterior; (3) P2 usa a instrução oficial do Qwen3-Embedding como prefixo da consulta.
- **01/11/2026, passada 3 e reinício da execução (antes de qualquer métrica de P3 ou de teste final):** os 5% de documentos descobertos eram principalmente efeito do verificador (caminho canônico da chave x caminho público no código; constantes de módulo que não são chamadas). A passada 3 usa casamento tolerante (mesmo nome final e mesmo pacote-raiz, também atributo sem chamada) e até 3 tentativas. Resultado: **7.182 pares / 2.931 de 2.987 documentos (98,1%)** na 1.10.0 e **8.378 / 3.501 de 3.557 (98,4%)** na 2.0.0. O restante são sobretudo chaves malformadas (caminho duplicado) e constantes sem uso exemplificável.
  **Erro de execução e rodada descartada:** o executor lia apenas as passadas 1 e 2, de modo que a primeira rodada de treino (log `recuperador_proprio_rodada1_sem_p3.log`) **não usou a passada 3** (8.683 pares no dev). Antes de eu parar essa rodada, o P1 já tinha produzido **uma** métrica, *recall*@3 no dev = **0,116** (95% de cobertura); P3 e o teste final não tinham resultado. A inclusão da passada 3 já estava decidida antes dessa métrica, e a omissão foi um erro de código; o número fica registrado aqui por transparência, e a rodada válida é a reiniciada com as três passadas. Também foi acrescentado o registro de progresso por passo no treino (para o *heartbeat* com porcentagem).
- **01/11/2026, resultado da rodada válida (três passadas, `resultados/recuperador_proprio_2026-10/metricas.json`, log `recuperador_proprio.log`):** pares de treino 8.900 (dev) e 10.263 (avaliação); APIs-alvo cobertas 31/32 e 23/23.
  ***Recall*@3 (dev; 31 tarefas):** P0 BM25 0,233; 0,258 · P1 bge-small treinado 0,070; 0,323 · P2 Qwen3-Embedding sem treino 0,116; 0,194 · **P3 Qwen3-Embedding + LoRA 0,488; 0,548** · P4 RRF(P0, P3) 0,326; 0,516. *Recall*@5 (31): 0,355; 0,387; 0,258; 0,613; 0,548. MRR (31): 0,277; 0,284; 0,203; 0,485; 0,485.
  **Leitura pela regra de recuperação ("melhor"):** **P3 satisfaz** (31 tarefas: +0,290 sobre P0 e ≥ 0,45; dev: +0,255, reproduzido). P1 não. O recuperador escolhido pelo dev é o P3 (maior *recall*@3 no dev entre P1, P3 e P4).
  **Jusante (P3, `final-recproprio-P3-<adaptador>`, 4 execuções):** 1,5B **12**, 7B Instruct **17**, 7B base **19**, 14B **19** (soma **67**). Referências: BM25 (b) 13, 15, 17, 18 (soma 63); exata 19, 19, 22, 22 (soma 82). P3 contra BM25: ganhas/perdidas 2/3, 3/1, 3/1, 2/1 (total 10/6; nenhum teste dos sinais por adaptador significativo, p ≥ 0,62).
  **Leitura pela regra a jusante:** "recupera" exigia soma ≥ BM25 + 8 = 71 e mais ganhas que perdidas: **não** (67; ganhas 10 > perdidas 6, mas +4 < +8). "Próximo do teto" (≥ 74): **não**. Fica 15 abaixo da documentação exata.
  **Conclusão:** o recuperador próprio **dobra o *recall* (0,258 → 0,548 nas 31)**, mas recupera apenas ≈ 4 das 19 tarefas perdidas pela troca da documentação exata pela recuperada (63 → 67 de 82). O elo da recuperação melhorou muito; o desempenho a jusante ainda depende de acertar o documento certo no topo 3 (a metade das tarefas continua sem a API-alvo entre os documentos) e de os outros dois documentos não atrapalharem. Ressalvas: premissa de índice declarada (a geração sintética viu a documentação das APIs-alvo), uma semente, 31 tarefas, geração sintética não reprodutível bit a bit, primeira rodada descartada por erro de código (item acima).
