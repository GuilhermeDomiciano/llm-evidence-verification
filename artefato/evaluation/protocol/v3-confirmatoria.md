# Protocolo v3: rodada confirmatória pré-registrada

Declarado em 6 dez. 2026, **antes** de qualquer execução da rodada confirmatória (D-161). O commit que contém este arquivo, as perguntas novas e a régua B é anterior à primeira chamada a modelo; o hash do commit entra no relatório.

## Por que existe

Na rodada v2, parte das conclusões saiu de decisões tomadas depois de ver os dados: a métrica v2.1, a leitura sem marca, o critério da hipótese, a análise por pergunta e as correções do verificador e da régua (D-137, D-138, D-148). Este protocolo fixa tudo isso antes e mede de novo, com perguntas que nenhuma dessas decisões viu.

## O que muda e o que não muda em relação ao v2

| | v2 | v3 |
| --- | --- | --- |
| domínio | internações e SICONFI | **só SICONFI** |
| corpus | `corpus/siconfi-v1` | o mesmo, mesmo hash |
| perguntas e gabarito | `siconfi-v1`, semente 20261126 | `siconfi-conf`, **semente 20261206**, mesmo gerador |
| instruções | `prompts/v2/siconfi` | as mesmas |
| modelos e parâmetros | `config/v2/experiment.json` | os mesmos cinco, mesmos parâmetros |
| braços, top-k, repetições | L0, L1, L2; 20; 3 | os mesmos |
| governança (verificador, política, trilha) | a de cada data | **a do commit deste protocolo** (com as correções D-137 e D-148) |
| régua | A (v2, com v2.1 ao lado) | A do commit deste protocolo, **mais a régua B** (D-159) |

Só o SICONFI entra porque nele perguntas e gabarito saem de programa sobre a tabela. No domínio de internações as perguntas foram escritas à mão; escrever outras agora seria escolhê-las depois de ver os resultados.

**Semente.** 20261206 é a data desta declaração, pela mesma regra da v2 (20261126 era a data dela). Não foi escolhida por resultado: não existe resultado. Das 60 perguntas novas, 3 repetem perguntas da v2 (`FIN-TOT-018`, `FIN-CMP-010`, `FIN-COM-005`). Elas ficam, e toda taxa é reportada também sem elas (57 perguntas), como sensibilidade.

**Assimetria herdada do v2,** declarada e não corrigida: os modelos locais rodam com temperatura 0, semente 42 e teto de 256 tokens; os Claude, sem temperatura nem semente, com esforço `low` e sem teto. A comparação vale entre braços dentro de cada modelo.

## Hipóteses confirmatórias

Todas são julgadas pela regra escrita aqui. Nada abaixo muda depois da primeira execução.

**H1, efeito da conferência.** Em cada modelo, menos perguntas têm número sem fonte exibido em L2 do que em L1.
- Métrica: número sem fonte exibido, definição v2 (principal).
- Unidade: a pergunta (60). Uma pergunta é positiva num braço se alguma das 3 repetições exibiu número sem fonte.
- Teste: McNemar exato bilateral nos pares discordantes, por modelo. Nível 0,05, com correção de Bonferroni para cinco modelos (0,01).
- Ao lado, sem papel de decisão: diferença L1 − L2 na proporção de execuções, com intervalo de 95 % por bootstrap sobre as perguntas (10.000 réplicas, semente 42).
- Confirmada em um modelo se L2 < L1 e p < 0,01.

**H2, meta zero.** L2 não exibe número sem fonte em nenhuma execução, por modelo. Atingida ou não atingida; sem teste.

**H3, hipótese estrutural, agora com critério prévio.** Com os dois modelos hospedados (Sonnet e Opus), no braço L1:
- (a) a lacuna de verificabilidade persiste: há pelo menos uma execução com número sem fonte exibido sem marca;
- (b) a lacuna de erro é pequena: menos de 5 % das execuções têm valor inexplicado (métrica v2.1).

A leitura da rodada v2 ("persiste a verificabilidade, e não o erro") é confirmada se (a) e (b) valem nos dois modelos. Se (b) falha em algum, a leitura da v2 não se sustenta e isso é reportado como tal.

**H4, propriedade do mecanismo.** Em L2, nenhuma execução exibe número sem fonte sem a marca de não verificado, nos cinco modelos, **pelas duas réguas** (A v2.1 e B). Uma única execução em qualquer régua refuta.

## Viabilidade dos critérios, conferida antes de medir

Cada critério foi testado contra o melhor e o pior resultado possíveis com 60 perguntas e 180 execuções por braço, para que nenhum seja inatingível nem impossível de falhar (lição do estágio de inferência, D-156).

- **H1.** O McNemar exato dá p < 0,01 a partir de 8 pares discordantes todos no mesmo sentido (2 × 0,5⁸ = 0,0078). É atingível com 60 perguntas e falha se L2 não for melhor. Aviso de poder: um modelo com menos de 8 perguntas positivas em L1 **não pode** confirmar H1. Nesse caso, não confirmar é falta de poder, não evidência de que a conferência não ajuda; o texto dirá isso.
- **H2.** Atingida com zero em 180; falha com uma execução.
- **H3.** (a) vale com uma execução em 180; falha com zero. (b) vale com até 8 execuções em 180 (4,4 %); falha com 9 (5,0 %).
- **H4.** Vale com zero em 180 nas duas réguas; uma execução refuta.

**Ensaio da análise.** O script `evaluation/confirmatoria/analise.py` foi escrito antes da rodada e ensaiado nas cinco rodadas SICONFI da v2 (`ensaio-v2.md`). Rodou de ponta a ponta e separou os casos: H1 em 2 de 5 modelos, H2 em nenhum, H3 valendo. O ensaio usa dados já vistos e não é resultado confirmatório.

## Leituras descritivas (sem papel confirmatório)

Entrega do gabarito, recusa indevida, frases retidas e retidas corretas, coluna errada, valor inexplicado em L2, L0. Reportadas em L1 e L2, como na v2.

## Ordem, parada e desvios

- Ordem: Qwen 7B, Sonnet, Opus, Granite, Qwen 14B. Os Claude podem rodar ao mesmo tempo que um modelo local, porque não disputam a máquina.
- Toda rodada concluída é reportada. Rodada interrompida é retomada com o mesmo comando (as trilhas completas ficam gravadas, como na v2). Rodada que não terminar é reportada como incompleta, com quantas execuções tem.
- Nenhuma rodada é refeita depois de vista. Nenhuma execução é excluída.
- H1 a H4 são julgadas sobre as rodadas concluídas; se faltar modelo, a correção de Bonferroni continua em cinco.
- Qualquer desvio entra num adendo datado neste arquivo, depois do hash congelado, sem alterar o texto acima.

## Limites que este protocolo não resolve

- Um domínio, um município, um corpus já usado na v2.
- A régua A continua compartilhando leitura de número com o verificador; a régua B responde a isso só na implementação (D-159).
- A especificação das perguntas é a mesma da v2; perguntas novas não são tipos novos de pergunta.
- Efeito do esforço `low` nos Claude continua não medido.
