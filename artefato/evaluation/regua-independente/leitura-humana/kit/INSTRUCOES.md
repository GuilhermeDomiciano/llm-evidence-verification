# Leitura de números: instruções

Obrigado por ajudar. São respostas escritas por programas de computador sobre dados públicos (internações em hospitais, gastos de prefeitura). Em cada linha da folha há um trecho de uma resposta, e **um número está entre ⟦ e ⟧**. Leia só esse número.

Não existe resposta "certa" que você precise adivinhar: queremos saber **como você lê**. Leve uns 30 segundos por linha. Não consulte ninguém nem outra ferramenta.

## O que você responde

1. **É valor medido? (sim/não)**
   - **sim**: o número é uma quantidade que a resposta afirma sobre os dados: quantas internações, quantos reais, uma soma, uma diferença, uma porcentagem, uma média.
   - **não**: o número só serve para identificar ou numerar alguma coisa: ano, data, número de citação como `[12]`, número de item de lista, número de lei ou artigo, nome de código ou de função (`função 16`, `Anexo 02`), ordinal (`6º`), número dentro de nome de arquivo.
2. **Qual valor?** Só se respondeu "sim". Escreva o número **completo**, como você entende que ele vale:
   - sem ponto de milhar e com **vírgula** para decimais: `38913145,56`;
   - se vier uma palavra como **mil, milhões, bilhões** logo depois, aplique: `165,79 milhões` → `165790000`;
   - se vier **%**, escreva só o número: `16,8%` → `16,8`;
   - sem sinal de menos.
3. **Dúvida/observação**: livre. Se ficou em dúvida, diga por quê (mesmo que tenha respondido).

## Exemplos resolvidos

| trecho | é valor medido? | qual valor? |
| --- | --- | --- |
| `a dotação foi de R$ ⟦165,79⟧ milhões` | sim | 165790000 |
| `houve um total de ⟦4.8⟧ ⟨fim da resposta⟩` (resposta cortada) | sim | 4,8 |
| `conforme a evidência [⟦12⟧]` | não | |
| `em ⟦2022⟧ foram 4.130 internações` (o ano) | não | |
| `a função ⟦16⟧ – Habitação liquidou...` | não | |
| `um aumento de ⟦16,8⟧%` | sim | 16,8 |

## Sinais no trecho

- `↵` é uma quebra de linha no texto original.
- `…` no começo ou no fim: o trecho continua, foi cortado para caber.
- `⟨fim da resposta⟩`: a resposta acabou ali (às vezes no meio de uma frase).
- Se o mesmo número aparece duas vezes no trecho, só vale o que está entre ⟦ e ⟧.

Ao terminar, salve a planilha com o seu lote no fim do nome do arquivo (por exemplo, `FOLHA-L-A-preenchida.xlsx`) e devolva. Não escreva o seu nome na folha.
