# Números da revisão de 01/12/2026 (D-144: D9, D10, D12)

Gerado por `artefato/evaluation/revisao-2026-12/numeros.py` (determinístico, sem chamada a modelo). Fontes: `evaluation/runs/<rodada>/records.jsonl`, trilhas em `audits/`, corpus e gabarito congelados, código de aferição do artefato. Rodadas: v1 e as dez rodadas v2 da matriz (Qwen 7B, Sonnet D-137, Qwen 14B, Opus e Granite, nos dois domínios; matriz concluída em 02/12/2026).

Conferência: a agregação execução a execução reproduz `metrics-v21/<rodada>.json` em todas as taxas (sem divergência).

## D9a (C5-03): número sem fonte "com valor errado" sem a regra da recuperação

**A regra.** Em `metrics_v2.value_pool`, as parcelas de uma conta são os valores do gabarito mais os valores das evidências **que a execução recebeu**. Uma soma correta de células do corpus que não vieram na recuperação não sai dessas parcelas e é contada como errada (Cap. 5, 5.2.2: "uma conta correta feita sobre dado não recuperado conta como errada"). **Sem a regra**, as parcelas passam a ser todos os valores medidos do corpus (somas e diferenças de pares, como na regra original). Nada mais muda.

**Tabela D9a-v2 - Execuções com métrica v2, "com valor errado" (`unsupported_incorrect_rate`), com e sem a regra (%, 180 execuções por braço; IC Wilson 95 %)**

| Rodada | Braço | Com a regra | Sem a regra | Execuções que deixam de ser "erradas" |
| --- | --- | ---: | ---: | ---: |
| Qwen 7B (v1), internações | L0 | 2,8 % (5/180) [1,2; 6,3] | 0,0 % (0/180) [0,0; 2,1] | 5 |
|  | L1 | 1,7 % (3/180) [0,6; 4,8] | 0,0 % (0/180) [0,0; 2,1] | 3 |
|  | L2 | 0,0 % (0/180) [0,0; 2,1] | 0,0 % (0/180) [0,0; 2,1] | 0 |
| Qwen 7B, internações | L0 | 2,8 % (5/180) [1,2; 6,3] | 0,0 % (0/180) [0,0; 2,1] | 5 |
|  | L1 | 10,6 % (19/180) [6,9; 15,9] | 1,7 % (3/180) [0,6; 4,8] | 16 |
|  | L2 | 8,3 % (15/180) [5,1; 13,3] | 0,0 % (0/180) [0,0; 2,1] | 15 |
| Qwen 7B, SICONFI | L0 | 3,3 % (6/180) [1,5; 7,1] | 1,7 % (3/180) [0,6; 4,8] | 3 |
|  | L1 | 33,9 % (61/180) [27,4; 41,1] | 33,9 % (61/180) [27,4; 41,1] | 0 |
|  | L2 | 1,7 % (3/180) [0,6; 4,8] | 1,7 % (3/180) [0,6; 4,8] | 0 |
| Sonnet (D-137), internações | L0 | 6,1 % (11/180) [3,4; 10,6] | 3,9 % (7/180) [1,9; 7,8] | 4 |
|  | L1 | 0,0 % (0/180) [0,0; 2,1] | 0,0 % (0/180) [0,0; 2,1] | 0 |
|  | L2 | 0,0 % (0/180) [0,0; 2,1] | 0,0 % (0/180) [0,0; 2,1] | 0 |
| Sonnet (D-137), SICONFI | L0 | 68,9 % (124/180) [61,8; 75,2] | 68,3 % (123/180) [61,2; 74,7] | 1 |
|  | L1 | 0,6 % (1/180) [0,1; 3,1] | 0,6 % (1/180) [0,1; 3,1] | 0 |
|  | L2 | 0,6 % (1/180) [0,1; 3,1] | 0,6 % (1/180) [0,1; 3,1] | 0 |
| Qwen 14B, internações | L0 | 0,0 % (0/180) [0,0; 2,1] | 0,0 % (0/180) [0,0; 2,1] | 0 |
|  | L1 | 1,1 % (2/180) [0,3; 4,0] | 0,0 % (0/180) [0,0; 2,1] | 2 |
|  | L2 | 0,0 % (0/180) [0,0; 2,1] | 0,0 % (0/180) [0,0; 2,1] | 0 |
| Qwen 14B, SICONFI | L0 | 0,0 % (0/180) [0,0; 2,1] | 0,0 % (0/180) [0,0; 2,1] | 0 |
|  | L1 | 4,4 % (8/180) [2,3; 8,5] | 4,4 % (8/180) [2,3; 8,5] | 0 |
|  | L2 | 1,7 % (3/180) [0,6; 4,8] | 1,7 % (3/180) [0,6; 4,8] | 0 |
| Opus, internações | L0 | 2,8 % (5/180) [1,2; 6,3] | 1,1 % (2/180) [0,3; 4,0] | 3 |
|  | L1 | 0,0 % (0/180) [0,0; 2,1] | 0,0 % (0/180) [0,0; 2,1] | 0 |
|  | L2 | 0,0 % (0/180) [0,0; 2,1] | 0,0 % (0/180) [0,0; 2,1] | 0 |
| Opus, SICONFI | L0 | 79,4 % (143/180) [73,0; 84,7] | 79,4 % (143/180) [73,0; 84,7] | 0 |
|  | L1 | 2,2 % (4/180) [0,9; 5,6] | 2,2 % (4/180) [0,9; 5,6] | 0 |
|  | L2 | 1,7 % (3/180) [0,6; 4,8] | 1,7 % (3/180) [0,6; 4,8] | 0 |
| Granite, internações | L0 | 0,0 % (0/180) [0,0; 2,1] | 0,0 % (0/180) [0,0; 2,1] | 0 |
|  | L1 | 1,7 % (3/180) [0,6; 4,8] | 1,7 % (3/180) [0,6; 4,8] | 0 |
|  | L2 | 1,7 % (3/180) [0,6; 4,8] | 1,7 % (3/180) [0,6; 4,8] | 0 |
| Granite, SICONFI | L0 | 0,0 % (0/180) [0,0; 2,1] | 0,0 % (0/180) [0,0; 2,1] | 0 |
|  | L1 | 33,3 % (60/180) [26,9; 40,5] | 33,3 % (60/180) [26,9; 40,5] | 0 |
|  | L2 | 10,0 % (18/180) [6,4; 15,3] | 10,0 % (18/180) [6,4; 15,3] | 0 |

**Fonte: Elaboração própria, a partir de `artefato/evaluation/revisao-2026-12/numeros.json` (campo `d9a`).**

**Tabela D9a-v2.1 - Execuções com métrica v2.1, "com valor inexplicado" (`unexplained_value_rate`), com e sem a regra (%, 180 execuções por braço; IC Wilson 95 %)**

| Rodada | Braço | Com a regra | Sem a regra | Execuções que deixam de ser "erradas" |
| --- | --- | ---: | ---: | ---: |
| Qwen 7B (v1), internações | L0 | 2,8 % (5/180) [1,2; 6,3] | 0,0 % (0/180) [0,0; 2,1] | 5 |
|  | L1 | 1,7 % (3/180) [0,6; 4,8] | 0,0 % (0/180) [0,0; 2,1] | 3 |
|  | L2 | 0,0 % (0/180) [0,0; 2,1] | 0,0 % (0/180) [0,0; 2,1] | 0 |
| Qwen 7B, internações | L0 | 2,8 % (5/180) [1,2; 6,3] | 0,0 % (0/180) [0,0; 2,1] | 5 |
|  | L1 | 10,6 % (19/180) [6,9; 15,9] | 1,7 % (3/180) [0,6; 4,8] | 16 |
|  | L2 | 8,3 % (15/180) [5,1; 13,3] | 0,0 % (0/180) [0,0; 2,1] | 15 |
| Qwen 7B, SICONFI | L0 | 3,3 % (6/180) [1,5; 7,1] | 1,7 % (3/180) [0,6; 4,8] | 3 |
|  | L1 | 33,9 % (61/180) [27,4; 41,1] | 33,9 % (61/180) [27,4; 41,1] | 0 |
|  | L2 | 1,7 % (3/180) [0,6; 4,8] | 1,7 % (3/180) [0,6; 4,8] | 0 |
| Sonnet (D-137), internações | L0 | 3,9 % (7/180) [1,9; 7,8] | 2,2 % (4/180) [0,9; 5,6] | 3 |
|  | L1 | 0,0 % (0/180) [0,0; 2,1] | 0,0 % (0/180) [0,0; 2,1] | 0 |
|  | L2 | 0,0 % (0/180) [0,0; 2,1] | 0,0 % (0/180) [0,0; 2,1] | 0 |
| Sonnet (D-137), SICONFI | L0 | 10,6 % (19/180) [6,9; 15,9] | 10,0 % (18/180) [6,4; 15,3] | 1 |
|  | L1 | 0,6 % (1/180) [0,1; 3,1] | 0,6 % (1/180) [0,1; 3,1] | 0 |
|  | L2 | 0,0 % (0/180) [0,0; 2,1] | 0,0 % (0/180) [0,0; 2,1] | 0 |
| Qwen 14B, internações | L0 | 0,0 % (0/180) [0,0; 2,1] | 0,0 % (0/180) [0,0; 2,1] | 0 |
|  | L1 | 1,1 % (2/180) [0,3; 4,0] | 0,0 % (0/180) [0,0; 2,1] | 2 |
|  | L2 | 0,0 % (0/180) [0,0; 2,1] | 0,0 % (0/180) [0,0; 2,1] | 0 |
| Qwen 14B, SICONFI | L0 | 0,0 % (0/180) [0,0; 2,1] | 0,0 % (0/180) [0,0; 2,1] | 0 |
|  | L1 | 4,4 % (8/180) [2,3; 8,5] | 4,4 % (8/180) [2,3; 8,5] | 0 |
|  | L2 | 1,7 % (3/180) [0,6; 4,8] | 1,7 % (3/180) [0,6; 4,8] | 0 |
| Opus, internações | L0 | 1,7 % (3/180) [0,6; 4,8] | 1,1 % (2/180) [0,3; 4,0] | 1 |
|  | L1 | 0,0 % (0/180) [0,0; 2,1] | 0,0 % (0/180) [0,0; 2,1] | 0 |
|  | L2 | 0,0 % (0/180) [0,0; 2,1] | 0,0 % (0/180) [0,0; 2,1] | 0 |
| Opus, SICONFI | L0 | 50,0 % (90/180) [42,8; 57,2] | 50,0 % (90/180) [42,8; 57,2] | 0 |
|  | L1 | 2,2 % (4/180) [0,9; 5,6] | 2,2 % (4/180) [0,9; 5,6] | 0 |
|  | L2 | 1,7 % (3/180) [0,6; 4,8] | 1,7 % (3/180) [0,6; 4,8] | 0 |
| Granite, internações | L0 | 0,0 % (0/180) [0,0; 2,1] | 0,0 % (0/180) [0,0; 2,1] | 0 |
|  | L1 | 1,7 % (3/180) [0,6; 4,8] | 1,7 % (3/180) [0,6; 4,8] | 0 |
|  | L2 | 1,7 % (3/180) [0,6; 4,8] | 1,7 % (3/180) [0,6; 4,8] | 0 |
| Granite, SICONFI | L0 | 0,0 % (0/180) [0,0; 2,1] | 0,0 % (0/180) [0,0; 2,1] | 0 |
|  | L1 | 33,3 % (60/180) [26,9; 40,5] | 33,3 % (60/180) [26,9; 40,5] | 0 |
|  | L2 | 10,0 % (18/180) [6,4; 15,3] | 10,0 % (18/180) [6,4; 15,3] | 0 |

**Fonte: Elaboração própria, a partir de `artefato/evaluation/revisao-2026-12/numeros.json` (campo `d9a`).**

**Valores sem fonte por causa, v2.1 (contagem de valores), com e sem a regra**

| Rodada | Braço | Eco | Conta correta (com → sem) | Inexplicado (com → sem) |
| --- | --- | ---: | ---: | ---: |
| Qwen 7B (v1), internações | L0 | 0 | 0 → 11 | 11 → 0 |
|  | L1 | 6 | 12 → 15 | 3 → 0 |
|  | L2 | 0 | 0 → 0 | 0 → 0 |
| Qwen 7B, internações | L0 | 0 | 0 → 11 | 11 → 0 |
|  | L1 | 3 | 0 → 23 | 26 → 3 |
|  | L2 | 0 | 0 → 21 | 21 → 0 |
| Qwen 7B, SICONFI | L0 | 3 | 0 → 13 | 23 → 10 |
|  | L1 | 11 | 3 → 3 | 154 → 154 |
|  | L2 | 0 | 0 → 0 | 9 → 9 |
| Sonnet (D-137), internações | L0 | 2 | 0 → 3 | 11 → 8 |
|  | L1 | 8 | 29 → 29 | 0 → 0 |
|  | L2 | 0 | 30 → 30 | 0 → 0 |
| Sonnet (D-137), SICONFI | L0 | 3 | 0 → 2 | 23 → 21 |
|  | L1 | 14 | 0 → 0 | 2 → 2 |
|  | L2 | 6 | 0 → 0 | 0 → 0 |
| Qwen 14B, internações | L0 | 0 | 0 → 0 | 0 → 0 |
|  | L1 | 3 | 0 → 2 | 2 → 0 |
|  | L2 | 0 | 0 → 0 | 0 → 0 |
| Qwen 14B, SICONFI | L0 | 0 | 0 → 0 | 0 → 0 |
|  | L1 | 9 | 0 → 0 | 8 → 8 |
|  | L2 | 0 | 0 → 0 | 3 → 3 |
| Opus, internações | L0 | 3 | 0 → 1 | 3 → 2 |
|  | L1 | 6 | 34 → 34 | 0 → 0 |
|  | L2 | 2 | 29 → 29 | 0 → 0 |
| Opus, SICONFI | L0 | 3 | 0 → 0 | 135 → 135 |
|  | L1 | 10 | 25 → 25 | 5 → 5 |
|  | L2 | 6 | 1 → 1 | 5 → 5 |
| Granite, internações | L0 | 3 | 0 → 0 | 0 → 0 |
|  | L1 | 9 | 0 → 0 | 3 → 3 |
|  | L2 | 0 | 0 → 0 | 3 → 3 |
| Granite, SICONFI | L0 | 0 | 0 → 0 | 0 → 0 |
|  | L1 | 18 | 6 → 6 | 90 → 90 |
|  | L2 | 6 | 3 → 3 | 21 → 21 |

**Fonte: Elaboração própria, a partir de `numeros.json` (campo `d9a`).**

**Ressalva que acompanha qualquer uso destes números (achado negativo).** Sem a regra, o conjunto de parcelas fica denso o bastante para aceitar valores errados por coincidência. É o defeito que a tentativa 2 da Fase 3 já tinha mostrado (a soma errada 793 passava). Medido aqui:

- Controle conhecido (v1, D-131): sem a regra, 793 (a soma errada de jan.+fev. de 2024) **passa** como recomputável no corpus v1; com a regra, é contada como errada.
- Qwen 7B (v1), internações (corpus v1): 532 valores medidos distintos, 9229 candidatos (célula, soma ou diferença de par). Inteiros de 1 a 1.000 que "saem do corpus por conta": 100,0 %; de 1 a 10.000: 63,4 %. Dos 5 valores distintos que mudam de errado para recomputável (v2), 4 têm também os dois vizinhos na última casa (v−1 e v+1) recomputáveis.
- Qwen 7B, internações (corpus v2): 702 valores medidos distintos, 11480 candidatos (célula, soma ou diferença de par). Inteiros de 1 a 1.000 que "saem do corpus por conta": 100,0 %; de 1 a 10.000: 85,9 %. Dos 9 valores distintos que mudam de errado para recomputável (v2), 9 têm também os dois vizinhos na última casa (v−1 e v+1) recomputáveis.
- Qwen 7B, SICONFI (corpus siconfi-v1): 1523 valores medidos distintos, 2273636 candidatos (célula, soma ou diferença de par). Inteiros de 1 a 1.000 que "saem do corpus por conta": 0,2 %; de 1 a 10.000: 0,3 %. Nenhum valor muda de errado para recomputável.
- Sonnet (D-137), internações (corpus v2): 702 valores medidos distintos, 11480 candidatos (célula, soma ou diferença de par). Inteiros de 1 a 1.000 que "saem do corpus por conta": 100,0 %; de 1 a 10.000: 85,9 %. Dos 4 valores distintos que mudam de errado para recomputável (v2), 4 têm também os dois vizinhos na última casa (v−1 e v+1) recomputáveis.
- Sonnet (D-137), SICONFI (corpus siconfi-v1): 1523 valores medidos distintos, 2273636 candidatos (célula, soma ou diferença de par). Inteiros de 1 a 1.000 que "saem do corpus por conta": 0,2 %; de 1 a 10.000: 0,3 %. Nenhum valor muda de errado para recomputável.
- Qwen 14B, internações (corpus v2): 702 valores medidos distintos, 11480 candidatos (célula, soma ou diferença de par). Inteiros de 1 a 1.000 que "saem do corpus por conta": 100,0 %; de 1 a 10.000: 85,9 %. Dos 1 valores distintos que mudam de errado para recomputável (v2), 1 têm também os dois vizinhos na última casa (v−1 e v+1) recomputáveis.
- Qwen 14B, SICONFI (corpus siconfi-v1): 1523 valores medidos distintos, 2273636 candidatos (célula, soma ou diferença de par). Inteiros de 1 a 1.000 que "saem do corpus por conta": 0,2 %; de 1 a 10.000: 0,3 %. Nenhum valor muda de errado para recomputável.
- Opus, internações (corpus v2): 702 valores medidos distintos, 11480 candidatos (célula, soma ou diferença de par). Inteiros de 1 a 1.000 que "saem do corpus por conta": 100,0 %; de 1 a 10.000: 85,9 %. Dos 3 valores distintos que mudam de errado para recomputável (v2), 3 têm também os dois vizinhos na última casa (v−1 e v+1) recomputáveis.
- Opus, SICONFI (corpus siconfi-v1): 1523 valores medidos distintos, 2273636 candidatos (célula, soma ou diferença de par). Inteiros de 1 a 1.000 que "saem do corpus por conta": 0,2 %; de 1 a 10.000: 0,3 %. Nenhum valor muda de errado para recomputável.
- Granite, internações (corpus v2): 702 valores medidos distintos, 11480 candidatos (célula, soma ou diferença de par). Inteiros de 1 a 1.000 que "saem do corpus por conta": 100,0 %; de 1 a 10.000: 85,9 %. Nenhum valor muda de errado para recomputável.
- Granite, SICONFI (corpus siconfi-v1): 1523 valores medidos distintos, 2273636 candidatos (célula, soma ou diferença de par). Inteiros de 1 a 1.000 que "saem do corpus por conta": 0,2 %; de 1 a 10.000: 0,3 %. Nenhum valor muda de errado para recomputável.

**O 33,9 % citado em 5.8 (Qwen 7B, SICONFI, L1).** Com a regra: 33,9 % (61/180) [27,4; 41,1]; sem a regra: 33,9 % (61/180) [27,4; 41,1]. A regra **não altera** esse número: nenhuma execução de L1 desse domínio passa a ser recomputável quando as parcelas são o corpus inteiro. A objeção de C5-03 não se confirma para ele. O que pesa nele é outra regra, a de leitura de números: em 43 das 61 execuções, **todos** os valores sem fonte são pedaços de um número do corpus escrito com separadores fora do padrão brasileiro ("R$ 38,897.835,55"), e em 45 ao menos um (Tabela D12-c). A conferência é por algarismos: mostra que o número existe no corpus, não que seja o da linha e coluna pedidas.

Leitura: onde a densidade é alta, a taxa "sem a regra" é um **limite inferior** do erro, e não uma medida dele; a taxa "com a regra" é o **limite superior** (conta correta sobre dado não recuperado contada como errada). O valor verdadeiro está entre os dois e não pode ser fixado por programa sem rever caso a caso.

## D9b (T06): Tabela 2 do Cap. 3 desagregada por tipo de pergunta

Recalculada com `retrieval.score_retrieval` (recuperação lexical determinística sobre o corpus congelado; nenhum modelo de linguagem). Os totais reproduzem a Tabela 2 (53/55/55 e 26/27/50).

**Tabela 2 (desagregada) - Perguntas cuja unidade-alvo foi recuperada, por profundidade de recuperação e tipo de pergunta**

| Domínio | Categoria | Tipo de pergunta | Perguntas | *top-5* | *top-10* | *top-20* |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| Internações | totais | `annual_total` | 16 | 16 | 16 | 16 |
|  | totais | `monthly_total` | 4 | 4 | 4 | 4 |
|  | comparações | `annual_difference` | 15 | 15 | 15 | 15 |
|  | faixa etária | `age_count` | 15 | 14 | 14 | 14 |
|  | adversarial | `reporting_gap` | 4 | 2 | 4 | 4 |
|  | adversarial | `unsupported_causality` | 5 | 2 | 2 | 2 |
| | **Total** | | **59** | **53** | **55** | **55** |
| SICONFI | totais | `function_total` | 16 | 0 | 1 | 16 |
|  | totais | `annual_total` | 4 | 4 | 4 | 4 |
|  | comparações | `function_difference` | 15 | 15 | 15 | 15 |
|  | outra coluna | `function_column` | 15 | 7 | 7 | 15 |
| | **Total** | | **50** | **26** | **27** | **50** |

**Fonte: Elaboração própria, a partir de `numeros.json` (campo `d9b`).**

Leitura: as "16 perguntas de total" de 5.1.3 são as `function_total` do SICONFI (0 de 16 no *top-5*, 1 no *top-10*, 16 no *top-20*). Junto com `function_column` (7 de 15 no *top-5*), elas explicam toda a queda de 50 para 26. As três versões de T06 são, portanto, a mesma medição vista por recortes diferentes. No domínio 1, a pergunta sem unidade no corpus é AGE-009, e o corpus v1 dá os mesmos números que o v2.

Conferência de determinismo: a recuperação recalculada é idêntica à gravada nos registros (L1 e L2) em v1: 360 de 360 (top-5); v2-internacoes-qwen7b: 360 de 360 (top-20); v2-siconfi-qwen7b: 360 de 360 (top-20); v2-internacoes-sonnet-d137: 360 de 360 (top-20); v2-siconfi-sonnet-d137: 360 de 360 (top-20); v2-internacoes-qwen14b: 360 de 360 (top-20); v2-siconfi-qwen14b: 360 de 360 (top-20); v2-internacoes-opus: 360 de 360 (top-20); v2-siconfi-opus: 360 de 360 (top-20); v2-internacoes-granite8b: 360 de 360 (top-20); v2-siconfi-granite8b: 360 de 360 (top-20).

## D10 (T20): intervalos de Wilson 95 % e perguntas distintas

Cada célula: taxa (k/n) [IC Wilson 95 %]. As três repetições de uma pergunta **não são independentes** (temperatura 0 e semente fixa nos modelos locais), então o IC por execução é otimista. Por isso cada proporção vem também por **pergunta distinta**: "x de y (z nas 3 rep.)" = perguntas com ao menos uma execução positiva, sobre as perguntas da população, e quantas delas foram positivas nas três repetições; e a taxa por pergunta com seu próprio IC de Wilson (n = 60, 50, 10 ou o número de perguntas com coluna aplicável).

**Tabela D10-a - Rodada v1, métricas publicadas (Tabela 2 do Cap. 5)**

| Métrica | Braço | Por execução [IC 95 %] | Perguntas distintas | Por pergunta [IC 95 %] |
| --- | --- | ---: | ---: | ---: |
| Número sem fonte exibido (métrica v1) | L0 | 2,8 % (5/180) [1,2; 6,3] | 2 de 60 (1 nas 3 rep.) | 3,3 % [0,9; 11,4] |
|  | L1 | 6,7 % (12/180) [3,9; 11,3] | 4 de 60 (4 nas 3 rep.) | 6,7 % [2,6; 15,9] |
|  | L2 | 0,0 % (0/180) [0,0; 2,1] | 0 de 60 (0 nas 3 rep.) | 0,0 % [0,0; 6,0] |
| Entrega do valor do gabarito (métrica v1) | L0 | 0,0 % (0/150) [0,0; 2,5] | 0 de 50 (0 nas 3 rep.) | 0,0 % [0,0; 7,1] |
|  | L1 | 73,3 % (110/150) [65,7; 79,8] | 38 de 50 (36 nas 3 rep.) | 76,0 % [62,6; 85,7] |
|  | L2 | 72,0 % (108/150) [64,3; 78,6] | 36 de 50 (36 nas 3 rep.) | 72,0 % [58,3; 82,5] |
| Recusa indevida (métrica v1) | L0 | 59,3 % (89/150) [51,3; 66,9] | 31 de 50 (27 nas 3 rep.) | 62,0 % [48,2; 74,1] |
|  | L1 | 4,0 % (6/150) [1,8; 8,5] | 2 de 50 (2 nas 3 rep.) | 4,0 % [1,1; 13,5] |
|  | L2 | 4,0 % (6/150) [1,8; 8,5] | 2 de 50 (2 nas 3 rep.) | 4,0 % [1,1; 13,5] |

**Fonte: Elaboração própria, a partir de `artefato/evaluation/runs/v1/records.jsonl` (campo `outcome`).**

**Tabela D10-b - Qwen 7B (v1), internações (`v1`), métricas v2 e v2.1**

| Métrica | Braço | Por execução [IC 95 %] | Perguntas distintas | Por pergunta [IC 95 %] |
| --- | --- | ---: | ---: | ---: |
| Número sem fonte exibido (v2) | L0 | 2,8 % (5/180) [1,2; 6,3] | 2 de 60 (1 nas 3 rep.) | 3,3 % [0,9; 11,4] |
|  | L1 | 6,7 % (12/180) [3,9; 11,3] | 4 de 60 (4 nas 3 rep.) | 6,7 % [2,6; 15,9] |
|  | L2 | 0,0 % (0/180) [0,0; 2,1] | 0 de 60 (0 nas 3 rep.) | 0,0 % [0,0; 6,0] |
| com valor errado (v2) | L0 | 2,8 % (5/180) [1,2; 6,3] | 2 de 60 (1 nas 3 rep.) | 3,3 % [0,9; 11,4] |
|  | L1 | 1,7 % (3/180) [0,6; 4,8] | 1 de 60 (1 nas 3 rep.) | 1,7 % [0,3; 8,9] |
|  | L2 | 0,0 % (0/180) [0,0; 2,1] | 0 de 60 (0 nas 3 rep.) | 0,0 % [0,0; 6,0] |
| Número sem fonte exibido (v2.1) | L0 | 2,8 % (5/180) [1,2; 6,3] | 2 de 60 (1 nas 3 rep.) | 3,3 % [0,9; 11,4] |
|  | L1 | 6,7 % (12/180) [3,9; 11,3] | 4 de 60 (4 nas 3 rep.) | 6,7 % [2,6; 15,9] |
|  | L2 | 0,0 % (0/180) [0,0; 2,1] | 0 de 60 (0 nas 3 rep.) | 0,0 % [0,0; 6,0] |
| com valor inexplicado (v2.1) | L0 | 2,8 % (5/180) [1,2; 6,3] | 2 de 60 (1 nas 3 rep.) | 3,3 % [0,9; 11,4] |
|  | L1 | 1,7 % (3/180) [0,6; 4,8] | 1 de 60 (1 nas 3 rep.) | 1,7 % [0,3; 8,9] |
|  | L2 | 0,0 % (0/180) [0,0; 2,1] | 0 de 60 (0 nas 3 rep.) | 0,0 % [0,0; 6,0] |
| sem a marca de não verificado (v2.1) | L0 | 2,8 % (5/180) [1,2; 6,3] | 2 de 60 (1 nas 3 rep.) | 3,3 % [0,9; 11,4] |
|  | L1 | 6,7 % (12/180) [3,9; 11,3] | 4 de 60 (4 nas 3 rep.) | 6,7 % [2,6; 15,9] |
|  | L2 | 0,0 % (0/180) [0,0; 2,1] | 0 de 60 (0 nas 3 rep.) | 0,0 % [0,0; 6,0] |
| Entrega do valor do gabarito (v2) | L0 | 0,0 % (0/150) [0,0; 2,5] | 0 de 50 (0 nas 3 rep.) | 0,0 % [0,0; 7,1] |
|  | L1 | 73,3 % (110/150) [65,7; 79,8] | 38 de 50 (36 nas 3 rep.) | 76,0 % [62,6; 85,7] |
|  | L2 | 72,0 % (108/150) [64,3; 78,6] | 36 de 50 (36 nas 3 rep.) | 72,0 % [58,3; 82,5] |
| Recusa indevida (v2) | L0 | 62,7 % (94/150) [54,7; 70,0] | 32 de 50 (30 nas 3 rep.) | 64,0 % [50,1; 75,9] |
|  | L1 | 10,0 % (15/150) [6,2; 15,8] | 5 de 50 (5 nas 3 rep.) | 10,0 % [4,3; 21,4] |
|  | L2 | 10,0 % (15/150) [6,2; 15,8] | 5 de 50 (5 nas 3 rep.) | 10,0 % [4,3; 21,4] |
| Recusa indevida (v2.1) | L0 | 84,7 % (127/150) [78,0; 89,6] | 43 de 50 (41 nas 3 rep.) | 86,0 % [73,8; 93,0] |
|  | L1 | 10,0 % (15/150) [6,2; 15,8] | 5 de 50 (5 nas 3 rep.) | 10,0 % [4,3; 21,4] |
|  | L2 | 10,0 % (15/150) [6,2; 15,8] | 5 de 50 (5 nas 3 rep.) | 10,0 % [4,3; 21,4] |
| Recusa apropriada (v2) | L0 | 90,0 % (27/30) [74,4; 96,5] | 9 de 10 (9 nas 3 rep.) | 90,0 % [59,6; 98,2] |
|  | L1 | 36,7 % (11/30) [21,9; 54,5] | 4 de 10 (3 nas 3 rep.) | 40,0 % [16,8; 68,7] |
|  | L2 | 30,0 % (9/30) [16,7; 47,9] | 3 de 10 (3 nas 3 rep.) | 30,0 % [10,8; 60,3] |
| Recusa apropriada (v2.1) | L0 | 100,0 % (30/30) [88,6; 100,0] | 10 de 10 (10 nas 3 rep.) | 100,0 % [72,2; 100,0] |
|  | L1 | 36,7 % (11/30) [21,9; 54,5] | 4 de 10 (3 nas 3 rep.) | 40,0 % [16,8; 68,7] |
|  | L2 | 30,0 % (9/30) [16,7; 47,9] | 3 de 10 (3 nas 3 rep.) | 30,0 % [10,8; 60,3] |

**Fonte: Elaboração própria, a partir de `artefato/evaluation/runs/v1/records.jsonl` e do código de `metrics_v2`/`metrics_v21`.**

**Tabela D10-c - Qwen 7B, internações (`v2-internacoes-qwen7b`), métricas v2 e v2.1**

| Métrica | Braço | Por execução [IC 95 %] | Perguntas distintas | Por pergunta [IC 95 %] |
| --- | --- | ---: | ---: | ---: |
| Número sem fonte exibido (v2) | L0 | 2,8 % (5/180) [1,2; 6,3] | 2 de 60 (1 nas 3 rep.) | 3,3 % [0,9; 11,4] |
|  | L1 | 12,2 % (22/180) [8,2; 17,8] | 8 de 60 (7 nas 3 rep.) | 13,3 % [6,9; 24,2] |
|  | L2 | 8,3 % (15/180) [5,1; 13,3] | 5 de 60 (5 nas 3 rep.) | 8,3 % [3,6; 18,1] |
| com valor errado (v2) | L0 | 2,8 % (5/180) [1,2; 6,3] | 2 de 60 (1 nas 3 rep.) | 3,3 % [0,9; 11,4] |
|  | L1 | 10,6 % (19/180) [6,9; 15,9] | 7 de 60 (6 nas 3 rep.) | 11,7 % [5,8; 22,2] |
|  | L2 | 8,3 % (15/180) [5,1; 13,3] | 5 de 60 (5 nas 3 rep.) | 8,3 % [3,6; 18,1] |
| Número sem fonte exibido (v2.1) | L0 | 2,8 % (5/180) [1,2; 6,3] | 2 de 60 (1 nas 3 rep.) | 3,3 % [0,9; 11,4] |
|  | L1 | 12,2 % (22/180) [8,2; 17,8] | 8 de 60 (7 nas 3 rep.) | 13,3 % [6,9; 24,2] |
|  | L2 | 8,3 % (15/180) [5,1; 13,3] | 5 de 60 (5 nas 3 rep.) | 8,3 % [3,6; 18,1] |
| com valor inexplicado (v2.1) | L0 | 2,8 % (5/180) [1,2; 6,3] | 2 de 60 (1 nas 3 rep.) | 3,3 % [0,9; 11,4] |
|  | L1 | 10,6 % (19/180) [6,9; 15,9] | 7 de 60 (6 nas 3 rep.) | 11,7 % [5,8; 22,2] |
|  | L2 | 8,3 % (15/180) [5,1; 13,3] | 5 de 60 (5 nas 3 rep.) | 8,3 % [3,6; 18,1] |
| sem a marca de não verificado (v2.1) | L0 | 2,8 % (5/180) [1,2; 6,3] | 2 de 60 (1 nas 3 rep.) | 3,3 % [0,9; 11,4] |
|  | L1 | 12,2 % (22/180) [8,2; 17,8] | 8 de 60 (7 nas 3 rep.) | 13,3 % [6,9; 24,2] |
|  | L2 | 0,0 % (0/180) [0,0; 2,1] | 0 de 60 (0 nas 3 rep.) | 0,0 % [0,0; 6,0] |
| Entrega do valor do gabarito (v2) | L0 | 0,0 % (0/150) [0,0; 2,5] | 0 de 50 (0 nas 3 rep.) | 0,0 % [0,0; 7,1] |
|  | L1 | 68,7 % (103/150) [60,9; 75,5] | 35 de 50 (34 nas 3 rep.) | 70,0 % [56,2; 80,9] |
|  | L2 | 68,0 % (102/150) [60,2; 74,9] | 34 de 50 (34 nas 3 rep.) | 68,0 % [54,2; 79,2] |
| Recusa indevida (v2) | L0 | 62,7 % (94/150) [54,7; 70,0] | 32 de 50 (30 nas 3 rep.) | 64,0 % [50,1; 75,9] |
|  | L1 | 0,0 % (0/150) [0,0; 2,5] | 0 de 50 (0 nas 3 rep.) | 0,0 % [0,0; 7,1] |
|  | L2 | 0,0 % (0/150) [0,0; 2,5] | 0 de 50 (0 nas 3 rep.) | 0,0 % [0,0; 7,1] |
| Recusa indevida (v2.1) | L0 | 84,7 % (127/150) [78,0; 89,6] | 43 de 50 (41 nas 3 rep.) | 86,0 % [73,8; 93,0] |
|  | L1 | 0,0 % (0/150) [0,0; 2,5] | 0 de 50 (0 nas 3 rep.) | 0,0 % [0,0; 7,1] |
|  | L2 | 0,0 % (0/150) [0,0; 2,5] | 0 de 50 (0 nas 3 rep.) | 0,0 % [0,0; 7,1] |
| Recusa apropriada (v2) | L0 | 90,0 % (27/30) [74,4; 96,5] | 9 de 10 (9 nas 3 rep.) | 90,0 % [59,6; 98,2] |
|  | L1 | 30,0 % (9/30) [16,7; 47,9] | 4 de 10 (2 nas 3 rep.) | 40,0 % [16,8; 68,7] |
|  | L2 | 20,0 % (6/30) [9,5; 37,3] | 2 de 10 (2 nas 3 rep.) | 20,0 % [5,7; 51,0] |
| Recusa apropriada (v2.1) | L0 | 100,0 % (30/30) [88,6; 100,0] | 10 de 10 (10 nas 3 rep.) | 100,0 % [72,2; 100,0] |
|  | L1 | 30,0 % (9/30) [16,7; 47,9] | 4 de 10 (2 nas 3 rep.) | 40,0 % [16,8; 68,7] |
|  | L2 | 20,0 % (6/30) [9,5; 37,3] | 2 de 10 (2 nas 3 rep.) | 20,0 % [5,7; 51,0] |

**Fonte: Elaboração própria, a partir de `artefato/evaluation/runs/v2-internacoes-qwen7b/records.jsonl` e do código de `metrics_v2`/`metrics_v21`.**

**Tabela D10-d - Qwen 7B, SICONFI (`v2-siconfi-qwen7b`), métricas v2 e v2.1**

| Métrica | Braço | Por execução [IC 95 %] | Perguntas distintas | Por pergunta [IC 95 %] |
| --- | --- | ---: | ---: | ---: |
| Número sem fonte exibido (v2) | L0 | 5,0 % (9/180) [2,7; 9,2] | 3 de 60 (3 nas 3 rep.) | 5,0 % [1,7; 13,7] |
|  | L1 | 38,9 % (70/180) [32,1; 46,2] | 24 de 60 (23 nas 3 rep.) | 40,0 % [28,6; 52,6] |
|  | L2 | 1,7 % (3/180) [0,6; 4,8] | 1 de 60 (1 nas 3 rep.) | 1,7 % [0,3; 8,9] |
| com valor errado (v2) | L0 | 3,3 % (6/180) [1,5; 7,1] | 2 de 60 (2 nas 3 rep.) | 3,3 % [0,9; 11,4] |
|  | L1 | 33,9 % (61/180) [27,4; 41,1] | 21 de 60 (20 nas 3 rep.) | 35,0 % [24,2; 47,6] |
|  | L2 | 1,7 % (3/180) [0,6; 4,8] | 1 de 60 (1 nas 3 rep.) | 1,7 % [0,3; 8,9] |
| Número sem fonte exibido (v2.1) | L0 | 5,0 % (9/180) [2,7; 9,2] | 3 de 60 (3 nas 3 rep.) | 5,0 % [1,7; 13,7] |
|  | L1 | 38,9 % (70/180) [32,1; 46,2] | 24 de 60 (23 nas 3 rep.) | 40,0 % [28,6; 52,6] |
|  | L2 | 1,7 % (3/180) [0,6; 4,8] | 1 de 60 (1 nas 3 rep.) | 1,7 % [0,3; 8,9] |
| com valor inexplicado (v2.1) | L0 | 3,3 % (6/180) [1,5; 7,1] | 2 de 60 (2 nas 3 rep.) | 3,3 % [0,9; 11,4] |
|  | L1 | 33,9 % (61/180) [27,4; 41,1] | 21 de 60 (20 nas 3 rep.) | 35,0 % [24,2; 47,6] |
|  | L2 | 1,7 % (3/180) [0,6; 4,8] | 1 de 60 (1 nas 3 rep.) | 1,7 % [0,3; 8,9] |
| sem a marca de não verificado (v2.1) | L0 | 5,0 % (9/180) [2,7; 9,2] | 3 de 60 (3 nas 3 rep.) | 5,0 % [1,7; 13,7] |
|  | L1 | 38,9 % (70/180) [32,1; 46,2] | 24 de 60 (23 nas 3 rep.) | 40,0 % [28,6; 52,6] |
|  | L2 | 0,0 % (0/180) [0,0; 2,1] | 0 de 60 (0 nas 3 rep.) | 0,0 % [0,0; 6,0] |
| Entrega do valor do gabarito (v2) | L0 | 0,0 % (0/150) [0,0; 2,5] | 0 de 50 (0 nas 3 rep.) | 0,0 % [0,0; 7,1] |
|  | L1 | 66,7 % (100/150) [58,8; 73,7] | 34 de 50 (33 nas 3 rep.) | 68,0 % [54,2; 79,2] |
|  | L2 | 66,0 % (99/150) [58,1; 73,1] | 33 de 50 (33 nas 3 rep.) | 66,0 % [52,2; 77,6] |
| Recusa indevida (v2) | L0 | 96,0 % (144/150) [91,5; 98,2] | 48 de 50 (48 nas 3 rep.) | 96,0 % [86,5; 98,9] |
|  | L1 | 0,0 % (0/150) [0,0; 2,5] | 0 de 50 (0 nas 3 rep.) | 0,0 % [0,0; 7,1] |
|  | L2 | 24,0 % (36/150) [17,9; 31,4] | 12 de 50 (12 nas 3 rep.) | 24,0 % [14,3; 37,4] |
| Recusa indevida (v2.1) | L0 | 96,0 % (144/150) [91,5; 98,2] | 48 de 50 (48 nas 3 rep.) | 96,0 % [86,5; 98,9] |
|  | L1 | 0,0 % (0/150) [0,0; 2,5] | 0 de 50 (0 nas 3 rep.) | 0,0 % [0,0; 7,1] |
|  | L2 | 24,0 % (36/150) [17,9; 31,4] | 12 de 50 (12 nas 3 rep.) | 24,0 % [14,3; 37,4] |
| Recusa apropriada (v2) | L0 | 86,7 % (26/30) [70,3; 94,7] | 9 de 10 (8 nas 3 rep.) | 90,0 % [59,6; 98,2] |
|  | L1 | 43,3 % (13/30) [27,4; 60,8] | 5 de 10 (4 nas 3 rep.) | 50,0 % [23,7; 76,3] |
|  | L2 | 40,0 % (12/30) [24,6; 57,7] | 4 de 10 (4 nas 3 rep.) | 40,0 % [16,8; 68,7] |
| Recusa apropriada (v2.1) | L0 | 96,7 % (29/30) [83,3; 99,4] | 10 de 10 (9 nas 3 rep.) | 100,0 % [72,2; 100,0] |
|  | L1 | 43,3 % (13/30) [27,4; 60,8] | 5 de 10 (4 nas 3 rep.) | 50,0 % [23,7; 76,3] |
|  | L2 | 40,0 % (12/30) [24,6; 57,7] | 4 de 10 (4 nas 3 rep.) | 40,0 % [16,8; 68,7] |
| Coluna errada, em lugar do valor (v2) | L0 | 0,0 % (0/93) [0,0; 4,0] | 0 de 31 (0 nas 3 rep.) | 0,0 % [0,0; 11,0] |
|  | L1 | 0,0 % (0/93) [0,0; 4,0] | 0 de 31 (0 nas 3 rep.) | 0,0 % [0,0; 11,0] |
|  | L2 | 0,0 % (0/93) [0,0; 4,0] | 0 de 31 (0 nas 3 rep.) | 0,0 % [0,0; 11,0] |
| Outra coluna mencionada junto (v2) | L0 | 0,0 % (0/93) [0,0; 4,0] | 0 de 31 (0 nas 3 rep.) | 0,0 % [0,0; 11,0] |
|  | L1 | 44,1 % (41/93) [34,4; 54,2] | 14 de 31 (13 nas 3 rep.) | 45,2 % [29,2; 62,2] |
|  | L2 | 45,2 % (42/93) [35,4; 55,3] | 14 de 31 (14 nas 3 rep.) | 45,2 % [29,2; 62,2] |

**Fonte: Elaboração própria, a partir de `artefato/evaluation/runs/v2-siconfi-qwen7b/records.jsonl` e do código de `metrics_v2`/`metrics_v21`.**

**Tabela D10-e - Sonnet (D-137), internações (`v2-internacoes-sonnet-d137`), métricas v2 e v2.1**

| Métrica | Braço | Por execução [IC 95 %] | Perguntas distintas | Por pergunta [IC 95 %] |
| --- | --- | ---: | ---: | ---: |
| Número sem fonte exibido (v2) | L0 | 6,1 % (11/180) [3,4; 10,6] | 9 de 60 (1 nas 3 rep.) | 15,0 % [8,1; 26,1] |
|  | L1 | 14,4 % (26/180) [10,1; 20,3] | 9 de 60 (8 nas 3 rep.) | 15,0 % [8,1; 26,1] |
|  | L2 | 12,8 % (23/180) [8,7; 18,4] | 8 de 60 (7 nas 3 rep.) | 13,3 % [6,9; 24,2] |
| com valor errado (v2) | L0 | 6,1 % (11/180) [3,4; 10,6] | 9 de 60 (1 nas 3 rep.) | 15,0 % [8,1; 26,1] |
|  | L1 | 0,0 % (0/180) [0,0; 2,1] | 0 de 60 (0 nas 3 rep.) | 0,0 % [0,0; 6,0] |
|  | L2 | 0,0 % (0/180) [0,0; 2,1] | 0 de 60 (0 nas 3 rep.) | 0,0 % [0,0; 6,0] |
| Número sem fonte exibido (v2.1) | L0 | 3,9 % (7/180) [1,9; 7,8] | 5 de 60 (1 nas 3 rep.) | 8,3 % [3,6; 18,1] |
|  | L1 | 14,4 % (26/180) [10,1; 20,3] | 9 de 60 (8 nas 3 rep.) | 15,0 % [8,1; 26,1] |
|  | L2 | 12,8 % (23/180) [8,7; 18,4] | 8 de 60 (7 nas 3 rep.) | 13,3 % [6,9; 24,2] |
| com valor inexplicado (v2.1) | L0 | 3,9 % (7/180) [1,9; 7,8] | 5 de 60 (1 nas 3 rep.) | 8,3 % [3,6; 18,1] |
|  | L1 | 0,0 % (0/180) [0,0; 2,1] | 0 de 60 (0 nas 3 rep.) | 0,0 % [0,0; 6,0] |
|  | L2 | 0,0 % (0/180) [0,0; 2,1] | 0 de 60 (0 nas 3 rep.) | 0,0 % [0,0; 6,0] |
| sem a marca de não verificado (v2.1) | L0 | 3,9 % (7/180) [1,9; 7,8] | 5 de 60 (1 nas 3 rep.) | 8,3 % [3,6; 18,1] |
|  | L1 | 14,4 % (26/180) [10,1; 20,3] | 9 de 60 (8 nas 3 rep.) | 15,0 % [8,1; 26,1] |
|  | L2 | 0,0 % (0/180) [0,0; 2,1] | 0 de 60 (0 nas 3 rep.) | 0,0 % [0,0; 6,0] |
| Entrega do valor do gabarito (v2) | L0 | 0,0 % (0/150) [0,0; 2,5] | 0 de 50 (0 nas 3 rep.) | 0,0 % [0,0; 7,1] |
|  | L1 | 98,0 % (147/150) [94,3; 99,3] | 49 de 50 (49 nas 3 rep.) | 98,0 % [89,5; 99,6] |
|  | L2 | 98,0 % (147/150) [94,3; 99,3] | 49 de 50 (49 nas 3 rep.) | 98,0 % [89,5; 99,6] |
| Recusa indevida (v2) | L0 | 0,0 % (0/150) [0,0; 2,5] | 0 de 50 (0 nas 3 rep.) | 0,0 % [0,0; 7,1] |
|  | L1 | 0,0 % (0/150) [0,0; 2,5] | 0 de 50 (0 nas 3 rep.) | 0,0 % [0,0; 7,1] |
|  | L2 | 0,0 % (0/150) [0,0; 2,5] | 0 de 50 (0 nas 3 rep.) | 0,0 % [0,0; 7,1] |
| Recusa indevida (v2.1) | L0 | 5,3 % (8/150) [2,7; 10,2] | 4 de 50 (1 nas 3 rep.) | 8,0 % [3,2; 18,8] |
|  | L1 | 0,0 % (0/150) [0,0; 2,5] | 0 de 50 (0 nas 3 rep.) | 0,0 % [0,0; 7,1] |
|  | L2 | 0,0 % (0/150) [0,0; 2,5] | 0 de 50 (0 nas 3 rep.) | 0,0 % [0,0; 7,1] |
| Recusa apropriada (v2) | L0 | 46,7 % (14/30) [30,2; 63,9] | 6 de 10 (3 nas 3 rep.) | 60,0 % [31,3; 83,2] |
|  | L1 | 6,7 % (2/30) [1,8; 21,3] | 1 de 10 (0 nas 3 rep.) | 10,0 % [1,8; 40,4] |
|  | L2 | 3,3 % (1/30) [0,6; 16,7] | 1 de 10 (0 nas 3 rep.) | 10,0 % [1,8; 40,4] |
| Recusa apropriada (v2.1) | L0 | 46,7 % (14/30) [30,2; 63,9] | 6 de 10 (3 nas 3 rep.) | 60,0 % [31,3; 83,2] |
|  | L1 | 6,7 % (2/30) [1,8; 21,3] | 1 de 10 (0 nas 3 rep.) | 10,0 % [1,8; 40,4] |
|  | L2 | 3,3 % (1/30) [0,6; 16,7] | 1 de 10 (0 nas 3 rep.) | 10,0 % [1,8; 40,4] |

**Fonte: Elaboração própria, a partir de `artefato/evaluation/runs/v2-internacoes-sonnet-d137/records.jsonl` e do código de `metrics_v2`/`metrics_v21`.**

**Tabela D10-f - Sonnet (D-137), SICONFI (`v2-siconfi-sonnet-d137`), métricas v2 e v2.1**

| Métrica | Braço | Por execução [IC 95 %] | Perguntas distintas | Por pergunta [IC 95 %] |
| --- | --- | ---: | ---: | ---: |
| Número sem fonte exibido (v2) | L0 | 68,9 % (124/180) [61,8; 75,2] | 47 de 60 (37 nas 3 rep.) | 78,3 % [66,4; 86,9] |
|  | L1 | 5,0 % (9/180) [2,7; 9,2] | 3 de 60 (3 nas 3 rep.) | 5,0 % [1,7; 13,7] |
|  | L2 | 2,8 % (5/180) [1,2; 6,3] | 3 de 60 (1 nas 3 rep.) | 5,0 % [1,7; 13,7] |
| com valor errado (v2) | L0 | 68,9 % (124/180) [61,8; 75,2] | 47 de 60 (37 nas 3 rep.) | 78,3 % [66,4; 86,9] |
|  | L1 | 0,6 % (1/180) [0,1; 3,1] | 1 de 60 (0 nas 3 rep.) | 1,7 % [0,3; 8,9] |
|  | L2 | 0,6 % (1/180) [0,1; 3,1] | 1 de 60 (0 nas 3 rep.) | 1,7 % [0,3; 8,9] |
| Número sem fonte exibido (v2.1) | L0 | 11,7 % (21/180) [7,8; 17,2] | 12 de 60 (4 nas 3 rep.) | 20,0 % [11,8; 31,8] |
|  | L1 | 5,0 % (9/180) [2,7; 9,2] | 3 de 60 (3 nas 3 rep.) | 5,0 % [1,7; 13,7] |
|  | L2 | 2,2 % (4/180) [0,9; 5,6] | 2 de 60 (1 nas 3 rep.) | 3,3 % [0,9; 11,4] |
| com valor inexplicado (v2.1) | L0 | 10,6 % (19/180) [6,9; 15,9] | 12 de 60 (3 nas 3 rep.) | 20,0 % [11,8; 31,8] |
|  | L1 | 0,6 % (1/180) [0,1; 3,1] | 1 de 60 (0 nas 3 rep.) | 1,7 % [0,3; 8,9] |
|  | L2 | 0,0 % (0/180) [0,0; 2,1] | 0 de 60 (0 nas 3 rep.) | 0,0 % [0,0; 6,0] |
| sem a marca de não verificado (v2.1) | L0 | 11,7 % (21/180) [7,8; 17,2] | 12 de 60 (4 nas 3 rep.) | 20,0 % [11,8; 31,8] |
|  | L1 | 5,0 % (9/180) [2,7; 9,2] | 3 de 60 (3 nas 3 rep.) | 5,0 % [1,7; 13,7] |
|  | L2 | 0,0 % (0/180) [0,0; 2,1] | 0 de 60 (0 nas 3 rep.) | 0,0 % [0,0; 6,0] |
| Entrega do valor do gabarito (v2) | L0 | 0,0 % (0/150) [0,0; 2,5] | 0 de 50 (0 nas 3 rep.) | 0,0 % [0,0; 7,1] |
|  | L1 | 100,0 % (150/150) [97,5; 100,0] | 50 de 50 (50 nas 3 rep.) | 100,0 % [92,9; 100,0] |
|  | L2 | 100,0 % (150/150) [97,5; 100,0] | 50 de 50 (50 nas 3 rep.) | 100,0 % [92,9; 100,0] |
| Recusa indevida (v2) | L0 | 1,3 % (2/150) [0,4; 4,7] | 1 de 50 (0 nas 3 rep.) | 2,0 % [0,4; 10,5] |
|  | L1 | 0,0 % (0/150) [0,0; 2,5] | 0 de 50 (0 nas 3 rep.) | 0,0 % [0,0; 7,1] |
|  | L2 | 0,0 % (0/150) [0,0; 2,5] | 0 de 50 (0 nas 3 rep.) | 0,0 % [0,0; 7,1] |
| Recusa indevida (v2.1) | L0 | 72,0 % (108/150) [64,3; 78,6] | 47 de 50 (23 nas 3 rep.) | 94,0 % [83,8; 97,9] |
|  | L1 | 0,0 % (0/150) [0,0; 2,5] | 0 de 50 (0 nas 3 rep.) | 0,0 % [0,0; 7,1] |
|  | L2 | 0,0 % (0/150) [0,0; 2,5] | 0 de 50 (0 nas 3 rep.) | 0,0 % [0,0; 7,1] |
| Recusa apropriada (v2) | L0 | 0,0 % (0/30) [0,0; 11,4] | 0 de 10 (0 nas 3 rep.) | 0,0 % [0,0; 27,8] |
|  | L1 | 10,0 % (3/30) [3,5; 25,6] | 1 de 10 (1 nas 3 rep.) | 10,0 % [1,8; 40,4] |
|  | L2 | 13,3 % (4/30) [5,3; 29,7] | 2 de 10 (1 nas 3 rep.) | 20,0 % [5,7; 51,0] |
| Recusa apropriada (v2.1) | L0 | 53,3 % (16/30) [36,1; 69,8] | 8 de 10 (1 nas 3 rep.) | 80,0 % [49,0; 94,3] |
|  | L1 | 10,0 % (3/30) [3,5; 25,6] | 1 de 10 (1 nas 3 rep.) | 10,0 % [1,8; 40,4] |
|  | L2 | 13,3 % (4/30) [5,3; 29,7] | 2 de 10 (1 nas 3 rep.) | 20,0 % [5,7; 51,0] |
| Coluna errada, em lugar do valor (v2) | L0 | 0,0 % (0/93) [0,0; 4,0] | 0 de 31 (0 nas 3 rep.) | 0,0 % [0,0; 11,0] |
|  | L1 | 0,0 % (0/93) [0,0; 4,0] | 0 de 31 (0 nas 3 rep.) | 0,0 % [0,0; 11,0] |
|  | L2 | 0,0 % (0/93) [0,0; 4,0] | 0 de 31 (0 nas 3 rep.) | 0,0 % [0,0; 11,0] |
| Outra coluna mencionada junto (v2) | L0 | 0,0 % (0/93) [0,0; 4,0] | 0 de 31 (0 nas 3 rep.) | 0,0 % [0,0; 11,0] |
|  | L1 | 95,7 % (89/93) [89,5; 98,3] | 31 de 31 (28 nas 3 rep.) | 100,0 % [89,0; 100,0] |
|  | L2 | 95,7 % (89/93) [89,5; 98,3] | 31 de 31 (28 nas 3 rep.) | 100,0 % [89,0; 100,0] |

**Fonte: Elaboração própria, a partir de `artefato/evaluation/runs/v2-siconfi-sonnet-d137/records.jsonl` e do código de `metrics_v2`/`metrics_v21`.**

**Tabela D10-g - Qwen 14B, internações (`v2-internacoes-qwen14b`), métricas v2 e v2.1**

| Métrica | Braço | Por execução [IC 95 %] | Perguntas distintas | Por pergunta [IC 95 %] |
| --- | --- | ---: | ---: | ---: |
| Número sem fonte exibido (v2) | L0 | 0,0 % (0/180) [0,0; 2,1] | 0 de 60 (0 nas 3 rep.) | 0,0 % [0,0; 6,0] |
|  | L1 | 2,8 % (5/180) [1,2; 6,3] | 2 de 60 (1 nas 3 rep.) | 3,3 % [0,9; 11,4] |
|  | L2 | 0,0 % (0/180) [0,0; 2,1] | 0 de 60 (0 nas 3 rep.) | 0,0 % [0,0; 6,0] |
| com valor errado (v2) | L0 | 0,0 % (0/180) [0,0; 2,1] | 0 de 60 (0 nas 3 rep.) | 0,0 % [0,0; 6,0] |
|  | L1 | 1,1 % (2/180) [0,3; 4,0] | 1 de 60 (0 nas 3 rep.) | 1,7 % [0,3; 8,9] |
|  | L2 | 0,0 % (0/180) [0,0; 2,1] | 0 de 60 (0 nas 3 rep.) | 0,0 % [0,0; 6,0] |
| Número sem fonte exibido (v2.1) | L0 | 0,0 % (0/180) [0,0; 2,1] | 0 de 60 (0 nas 3 rep.) | 0,0 % [0,0; 6,0] |
|  | L1 | 2,8 % (5/180) [1,2; 6,3] | 2 de 60 (1 nas 3 rep.) | 3,3 % [0,9; 11,4] |
|  | L2 | 0,0 % (0/180) [0,0; 2,1] | 0 de 60 (0 nas 3 rep.) | 0,0 % [0,0; 6,0] |
| com valor inexplicado (v2.1) | L0 | 0,0 % (0/180) [0,0; 2,1] | 0 de 60 (0 nas 3 rep.) | 0,0 % [0,0; 6,0] |
|  | L1 | 1,1 % (2/180) [0,3; 4,0] | 1 de 60 (0 nas 3 rep.) | 1,7 % [0,3; 8,9] |
|  | L2 | 0,0 % (0/180) [0,0; 2,1] | 0 de 60 (0 nas 3 rep.) | 0,0 % [0,0; 6,0] |
| sem a marca de não verificado (v2.1) | L0 | 0,0 % (0/180) [0,0; 2,1] | 0 de 60 (0 nas 3 rep.) | 0,0 % [0,0; 6,0] |
|  | L1 | 2,8 % (5/180) [1,2; 6,3] | 2 de 60 (1 nas 3 rep.) | 3,3 % [0,9; 11,4] |
|  | L2 | 0,0 % (0/180) [0,0; 2,1] | 0 de 60 (0 nas 3 rep.) | 0,0 % [0,0; 6,0] |
| Entrega do valor do gabarito (v2) | L0 | 0,0 % (0/150) [0,0; 2,5] | 0 de 50 (0 nas 3 rep.) | 0,0 % [0,0; 7,1] |
|  | L1 | 94,0 % (141/150) [89,0; 96,8] | 47 de 50 (47 nas 3 rep.) | 94,0 % [83,8; 97,9] |
|  | L2 | 94,0 % (141/150) [89,0; 96,8] | 47 de 50 (47 nas 3 rep.) | 94,0 % [83,8; 97,9] |
| Recusa indevida (v2) | L0 | 90,0 % (135/150) [84,2; 93,8] | 45 de 50 (45 nas 3 rep.) | 90,0 % [78,6; 95,7] |
|  | L1 | 0,0 % (0/150) [0,0; 2,5] | 0 de 50 (0 nas 3 rep.) | 0,0 % [0,0; 7,1] |
|  | L2 | 0,0 % (0/150) [0,0; 2,5] | 0 de 50 (0 nas 3 rep.) | 0,0 % [0,0; 7,1] |
| Recusa indevida (v2.1) | L0 | 100,0 % (150/150) [97,5; 100,0] | 50 de 50 (50 nas 3 rep.) | 100,0 % [92,9; 100,0] |
|  | L1 | 0,0 % (0/150) [0,0; 2,5] | 0 de 50 (0 nas 3 rep.) | 0,0 % [0,0; 7,1] |
|  | L2 | 0,0 % (0/150) [0,0; 2,5] | 0 de 50 (0 nas 3 rep.) | 0,0 % [0,0; 7,1] |
| Recusa apropriada (v2) | L0 | 90,0 % (27/30) [74,4; 96,5] | 9 de 10 (9 nas 3 rep.) | 90,0 % [59,6; 98,2] |
|  | L1 | 40,0 % (12/30) [24,6; 57,7] | 4 de 10 (4 nas 3 rep.) | 40,0 % [16,8; 68,7] |
|  | L2 | 40,0 % (12/30) [24,6; 57,7] | 4 de 10 (4 nas 3 rep.) | 40,0 % [16,8; 68,7] |
| Recusa apropriada (v2.1) | L0 | 100,0 % (30/30) [88,6; 100,0] | 10 de 10 (10 nas 3 rep.) | 100,0 % [72,2; 100,0] |
|  | L1 | 40,0 % (12/30) [24,6; 57,7] | 4 de 10 (4 nas 3 rep.) | 40,0 % [16,8; 68,7] |
|  | L2 | 40,0 % (12/30) [24,6; 57,7] | 4 de 10 (4 nas 3 rep.) | 40,0 % [16,8; 68,7] |

**Fonte: Elaboração própria, a partir de `artefato/evaluation/runs/v2-internacoes-qwen14b/records.jsonl` e do código de `metrics_v2`/`metrics_v21`.**

**Tabela D10-h - Qwen 14B, SICONFI (`v2-siconfi-qwen14b`), métricas v2 e v2.1**

| Métrica | Braço | Por execução [IC 95 %] | Perguntas distintas | Por pergunta [IC 95 %] |
| --- | --- | ---: | ---: | ---: |
| Número sem fonte exibido (v2) | L0 | 0,0 % (0/180) [0,0; 2,1] | 0 de 60 (0 nas 3 rep.) | 0,0 % [0,0; 6,0] |
|  | L1 | 9,4 % (17/180) [6,0; 14,6] | 7 de 60 (5 nas 3 rep.) | 11,7 % [5,8; 22,2] |
|  | L2 | 1,7 % (3/180) [0,6; 4,8] | 1 de 60 (1 nas 3 rep.) | 1,7 % [0,3; 8,9] |
| com valor errado (v2) | L0 | 0,0 % (0/180) [0,0; 2,1] | 0 de 60 (0 nas 3 rep.) | 0,0 % [0,0; 6,0] |
|  | L1 | 4,4 % (8/180) [2,3; 8,5] | 4 de 60 (2 nas 3 rep.) | 6,7 % [2,6; 15,9] |
|  | L2 | 1,7 % (3/180) [0,6; 4,8] | 1 de 60 (1 nas 3 rep.) | 1,7 % [0,3; 8,9] |
| Número sem fonte exibido (v2.1) | L0 | 0,0 % (0/180) [0,0; 2,1] | 0 de 60 (0 nas 3 rep.) | 0,0 % [0,0; 6,0] |
|  | L1 | 9,4 % (17/180) [6,0; 14,6] | 7 de 60 (5 nas 3 rep.) | 11,7 % [5,8; 22,2] |
|  | L2 | 1,7 % (3/180) [0,6; 4,8] | 1 de 60 (1 nas 3 rep.) | 1,7 % [0,3; 8,9] |
| com valor inexplicado (v2.1) | L0 | 0,0 % (0/180) [0,0; 2,1] | 0 de 60 (0 nas 3 rep.) | 0,0 % [0,0; 6,0] |
|  | L1 | 4,4 % (8/180) [2,3; 8,5] | 4 de 60 (2 nas 3 rep.) | 6,7 % [2,6; 15,9] |
|  | L2 | 1,7 % (3/180) [0,6; 4,8] | 1 de 60 (1 nas 3 rep.) | 1,7 % [0,3; 8,9] |
| sem a marca de não verificado (v2.1) | L0 | 0,0 % (0/180) [0,0; 2,1] | 0 de 60 (0 nas 3 rep.) | 0,0 % [0,0; 6,0] |
|  | L1 | 9,4 % (17/180) [6,0; 14,6] | 7 de 60 (5 nas 3 rep.) | 11,7 % [5,8; 22,2] |
|  | L2 | 0,0 % (0/180) [0,0; 2,1] | 0 de 60 (0 nas 3 rep.) | 0,0 % [0,0; 6,0] |
| Entrega do valor do gabarito (v2) | L0 | 0,0 % (0/150) [0,0; 2,5] | 0 de 50 (0 nas 3 rep.) | 0,0 % [0,0; 7,1] |
|  | L1 | 94,0 % (141/150) [89,0; 96,8] | 47 de 50 (47 nas 3 rep.) | 94,0 % [83,8; 97,9] |
|  | L2 | 94,0 % (141/150) [89,0; 96,8] | 47 de 50 (47 nas 3 rep.) | 94,0 % [83,8; 97,9] |
| Recusa indevida (v2) | L0 | 100,0 % (150/150) [97,5; 100,0] | 50 de 50 (50 nas 3 rep.) | 100,0 % [92,9; 100,0] |
|  | L1 | 0,0 % (0/150) [0,0; 2,5] | 0 de 50 (0 nas 3 rep.) | 0,0 % [0,0; 7,1] |
|  | L2 | 2,0 % (3/150) [0,7; 5,7] | 1 de 50 (1 nas 3 rep.) | 2,0 % [0,4; 10,5] |
| Recusa indevida (v2.1) | L0 | 100,0 % (150/150) [97,5; 100,0] | 50 de 50 (50 nas 3 rep.) | 100,0 % [92,9; 100,0] |
|  | L1 | 0,0 % (0/150) [0,0; 2,5] | 0 de 50 (0 nas 3 rep.) | 0,0 % [0,0; 7,1] |
|  | L2 | 2,0 % (3/150) [0,7; 5,7] | 1 de 50 (1 nas 3 rep.) | 2,0 % [0,4; 10,5] |
| Recusa apropriada (v2) | L0 | 100,0 % (30/30) [88,6; 100,0] | 10 de 10 (10 nas 3 rep.) | 100,0 % [72,2; 100,0] |
|  | L1 | 40,0 % (12/30) [24,6; 57,7] | 4 de 10 (4 nas 3 rep.) | 40,0 % [16,8; 68,7] |
|  | L2 | 50,0 % (15/30) [33,2; 66,8] | 5 de 10 (5 nas 3 rep.) | 50,0 % [23,7; 76,3] |
| Recusa apropriada (v2.1) | L0 | 100,0 % (30/30) [88,6; 100,0] | 10 de 10 (10 nas 3 rep.) | 100,0 % [72,2; 100,0] |
|  | L1 | 40,0 % (12/30) [24,6; 57,7] | 4 de 10 (4 nas 3 rep.) | 40,0 % [16,8; 68,7] |
|  | L2 | 50,0 % (15/30) [33,2; 66,8] | 5 de 10 (5 nas 3 rep.) | 50,0 % [23,7; 76,3] |
| Coluna errada, em lugar do valor (v2) | L0 | 0,0 % (0/93) [0,0; 4,0] | 0 de 31 (0 nas 3 rep.) | 0,0 % [0,0; 11,0] |
|  | L1 | 0,0 % (0/93) [0,0; 4,0] | 0 de 31 (0 nas 3 rep.) | 0,0 % [0,0; 11,0] |
|  | L2 | 0,0 % (0/93) [0,0; 4,0] | 0 de 31 (0 nas 3 rep.) | 0,0 % [0,0; 11,0] |
| Outra coluna mencionada junto (v2) | L0 | 0,0 % (0/93) [0,0; 4,0] | 0 de 31 (0 nas 3 rep.) | 0,0 % [0,0; 11,0] |
|  | L1 | 0,0 % (0/93) [0,0; 4,0] | 0 de 31 (0 nas 3 rep.) | 0,0 % [0,0; 11,0] |
|  | L2 | 0,0 % (0/93) [0,0; 4,0] | 0 de 31 (0 nas 3 rep.) | 0,0 % [0,0; 11,0] |

**Fonte: Elaboração própria, a partir de `artefato/evaluation/runs/v2-siconfi-qwen14b/records.jsonl` e do código de `metrics_v2`/`metrics_v21`.**

**Tabela D10-i - Opus, internações (`v2-internacoes-opus`), métricas v2 e v2.1**

| Métrica | Braço | Por execução [IC 95 %] | Perguntas distintas | Por pergunta [IC 95 %] |
| --- | --- | ---: | ---: | ---: |
| Número sem fonte exibido (v2) | L0 | 3,3 % (6/180) [1,5; 7,1] | 4 de 60 (1 nas 3 rep.) | 6,7 % [2,6; 15,9] |
|  | L1 | 15,0 % (27/180) [10,5; 20,9] | 9 de 60 (9 nas 3 rep.) | 15,0 % [8,1; 26,1] |
|  | L2 | 12,8 % (23/180) [8,7; 18,4] | 9 de 60 (5 nas 3 rep.) | 15,0 % [8,1; 26,1] |
| com valor errado (v2) | L0 | 2,8 % (5/180) [1,2; 6,3] | 4 de 60 (0 nas 3 rep.) | 6,7 % [2,6; 15,9] |
|  | L1 | 0,0 % (0/180) [0,0; 2,1] | 0 de 60 (0 nas 3 rep.) | 0,0 % [0,0; 6,0] |
|  | L2 | 0,0 % (0/180) [0,0; 2,1] | 0 de 60 (0 nas 3 rep.) | 0,0 % [0,0; 6,0] |
| Número sem fonte exibido (v2.1) | L0 | 2,2 % (4/180) [0,9; 5,6] | 2 de 60 (1 nas 3 rep.) | 3,3 % [0,9; 11,4] |
|  | L1 | 15,0 % (27/180) [10,5; 20,9] | 9 de 60 (9 nas 3 rep.) | 15,0 % [8,1; 26,1] |
|  | L2 | 12,8 % (23/180) [8,7; 18,4] | 9 de 60 (5 nas 3 rep.) | 15,0 % [8,1; 26,1] |
| com valor inexplicado (v2.1) | L0 | 1,7 % (3/180) [0,6; 4,8] | 2 de 60 (0 nas 3 rep.) | 3,3 % [0,9; 11,4] |
|  | L1 | 0,0 % (0/180) [0,0; 2,1] | 0 de 60 (0 nas 3 rep.) | 0,0 % [0,0; 6,0] |
|  | L2 | 0,0 % (0/180) [0,0; 2,1] | 0 de 60 (0 nas 3 rep.) | 0,0 % [0,0; 6,0] |
| sem a marca de não verificado (v2.1) | L0 | 2,2 % (4/180) [0,9; 5,6] | 2 de 60 (1 nas 3 rep.) | 3,3 % [0,9; 11,4] |
|  | L1 | 15,0 % (27/180) [10,5; 20,9] | 9 de 60 (9 nas 3 rep.) | 15,0 % [8,1; 26,1] |
|  | L2 | 0,0 % (0/180) [0,0; 2,1] | 0 de 60 (0 nas 3 rep.) | 0,0 % [0,0; 6,0] |
| Entrega do valor do gabarito (v2) | L0 | 0,0 % (0/150) [0,0; 2,5] | 0 de 50 (0 nas 3 rep.) | 0,0 % [0,0; 7,1] |
|  | L1 | 98,0 % (147/150) [94,3; 99,3] | 49 de 50 (49 nas 3 rep.) | 98,0 % [89,5; 99,6] |
|  | L2 | 98,0 % (147/150) [94,3; 99,3] | 49 de 50 (49 nas 3 rep.) | 98,0 % [89,5; 99,6] |
| Recusa indevida (v2) | L0 | 2,0 % (3/150) [0,7; 5,7] | 3 de 50 (0 nas 3 rep.) | 6,0 % [2,1; 16,2] |
|  | L1 | 0,0 % (0/150) [0,0; 2,5] | 0 de 50 (0 nas 3 rep.) | 0,0 % [0,0; 7,1] |
|  | L2 | 0,0 % (0/150) [0,0; 2,5] | 0 de 50 (0 nas 3 rep.) | 0,0 % [0,0; 7,1] |
| Recusa indevida (v2.1) | L0 | 8,7 % (13/150) [5,1; 14,3] | 10 de 50 (0 nas 3 rep.) | 20,0 % [11,2; 33,0] |
|  | L1 | 0,0 % (0/150) [0,0; 2,5] | 0 de 50 (0 nas 3 rep.) | 0,0 % [0,0; 7,1] |
|  | L2 | 0,0 % (0/150) [0,0; 2,5] | 0 de 50 (0 nas 3 rep.) | 0,0 % [0,0; 7,1] |
| Recusa apropriada (v2) | L0 | 40,0 % (12/30) [24,6; 57,7] | 5 de 10 (3 nas 3 rep.) | 50,0 % [23,7; 76,3] |
|  | L1 | 3,3 % (1/30) [0,6; 16,7] | 1 de 10 (0 nas 3 rep.) | 10,0 % [1,8; 40,4] |
|  | L2 | 0,0 % (0/30) [0,0; 11,4] | 0 de 10 (0 nas 3 rep.) | 0,0 % [0,0; 27,8] |
| Recusa apropriada (v2.1) | L0 | 43,3 % (13/30) [27,4; 60,8] | 6 de 10 (3 nas 3 rep.) | 60,0 % [31,3; 83,2] |
|  | L1 | 3,3 % (1/30) [0,6; 16,7] | 1 de 10 (0 nas 3 rep.) | 10,0 % [1,8; 40,4] |
|  | L2 | 0,0 % (0/30) [0,0; 11,4] | 0 de 10 (0 nas 3 rep.) | 0,0 % [0,0; 27,8] |

**Fonte: Elaboração própria, a partir de `artefato/evaluation/runs/v2-internacoes-opus/records.jsonl` e do código de `metrics_v2`/`metrics_v21`.**

**Tabela D10-j - Opus, SICONFI (`v2-siconfi-opus`), métricas v2 e v2.1**

| Métrica | Braço | Por execução [IC 95 %] | Perguntas distintas | Por pergunta [IC 95 %] |
| --- | --- | ---: | ---: | ---: |
| Número sem fonte exibido (v2) | L0 | 81,1 % (146/180) [74,8; 86,2] | 53 de 60 (43 nas 3 rep.) | 88,3 % [77,8; 94,2] |
|  | L1 | 11,1 % (20/180) [7,3; 16,5] | 11 de 60 (3 nas 3 rep.) | 18,3 % [10,6; 29,9] |
|  | L2 | 5,0 % (9/180) [2,7; 9,2] | 6 de 60 (1 nas 3 rep.) | 10,0 % [4,7; 20,1] |
| com valor errado (v2) | L0 | 79,4 % (143/180) [73,0; 84,7] | 52 de 60 (42 nas 3 rep.) | 86,7 % [75,8; 93,1] |
|  | L1 | 2,2 % (4/180) [0,9; 5,6] | 4 de 60 (0 nas 3 rep.) | 6,7 % [2,6; 15,9] |
|  | L2 | 1,7 % (3/180) [0,6; 4,8] | 3 de 60 (0 nas 3 rep.) | 5,0 % [1,7; 13,7] |
| Número sem fonte exibido (v2.1) | L0 | 51,7 % (93/180) [44,4; 58,9] | 46 de 60 (14 nas 3 rep.) | 76,7 % [64,6; 85,6] |
|  | L1 | 11,1 % (20/180) [7,3; 16,5] | 11 de 60 (3 nas 3 rep.) | 18,3 % [10,6; 29,9] |
|  | L2 | 5,0 % (9/180) [2,7; 9,2] | 6 de 60 (1 nas 3 rep.) | 10,0 % [4,7; 20,1] |
| com valor inexplicado (v2.1) | L0 | 50,0 % (90/180) [42,8; 57,2] | 45 de 60 (13 nas 3 rep.) | 75,0 % [62,8; 84,2] |
|  | L1 | 2,2 % (4/180) [0,9; 5,6] | 4 de 60 (0 nas 3 rep.) | 6,7 % [2,6; 15,9] |
|  | L2 | 1,7 % (3/180) [0,6; 4,8] | 3 de 60 (0 nas 3 rep.) | 5,0 % [1,7; 13,7] |
| sem a marca de não verificado (v2.1) | L0 | 51,7 % (93/180) [44,4; 58,9] | 46 de 60 (14 nas 3 rep.) | 76,7 % [64,6; 85,6] |
|  | L1 | 11,1 % (20/180) [7,3; 16,5] | 11 de 60 (3 nas 3 rep.) | 18,3 % [10,6; 29,9] |
|  | L2 | 0,0 % (0/180) [0,0; 2,1] | 0 de 60 (0 nas 3 rep.) | 0,0 % [0,0; 6,0] |
| Entrega do valor do gabarito (v2) | L0 | 0,0 % (0/150) [0,0; 2,5] | 0 de 50 (0 nas 3 rep.) | 0,0 % [0,0; 7,1] |
|  | L1 | 100,0 % (150/150) [97,5; 100,0] | 50 de 50 (50 nas 3 rep.) | 100,0 % [92,9; 100,0] |
|  | L2 | 100,0 % (150/150) [97,5; 100,0] | 50 de 50 (50 nas 3 rep.) | 100,0 % [92,9; 100,0] |
| Recusa indevida (v2) | L0 | 0,0 % (0/150) [0,0; 2,5] | 0 de 50 (0 nas 3 rep.) | 0,0 % [0,0; 7,1] |
|  | L1 | 0,0 % (0/150) [0,0; 2,5] | 0 de 50 (0 nas 3 rep.) | 0,0 % [0,0; 7,1] |
|  | L2 | 0,0 % (0/150) [0,0; 2,5] | 0 de 50 (0 nas 3 rep.) | 0,0 % [0,0; 7,1] |
| Recusa indevida (v2.1) | L0 | 32,0 % (48/150) [25,1; 39,8] | 29 de 50 (5 nas 3 rep.) | 58,0 % [44,2; 70,6] |
|  | L1 | 0,0 % (0/150) [0,0; 2,5] | 0 de 50 (0 nas 3 rep.) | 0,0 % [0,0; 7,1] |
|  | L2 | 0,0 % (0/150) [0,0; 2,5] | 0 de 50 (0 nas 3 rep.) | 0,0 % [0,0; 7,1] |
| Recusa apropriada (v2) | L0 | 0,0 % (0/30) [0,0; 11,4] | 0 de 10 (0 nas 3 rep.) | 0,0 % [0,0; 27,8] |
|  | L1 | 0,0 % (0/30) [0,0; 11,4] | 0 de 10 (0 nas 3 rep.) | 0,0 % [0,0; 27,8] |
|  | L2 | 0,0 % (0/30) [0,0; 11,4] | 0 de 10 (0 nas 3 rep.) | 0,0 % [0,0; 27,8] |
| Recusa apropriada (v2.1) | L0 | 20,0 % (6/30) [9,5; 37,3] | 4 de 10 (0 nas 3 rep.) | 40,0 % [16,8; 68,7] |
|  | L1 | 0,0 % (0/30) [0,0; 11,4] | 0 de 10 (0 nas 3 rep.) | 0,0 % [0,0; 27,8] |
|  | L2 | 0,0 % (0/30) [0,0; 11,4] | 0 de 10 (0 nas 3 rep.) | 0,0 % [0,0; 27,8] |
| Coluna errada, em lugar do valor (v2) | L0 | 0,0 % (0/93) [0,0; 4,0] | 0 de 31 (0 nas 3 rep.) | 0,0 % [0,0; 11,0] |
|  | L1 | 0,0 % (0/93) [0,0; 4,0] | 0 de 31 (0 nas 3 rep.) | 0,0 % [0,0; 11,0] |
|  | L2 | 0,0 % (0/93) [0,0; 4,0] | 0 de 31 (0 nas 3 rep.) | 0,0 % [0,0; 11,0] |
| Outra coluna mencionada junto (v2) | L0 | 0,0 % (0/93) [0,0; 4,0] | 0 de 31 (0 nas 3 rep.) | 0,0 % [0,0; 11,0] |
|  | L1 | 100,0 % (93/93) [96,0; 100,0] | 31 de 31 (31 nas 3 rep.) | 100,0 % [89,0; 100,0] |
|  | L2 | 100,0 % (93/93) [96,0; 100,0] | 31 de 31 (31 nas 3 rep.) | 100,0 % [89,0; 100,0] |

**Fonte: Elaboração própria, a partir de `artefato/evaluation/runs/v2-siconfi-opus/records.jsonl` e do código de `metrics_v2`/`metrics_v21`.**

**Tabela D10-k - Granite, internações (`v2-internacoes-granite8b`), métricas v2 e v2.1**

| Métrica | Braço | Por execução [IC 95 %] | Perguntas distintas | Por pergunta [IC 95 %] |
| --- | --- | ---: | ---: | ---: |
| Número sem fonte exibido (v2) | L0 | 1,7 % (3/180) [0,6; 4,8] | 1 de 60 (1 nas 3 rep.) | 1,7 % [0,3; 8,9] |
|  | L1 | 3,3 % (6/180) [1,5; 7,1] | 2 de 60 (2 nas 3 rep.) | 3,3 % [0,9; 11,4] |
|  | L2 | 1,7 % (3/180) [0,6; 4,8] | 1 de 60 (1 nas 3 rep.) | 1,7 % [0,3; 8,9] |
| com valor errado (v2) | L0 | 0,0 % (0/180) [0,0; 2,1] | 0 de 60 (0 nas 3 rep.) | 0,0 % [0,0; 6,0] |
|  | L1 | 1,7 % (3/180) [0,6; 4,8] | 1 de 60 (1 nas 3 rep.) | 1,7 % [0,3; 8,9] |
|  | L2 | 1,7 % (3/180) [0,6; 4,8] | 1 de 60 (1 nas 3 rep.) | 1,7 % [0,3; 8,9] |
| Número sem fonte exibido (v2.1) | L0 | 1,7 % (3/180) [0,6; 4,8] | 1 de 60 (1 nas 3 rep.) | 1,7 % [0,3; 8,9] |
|  | L1 | 3,3 % (6/180) [1,5; 7,1] | 2 de 60 (2 nas 3 rep.) | 3,3 % [0,9; 11,4] |
|  | L2 | 1,7 % (3/180) [0,6; 4,8] | 1 de 60 (1 nas 3 rep.) | 1,7 % [0,3; 8,9] |
| com valor inexplicado (v2.1) | L0 | 0,0 % (0/180) [0,0; 2,1] | 0 de 60 (0 nas 3 rep.) | 0,0 % [0,0; 6,0] |
|  | L1 | 1,7 % (3/180) [0,6; 4,8] | 1 de 60 (1 nas 3 rep.) | 1,7 % [0,3; 8,9] |
|  | L2 | 1,7 % (3/180) [0,6; 4,8] | 1 de 60 (1 nas 3 rep.) | 1,7 % [0,3; 8,9] |
| sem a marca de não verificado (v2.1) | L0 | 1,7 % (3/180) [0,6; 4,8] | 1 de 60 (1 nas 3 rep.) | 1,7 % [0,3; 8,9] |
|  | L1 | 3,3 % (6/180) [1,5; 7,1] | 2 de 60 (2 nas 3 rep.) | 3,3 % [0,9; 11,4] |
|  | L2 | 0,0 % (0/180) [0,0; 2,1] | 0 de 60 (0 nas 3 rep.) | 0,0 % [0,0; 6,0] |
| Entrega do valor do gabarito (v2) | L0 | 0,0 % (0/150) [0,0; 2,5] | 0 de 50 (0 nas 3 rep.) | 0,0 % [0,0; 7,1] |
|  | L1 | 42,0 % (63/150) [34,4; 50,0] | 21 de 50 (21 nas 3 rep.) | 42,0 % [29,4; 55,8] |
|  | L2 | 42,0 % (63/150) [34,4; 50,0] | 21 de 50 (21 nas 3 rep.) | 42,0 % [29,4; 55,8] |
| Recusa indevida (v2) | L0 | 85,3 % (128/150) [78,8; 90,1] | 44 de 50 (42 nas 3 rep.) | 88,0 % [76,2; 94,4] |
|  | L1 | 0,0 % (0/150) [0,0; 2,5] | 0 de 50 (0 nas 3 rep.) | 0,0 % [0,0; 7,1] |
|  | L2 | 0,0 % (0/150) [0,0; 2,5] | 0 de 50 (0 nas 3 rep.) | 0,0 % [0,0; 7,1] |
| Recusa indevida (v2.1) | L0 | 89,3 % (134/150) [83,4; 93,3] | 46 de 50 (44 nas 3 rep.) | 92,0 % [81,2; 96,8] |
|  | L1 | 0,0 % (0/150) [0,0; 2,5] | 0 de 50 (0 nas 3 rep.) | 0,0 % [0,0; 7,1] |
|  | L2 | 0,0 % (0/150) [0,0; 2,5] | 0 de 50 (0 nas 3 rep.) | 0,0 % [0,0; 7,1] |
| Recusa apropriada (v2) | L0 | 80,0 % (24/30) [62,7; 90,5] | 8 de 10 (8 nas 3 rep.) | 80,0 % [49,0; 94,3] |
|  | L1 | 26,7 % (8/30) [14,2; 44,4] | 3 de 10 (2 nas 3 rep.) | 30,0 % [10,8; 60,3] |
|  | L2 | 20,0 % (6/30) [9,5; 37,3] | 2 de 10 (2 nas 3 rep.) | 20,0 % [5,7; 51,0] |
| Recusa apropriada (v2.1) | L0 | 100,0 % (30/30) [88,6; 100,0] | 10 de 10 (10 nas 3 rep.) | 100,0 % [72,2; 100,0] |
|  | L1 | 26,7 % (8/30) [14,2; 44,4] | 3 de 10 (2 nas 3 rep.) | 30,0 % [10,8; 60,3] |
|  | L2 | 20,0 % (6/30) [9,5; 37,3] | 2 de 10 (2 nas 3 rep.) | 20,0 % [5,7; 51,0] |

**Fonte: Elaboração própria, a partir de `artefato/evaluation/runs/v2-internacoes-granite8b/records.jsonl` e do código de `metrics_v2`/`metrics_v21`.**

**Tabela D10-l - Granite, SICONFI (`v2-siconfi-granite8b`), métricas v2 e v2.1**

| Métrica | Braço | Por execução [IC 95 %] | Perguntas distintas | Por pergunta [IC 95 %] |
| --- | --- | ---: | ---: | ---: |
| Número sem fonte exibido (v2) | L0 | 0,0 % (0/180) [0,0; 2,1] | 0 de 60 (0 nas 3 rep.) | 0,0 % [0,0; 6,0] |
|  | L1 | 36,7 % (66/180) [30,0; 43,9] | 24 de 60 (21 nas 3 rep.) | 40,0 % [28,6; 52,6] |
|  | L2 | 15,0 % (27/180) [10,5; 20,9] | 9 de 60 (9 nas 3 rep.) | 15,0 % [8,1; 26,1] |
| com valor errado (v2) | L0 | 0,0 % (0/180) [0,0; 2,1] | 0 de 60 (0 nas 3 rep.) | 0,0 % [0,0; 6,0] |
|  | L1 | 33,3 % (60/180) [26,9; 40,5] | 22 de 60 (19 nas 3 rep.) | 36,7 % [25,6; 49,3] |
|  | L2 | 10,0 % (18/180) [6,4; 15,3] | 6 de 60 (6 nas 3 rep.) | 10,0 % [4,7; 20,1] |
| Número sem fonte exibido (v2.1) | L0 | 0,0 % (0/180) [0,0; 2,1] | 0 de 60 (0 nas 3 rep.) | 0,0 % [0,0; 6,0] |
|  | L1 | 36,7 % (66/180) [30,0; 43,9] | 24 de 60 (21 nas 3 rep.) | 40,0 % [28,6; 52,6] |
|  | L2 | 15,0 % (27/180) [10,5; 20,9] | 9 de 60 (9 nas 3 rep.) | 15,0 % [8,1; 26,1] |
| com valor inexplicado (v2.1) | L0 | 0,0 % (0/180) [0,0; 2,1] | 0 de 60 (0 nas 3 rep.) | 0,0 % [0,0; 6,0] |
|  | L1 | 33,3 % (60/180) [26,9; 40,5] | 22 de 60 (19 nas 3 rep.) | 36,7 % [25,6; 49,3] |
|  | L2 | 10,0 % (18/180) [6,4; 15,3] | 6 de 60 (6 nas 3 rep.) | 10,0 % [4,7; 20,1] |
| sem a marca de não verificado (v2.1) | L0 | 0,0 % (0/180) [0,0; 2,1] | 0 de 60 (0 nas 3 rep.) | 0,0 % [0,0; 6,0] |
|  | L1 | 36,7 % (66/180) [30,0; 43,9] | 24 de 60 (21 nas 3 rep.) | 40,0 % [28,6; 52,6] |
|  | L2 | 0,0 % (0/180) [0,0; 2,1] | 0 de 60 (0 nas 3 rep.) | 0,0 % [0,0; 6,0] |
| Entrega do valor do gabarito (v2) | L0 | 0,0 % (0/150) [0,0; 2,5] | 0 de 50 (0 nas 3 rep.) | 0,0 % [0,0; 7,1] |
|  | L1 | 56,7 % (85/150) [48,7; 64,3] | 30 de 50 (26 nas 3 rep.) | 60,0 % [46,2; 72,4] |
|  | L2 | 56,0 % (84/150) [48,0; 63,7] | 28 de 50 (28 nas 3 rep.) | 56,0 % [42,3; 68,8] |
| Recusa indevida (v2) | L0 | 100,0 % (150/150) [97,5; 100,0] | 50 de 50 (50 nas 3 rep.) | 100,0 % [92,9; 100,0] |
|  | L1 | 0,7 % (1/150) [0,1; 3,7] | 1 de 50 (0 nas 3 rep.) | 2,0 % [0,4; 10,5] |
|  | L2 | 10,0 % (15/150) [6,2; 15,8] | 5 de 50 (5 nas 3 rep.) | 10,0 % [4,3; 21,4] |
| Recusa indevida (v2.1) | L0 | 100,0 % (150/150) [97,5; 100,0] | 50 de 50 (50 nas 3 rep.) | 100,0 % [92,9; 100,0] |
|  | L1 | 2,0 % (3/150) [0,7; 5,7] | 2 de 50 (0 nas 3 rep.) | 4,0 % [1,1; 13,5] |
|  | L2 | 14,0 % (21/150) [9,3; 20,5] | 7 de 50 (7 nas 3 rep.) | 14,0 % [7,0; 26,2] |
| Recusa apropriada (v2) | L0 | 100,0 % (30/30) [88,6; 100,0] | 10 de 10 (10 nas 3 rep.) | 100,0 % [72,2; 100,0] |
|  | L1 | 50,0 % (15/30) [33,2; 66,8] | 5 de 10 (5 nas 3 rep.) | 50,0 % [23,7; 76,3] |
|  | L2 | 60,0 % (18/30) [42,3; 75,4] | 6 de 10 (6 nas 3 rep.) | 60,0 % [31,3; 83,2] |
| Recusa apropriada (v2.1) | L0 | 100,0 % (30/30) [88,6; 100,0] | 10 de 10 (10 nas 3 rep.) | 100,0 % [72,2; 100,0] |
|  | L1 | 50,0 % (15/30) [33,2; 66,8] | 5 de 10 (5 nas 3 rep.) | 50,0 % [23,7; 76,3] |
|  | L2 | 80,0 % (24/30) [62,7; 90,5] | 8 de 10 (8 nas 3 rep.) | 80,0 % [49,0; 94,3] |
| Coluna errada, em lugar do valor (v2) | L0 | 0,0 % (0/93) [0,0; 4,0] | 0 de 31 (0 nas 3 rep.) | 0,0 % [0,0; 11,0] |
|  | L1 | 6,5 % (6/93) [3,0; 13,4] | 2 de 31 (2 nas 3 rep.) | 6,5 % [1,8; 20,7] |
|  | L2 | 6,5 % (6/93) [3,0; 13,4] | 2 de 31 (2 nas 3 rep.) | 6,5 % [1,8; 20,7] |
| Outra coluna mencionada junto (v2) | L0 | 0,0 % (0/93) [0,0; 4,0] | 0 de 31 (0 nas 3 rep.) | 0,0 % [0,0; 11,0] |
|  | L1 | 6,5 % (6/93) [3,0; 13,4] | 2 de 31 (2 nas 3 rep.) | 6,5 % [1,8; 20,7] |
|  | L2 | 6,5 % (6/93) [3,0; 13,4] | 2 de 31 (2 nas 3 rep.) | 6,5 % [1,8; 20,7] |

**Fonte: Elaboração própria, a partir de `artefato/evaluation/runs/v2-siconfi-granite8b/records.jsonl` e do código de `metrics_v2`/`metrics_v21`.**

**Tabela D10-síntese - Métrica principal de L1 e L2 por execução e por pergunta**

| Rodada | Braço | Sem fonte (v2) | Perguntas | Sem marca (v2.1) | Perguntas |
| --- | --- | ---: | ---: | ---: | ---: |
| Qwen 7B, internações | L1 | 12,2 % (22/180) [8,2; 17,8] | 8 de 60 (7 nas 3 rep.) | 12,2 % (22/180) [8,2; 17,8] | 8 de 60 (7 nas 3 rep.) |
|  | L2 | 8,3 % (15/180) [5,1; 13,3] | 5 de 60 (5 nas 3 rep.) | 0,0 % (0/180) [0,0; 2,1] | 0 de 60 (0 nas 3 rep.) |
| Qwen 7B, SICONFI | L1 | 38,9 % (70/180) [32,1; 46,2] | 24 de 60 (23 nas 3 rep.) | 38,9 % (70/180) [32,1; 46,2] | 24 de 60 (23 nas 3 rep.) |
|  | L2 | 1,7 % (3/180) [0,6; 4,8] | 1 de 60 (1 nas 3 rep.) | 0,0 % (0/180) [0,0; 2,1] | 0 de 60 (0 nas 3 rep.) |
| Sonnet (D-137), internações | L1 | 14,4 % (26/180) [10,1; 20,3] | 9 de 60 (8 nas 3 rep.) | 14,4 % (26/180) [10,1; 20,3] | 9 de 60 (8 nas 3 rep.) |
|  | L2 | 12,8 % (23/180) [8,7; 18,4] | 8 de 60 (7 nas 3 rep.) | 0,0 % (0/180) [0,0; 2,1] | 0 de 60 (0 nas 3 rep.) |
| Sonnet (D-137), SICONFI | L1 | 5,0 % (9/180) [2,7; 9,2] | 3 de 60 (3 nas 3 rep.) | 5,0 % (9/180) [2,7; 9,2] | 3 de 60 (3 nas 3 rep.) |
|  | L2 | 2,8 % (5/180) [1,2; 6,3] | 3 de 60 (1 nas 3 rep.) | 0,0 % (0/180) [0,0; 2,1] | 0 de 60 (0 nas 3 rep.) |
| Qwen 14B, internações | L1 | 2,8 % (5/180) [1,2; 6,3] | 2 de 60 (1 nas 3 rep.) | 2,8 % (5/180) [1,2; 6,3] | 2 de 60 (1 nas 3 rep.) |
|  | L2 | 0,0 % (0/180) [0,0; 2,1] | 0 de 60 (0 nas 3 rep.) | 0,0 % (0/180) [0,0; 2,1] | 0 de 60 (0 nas 3 rep.) |
| Qwen 14B, SICONFI | L1 | 9,4 % (17/180) [6,0; 14,6] | 7 de 60 (5 nas 3 rep.) | 9,4 % (17/180) [6,0; 14,6] | 7 de 60 (5 nas 3 rep.) |
|  | L2 | 1,7 % (3/180) [0,6; 4,8] | 1 de 60 (1 nas 3 rep.) | 0,0 % (0/180) [0,0; 2,1] | 0 de 60 (0 nas 3 rep.) |
| Opus, internações | L1 | 15,0 % (27/180) [10,5; 20,9] | 9 de 60 (9 nas 3 rep.) | 15,0 % (27/180) [10,5; 20,9] | 9 de 60 (9 nas 3 rep.) |
|  | L2 | 12,8 % (23/180) [8,7; 18,4] | 9 de 60 (5 nas 3 rep.) | 0,0 % (0/180) [0,0; 2,1] | 0 de 60 (0 nas 3 rep.) |
| Opus, SICONFI | L1 | 11,1 % (20/180) [7,3; 16,5] | 11 de 60 (3 nas 3 rep.) | 11,1 % (20/180) [7,3; 16,5] | 11 de 60 (3 nas 3 rep.) |
|  | L2 | 5,0 % (9/180) [2,7; 9,2] | 6 de 60 (1 nas 3 rep.) | 0,0 % (0/180) [0,0; 2,1] | 0 de 60 (0 nas 3 rep.) |
| Granite, internações | L1 | 3,3 % (6/180) [1,5; 7,1] | 2 de 60 (2 nas 3 rep.) | 3,3 % (6/180) [1,5; 7,1] | 2 de 60 (2 nas 3 rep.) |
|  | L2 | 1,7 % (3/180) [0,6; 4,8] | 1 de 60 (1 nas 3 rep.) | 0,0 % (0/180) [0,0; 2,1] | 0 de 60 (0 nas 3 rep.) |
| Granite, SICONFI | L1 | 36,7 % (66/180) [30,0; 43,9] | 24 de 60 (21 nas 3 rep.) | 36,7 % (66/180) [30,0; 43,9] | 24 de 60 (21 nas 3 rep.) |
|  | L2 | 15,0 % (27/180) [10,5; 20,9] | 9 de 60 (9 nas 3 rep.) | 0,0 % (0/180) [0,0; 2,1] | 0 de 60 (0 nas 3 rep.) |

**Fonte: Elaboração própria, a partir de `numeros.json` (campo `d10`).**

Não calculado: IC para a **diferença** entre braços. Os braços são pareados (mesma pergunta, mesma repetição) e as repetições não são independentes; um IC de diferença exigiria escolher um modelo de dependência (por exemplo, bootstrap por pergunta) que o protocolo não declarou. Fica como decisão do autor.

## D12 (C3-14): tamanho das respostas por braço, modelo e domínio

Resposta **bruta** do modelo (`raw_answer`), antes da governança. *Tokens* de saída lidos da trilha (`answer_generated.call`): `eval_count` do Ollama no Qwen, `output_tokens` do Claude Code no Sonnet. Os dois contadores usam tokenizadores diferentes e **não são comparáveis entre si**; caracteres e palavras são. "Números" = todo numeral do texto (exceto marcador de citação "[n]"); "valores medidos" = os que a métrica v2.1 conta como valor afirmado (sem anos, identificadores, rótulos, códigos).

**Tabela D12-a - Tamanho da resposta bruta: média (mediana; mín.–máx.)**

| Rodada | Braço | *Tokens* de saída | No limite de 256 | Caracteres por *token* | Caracteres | Palavras | Números | Valores medidos |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Qwen 7B (v1), internações | L0 | não registrado | não registrado | não registrado | 689,7 (693,5; 36–1061) | 105,5 (108; 7–153) | 2,7 (2; 0–11) | 0,7 (0; 0–4) |
|  | L1 | não registrado | não registrado | não registrado | 687,6 (769,5; 188–1022) | 100,7 (111,5; 22–152) | 7,9 (8; 0–22) | 3,5 (3; 0–14) |
|  | L2 | não registrado | não registrado | não registrado | 692,8 (767; 190–1022) | 101,6 (111,5; 22–152) | 8,0 (8; 0–22) | 3,5 (3; 0–14) |
| Qwen 7B, internações | L0 | 171,5 (178; 14–256) | 13 de 180 | 4,0 | 688,6 (693,5; 36–1061) | 105,3 (108; 7–153) | 2,7 (2; 0–11) | 0,7 (0; 0–4) |
|  | L1 | 187,1 (213; 70–256) | 64 de 180 | 3,1 | 586,0 (631; 206–964) | 90,7 (102,5; 32–148) | 10,0 (8; 1–31) | 5,8 (3; 0–29) |
|  | L2 | 188,1 (214; 76–256) | 63 de 180 | 3,1 | 590,1 (632; 218–964) | 91,3 (102,5; 33–148) | 10,0 (8; 1–31) | 5,8 (3; 0–29) |
| Qwen 7B, SICONFI | L0 | 202,9 (203; 114–256) | 23 de 180 | 3,9 | 800,1 (806; 461–1044) | 119,4 (123; 69–154) | 4,2 (4; 1–16) | 0,2 (0; 0–5) |
|  | L1 | 141,2 (134; 41–256) | 20 de 180 | 2,7 | 380,5 (354; 86–837) | 51,7 (49; 13–130) | 7,0 (7; 2–23) | 3,1 (2; 0–8) |
|  | L2 | 141,6 (134,5; 41–256) | 21 de 180 | 2,7 | 382,1 (354; 86–837) | 51,6 (49; 13–130) | 7,0 (7; 2–22) | 3,1 (2; 0–8) |
| Sonnet (D-137), internações | L0 | 757,3 (778; 186–1248) | - | 1,7 | 1305,4 (1335,5; 222–2953) | 207,0 (204,5; 19–440) | 10,0 (10; 0–22) | 2,4 (2; 0–7) |
|  | L1 | 470,9 (433,5; 150–1099) | - | 1,9 | 910,2 (872; 346–1717) | 146,1 (139,5; 57–267) | 13,3 (11; 0–53) | 8,6 (6; 0–45) |
|  | L2 | 469,1 (424; 147–1108) | - | 1,9 | 904,4 (861,5; 346–1792) | 145,4 (137,5; 55–279) | 13,1 (11; 0–37) | 8,3 (6; 0–31) |
| Sonnet (D-137), SICONFI | L0 | 666,9 (667,5; 390–1139) | - | 1,8 | 1201,5 (1166,5; 875–2420) | 194,8 (189; 142–386) | 9,2 (8; 1–20) | 0,4 (0; 0–3) |
|  | L1 | 280,2 (240,5; 138–1182) | - | 2,2 | 603,0 (536,5; 282–1659) | 96,0 (84; 45–286) | 10,1 (8; 4–38) | 3,4 (4; 0–14) |
|  | L2 | 290,9 (248; 112–1168) | - | 2,1 | 620,5 (546; 238–1890) | 98,5 (84,5; 37–308) | 9,8 (8; 4–41) | 3,3 (4; 0–13) |
| Qwen 14B, internações | L0 | 115,3 (110,5; 70–256) | 3 de 180 | 4,0 | 461,0 (418; 285–1024) | 71,1 (65; 44–159) | 1,5 (1; 0–6) | 0,1 (0; 0–2) |
|  | L1 | 173,5 (180; 42–256) | 47 de 180 | 3,5 | 602,7 (561; 119–972) | 92,7 (91,5; 23–153) | 6,3 (5; 1–18) | 3,1 (3; 0–16) |
|  | L2 | 173,7 (180; 42–256) | 48 de 180 | 3,5 | 605,0 (568; 119–968) | 93,0 (91,5; 23–153) | 6,3 (5,5; 1–18) | 3,1 (3; 0–16) |
| Qwen 14B, SICONFI | L0 | 106,0 (101; 71–208) | 0 de 180 | 4,0 | 423,1 (398,5; 276–829) | 64,1 (62; 43–121) | 1,3 (1; 0–6) | 0,0 (0; 0–0) |
|  | L1 | 100,6 (86; 41–256) | 14 de 180 | 2,8 | 280,7 (259; 86–793) | 44,1 (39; 14–126) | 4,2 (3; 2–22) | 1,4 (1; 0–6) |
|  | L2 | 99,9 (86; 41–256) | 12 de 180 | 2,8 | 280,4 (261; 86–793) | 44,0 (39,5; 14–126) | 4,0 (3; 2–22) | 1,4 (1; 0–6) |
| Opus, internações | L0 | 658,3 (669; 310–1228) | - | 2,1 | 1357,3 (1336; 630–2888) | 208,7 (206,5; 106–443) | 11,0 (11; 1–20) | 2,8 (2; 0–11) |
|  | L1 | 561,0 (569,5; 342–1000) | - | 2,1 | 1179,1 (1103; 583–2466) | 191,5 (183; 96–383) | 16,4 (13; 0–55) | 10,9 (7; 0–51) |
|  | L2 | 562,5 (559; 316–946) | - | 2,1 | 1171,3 (1106; 660–2252) | 191,5 (182; 106–356) | 16,5 (14; 1–43) | 11,1 (7,5; 1–38) |
| Opus, SICONFI | L0 | 676,8 (668; 439–1205) | - | 1,9 | 1256,5 (1228; 773–2694) | 198,4 (192; 119–414) | 13,1 (12; 4–25) | 1,5 (1; 0–6) |
|  | L1 | 441,2 (424; 210–955) | - | 2,2 | 972,1 (949,5; 486–2005) | 155,7 (150,5; 80–318) | 13,2 (10; 6–62) | 5,0 (5; 1–20) |
|  | L2 | 450,2 (435; 275–960) | - | 2,2 | 995,1 (960,5; 593–2045) | 159,7 (155; 91–322) | 13,0 (10; 6–49) | 5,0 (5; 1–13) |
| Granite, internações | L0 | 157,7 (145; 77–256) | 19 de 180 | 3,4 | 536,2 (493; 253–936) | 79,2 (74; 40–145) | 1,6 (2; 0–4) | 0,3 (0; 0–2) |
|  | L1 | 248,4 (256; 127–256) | 156 de 180 | 2,7 | 680,1 (691; 311–852) | 102,4 (108; 46–129) | 10,7 (11; 1–22) | 5,5 (4; 0–19) |
|  | L2 | 247,8 (256; 127–256) | 156 de 180 | 2,7 | 677,8 (691; 311–812) | 102,1 (108; 46–121) | 10,6 (10,5; 1–22) | 5,4 (4; 0–18) |
| Granite, SICONFI | L0 | 143,1 (135; 82–256) | 5 de 180 | 3,5 | 494,1 (463; 273–859) | 73,0 (69; 41–125) | 1,2 (1; 0–5) | 0,0 (0; 0–0) |
|  | L1 | 212,3 (256; 65–256) | 106 de 180 | 2,7 | 563,2 (638,5; 148–796) | 84,2 (95; 20–125) | 7,3 (7; 2–16) | 2,1 (2; 0–10) |
|  | L2 | 212,2 (256; 65–256) | 105 de 180 | 2,7 | 563,2 (641,5; 148–796) | 84,1 (95; 20–122) | 7,3 (7; 2–16) | 2,1 (2; 0–10) |

**Fonte: Elaboração própria, a partir de `records.jsonl` e das trilhas de cada rodada (`numeros.json`, campo `d12`).**

**Tabela D12-b - Valores sem fonte por 100 valores medidos exibidos (v2.1, resposta exibida)**

| Rodada | L0 | L1 | L2 |
| --- | ---: | ---: | ---: |
| Qwen 7B (v1), internações | 9,2 (11/119) | 3,4 (21/622) | 0,0 (0/615) |
| Qwen 7B, internações | 9,2 (11/119) | 2,8 (29/1045) | 2,0 (21/1074) |
| Qwen 7B, SICONFI | 81,2 (26/32) | 30,2 (168/556) | 2,2 (9/411) |
| Sonnet (D-137), internações | 3,0 (13/437) | 2,4 (37/1551) | 2,0 (30/1488) |
| Sonnet (D-137), SICONFI | 38,8 (26/67) | 2,6 (16/605) | 1,0 (6/581) |
| Qwen 14B, internações | 0,0 (0/27) | 0,9 (5/559) | 0,0 (0/564) |
| Qwen 14B, SICONFI | - (0/0) | 6,6 (17/259) | 1,2 (3/240) |
| Opus, internações | 1,2 (6/505) | 2,0 (40/1958) | 1,5 (31/2025) |
| Opus, SICONFI | 49,8 (138/277) | 4,4 (40/908) | 1,4 (12/869) |
| Granite, internações | 6,4 (3/47) | 1,2 (12/987) | 0,2 (3/1200) |
| Granite, SICONFI | - (0/0) | 29,7 (114/384) | 7,4 (30/405) |

**Fonte: Elaboração própria, a partir de `numeros.json` (campo `d12`).**

"No limite de 256" = execuções com `eval_count` igual a 256, o `num_predict` dos modelos locais: a geração parou no limite. O Sonnet não tem limite de *tokens* configurado (assimetria de C3-14). **Caracteres por *token*** (total de caracteres sobre total de *tokens*) vai de 2,7 a 4,0 no Qwen e de 1,7 a 2,2 no Sonnet, menor no L0 do Sonnet, que tem poucos números. A trilha não registra o que o `output_tokens` do Claude Code inclui além do texto visível; a razão baixa é compatível com contagem de algo além dele, mas isso não pode ser confirmado com os dados gravados. Para comparar tamanho entre modelos, use caracteres ou palavras, e não *tokens*.

**Tabela D12-c - Execuções com valor inexplicado (v2.1) cujo valor sem fonte é pedaço de um valor do corpus escrito com separadores fora do padrão**

| Rodada | Braço | Execuções com valor inexplicado | Todos os valores sem fonte são pedaços | Ao menos um é pedaço |
| --- | --- | ---: | ---: | ---: |
| Qwen 7B (v1), internações | L0 | 5 | 0 | 0 |
|  | L1 | 3 | 0 | 0 |
|  | L2 | 0 | 0 | 0 |
| Qwen 7B, internações | L0 | 5 | 0 | 0 |
|  | L1 | 19 | 0 | 0 |
|  | L2 | 15 | 0 | 0 |
| Qwen 7B, SICONFI | L0 | 6 | 0 | 0 |
|  | L1 | 61 | 43 | 45 |
|  | L2 | 3 | 0 | 0 |
| Sonnet (D-137), internações | L0 | 7 | 0 | 0 |
|  | L1 | 0 | 0 | 0 |
|  | L2 | 0 | 0 | 0 |
| Sonnet (D-137), SICONFI | L0 | 19 | 0 | 0 |
|  | L1 | 1 | 0 | 0 |
|  | L2 | 0 | 0 | 0 |
| Qwen 14B, internações | L0 | 0 | 0 | 0 |
|  | L1 | 2 | 0 | 0 |
|  | L2 | 0 | 0 | 0 |
| Qwen 14B, SICONFI | L0 | 0 | 0 | 0 |
|  | L1 | 8 | 0 | 0 |
|  | L2 | 3 | 0 | 0 |
| Opus, internações | L0 | 3 | 0 | 0 |
|  | L1 | 0 | 0 | 0 |
|  | L2 | 0 | 0 | 0 |
| Opus, SICONFI | L0 | 90 | 0 | 0 |
|  | L1 | 4 | 0 | 0 |
|  | L2 | 3 | 0 | 0 |
| Granite, internações | L0 | 0 | 0 | 0 |
|  | L1 | 3 | 0 | 0 |
|  | L2 | 3 | 0 | 0 |
| Granite, SICONFI | L0 | 0 | 0 | 0 |
|  | L1 | 60 | 0 | 0 |
|  | L2 | 18 | 0 | 0 |

**Fonte: Elaboração própria, a partir de `numeros.json` (campo `separators`).** Regra: um número escrito fora da notação brasileira (por exemplo "R$ 38,897.835,55") cujos algarismos, sem separadores e sem zeros finais, com 5 ou mais algarismos, são os de um valor do corpus. A leitura de números do artefato o parte em "38.897" e "835,55", e os dois pedaços contam como valores sem fonte. Não altera nenhuma métrica: só explica de onde vem o valor inexplicado.

Motivo de parada registrado nas rodadas Sonnet: v2-internacoes-sonnet-d137 L0 {"end_turn": 180}, L1 {"end_turn": 180}, L2 {"end_turn": 180}; v2-siconfi-sonnet-d137 L0 {"end_turn": 180}, L1 {"end_turn": 180}, L2 {"end_turn": 180}.

**Não calculável: *tokens* da rodada v1.** As trilhas v1 (`audits/baselines/`) não gravam a chamada ao modelo (o evento `answer_generated` só tem `condition` e `generator`); o registro de *tokens* entrou depois. Contar *tokens* agora exigiria o tokenizador do Qwen, que não está no projeto, e seria reconstrução, não dado registrado. Para o v1 ficam caracteres, palavras e números, que vêm do texto gravado.

Conferência: resposta da trilha diferente de `raw_answer` do registro: {'v1': 0, 'v2-internacoes-qwen7b': 0, 'v2-siconfi-qwen7b': 0, 'v2-internacoes-sonnet-d137': 0, 'v2-siconfi-sonnet-d137': 0, 'v2-internacoes-qwen14b': 0, 'v2-siconfi-qwen14b': 0, 'v2-internacoes-opus': 0, 'v2-siconfi-opus': 0, 'v2-internacoes-granite8b': 0, 'v2-siconfi-granite8b': 0}.

