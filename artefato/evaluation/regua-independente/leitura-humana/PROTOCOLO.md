# Leitura humana dos números (D-159, camada 4): protocolo

Escrito em 06/12/2026, **antes** do sorteio da amostra e antes de qualquer leitor ver um item. Depois do sorteio, este arquivo não muda; o que for decidido depois vai para uma seção nova, datada, no fim.

## 1. Objetivo

Medir a **taxa de leitura errada de números pela régua B**, que é a régua que mede o resultado do trabalho (ver `../ESPEC.md` e `../LEITURA.md`). As réguas A e B concordam em 99,6 % das execuções; o risco que sobra é as duas lerem errado do mesmo jeito, porque a especificação da B foi escrita pelo autor da A. Pessoas que não são o autor leem números sorteados e dizem como elas leem. A régua B é comparada com essa leitura.

## 2. Unidade e população

- **Unidade:** uma ocorrência de sequência numérica num texto exibido, tal como a régua B a recorta (`regua_b.classificar`): um `Numero` com posição de início e fim no texto.
- **População:** todas as ocorrências que a régua B lê nos textos `rendered_answer` dos braços **L1 e L2** das **dez rodadas da matriz** (lista `RUNS` em `../cobertura.py`).
  - registros: `artefato/evaluation/runs/<rodada>/records.jsonl`;
  - parâmetros da pergunta (regra 1): `../perguntas-sem-valor-alegado/<v1|siconfi-v1>.json` (a versão da seção 2 de `LEITURA.md`, que dá 99,6 % de concordância);
  - anos do corpus (regra 2): `regua_b.carregar_corpus` sobre `artefato/evaluation/corpus/<v2|siconfi-v1>`.
- O texto é normalizado em NFC antes de tudo (a régua B faz o mesmo), e as posições valem para o texto normalizado.
- Fontes (corpus e derivações) **não** entram: a leitura humana mede a leitura do número, não se ele tem fonte.

## 3. Estratos e tamanho da amostra

Amostra de **400 ocorrências**, semente **20261206** (`random.Random(20261206)`, um único gerador usado na ordem abaixo). Estratos definidos pela leitura da própria régua B:

| estrato | definição | n |
| --- | --- | ---: |
| E1 medido difícil | valor medido (motivo `None`) **e** pelo menos um de: escala (`mil`, `milhões`...), porcentagem, separador fora da notação brasileira, ponto que não é de milhar (como `4.8` ou `0.400`), ou pedaço de uma sequência que não se lê como um número só | 100 |
| E2 medido comum | valor medido que não está em E1 | 100 |
| E3 excluído por regra | motivo `regra N`; subestratos por regra | 150 |
| E4 ao acaso | sorteio simples entre **todas** as ocorrências da população que não saíram em E1 a E3 | 50 |

"Notação brasileira" é exatamente: só algarismos (`19486859`), ou algarismos com uma vírgula decimal (`14790157,37`), ou grupos de milhar com ponto e vírgula decimal opcional (`38.913.145,56`, `4.130`), exceto cabeça só de zeros com um ponto (`0.400`, que a régua lê como decimal).

**Alocação de E3.** Cada regra com 10 ou mais ocorrências recebe primeiro 10. O que falta para 150 é dividido entre todas as regras em proporção ao número de ocorrências (maiores restos), sem passar do total de ocorrências da regra. Regra com menos de 10 ocorrências recebe só a parte proporcional (pode ser 0); ela continua elegível em E4.

**Ordem do sorteio.** E1, E2, E3 (regras em ordem `regra 1`, `regra 2`, ..., `regra 11`), E4. Em cada estrato, `random.sample` sobre a lista das ocorrências em ordem fixa (rodada na ordem de `RUNS`, registro na ordem do arquivo, ocorrência na ordem do texto).

**Pesos.** Cada ocorrência tem uma probabilidade exata de inclusão:

    π = n_h / N_h + (1 − n_h / N_h) × 50 / (N − 350)

em que `h` é o estrato (ou subestrato de regra em E3) da ocorrência, `N_h` o seu tamanho na população, `n_h` o que foi sorteado nele, e `N` o tamanho da população. O segundo termo é a chance de sair em E4. O peso é `1/π`. Os `N_h`, `n_h`, π e pesos ficam registrados em `gabarito/sorteio.json`.

## 4. O que o leitor vê

Para cada ocorrência, um trecho de cerca de 160 caracteres do texto exibido, com **só a ocorrência sorteada** entre `⟦` e `⟧` (o recorte de algarismos da régua B, sem a palavra de escala nem o `%`, que ficam visíveis do lado de fora). Quebra de linha aparece como `↵`; trecho cortado aparece com `…`; quando o texto acaba no trecho, aparece `⟨fim da resposta⟩`.

A folha **não** revela: a leitura da régua B, o modelo, o braço, a rodada, o estrato, a pergunta. Os ids (`L001`...) são dados depois de embaralhar, e a ordem das linhas de cada folha é embaralhada de novo.

O leitor responde: **é valor medido? (sim/não)**; **qual valor?** (o número completo, sem separador de milhar, com vírgula decimal, já com a escala aplicada); **dúvida/observação**. As instruções (`kit/INSTRUCOES.md`) dão a definição de valor medido e seis exemplos resolvidos, tirados de `ESPEC.md`.

## 5. Leitores e lotes

- Três leitores humanos, um por lote (L-A, L-B, L-C). Cada lote tem 160 linhas: 120 ocorrências só dele e **40 ocorrências comuns aos três lotes**, sorteadas entre as 400, para medir a concordância entre leitores.
- Lote de origem: as 400 são divididas em três partes de 133, 133 e 134 (as 40 comuns ficam distribuídas entre elas). Para a medida principal, a leitura de cada ocorrência é a do leitor do seu lote de origem; as outras duas leituras das 40 comuns servem para o kappa e para a lista de discordâncias.
- Uma folha completa (`kit/FOLHA.json`, 400 linhas) existe para um leitor de IA, avaliado à parte e nunca misturado com os humanos.

## 6. Critério de concordância (declarado antes)

O leitor e a régua B **concordam** numa ocorrência se:

- os dois dizem que **não** é valor medido; ou
- os dois dizem que **é** valor medido **e** o valor numérico é o mesmo (comparação em `Decimal`, em módulo, com a escala aplicada, zeros à direita ignorados: `100,00` = `100`).

Qualquer outro caso é **discordância**, inclusive "sim" sem valor escrito e valor que não se consegue ler. Linha sem resposta em "é valor medido?" fica fora do denominador e é contada à parte.

A leitura do valor escrito pelo leitor é tolerante: aceita `R$`, `%`, espaços e as palavras de escala; vírgula é decimal; ponto seguido de grupos de exatamente três algarismos é milhar, outro ponto é decimal.

## 7. Medidas

- **Proporção de discordância**, com intervalo de Wilson a 95 % (z = 1,959964), por estrato (E1, E2, E3, E4) sem peso, e para a população com os pesos da seção 3 (estimador de razão de Hájek; o intervalo de Wilson usa o tamanho efetivo de Kish, `n_ef = (Σw)² / Σw²`).
- Com **zero discordâncias em 400**, o limite superior de Wilson é **0,951 %** (z²/(400 + z²) = 0,0095123). Por estrato, com zero discordâncias: E1 e E2 (n = 100) 3,70 %; E3 (n = 150) 2,50 %; E4 (n = 50) 7,13 %. O limite ponderado depende de `n_ef`, calculado no sorteio.
- **Kappa entre leitores** nas 40 comuns: kappa de Fleiss (três leitores) sobre a resposta completa (categoria "não" ou o valor lido) e sobre a resposta binária (sim/não); kappa de Cohen por par.
- Concordância de cada leitor com a régua B, por leitor.

## 8. Julgamento das discordâncias

Cada discordância é listada com o trecho (`gabarito/corrigir.py`) e julgada depois, por **mais de um leitor**, em uma de três classes: **erro da régua B**, **erro do leitor**, **caso ambíguo**. A taxa de leitura errada da régua B é a proporção de ocorrências julgadas "erro da régua B"; a proporção bruta de discordância (seção 7) é o seu limite superior. Ambíguos são relatados à parte, e a taxa é dada com e sem eles.

## 9. Régua A (opcional, registro)

Para cada ocorrência, `gabarito/CHAVE.json` guarda também os valores que a régua A (`asserted_values_v21`, código do artefato em 06/12/2026) lê no **texto inteiro**. A régua A não devolve posições: só dá para comparar **por valor** (a régua A tem, em algum lugar do texto, o valor que a B leu nesta posição?), não por posição.

## 10. Limites

- Leitores por **conveniência**: estudantes de computação próximos ao autor; não são amostra de nenhuma população de leitores.
- O trecho de 160 caracteres pode faltar contexto que o texto inteiro daria (por exemplo, se um número é ano ou contagem).
- A unidade é o recorte da régua B. Um número que a régua B não recorta (algarismo "sem destino") não entra; a camada 3 (`../LEITURA.md`, seção 5) mostrou que não há nenhum nas frases sem marca de L2, mas a população aqui inclui L1 e frases marcadas.
- O autor montou o kit com o assistente de IA; não lê nem preenche as folhas.

## 11. Registro do sorteio (06/12/2026, depois do texto acima, que não mudou)

Executado `sortear.py` (semente 20261206; rodá-lo de novo dá arquivos idênticos). Números completos em `gabarito/sorteio.json`.

| estrato | população N_h | sorteado | π (inclusão) |
| --- | ---: | ---: | ---: |
| E1 medido difícil | 156 | 100 | 0,6414 |
| E2 medido comum | 16.179 | 100 | 0,00722 |
| E3 excluído | 31.977 | 150 | por regra, abaixo |
| E4 ao acaso | 47.962 restantes | 50 | 50/47.962 = 0,00104 condicional |
| **total** | **48.312** (L1 24.689; L2 23.623) | **400** | |

E3 por regra (população → sorteado): regra 1, parâmetro da pergunta, 10.830 → 37; regra 2, ano, 3.466 → 19; regra 3, citação, 14.341 → 46; regra 4, lista, 534 → 11; regra 5, referência legal, 6 → 0; regra 6, rótulo, 1.458 → 14; regra 7, ordinal, 290 → 11; regra 9, colado em letras, 1.052 → 12. As regras 8, 10 e 11 não têm nenhuma ocorrência na população. E4 saiu com 16 de E2, 12 da regra 1, 19 da regra 3, 2 da regra 2 e 1 da regra 4.

Tamanho efetivo de Kish da amostra ponderada: 264,6. Com zero discordâncias, o limite superior de Wilson ponderado é **1,43 %**; sem peso, **0,951 %** (0,0095123).

Na amostra, 216 ocorrências a régua B lê como valor medido e 184 como excluídas. A régua A tem no texto o valor que a B leu em 172 das 216; das 44 que faltam, 42 estão em E1 (escala, separadores trocados, ponto decimal), que é onde `LEITURA.md` já mostrou que a A lê diferente, e 2 em E2. Isso é comparação por valor, não por posição, e não substitui a leitura humana.

## 12. Registro do julgamento (07/12/2026, antes de qualquer julgamento)

Os três lotes voltaram com 47 discordâncias primárias. O julgamento da seção 8 é cego quanto à origem: `julgamento/montar.py` mostra a leitura da régua B e a do leitor como "leitura 1" e "leitura 2", em ordem sorteada (semente 20261207), e o julgador escolhe entre "leitura 1 certa", "leitura 2 certa", "as duas erradas" e "não dá para decidir". Regras de agregação fixadas em `julgamento/julgar.py` antes de qualquer folha: "as duas erradas" conta como erro da régua B; ocorrência em que os julgadores divergem vira caso ambíguo e é listada; a taxa sai sem os ambíguos e com os ambíguos contados como erro da régua. Os julgadores não são os leitores dos lotes. A proposta de classificação escrita pela IA assistente fica em `julgamento/proposta-ia.json`, não é julgamento e não entra na taxa.
