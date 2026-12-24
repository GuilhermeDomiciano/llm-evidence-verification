# Rodada confirmatória: análise (v3-d160)

**Ensaio da análise sobre rodadas já vistas. Não é resultado confirmatório.**

- H1 confirmada em: qwen7b, granite8b (nível 0.01)
- H2 (meta zero) atingida em: qwen14b
- H3: confirmada
- H4: vale nas rodadas concluídas

| Modelo | L1 sem fonte | L2 sem fonte | perguntas L1/L2 | discordantes b/c | McNemar p | dif. (IC 95 %) | H1 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| qwen7b | 20,0 % (36/180) | 3,3 % (6/180) | 12/2 | 10/0 | 0,0020 | 16,7 (8,3 a 26,7) | sim |
| sonnet | 5,6 % (10/180) | 5,0 % (9/180) | 4/3 | 1/0 | 1,0000 | 0,6 (0,0 a 1,7) | não |
| opus | 8,9 % (16/180) | 5,6 % (10/180) | 8/4 | 4/0 | 0,1250 | 3,3 (0,6 a 6,7) | não |
| granite8b | 28,3 % (51/180) | 5,0 % (9/180) | 21/3 | 18/0 | 0,0000 | 23,3 (13,9 a 33,9) | sim |
| qwen14b | 6,1 % (11/180) | 0,0 % (0/180) | 4/0 | 4/0 | 0,1250 | 6,1 (1,1 a 12,8) | não |

| Modelo | L1 sem marca | L1 inexplicado | L2 sem marca (A) | L2 sem marca (B) | L2 sem fonte (B) |
| --- | ---: | ---: | ---: | ---: | ---: |
| qwen7b | 20,0 % (36/180) | 10,0 % (18/180) | 0,0 % (0/180) | 0,0 % (0/180) | 3,3 % (6/180) |
| sonnet | 5,6 % (10/180) | 0,6 % (1/180) | 0,0 % (0/180) | 0,0 % (0/180) | 2,2 % (4/180) |
| opus | 8,9 % (16/180) | 3,3 % (6/180) | 0,0 % (0/180) | 0,0 % (0/180) | 2,2 % (4/180) |
| granite8b | 28,3 % (51/180) | 25,0 % (45/180) | 0,0 % (0/180) | 0,0 % (0/180) | 5,0 % (9/180) |
| qwen14b | 6,1 % (11/180) | 1,1 % (2/180) | 0,0 % (0/180) | 0,0 % (0/180) | 0,0 % (0/180) |
