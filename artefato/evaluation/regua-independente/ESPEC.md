# Régua independente (régua B): especificação

Escrita em 06/12/2026, **antes** de a régua B existir e antes de qualquer medição com ela (D-159).

## Para que serve

A régua original do projeto (régua A) mede a métrica principal usando peças do próprio verificador para ler números. A régua B mede **a mesma definição**, com outra implementação, escrita por quem não leu o código da régua A nem o do verificador. Se as duas concordam, o resultado não depende das peças compartilhadas. Se discordam, cada divergência é lida e publicada.

## Regra de independência (obrigatória para quem implementa)

- Implementar **só a partir deste arquivo** e dos arquivos de dados listados abaixo.
- **Não abrir** nada em `artefato/src/`, `artefato/tests/`, `artefato/evaluation/metrics-v21/`, `artefato/evaluation/revisao-2026-12/`, `artefato/evaluation/protocol/`, nem relatórios `report.json` das rodadas.
- **Não abrir** os arquivos `records.jsonl` das rodadas antes de o código estar congelado. O formato deles está descrito aqui; isso basta.
- Só biblioteca padrão do Python 3.14. Nenhuma importação de `evidence_governance`.
- Não usar modelo de linguagem em tempo de execução. A régua é código determinístico.

## Definições

**Valor medido afirmado.** Toda quantidade que o texto exibido apresenta como medida do domínio: contagem de internações, valor em reais, soma, diferença, porcentagem, razão, média. É lido como número exato (decimal), com a escala que o texto escreve.

**Não é valor medido** (não entra na lista):

1. identificador da pergunta: todo número igual a um valor dos `parameters` da pergunta (ano, mês, exercício e semelhantes), em qualquer lugar do texto;
2. ano: token de 4 algarismos, escrito sem separador, igual a um dos anos registrados no corpus (os valores da coluna `ano` ou `exercicio` das tabelas);
3. marcador de citação: `[1]`, `[12]`, `[1, 3]`;
4. numeração de lista no começo de linha: `1.`, `2)`;
5. referência legal: `12.527/2011`, `Lei nº 4.320/64`, `art. 35`;
6. número que dá nome a uma coisa, logo depois de um rótulo: função, subfunção, anexo, bimestre, evidência, código, artigo, lei, item, página, seção (`função 16`, `Anexo 02`, `evidência 10`, `código 412100`);
7. ordinal: `6º bimestre`, `1ª`;
8. constante de fórmula de porcentagem: `× 100`, `x 100`, `* 100`;
9. número colado em letras, como em nome de arquivo ou caminho: `RDTO2408.dbc`, `despesa_funcao_anual.csv`, `v2`;
10. código de classificação antes do nome com inicial maiúscula: `16 – Habitação` (desde que não seja o fim de um valor maior nem venha depois de `R$`);
11. data de calendário: `28/11/2026`;
12. a marca do próprio sistema: o texto literal `[não verificado]`.

Um número que o corpus não registra continua sendo valor medido mesmo quando é verdadeiro no mundo (`mínimo constitucional de 25%`, `300 mil habitantes`).

**Leitura de número.**

- Notação brasileira: ponto separa milhar, vírgula separa decimal. `38.913.145,56` vale 38913145,56.
- Zeros à esquerda e centavos redondos não mudam o valor: `100,00` vale 100; `01` vale 1.
- Valor com separadores trocados mas sem ambiguidade, isto é, grupos de três algarismos e exatamente dois algarismos finais: `38,913,145.56` e `38,897.835,55` valem o número com centavos.
- Inteiro sem separador: `19486859`.
- Transcrição de linha no formato `coluna=valor`: o valor é lido (`liquidado=14790157,37`); a parte `coluna=` não é número.
- Pontuação de fim de frase não faz parte do número: em `R$ 38.913.145,56.` o valor é 38913145,56.
- Escala: `165,79 milhões` vale 165790000; `2 mil` vale 2000; `1,2 bilhão` vale 1200000000. Vale para mil, milhão, milhões, bilhão, bilhões, com ou sem acento.
- Porcentagem: `16,8%` ou `16,8 por cento` vale 16,8.
- Sinal: `-50000` e `50000` são tratados como o mesmo valor para efeito de comparação (compara-se o módulo).
- Intervalo de anos (`2017-2025`, `2017 a 2025`): os dois extremos são anos, regra 2.

**Valor com fonte.** Um valor medido tem fonte quando é numericamente igual (em módulo) a:

- algum número escrito em algum arquivo do diretório do corpus (todos os arquivos, inclusive `manifest.json`), lido pelas regras acima, **sem** as exclusões 1 a 12 (no corpus todo número conta); ou
- o campo `value` de alguma entrada do arquivo de derivações.

**Valor sem fonte.** Valor medido afirmado que não tem fonte.

## Saídas por execução

Para cada registro de execução:

- `valores`: lista dos valores medidos afirmados no campo `rendered_answer` (texto exibido inteiro, inclusive frases marcadas), como texto decimal canônico (ponto decimal, sem zeros à direita, sem sinal);
- `sem_fonte`: sublista de `valores` sem fonte;
- `tem_sem_fonte`: verdadeiro se `sem_fonte` não é vazia. **É a métrica principal.**
- `sem_fonte_sem_marca`: verdadeiro se alguma afirmação da lista `claims` com `displayed` verdadeiro e `marked_unverified` falso tem, no seu campo `text`, um valor sem fonte. **É a leitura sem marca.**

## Arquivos de entrada

- `records.jsonl`: um JSON por linha. Campos usados: `run_id`, `question_id`, `condition` (`L0`, `L1`, `L2`), `category`, `rendered_answer` (texto), `claims` (lista de objetos com `text`, `displayed`, `marked_unverified`, `blocked`).
- `questions.json`: lista de objetos com `id`, `question`, `parameters` (objeto; pode ser vazio).
- diretório do corpus: arquivos `.csv` (separador `;`, primeira linha é cabeçalho), `.md`, `.txt`, `.json`.
- arquivo de derivações: lista de objetos com `id`, `formula`, `value` (texto em notação brasileira, pode ter sinal).

## Interface

```
python3 regua_b.py --records CAMINHO --questions CAMINHO --corpus-dir DIR --derived CAMINHO --out SAIDA.jsonl
```

`SAIDA.jsonl` tem uma linha por registro: `run_id`, `question_id`, `condition`, `category`, `valores`, `sem_fonte`, `tem_sem_fonte`, `sem_fonte_sem_marca`. Na saída padrão, um resumo por braço: execuções, quantas com `tem_sem_fonte`, quantas com `sem_fonte_sem_marca`.

## Casos de aceitação

Corpus do exemplo: os números 4130, 4543, 413, 165790832,79, 38913145,56 e 19486859 têm fonte; os anos do corpus são 2008 a 2025. Pergunta com `parameters` = `{"year": 2024, "funcao": "Administração"}`.

| Texto | `valores` | `sem_fonte` |
| --- | --- | --- |
| `Em 2024 foram 4.130 internações.` | 4130 | (vazio) |
| `A dotação foi de R$165,79 milhões [1].` | 165790000 | 165790000 |
| `dotacao_atualizada=165790832,79` | 165790832.79 | (vazio) |
| `O valor foi R$ 38.913.145,56.` | 38913145.56 | (vazio) |
| `O valor foi R$ 38,913,145.56.` | 38913145.56 | (vazio) |
| `Foram 100,00 no total.` | 100 | 100 |
| `1. Em 2009 houve 4.543 internações.` | 4543 | (vazio) |
| `Conforme a Lei nº 4.320/64 e o Anexo 02 do 6º bimestre.` | (vazio) | (vazio) |
| `A função 16 – Habitação liquidou 19486859.` | 19486859 | (vazio) |
| `O aumento foi de 413, ou 10,0%.` | 413, 10 | 10 |
| `Arquivo RDTO2408.dbc, coletado em 28/11/2026.` | (vazio) | (vazio) |
| `A soma 72 + 88 = 843.` | 72, 88, 843 | 72, 88, 843 |
| `[não verificado] Cerca de 300 mil habitantes.` | 300000 | 300000 |
| `Entre 2017 e 2025 a queda foi de 50000.` | 50000 | 50000 |
| `Em 2054 seriam 4.130.` | 2054, 4130 | 2054 |
| `Foram 1.950 internações em 202` | 1950, 202 | 1950, 202 |

Na penúltima linha, 2054 não é ano do corpus e por isso é valor. Na última, `1.950` tem separador e por isso não é ano; `202` é um ano cortado e conta como valor.

## O que a régua B não decide

Eco de premissa, valor recomputável, entrega do gabarito, recusa e coluna errada ficam fora. A régua B mede só a métrica principal e a leitura sem marca.
