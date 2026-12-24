# Régua B: notas de implementação

Escrita a partir de `ESPEC.md` e dos arquivos de dados permitidos, sem ler a régua A, o verificador, os registros das rodadas nem os relatórios. Nenhum `records.jsonl` foi aberto nem processado; os testes usam registros sintéticos.

## (a) Pontos ambíguos da especificação e a decisão tomada

Leitura de número

1. **`4,130` (vírgula e três algarismos).** Leitura literal: vírgula separa decimal, vale 4,13. Não é tratado como milhar à inglesa.
2. **Ponto que não pode ser milhar (`0.4`, `10.5`, `1234.567`).** A especificação não cobre. Decisão: ponto decimal. Idem `0.400` (cabeça só de zeros).
3. **Várias vírgulas com grupos de três, sem centavos (`38,913,145`).** A regra de separadores trocados exige dois algarismos finais. Decisão: inteiro com milhar à inglesa, porque vírgula decimal não se repete. Idem `1,234,567.5` (vírgulas e um ponto final).
4. **Sequência que não é um número só (`1.2.3`).** Lê o maior prefixo que seja número e recomeça no grupo seguinte (`1.2` e `3`).
5. **Escala.** Só as cinco palavras da especificação, como palavra inteira, na mesma linha, com ou sem espaço (`2mil`). `trilhão`, `mi`, `bi`, `k` e `milhares` não são escala.
6. **`valores` repetidos.** Uma entrada por ocorrência no texto, na ordem; não deduplica. `sem_fonte` é a sublista na mesma ordem.

Exclusões

7. **Regra 1, parâmetro em texto.** Conta valor numérico e texto que é inteiro um número (`"10072207,64"`). Texto com mais coisa (`"10-14 (adolesc. precoce)"`) não exclui nada. A igualdade é numérica: `2.024` também é excluído quando o parâmetro é 2024.
8. **Regra 2, intervalo de anos.** Lida literalmente como "regra 2": cada extremo só é excluído se for ano do corpus. `2017-2054` deixa 2054 como valor. Ano seguido de `%` ou de escala não é ano.
9. **Regra 3.** Itens de até três algarismos, separados por vírgula, ponto e vírgula ou hífen (`[2-4]`); aceita `[^1]`. `[4130]` não é citação.
10. **Regra 4.** Um ou dois algarismos (ou `1.1.`), no começo da linha, depois de recuo ou marcação markdown, seguidos de `.` ou `)`, espaço e texto. `413. Esse valor` no começo da linha é valor.
11. **Regra 5.** `N/AAAA` com ano entre 1800 e 2100 é referência legal em qualquer lugar. `N/AA` só com N de três algarismos ou mais, ou depois de rótulo. `413/4130` e `1/12` são valores.
12. **Regra 6.** Rótulos da especificação, com e sem acento, singular e plural, mais `art.`, `§`, `decreto`, `portaria`, `resolução`, `emenda`, `inciso`, `parágrafo` e `nº` sozinho. Entre o rótulo e o número só espaço e, opcionalmente, `nº`/`n.`/`no`/`número`/`#`; depois de `lei` e semelhantes aceita qualificador (`Lei Complementar nº 101`). Dois-pontos e `=` não contam (`funcao=16` é lido, pela regra de `coluna=valor`). Depois de rótulo no plural a enumeração continua (`funções 10, 12 e 16`).
13. **Regra 8.** Só o valor 100 com o operador antes (`× 100`, `x 100`, `* 100`, `\times 100`). `100 × ...` com a constante na frente não é excluído. `**100**`, `*100*` e marcador de lista `* 100` são valor.
14. **Regra 9.** Colado é: letra imediatamente antes ou depois; sublinhado ligando a letra ou algarismo (`ano_2024`, mas `_4130_` em itálico é valor); letra-hífen-número (`CID-10`, `TOT-001`); número em pedaço de texto que termina em extensão de arquivo conhecida, que tem `://` ou `www.`, ou que começa por `/`, `./`, `~/`.
15. **Regra 10.** Exige travessão ou hífen entre o código e o nome; o código é inteiro sem separador, sem `R$` antes e sem algarismo antes. Sem limite de tamanho do código.
16. **Regra 11.** Datas: `dd/mm/aaaa`, `dd/mm/aa`, `dd.mm.aaaa`, `dd-mm-aaaa`, `aaaa-mm-dd` e por extenso com dia (`5 de março de 2031`). Mês e ano sem dia (`janeiro de 2054`) não é data aqui: o ano segue a regra 2.
17. **Regra 12.** A marca não tem algarismo; não há o que excluir. A frase marcada é lida como qualquer outra.

Fontes e registros

18. **"Todo número conta" no corpus.** Lido literalmente: sequências de algarismos dentro de hashes SHA-256, de endereços e de nomes de arquivo do corpus viram valores com fonte. Efeito: alguns números pequenos ganham fonte por acaso. Ver a observação abaixo.
19. **Arquivos `.json` do corpus.** Lidos pela estrutura (valores, textos e chaves), para escape `\uXXXX` não virar número. JSON inválido é lido como texto.
20. **Arquivos do corpus.** Percorre subdiretórios; ignora arquivos e pastas ocultos (nome começando por `.`) e arquivos que não são UTF-8.
21. **Anos do corpus.** Colunas `ano` e `exercicio` (nome exato, sem acento, sem diferença de caixa) dos `.csv`.
22. **Campos ausentes.** `rendered_answer` nulo vale texto vazio; `displayed` tem de ser verdadeiro; `marked_unverified` ausente vale falso; pergunta sem entrada em `questions.json` vale `parameters` vazio, com aviso na saída de erro.
23. **Resumo na saída padrão.** Tabela separada por tabulação, um braço por linha, em ordem alfabética.

Observação sobre a especificação (não alterada): o item 18 torna a leitura do corpus mais larga do que "números que o corpus registra" sugere. Se a intenção era excluir hashes e endereços, a especificação precisa dizer; a implementação seguiu a leitura literal.

## (b) Limites conhecidos do leitor

- Número por extenso (`dois mil`, `mil internações`) não é lido.
- Milhar separado por espaço (`19 486 859`) vira três números.
- Notação científica, frações unicode e algarismos não ASCII não são lidos.
- Hora (`14:30`) vira dois valores; data e hora ISO deixa a hora como valor.
- Arredondamento não é tolerado: `10,0%` não tem fonte se a derivação registra `10,01`. A igualdade é exata.
- Índice de linha em tabela markdown (`| 1 | 2008 | 4.130 |`) entra como valor.
- Faixa etária (`10-14`, `15 a 19 anos`) entra como valor; no corpus v2 esses números têm fonte.
- Regra 10: `4130 – Total` (inteiro sem separador, travessão, palavra com maiúscula) é excluído como código mesmo quando é uma contagem.
- Regra 5: `4130/2024` é excluído como referência legal mesmo quando é uma razão.
- Regra 6: `item 4130` é excluído mesmo quando o número é uma contagem; `código IBGE 1721000` não é excluído (há uma palavra entre o rótulo e o número).
- Regra 9: unidade colada (`5km`, `10h`) é excluída; `covid-19` é excluído.
- Regra 4: valor de um ou dois algarismos no começo da linha seguido de ponto e texto (`72. Esse total`) é excluído como numeração.

## Testes

`test_regua_b.py`: 70 testes (16 de aceitação, 47 de borda, 4 de fontes, avaliação e linha de comando com registros sintéticos, 3 de fumaça com os corpora reais). Passam em Python 3.14.6 (`uv run`) e em 3.9.6.
