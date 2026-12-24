# Resultado: estágio de inferência na ASSIN 2 (partição de teste)

Gerado por `pontuar.py resultado` a partir de `escores.jsonl`, sem rodar o modelo. Protocolo declarado antes da medida: `PROTOCOLO.md`.

- Base: ASSIN 2, partição de teste, 2448 pares (1224 Entailment, 1224 None); sha256 `7300d08098a74175b75c5be7c04ec06a69a09857f2cf5c6dbaeff59b6fbc2557`.
- Classificador: `MoritzLaurer/mDeBERTa-v3-base-xnli-multilingual-nli-2mil7`, revisão `b5113eb38ab63efdd7f280f8c144ea8b13f978ce`.
- Escores: `escores.jsonl`, sha256 `ae1548e3b91dc6cb3e5f298deb836b60d81be6e582a3f247b6b668649476919c`.

## O critério é atingível aqui

Com zero promoções falsas em n promoções, o limite superior de Wilson (z = 1,96) é z² / (n + z²). Para ficar <= 0,10 é preciso n >= 9 z² = 34,57, ou seja, 35 promoções sem nenhuma falsa (com 34: 0,1015; com 35: 0,0989).

| promoções falsas | promoções mínimas para limite <= 0,10 |
| --- | --- |
| 0 | 35 |
| 1 | 53 |
| 2 | 69 |
| 3 | 84 |
| 4 | 99 |
| 5 | 113 |

As amostras reais tinham 16 (SICONFI) e 13 (internações) frases sustentadas: nem um classificador perfeito chegaria a 35 promoções. A partição de teste da ASSIN 2 tem 1224 pares Entailment.

## Veredito por ponto de operação (partição inteira)

Origem do ponto A: `evaluation/inference/v1/siconfi/approval.json`.

### Ponto A: τ = 0,90, κ = 0,05

Pares: 2448 (1224 Entailment, 1224 None).

| rótulo humano | promovida | não promovida |
| --- | --- | --- |
| Entailment (sustentada) | 817 | 407 |
| None (não sustentada) | 48 | 1176 |

| medida | valor |
| --- | --- |
| F1 sustentada | 0,7822 |
| F1 não sustentada | 0,8379 |
| **macro-F1** | **0,8100** |
| cobertura das sustentadas (promovidas / Entailment) | 0,6675 |
| **promoções** | **865** |
| **promoções falsas** | **48** |
| proporção de promoções falsas | 0,0555 |
| **limite superior de Wilson (95 %)** | **0,0728** |
| promoções mínimas para cumprir o critério com esse nº de falsas | 628 |
| Entailment com implicação >= τ barradas só pelo κ | 2 |

| critério | veredito |
| --- | --- |
| macro-F1 >= 0,70 | cumprido |
| pelo menos uma promoção | cumprido |
| limite superior de Wilson <= 0,10 | cumprido |
| detecção de contraditas >= 80 % | NÃO APLICÁVEL (sem classe de contradição) |
| **veredito** | **APROVADO** |

Origem do ponto B: `evaluation/inference/v1/internacoes-v2/approval.json`.

### Ponto B: τ = 0,50, κ = 0,05

Pares: 2448 (1224 Entailment, 1224 None).

| rótulo humano | promovida | não promovida |
| --- | --- | --- |
| Entailment (sustentada) | 1005 | 219 |
| None (não sustentada) | 81 | 1143 |

| medida | valor |
| --- | --- |
| F1 sustentada | 0,8701 |
| F1 não sustentada | 0,8840 |
| **macro-F1** | **0,8771** |
| cobertura das sustentadas (promovidas / Entailment) | 0,8211 |
| **promoções** | **1086** |
| **promoções falsas** | **81** |
| proporção de promoções falsas | 0,0746 |
| **limite superior de Wilson (95 %)** | **0,0918** |
| promoções mínimas para cumprir o critério com esse nº de falsas | 996 |
| Entailment com implicação >= τ barradas só pelo κ | 46 |

| critério | veredito |
| --- | --- |
| macro-F1 >= 0,70 | cumprido |
| pelo menos uma promoção | cumprido |
| limite superior de Wilson <= 0,10 | cumprido |
| detecção de contraditas >= 80 % | NÃO APLICÁVEL (sem classe de contradição) |
| **veredito** | **APROVADO** |

## Leitura secundária: só hipóteses sem número (descritiva, não decide)

2448 dos 2448 pares têm hipótese que passa no guarda `numberless` do artefato (só essas chegariam ao classificador).

### Ponto A: τ = 0,90, κ = 0,05

Pares: 2448 (1224 Entailment, 1224 None).

| rótulo humano | promovida | não promovida |
| --- | --- | --- |
| Entailment (sustentada) | 817 | 407 |
| None (não sustentada) | 48 | 1176 |

| medida | valor |
| --- | --- |
| F1 sustentada | 0,7822 |
| F1 não sustentada | 0,8379 |
| **macro-F1** | **0,8100** |
| cobertura das sustentadas (promovidas / Entailment) | 0,6675 |
| **promoções** | **865** |
| **promoções falsas** | **48** |
| proporção de promoções falsas | 0,0555 |
| **limite superior de Wilson (95 %)** | **0,0728** |
| promoções mínimas para cumprir o critério com esse nº de falsas | 628 |
| Entailment com implicação >= τ barradas só pelo κ | 2 |

| critério | veredito |
| --- | --- |
| macro-F1 >= 0,70 | cumprido |
| pelo menos uma promoção | cumprido |
| limite superior de Wilson <= 0,10 | cumprido |
| detecção de contraditas >= 80 % | NÃO APLICÁVEL (sem classe de contradição) |
| **veredito** | **APROVADO** |

### Ponto B: τ = 0,50, κ = 0,05

Pares: 2448 (1224 Entailment, 1224 None).

| rótulo humano | promovida | não promovida |
| --- | --- | --- |
| Entailment (sustentada) | 1005 | 219 |
| None (não sustentada) | 81 | 1143 |

| medida | valor |
| --- | --- |
| F1 sustentada | 0,8701 |
| F1 não sustentada | 0,8840 |
| **macro-F1** | **0,8771** |
| cobertura das sustentadas (promovidas / Entailment) | 0,8211 |
| **promoções** | **1086** |
| **promoções falsas** | **81** |
| proporção de promoções falsas | 0,0746 |
| **limite superior de Wilson (95 %)** | **0,0918** |
| promoções mínimas para cumprir o critério com esse nº de falsas | 996 |
| Entailment com implicação >= τ barradas só pelo κ | 46 |

| critério | veredito |
| --- | --- |
| macro-F1 >= 0,70 | cumprido |
| pelo menos uma promoção | cumprido |
| limite superior de Wilson <= 0,10 | cumprido |
| detecção de contraditas >= 80 % | NÃO APLICÁVEL (sem classe de contradição) |
| **veredito** | **APROVADO** |

## Descrição dos escores

- Pares truncados (mais de 512 tokens): 0.
- Hipóteses alteradas pela remoção de marcadores de citação: 0.

| escore | classe | mín | p10 | p25 | mediana | p75 | p90 | máx | média |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| implicação | Entailment | 0,001 | 0,320 | 0,821 | 0,972 | 0,995 | 0,998 | 1,000 | 0,827 |
| implicação | None | 0,000 | 0,001 | 0,003 | 0,011 | 0,062 | 0,428 | 0,999 | 0,113 |
| contradição | Entailment | 0,000 | 0,000 | 0,001 | 0,002 | 0,011 | 0,081 | 0,998 | 0,044 |
| contradição | None | 0,000 | 0,002 | 0,022 | 0,389 | 0,937 | 0,988 | 0,999 | 0,461 |

## Limite

A ASSIN 2 são pares de frases gerais, não frases de resposta sobre tabelas. O veredito acima vale para esta base e não aprova o estágio nos domínios do trabalho (SICONFI e internações), onde ele segue reprovado e desligado. O critério de detecção de contraditas não pôde ser medido aqui.
