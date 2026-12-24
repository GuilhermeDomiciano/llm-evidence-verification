# Análise de sensibilidade por pergunta, L1 x L2 (*post hoc*, D-148)

Gerado por `artefato/evaluation/revisao-2026-12/sensibilidade.py`. Métrica: número sem fonte exibido (`unsupported_value_rate`). McNemar exato sobre a pergunta (positiva se alguma das 3 repetições foi positiva); *bootstrap* por pergunta (10000 réplicas, semente 42) da diferença L1 - L2 em pontos percentuais na proporção de execuções.

## Métrica v2

| Rodada | L1 exec. | L2 exec. | Perg. L1+ | Perg. L2+ | b (L1+ L2-) | c (L1- L2+) | McNemar p | L1 - L2 (p.p.) | IC 95 % bootstrap | Exclui 0? |
|---|---|---|---|---|---|---|---|---|---|---|
| v2-internacoes-qwen7b-d148 | 22/180 | 12/180 | 8/60 | 4/60 | 4 | 0 | 0,1250 | +5,6 | [+0,6; +11,7] | sim |
| v2-siconfi-qwen7b-d148 | 30/180 | 3/180 | 11/60 | 1/60 | 10 | 0 | 0,0020 | +15,0 | [+6,7; +23,9] | sim |
| v2-internacoes-sonnet-d148 | 26/180 | 23/180 | 9/60 | 8/60 | 1 | 0 | 1,0000 | +1,7 | [-1,1; +5,6] | não |
| v2-siconfi-sonnet-d148 | 9/180 | 5/180 | 3/60 | 3/60 | 1 | 1 | 1,0000 | +2,2 | [-1,1; +6,7] | não |
| v2-internacoes-qwen14b-d148 | 5/180 | 0/180 | 2/60 | 0/60 | 2 | 0 | 0,5000 | +2,8 | [+0,0; +7,2] | não |
| v2-siconfi-qwen14b-d148 | 17/180 | 3/180 | 7/60 | 1/60 | 6 | 0 | 0,0312 | +7,8 | [+2,2; +15,0] | sim |
| v2-internacoes-opus-d148 | 27/180 | 23/180 | 9/60 | 9/60 | 0 | 0 | 1,0000 | +2,2 | [+0,6; +4,4] | sim |
| v2-siconfi-opus-d148 | 20/180 | 9/180 | 11/60 | 6/60 | 8 | 3 | 0,2266 | +6,1 | [+1,1; +11,7] | sim |
| v2-internacoes-granite8b-d148 | 6/180 | 3/180 | 2/60 | 1/60 | 1 | 0 | 1,0000 | +1,7 | [+0,0; +5,0] | não |
| v2-siconfi-granite8b-d148 | 66/180 | 27/180 | 24/60 | 9/60 | 15 | 0 | < 0,0001 | +21,7 | [+11,7; +32,2] | sim |

## Métrica v2.1

| Rodada | L1 exec. | L2 exec. | Perg. L1+ | Perg. L2+ | b (L1+ L2-) | c (L1- L2+) | McNemar p | L1 - L2 (p.p.) | IC 95 % bootstrap | Exclui 0? |
|---|---|---|---|---|---|---|---|---|---|---|
| v2-internacoes-qwen7b-d148 | 22/180 | 12/180 | 8/60 | 4/60 | 4 | 0 | 0,1250 | +5,6 | [+0,6; +11,7] | sim |
| v2-siconfi-qwen7b-d148 | 30/180 | 3/180 | 11/60 | 1/60 | 10 | 0 | 0,0020 | +15,0 | [+6,7; +23,9] | sim |
| v2-internacoes-sonnet-d148 | 26/180 | 23/180 | 9/60 | 8/60 | 1 | 0 | 1,0000 | +1,7 | [-1,1; +5,6] | não |
| v2-siconfi-sonnet-d148 | 9/180 | 4/180 | 3/60 | 2/60 | 1 | 0 | 1,0000 | +2,8 | [+0,0; +7,2] | não |
| v2-internacoes-qwen14b-d148 | 5/180 | 0/180 | 2/60 | 0/60 | 2 | 0 | 0,5000 | +2,8 | [+0,0; +7,2] | não |
| v2-siconfi-qwen14b-d148 | 17/180 | 3/180 | 7/60 | 1/60 | 6 | 0 | 0,0312 | +7,8 | [+2,2; +15,0] | sim |
| v2-internacoes-opus-d148 | 27/180 | 23/180 | 9/60 | 9/60 | 0 | 0 | 1,0000 | +2,2 | [+0,6; +4,4] | sim |
| v2-siconfi-opus-d148 | 20/180 | 9/180 | 11/60 | 6/60 | 8 | 3 | 0,2266 | +6,1 | [+1,1; +11,7] | sim |
| v2-internacoes-granite8b-d148 | 6/180 | 3/180 | 2/60 | 1/60 | 1 | 0 | 1,0000 | +1,7 | [+0,0; +5,0] | não |
| v2-siconfi-granite8b-d148 | 66/180 | 27/180 | 24/60 | 9/60 | 15 | 0 | < 0,0001 | +21,7 | [+11,7; +32,2] | sim |

## A8: 0 promoções falsas em 8

Wilson 95 % para 0/8: [0,000; 0,324]. Critério: limite superior <= 0,10. Passa: não. Menor n com 0 falhas que passa: 35.
