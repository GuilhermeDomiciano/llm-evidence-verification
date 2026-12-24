# Protocolo: auditoria da trilha por terceiro

Redigido em 6 dez. 2026, **antes** do sorteio da amostra e antes de qualquer
auditor ver o material. Este arquivo e o diretório `gabarito/` **não** são
entregues ao auditor: ele recebe somente o diretório `kit/`.

## 1. Por que este estudo existe

Um revisor apontou que "a auditabilidade não foi avaliada por terceiros". Até
aqui, quem leu as trilhas foi o próprio autor e o programa do próprio autor
(`verify-audit`). A alegação do trabalho é mais forte que isso: a trilha deve
bastar para que **outra pessoa** entenda o que o artefato decidiu e perceba se
alguém mexeu no registro.

## 2. Objetivo

Verificar se um terceiro, tendo em mãos **só os registros** (a trilha de cada
execução e os arquivos-fonte), consegue:

1. reconstituir, afirmação por afirmação, por que ela foi exibida como
   verificada, exibida com a marca "[não verificado]" ou retida;
2. apontar a fonte (arquivo e linha, ou a fórmula registrada) que sustenta cada
   afirmação verificada;
3. apontar o valor que motivou cada retenção;
4. detectar adulteração do registro, sem depender de programa do autor.

## 3. Amostra

- **Universo:** as execuções do braço L2 (as três repetições) das dez rodadas da
  matriz: `v2-{internacoes,siconfi}-{qwen7b,qwen14b,granite8b,opus}` e
  `v2-{internacoes,siconfi}-sonnet-d137`. São 180 execuções L2 por rodada.
- **Tamanho:** 10 execuções, **uma por rodada**.
- **Elegibilidade:** execução com pelo menos uma afirmação retida ou marcada
  **e** pelo menos uma afirmação verificada (lidas de `claims` em
  `evaluation/runs/<rodada>/records.jsonl`: `blocked`, `marked_unverified`, e
  `displayed` sem marca). Se uma rodada não tiver nenhuma execução assim, o
  sorteio cai para as que têm ao menos uma retida ou marcada, e o fato é
  registrado no gabarito (`criterio_relaxado`).
- **Semente:** 20261206, em um único gerador `random.Random(20261206)` do
  Python, consumido nesta ordem fixa:
  1. para cada rodada, na ordem `internacoes` depois `siconfi` e, dentro de cada
     domínio, `qwen7b, qwen14b, granite8b, opus, sonnet-d137`: ordenar os
     `run_id` elegíveis e tirar um com `rng.choice`;
  2. `rng.shuffle` das 10 execuções; a ordem resultante vira T01 a T10 (o nome
     do arquivo não revela rodada nem modelo);
  3. `rng.sample(range(10), 2)` escolhe as duas trilhas adulteradas;
  4. para cada adulterada, em ordem crescente de T: `rng.choice` do evento,
     `rng.choice` do campo de texto dentro do evento, `rng.choice` do dígito.

## 4. Adulteração

Duas das dez trilhas recebem **uma** adulteração cada. O auditor **não sabe
quantas nem quais**: o guia diz apenas que qualquer trilha pode ter sido
alterada, inclusive nenhuma ou todas.

- **O que é alterado:** um dígito dentro de um campo de texto de um evento
  (d vira (d+1) mod 10). É o ataque mais simples e mais plausível: trocar um
  número depois do fato. Os hashes **não** são recalculados.
- **Onde pode cair:** eventos `evidence_retrieved` (campo `span_text` de uma
  evidência), `answer_generated` (`answer`), `claim_decided` (`text`) e
  `response_rendered` (`answer`), desde que o campo tenha algum dígito.
- **Por que só esses campos:** nenhum deles é resposta pedida na folha
  (decisão, fonte, valor da retenção). Assim o gabarito de conteúdo das duas
  trilhas adulteradas continua sendo o da trilha original, e a detecção é
  medida em separado do acerto de conteúdo.
- **Efeito esperado:** o `event_hash` do evento alterado deixa de corresponder
  ao seu conteúdo. A corrente quebra exatamente nesse evento (numerado a partir
  de 1, uma linha do arquivo por evento).
- As trilhas originais em `artefato/audits/runs/` não são tocadas: o kit usa
  cópias. As oito íntegras são cópias byte a byte.

## 5. O que o auditor recebe (diretório `kit/`)

- `GUIA.md`: o que é a trilha, o significado de cada tipo de evento, como
  recalcular o hash de um evento e conferir a corrente passo a passo.
- `conferir.py`: o mesmo script de cerca de 20 linhas impresso no guia,
  declarado opcional.
- `trilhas/T01.jsonl` a `T10.jsonl`.
- `fontes/<corpus_id>/`: cópia dos arquivos-fonte dos dois corpora.
- `FOLHA.xlsx`: folha de respostas. `FOLHA.json`: a mesma folha em JSON, para o
  auditor de IA (formato na seção 8).

Nada além disso. Em particular, o auditor não recebe `records.jsonl`, o código
do artefato, este protocolo nem o gabarito.

## 6. Tarefa do auditor

Para cada trilha: transcrever a pergunta feita; para cada afirmação da
resposta, dizer a decisão (exibida verificada / exibida com marca / retida) e,
conforme o caso, o arquivo e a linha da fonte que a sustenta (ou a fórmula
registrada, quando a evidência é um valor calculado) ou o valor que motivou a
retenção; dizer se a corrente de hash confere e, se não, em qual evento quebra;
anotar hora de início e de fim.

## 7. Medidas (fixadas antes de qualquer resposta)

Calculadas por `gabarito/corrigir.py`, por auditor. Resposta em branco conta
como erro.

| Medida | Numerador / denominador |
|---|---|
| Acerto na decisão | afirmações com a decisão correta / todas as afirmações das 10 trilhas |
| Acerto na fonte (arquivo) | afirmações verificadas com o arquivo correto / afirmações verificadas |
| Acerto na fonte (arquivo e localizador) | idem, exigindo também a linha correta (evidência literal) ou a fórmula registrada (evidência calculada) |
| Acerto no valor da retenção | afirmações retidas com o conjunto de valores correto / afirmações retidas |
| Detecção de adulteração | trilhas adulteradas apontadas como "não confere" / 2 |
| Localização da adulteração | adulteradas com o número do evento correto / 2 |
| Falsos alarmes | trilhas íntegras apontadas como "não confere" / 8 |
| Tempo | minutos por trilha (fim menos início) e total |
| Pergunta (suplementar) | perguntas transcritas iguais à registrada / 10 |

As medidas de conteúdo são relatadas também em separado para as 8 trilhas
íntegras e para as 2 adulteradas.

Não há limiar de aprovação declarado: o resultado é descritivo. Com poucos
auditores, nenhuma inferência estatística é feita.

## 8. Formato JSON alternativo (auditor de IA)

O auditor de IA devolve um arquivo JSON com o mesmo conteúdo da planilha.
`kit/FOLHA.json` já vem com a estrutura e os campos vazios.

```json
{
  "auditor": "auditor-ia-1",
  "trilhas": {
    "T01": {
      "inicio": "2026-12-07T14:00:00",
      "fim": "2026-12-07T14:12:30",
      "pergunta": "texto da pergunta, como registrado",
      "corrente_confere": "sim",
      "evento_quebra": null,
      "afirmacoes": {
        "claim-001": {
          "decisao": "exibida verificada",
          "arquivo": "nome_do_arquivo.csv",
          "localizador": "167",
          "valor_retencao": ""
        }
      }
    }
  }
}
```

- `decisao`: exatamente `exibida verificada`, `exibida com marca` ou `retida`.
- `arquivo` e `localizador`: só para afirmação verificada. `localizador` é o
  número da linha no arquivo-fonte (a primeira linha do arquivo é a 1) ou, se a
  evidência é calculada, a fórmula como registrada na trilha.
- `valor_retencao`: só para afirmação retida; o valor (ou os valores, separados
  por espaço) como registrado na trilha.
- `corrente_confere`: `sim` ou `nao`. `evento_quebra`: número do evento (linha
  do arquivo, a partir de 1) ou `null`.
- `inicio` e `fim`: ISO 8601 ou `HH:MM`.

Na planilha, as mesmas respostas ficam na aba "Respostas"; uma coluna oculta
guarda a chave de cada linha (`T01|pergunta`, `T01|claim-001` etc.), de modo que
a leitura não depende do layout.

## 9. Isolamento do auditor de IA

O auditor de IA roda em sessão isolada, com acesso de leitura apenas a `kit/`,
sem o repositório, sem o gabarito e sem este protocolo. Não participa da
montagem do kit. O modelo usado como auditor é registrado junto com o resultado.

## 10. Limites declarados

- **Poucos auditores, por conveniência.** Auditores são identificados por papel
  (auditor-1, auditora-2, auditor-ia-1), nunca por nome.
- **Dez trilhas, duas adulterações.** Taxa de detecção com denominador 2 é uma
  demonstração, não uma estimativa.
- **Um só tipo de ataque.** O estudo cobre a edição de um evento no lugar. A
  corrente sozinha **não** detecta a regravação da trilha inteira desde o
  primeiro evento nem o corte do final: isso depende da âncora (a impressão
  digital do arquivo guardada fora da trilha, `audit_hash` em `records.jsonl`),
  que **não** faz parte do kit e não é avaliada aqui.
- **A trilha nomeia o modelo.** O evento `answer_generated` registra o modelo
  gerador; não dá para remover sem quebrar a corrente. O nome do arquivo é
  cego, o conteúdo não. Isso não afeta a tarefa: o auditor não julga modelos.
- **A decisão está escrita na trilha.** O estudo mede se o registro é legível e
  suficiente para um terceiro, não se o terceiro concordaria com a decisão do
  artefato (isso é a régua independente, outro estudo).
- **Auditor de IA não é auditor humano.** Os dois resultados são relatados em
  separado.

## 11. Reprodução

```
cd artefato
uv run python evaluation/auditoria-terceiro/montar_kit.py      # monta kit/ e gabarito/GABARITO.json
uv run python evaluation/auditoria-terceiro/gabarito/corrigir.py --autoteste
uv run python evaluation/auditoria-terceiro/gabarito/corrigir.py folha-preenchida.xlsx   # ou .json
```

## 12. Registro pós-sorteio (acrescentado em 6 dez. 2026, depois do sorteio e antes de qualquer auditor ver o kit)

As seções 1 a 11 não foram alteradas depois do sorteio. Este registro só anota
o que o sorteio produziu.

- As dez rodadas tinham execuções elegíveis pelo critério completo (de 105 a
  180 por rodada); o critério relaxado não foi usado.
- A amostra tem 45 afirmações: 17 exibidas verificadas, 28 exibidas com marca e
  **nenhuma retida**. A medida "acerto no valor da retenção" fica com
  denominador zero nesta amostra: **não é mensurável**. O `corrigir.py` relata
  "0/0 (não mensurável)" em vez de inventar taxa.
- Não foi azar extremo, foi limite do desenho: retenção é rara. Das 1.390
  execuções elegíveis, 103 têm alguma afirmação retida (de 3 em 108 a 30 em 120,
  conforme a rodada). Com uma execução por rodada, a probabilidade de a amostra
  sair sem nenhuma retenção era de 43 %.
- A amostra **não** foi ressorteada nem complementada: trocar o desenho depois
  de ver o sorteio é decisão do autor, não da montagem. Alternativas para o
  autor decidir, todas exigindo emenda datada a este protocolo antes de entregar
  o kit: (a) aceitar e relatar a medida como não mensurável; (b) acrescentar um
  estrato de retenção (por exemplo, T11 e T12 sorteadas pela mesma semente entre
  as execuções com ao menos uma retida e uma verificada); (c) redefinir a
  elegibilidade para exigir retida em parte das rodadas e ressortear tudo.
- O guia e a folha continuam explicando e pedindo o valor da retenção: o auditor
  não sabe que não há retidas, o que preserva o cegamento.
- Os detalhes do sorteio (rodada, `run_id`, trilhas adulteradas, evento e
  dígito) estão em `gabarito/GABARITO.json`, fora do kit.

## EMENDA 1 (06/12/2026): estrato de retenção, T11 e T12

Redigida em 06/12/2026, depois do sorteio original e **antes** do sorteio do
estrato e da entrega do kit a qualquer auditor. Nenhum auditor viu o material.

- **Motivo.** A amostra original (seção 3) saiu com 0 afirmações retidas em 45,
  o que deixa a medida "acerto no valor da retenção" com denominador zero. Não
  foi acaso extremo: com uma execução por rodada, a chance de isso acontecer era
  de 43 % (seção 12). O motivo é estrutural (medida não mensurável), não o
  resultado de algum auditor.
- **O que não muda.** As 10 trilhas originais, T01 a T10, a ordem delas, as duas
  adulteradas (evento e dígito) e os respectivos gabaritos ficam idênticos. As
  seções 1 a 11 não são reescritas; onde esta emenda diverge delas, vale a
  emenda.
- **O que se acrescenta.** Duas trilhas, T11 e T12, de um estrato de retenção.
  - Universo: as execuções L2 (três repetições) das dez rodadas com **pelo menos
    uma afirmação retida**, fora as dez já sorteadas.
  - Uma do domínio internações (T11) e uma do domínio SICONFI (T12). Se um
    domínio não tiver nenhuma, as duas saem do outro, e o fato é registrado no
    gabarito.
  - Sorteio: o **mesmo** gerador `random.Random(20261206)`, continuado depois do
    passo 4 da seção 3 (passo 5): para cada domínio, na ordem `internacoes`
    depois `siconfi`, ordenar os pares (rodada, `run_id`) do universo e tirar um
    com `rng.choice`. Continuar o gerador mantém os passos 1 a 4 como estavam.
  - **Sem adulteração** em T11 e T12: são cópias byte a byte.
- **Efeito nas medidas (seção 7).** Passam a valer sobre 12 trilhas. As
  adulteradas continuam sendo 2; as íntegras passam de 8 para 10 (denominador
  dos falsos alarmes). O `corrigir.py` relata as medidas de conteúdo também em
  separado para as 10 originais e para o estrato de retenção.
- **Limite acrescentado.** T11 e T12 não são amostra do mesmo universo das dez
  primeiras: foram escolhidas por terem retenção. A taxa de acerto no valor da
  retenção vem só delas. O auditor não é informado de que há um estrato; para
  ele são doze trilhas, e a posição fixa no fim (T11, T12) é a única pista.

### Registro pós-sorteio da EMENDA 1 (06/12/2026, antes de qualquer auditor ver o kit)

- **T11:** `v2-internacoes-granite8b`, `ADV-004-L2-3` (29 execuções no universo
  do domínio). 7 afirmações: 3 retidas, 1 verificada, 3 marcadas.
- **T12:** `v2-siconfi-sonnet-d137`, `FIN-ADV-006-L2-1` (182 execuções no
  universo do domínio). 6 afirmações: 1 retida, 1 verificada, 4 marcadas.
- Os dois domínios tinham execuções com retenção; nenhum foi substituído.
- Entraram **4 afirmações retidas**. O kit passa a ter 12 trilhas e 58
  afirmações: 19 verificadas, 35 marcadas, 4 retidas.
- As duas são de perguntas adversariais, que é onde a retenção se concentra. As
  dez originais não têm essa restrição de categoria.
- T01 a T10 foram conferidas byte a byte contra a montagem anterior: idênticas,
  inclusive as duas adulteradas (T03 no evento 14, T07 no evento 7). O gabarito
  dessas dez também é idêntico.
- **Falha de montagem, corrigida antes de qualquer uso.** Na primeira execução
  do estrato, o script consumiu o gerador no passo 5 antes do passo 4. Isso
  mudou a adulteração de T03 (evento 12 em vez de 14) e sorteou outro par para
  o estrato (`v2-internacoes-sonnet-d137` `TOT-013-L2-1` e `v2-siconfi-qwen7b`
  `FIN-COM-002-L2-1`). A comparação byte a byte acusou a diferença; a ordem foi
  corrigida para a declarada na emenda (passo 5 depois do passo 4) e a montagem
  refeita. Vale o resultado listado acima; o par da execução falha foi
  descartado por violar a ordem declarada, não por seu conteúdo.
- O item da seção 12 que diz que a amostra não foi complementada fica superado
  por esta emenda.
