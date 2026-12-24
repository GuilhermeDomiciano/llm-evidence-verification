# Protocolo v4: configuração final do artefato e comparador que calcula antes

**Estado: RASCUNHO de 23 dez. 2026. Nada foi medido.** Passa a valer quando for congelado num *commit* anterior à primeira chamada a modelo e, de preferência, publicado no repositório público antes disso, para que a data possa ser conferida por terceiros. Exige aval do orientador (D-167, D-168).

## Por que existe

A rodada confirmatória (v3) refutou a H4. As duas correções que vieram depois (rejeição de número malformado e ligação do valor à célula) só foram vistas nas respostas em que os defeitos foram achados. Além disso, nenhuma rodada comparou a arquitetura com um sistema que calcula por código e deixa ao modelo só a redação. Esta rodada responde às duas faltas.

## O que muda em relação ao v3

| | v3 | v4 |
| --- | --- | --- |
| corpus, instruções, modelos, parâmetros, top-k, repetições | | os mesmos |
| perguntas e gabarito | `siconfi-conf`, semente 20261206 | `siconfi-final`, **semente 20261223**, mesmo gerador |
| governança | a de 6 dez., sem ligação à célula | **a do *commit* deste protocolo** (configuração final, D-160) |
| braços | L0, L1, L2 | os mesmos, **mais CF** (calcula antes) |

A semente é a data desta declaração. Das 60 perguntas, 8 já apareceram: `FIN-TOT-007`, `FIN-TOT-017`, `FIN-TOT-020` e `FIN-ADV-004` na v2, e `FIN-TOT-004`, `FIN-TOT-017`, `FIN-TOT-019` e `FIN-ADV-009` na v3 (a `FIN-TOT-017` nas duas, 7 distintas). Elas ficam, e H1 e H3 são reportadas também sem elas.

## O braço CF

O modelo recebe a pergunta e a descrição da tabela (funções, colunas e anos, sem nenhum valor) e escreve um plano em JSON: uma célula, o total de um ano, uma diferença ou "sem dado". O código executa o plano na tabela congelada. O modelo redige a resposta a partir do fato calculado. O braço não lê os parâmetros da pergunta nem o gabarito. Plano inválido vira "sem dado", sem nova tentativa. Código: `evaluation/compute_first.py`; execução: `evaluation/calcula-antes/rodar_cf.py`.

Limite declarado: as operações do plano foram escritas por quem conhece os tipos de pergunta do gerador. O CF é, portanto, um comparador forte neste conjunto, e não uma estimativa de como um sistema desses se sairia com perguntas livres.

## Hipóteses

- **H1, efeito da conferência.** Em cada modelo, menos perguntas têm número sem fonte exibido em L2 do que em L1. McNemar exato bilateral por pergunta (positiva se alguma das 3 repetições exibiu), nível 0,01 (Bonferroni, 5 modelos). Confirmada se L2 < L1 e p < 0,01.
- **H2, marca.** Em L2, nenhuma execução exibe número sem fonte sem a marca, nos cinco modelos, pelas duas réguas. Uma execução em qualquer régua refuta.
- **H3, comparador.** Em cada modelo, a entrega do gabarito difere entre CF e L2. Unidade: as 50 perguntas respondíveis; a pergunta conta como entregue se as 3 repetições entregam. McNemar exato bilateral, nível 0,01. A direção não é prevista. Se o CF entregar mais, o texto dirá que calcular antes é melhor neste tipo de pergunta.

Ao lado, sem decisão: número sem fonte no CF contra L2, recusa indevida, valor inexplicado, frases retidas, planos inválidos, planos errados e, em L2, frases verificadas com valor de outra célula.

## Viabilidade

- H1 e H3 precisam de ao menos 8 pares discordantes no mesmo sentido (2 × 0,5⁸ = 0,0078). Modelo com menos de 8 perguntas positivas em L1 não pode confirmar H1; não confirmar, nesse caso, é falta de poder.
- H2 vale com zero em 180 por modelo e cai com uma execução.
- O gabarito é alcançável pelo CF: no ensaio sem modelo, com planos perfeitos, ele entregou 150 de 150.

## Ordem, parada e desvios

- Locais: Qwen 7B, Granite, Qwen 14B, com a máquina na tomada. Hospedados: Sonnet e Opus.
- Toda rodada concluída é reportada, a interrompida é retomada, nenhuma é refeita depois de vista e nenhuma execução é excluída.
- Faltando modelo, a correção de Bonferroni continua em cinco.
- Desvio entra em adendo datado, sem alterar o texto congelado.

## O que este protocolo não resolve

Um domínio e um município; o mesmo corpus e os mesmos tipos de pergunta; gabarito gerado por programa, sem recálculo por outra pessoa; nenhum teste da marca com quem usa esses dados.
