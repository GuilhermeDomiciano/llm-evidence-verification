# Como contribuir

Este repositório é um TCC que foi feito para ser continuado: outro aluno pega o artefato, escolhe uma extensão e a leva adiante como TCC próprio. As regras abaixo são as que sustentaram a defesa do trabalho original. Elas valem para quem chega.

Leitura de entrada:

- [`README.md`](README.md): o que é o projeto e por onde começar;
- [`artefato/README.md`](artefato/README.md): comandos do artefato e o que cada medição mostrou;
- [`docs/como-estender.md`](docs/como-estender.md): passo a passo para domínio novo, modelo novo, métrica nova e rodada pequena;
- [`docs/cardapio-tccs-filhos.md`](docs/cardapio-tccs-filhos.md): extensões que cabem num TCC;
- [`pesquisa/decisoes.md`](pesquisa/decisoes.md): o caderno de bordo, com toda decisão já tomada.

## 1. Toda decisão vai para o caderno de bordo

Decisão de método, escopo, stack, protocolo ou métrica entra em `pesquisa/decisoes.md` antes de virar código ou texto, no formato usado desde a D-001:

```markdown
## Decisão D-NNN — Título curto
**Data:** AAAA-MM-DD · **Etapa:** ...

**Decisão:** o que foi decidido.
**Justificativa:** por quê, com o número medido que levou a isso.
**Alternativas consideradas:** o que foi descartado e por quê.
**Trade-offs:** o que se perde.
**Exige aval do orientador:** SIM ou NÃO.
```

Use o próximo número livre (a última decisão registrada hoje é a D-146). Decisão não se apaga: se mudar de ideia, registre uma nova que cite a anterior, como a D-143 fez com a D-140.

O ciclo de trabalho também vira narrativa em `relatorios/passo-a-passo-*.md`: fizemos X, esbarramos em Y com estes números, analisamos A, B e C, escolhemos B por este motivo, os números viraram Z, e isso expôs W. Cada elo leva o número de antes e o de depois.

## 2. R-IA-06: nada inventado

- Número só entra em texto, tabela ou relatório se o artefato o produziu de fato. Sem medição, sem número.
- Comando citado em documentação precisa existir no código (`artefato/src/evidence_governance/cli.py`) e ter sido rodado.
- Referência só é citada com status validado em `pesquisa/referencias.md` (URL ou DOI acessado de fato). Memória e slide não contam como fonte.
- O que falta confirmar fica marcado como `[A VERIFICAR]` ou `[REQUER AVAL DO ORIENTADOR]`.

## 3. Achado negativo é resultado

Bug encontrado, limitação medida, métrica que não pôde ser calculada e alternativa descartada entram no registro com o mesmo peso de um ganho. Exemplos do próprio projeto: o verificador neural reprovado nos dois domínios, a regra da v2.1 que comia o fim de valores e subiu uma taxa de 2,8 % para 12,8 % (D-138), o gabarito que respondia zero onde a fonte não registrava nada (D-122). Um teste que fixa um comportamento indesejado como achado (por exemplo, `test_finding_an_amount_from_the_wrong_column_of_the_same_row_is_also_verified`) diz isso no próprio nome e na docstring.

## 4. O v1 congelado e o protocolo v2 não se tocam

- `artefato/evaluation/runs/v1/` e as trilhas em `artefato/audits/baselines/` são a rodada publicada. O comando `score-baselines --run v1` é recusado por código, e `tests/acceptance/test_v1_regression.py` reconstrói o relatório v1 das trilhas e compara com o publicado.
- `artefato/evaluation/protocol/v2.md`, `artefato/evaluation/config/v2/experiment.json` e `artefato/evaluation/prompts/v2/` entram no `sha256` do protocolo gravado em cada rodada v2 (D-135). Editar qualquer um muda o hash das rodadas novas. Métrica nova vai em arquivo e versão próprios, ao lado da anterior (D-138). Detalhes em [`docs/como-estender.md`, parte (c)](docs/como-estender.md#c-métrica-nova-ou-alterada-sem-quebrar-o-v1-e-o-protocolo-v2).
- Corpus, perguntas e gabarito congelados têm `sha256` no manifesto e não são regenerados sem `--force` e sem D-NNN.

## 5. Testes antes de PR

```bash
cd artefato
uv run pytest -q        # roda offline; não depende de Ollama nem de rede
uv run ruff check .
uv run ruff format --check .
```

Ou, da raiz, `./setup.sh test`. A suíte precisa estar verde antes de abrir PR. Código novo chega com teste; código que muda um comportamento medido chega com o teste que mostra a mudança.

## 6. Modelos e dados

- Nenhum corpus, gabarito ou prompt é enviado a serviço externo sem decisão registrada. Os modelos locais rodam pelo Ollama em `localhost`; os modelos Claude, pelo Claude Code na assinatura de quem roda (D-136).
- Medição longa com modelo local: em primeiro plano, com o computador na tomada, e um modelo carregado por vez.
- Dados novos entram com `metodologia-coleta.md` e data da coleta.

## 7. Estilo

PT-BR direto, norma ABNT na monografia, citações autor-data. Python 3.14 com `uv`, `pytest` e `ruff` (linha de 100 colunas).
