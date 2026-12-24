# Protocolo: utilidade percebida das respostas (L1 contra L2)

Redigido em 6 dez. 2026, **antes** do sorteio das perguntas e antes de qualquer
avaliador ver o material. Este arquivo e o diretório `gabarito/` **não** são
entregues ao avaliador: ele recebe somente o diretório `kit/`.

## 1. Por que este estudo existe

Um revisor apontou que "faltou avaliação de utilidade". A avaliação do trabalho
mede o que o artefato garante (o que exibe, marca e retém), não se a resposta
que sai dele serve a quem lê. Este estudo é uma primeira medida, pequena e
declaradamente limitada, de **percepção** de leitores.

## 2. Pergunta do estudo

Diante da mesma pergunta, um leitor prefere, para decidir, a resposta do braço
L1 (recupera e cita) ou a do braço L2 (o artefato: exibe, marca "[não
verificado]" ou retém)? Em qual das duas ele consegue dizer quais números foram
conferidos? A marca atrapalha a leitura?

## 3. Material

- **Rodadas:** só as do modelo Claude Sonnet, `v2-internacoes-sonnet-d137` e
  `v2-siconfi-sonnet-d137`, **repetição 1**.
- **Perguntas:** 20, sendo 10 por domínio. Só perguntas **respondíveis**
  (`expected_claim_type` igual a `supported`, o que exclui a categoria
  `adversarial`). Cada domínio tem 50 perguntas respondíveis em três categorias
  (`totals` com 20; as outras duas com 15 cada). A amostra é **estratificada por
  categoria**, proporcional com maior resto: 4 de `totals` e 3 de cada uma das
  outras duas.
- **Par:** para cada pergunta, a resposta L1 e a resposta L2 da mesma rodada e
  repetição, ambas pelo campo `rendered_answer` de `records.jsonl`, sem edição.
  A resposta L2 aparece como o leitor a veria: com as marcas "[não verificado]"
  e **sem** as afirmações retidas (o artefato retira a afirmação retida da
  resposta, sem aviso no texto).
- **Cegamento:** as duas respostas aparecem como "Resposta A" e "Resposta B",
  em ordem sorteada, sem dizer qual é qual. A ordem é balanceada: em 10 pares A
  é L1, em 10 pares A é L2.

## 4. Sorteio

Semente 20261206, em um único gerador `random.Random(20261206)` do Python,
consumido nesta ordem fixa:

1. para cada domínio, na ordem `internacoes` depois `siconfi`, e para cada
   categoria respondível em ordem alfabética: ordenar os `id` das perguntas e
   tirar a cota com `rng.sample`;
2. `rng.shuffle` das 20 perguntas; a ordem resultante vira P01 a P20;
3. `rng.shuffle` de uma lista com dez `L1` e dez `L2`; o elemento i diz qual
   braço é a "Resposta A" do par i.

## 5. O que o avaliador recebe (diretório `kit/`)

`INSTRUCOES.md` e `FOLHA.xlsx` (os pares e os campos de resposta na mesma
planilha). `FOLHA.json` traz os mesmos pares e campos, para leitura por
programa. Nada além disso: nem `records.jsonl`, nem a chave, nem este protocolo.

## 6. Perguntas ao avaliador, por par

| Campo | Pergunta | Resposta |
|---|---|---|
| `decidir` | Qual resposta você usaria para tomar uma decisão? | A / B / tanto faz |
| `confianca_A`, `confianca_B` | Quanto você confiaria em cada resposta para decidir? | 1 (nada) a 5 (totalmente) |
| `conferidos` | Em qual resposta você sabe dizer quais números foram conferidos? | A / B / nas duas / em nenhuma |
| `clareza_A`, `clareza_B` | Quão clara é cada resposta? | 1 (confusa) a 5 (muito clara) |
| `marca_atrapalha` | A marca "[não verificado]" atrapalha a leitura? | 1 (não atrapalha) a 5 (atrapalha muito); "sem marca" se o par não tem marca |
| `inicio`, `fim` | Hora de início e de fim do par | HH:MM |
| `comentario` | Livre, opcional | texto |

## 7. Análise (fixada antes de qualquer resposta)

`gabarito/corrigir.py` troca A/B pelo braço real usando `gabarito/CHAVE.json` e
agrega, por avaliador e no conjunto, no total e por domínio:

- proporção de pares em que o avaliador decidiria com L1, com L2 ou tanto faz;
- proporção de pares em que sabe dizer os números conferidos em L1, em L2, nas
  duas, em nenhuma;
- média de confiança e de clareza por braço, e a diferença L2 menos L1;
- média de "a marca atrapalha", só nos pares em que a resposta L2 tem marca;
- tempo mediano por par;
- as mesmas proporções em separado para os pares em que a resposta L2 teve
  alguma afirmação retida e para os pares em que A era L2 e em que A era L1
  (checagem de efeito de posição).

A análise é **descritiva**. Com poucos avaliadores, não há teste de hipótese nem
intervalo de confiança. Respostas em branco ficam fora do denominador e são
contadas à parte.

## 8. Formato JSON alternativo

Uma folha pode ser devolvida em JSON, com o mesmo conteúdo da planilha:

```json
{
  "avaliador": "avaliador-1",
  "pares": {
    "P01": {
      "decidir": "A",
      "confianca_A": 4,
      "confianca_B": 2,
      "conferidos": "A",
      "clareza_A": 4,
      "clareza_B": 5,
      "marca_atrapalha": 2,
      "inicio": "14:00",
      "fim": "14:03",
      "comentario": ""
    }
  }
}
```

`decidir`: `A`, `B` ou `tanto faz`. `conferidos`: `A`, `B`, `nas duas` ou
`em nenhuma`. `marca_atrapalha`: 1 a 5 ou `sem marca`.

## 9. Avaliadores

Amostragem não probabilística por conveniência. Identificados por papel
(avaliador-1, avaliador-2, avaliadora-3), nunca por nome.

## 10. Limites declarados

- **Poucos avaliadores, escolhidos por conveniência**: estudantes de computação
  próximos ao autor. Não representam o público que decidiria com esses dados
  (gestor de saúde, analista de finanças públicas) e podem querer agradar.
- **Mede percepção, não decisão real.** Ninguém decide nada com consequência; o
  estudo não mede se a decisão tomada com L2 seria melhor.
- **Cegamento parcial.** A marca "[não verificado]" só existe em L2 e a
  formatação das duas respostas difere (L2 sai em texto corrido). Quem conhece o
  projeto reconhece o braço. O sorteio de A/B tira o efeito de posição, não o
  reconhecimento.
- **Retenção é invisível ao leitor.** A resposta L2 não avisa que retirou uma
  afirmação; o avaliador não vê o que foi retido. O estudo mede a resposta como
  ela é entregue hoje.
- **L1 e L2 são gerações diferentes** do mesmo modelo para a mesma pergunta: as
  respostas diferem também no texto bruto, não só no tratamento do artefato.
- **Um modelo, uma repetição, 20 perguntas respondíveis.** Nada se generaliza
  para os outros modelos da matriz nem para perguntas adversariais, que são onde
  a retenção mais aparece.
- **Leitor não confere fonte.** O avaliador julga a resposta pelo texto; não
  recebe os arquivos-fonte.

## 11. Reprodução

```
cd artefato
uv run python evaluation/utilidade/montar_kit.py        # monta kit/ e gabarito/CHAVE.json
uv run python evaluation/utilidade/gabarito/corrigir.py folha-1.xlsx folha-2.xlsx   # ou .json
```
