# Rodada confirmatória: análise (ensaio-v2)

**Ensaio da análise sobre rodadas já vistas. Não é resultado confirmatório.**

- H1 confirmada em: qwen7b, granite8b (nível 0.01)
- H2 (meta zero) atingida em: nenhum modelo
- H3: confirmada
- H4: pendente: falta a régua B

| Modelo | L1 sem fonte | L2 sem fonte | perguntas L1/L2 | discordantes b/c | McNemar p | dif. (IC 95 %) | H1 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| qwen7b | 16,7 % (30/180) | 1,7 % (3/180) | 11/1 | 10/0 | 0,0020 | 15,0 (6,7 a 23,9) | sim |
| sonnet | 5,0 % (9/180) | 2,8 % (5/180) | 3/3 | 1/1 | 1,0000 | 2,2 (-1,1 a 6,7) | não |
| opus | 11,1 % (20/180) | 5,0 % (9/180) | 11/6 | 8/3 | 0,2266 | 6,1 (1,1 a 11,7) | não |
| granite8b | 36,7 % (66/180) | 15,0 % (27/180) | 24/9 | 15/0 | 0,0001 | 21,7 (11,7 a 32,2) | sim |
| qwen14b | 9,4 % (17/180) | 1,7 % (3/180) | 7/1 | 6/0 | 0,0312 | 7,8 (2,2 a 15,0) | não |

| Modelo | L1 sem marca | L1 inexplicado | L2 sem marca (A) | L2 sem marca (B) | L2 sem fonte (B) |
| --- | ---: | ---: | ---: | ---: | ---: |
| qwen7b | 16,7 % (30/180) | 11,7 % (21/180) | 0,0 % (0/180) | n/d | n/d |
| sonnet | 5,0 % (9/180) | 0,6 % (1/180) | 0,0 % (0/180) | n/d | n/d |
| opus | 11,1 % (20/180) | 2,2 % (4/180) | 0,0 % (0/180) | n/d | n/d |
| granite8b | 36,7 % (66/180) | 33,3 % (60/180) | 0,0 % (0/180) | n/d | n/d |
| qwen14b | 9,4 % (17/180) | 4,4 % (8/180) | 0,0 % (0/180) | n/d | n/d |
