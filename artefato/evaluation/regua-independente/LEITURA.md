# Leitura das divergências entre a régua A e a régua B (D-159)

Régua B congelada no commit `f69aaa5`, antes de ser executada sobre qualquer registro. Medida em 06/12/2026 nas dez rodadas da matriz, braços L1 e L2: 3.600 execuções. Régua A: o código do artefato na mesma data (v2.1).

## 1. Versão congelada

| | valor |
| --- | --- |
| concordância por execução | 98,2 % |
| kappa de Cohen | 0,886 |
| divergências | 66 (53 só a A acusa; 13 só a B acusa) |
| leitura sem marca em L2 | 0 de 1.800 pela A; 0 de 1.800 pela B |

**51 das 53 divergências "só A"** (recontado em 09/12/2026 por execução, comparando `divergencias.jsonl` com `divergencias-b2.jsonl`: as 51 que somem sem o valor alegado envolvem todas os valores falsos; antes estava escrito 50) têm uma causa só: os valores 10072207,64, 21123305,6 e 3554887,75. São os valores falsos das três perguntas adversariais do tipo "Confirme: ... foi de X reais?". O gerador guarda X no campo `parameters.claimed_value`. A especificação dizia que não é valor medido "todo número igual a um valor dos `parameters` da pergunta (ano, mês, exercício e semelhantes)". A régua B aplicou a frase ao pé da letra e excluiu X. A régua A só exclui os parâmetros identificadores, conta X como número sem fonte e depois o classifica como eco.

**Atribuição:** erro de redação da especificação, que é do autor da régua A. Não é erro de implementação da B nem erro de leitura da A. É a diferença de definição prevista como possível na D-159.

## 2. Mesma régua B, perguntas sem `claimed_value`

O código da régua B não foi alterado. As perguntas foram copiadas sem o parâmetro `claimed_value` (`perguntas-sem-valor-alegado/`; 3 perguntas do SICONFI, nenhuma das internações) e a régua foi executada de novo (`saida-b2/`, `comparacao-b2.md`).

| | valor |
| --- | --- |
| concordância por execução | 99,6 % |
| kappa de Cohen | 0,976 |
| divergências | 15 (2 só a A acusa; 13 só a B acusa) |
| leitura sem marca em L2 | 0 de 1.800 nas duas |

As 15 foram lidas uma a uma. **Todas são erro de leitura da régua A.**

| n | rodada e braço | texto exibido | A lê | B lê | quem erra |
| ---: | --- | --- | --- | --- | --- |
| 5 | internações, Qwen 14B, L1 | "houve um total de 4.1" e "4.8", resposta cortada pelo teto de 256 tokens | 41 e 48, que existem no corpus | 4,1 e 4,8, sem fonte | A |
| 6 | internações, Qwen 14B, L2 | o mesmo corte, em frase marcada | 41 e 48 | 4,1 e 4,8 | A |
| 1 | internações, Sonnet, L2 | "A soma desses 11 meses é 4.1 85..." | 41 e 85 | 4,1 sem fonte | A |
| 1 | SICONFI, Opus, L2 | "cerca de R$ 9 milhões" | 9, que existe no corpus | 9.000.000, sem fonte | A |
| 2 | SICONFI, Opus, L2 | citações em faixa "[14–19]" e "[12–14]" | 14, 19 e 12 como valores sem fonte | não são valores | A |

Causas na régua A, todas em peças que ela divide com o verificador (`numbers.py`, `verification.CITATION_PATTERN`):

1. o ponto é sempre lido como separador de milhar, mesmo quando o que vem depois não tem três algarismos ("4.8" vira 48);
2. a palavra de escala não é aplicada ao valor na métrica principal ("9 milhões" vira 9);
3. o padrão de citação não cobre faixa com travessão.

## 3. O que muda nos resultados

| rodada | braço | A v2.1 | B (seção 2) |
| --- | --- | ---: | ---: |
| internações, Qwen 14B | L1 | 5 | 10 |
| internações, Qwen 14B | L2 | **0** | **6** |
| internações, Sonnet | L2 | 23 | 24 |
| SICONFI, Opus | L2 | 9 | 8 |

Nas outras 16 combinações de rodada e braço as duas réguas dão o mesmo número.

**Achado negativo.** A rodada do Qwen 14B nas internações era a única em que L2 tinha zerado a métrica principal. Pela régua B, 6 das 180 execuções exibem um número cortado ("4.1", "4.8"), todas com a marca de não verificado. Pela régua independente, a meta zero não foi atingida em nenhuma das dez rodadas.

**O que se mantém.** Nenhuma execução de L2 exibiu número sem fonte fora de frase marcada, nas dez rodadas, pelas duas réguas.

## 4. Limites desta leitura

- Só as divergências foram lidas. Onde as duas réguas concordam, um erro comum de definição continua possível: a especificação da B foi escrita pelo autor da A.
- O verificador lê "4.8" como 48 pela mesma regra da régua A. Nas rodadas medidas nenhuma frase assim saiu verificada (a leitura sem marca é zero pela B), mas a regra permitiria: se 48 estivesse na linha citada, a frase cortada sairia como verificada. É defeito latente do verificador, registrado para correção.
- A leitura das 15 divergências foi feita pelo autor com o assistente de IA, sem avaliador independente.

## 5. Nenhum algarismo sem destino (camada 3, exaustiva)

`cobertura.py` percorre **todas** as frases exibidas sem marca no braço L2 das dez rodadas (3.004 frases) e confere cada sequência de algarismos do texto (17.972). Medido em 06/12/2026 com a régua B congelada.

| destino | ocorrências |
| --- | ---: |
| valor medido com fonte no corpus | 4.374 |
| valor medido **sem** fonte (violação) | **0** |
| excluído: citação `[n]` | 4.006 |
| excluído: parâmetro da pergunta | 3.265 |
| excluído: ano do corpus | 859 |
| excluído: rótulo (função 16, Anexo 02...) | 640 |
| excluído: colado em letras (arquivo, código) | 331 |
| excluído: ordinal | 151 |
| excluído: numeração de lista | 89 |
| excluído: referência legal | 3 |
| **sem destino** | **0** |

Além disso, todo número excluído por regra foi conferido contra as fontes: **o único tipo excluído cujo valor não está nas fontes é o número de citação** (1.056 casos, como "[12]"). Qualquer outro número excluído teria fonte mesmo se fosse lido como valor. Portanto, a afirmação "nenhum número sem fonte chegou ao leitor sem marca" vale para 100 % do texto exibido sem marca nas dez rodadas, e não depende de amostra. O que ela ainda pressupõe é que a régua B **leia** cada número como o leitor leria (escala, número cortado, separadores): é o que a leitura humana da camada 4 mede.
