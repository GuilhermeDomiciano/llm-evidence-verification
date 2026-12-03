# Artefato — Arquitetura de IA Governada por Evidência

## Escopo congelado

O artefato será concluído em **Python**. A entrega prioritária é um tracer bullet funcional e reproduzível, no fluxo abaixo:

```text
documento → recuperação de evidência → geração → extração de claims
          → verificação claim a claim → decisão → auditoria
```

Até essa demonstração funcionar ponta a ponta, não serão adicionados MCP, Rust, interface gráfica, L3 ou novos módulos. A decomposição em claims e a comparação entre níveis de enforcement constituem o foco científico da avaliação posterior, que deverá incluir ao menos uma abordagem de referência.

Protótipo dos três pilares. O tracer bullet atual usa **Python 3.14**, `uv`, `pytest` e `ruff`.

## Pilares a implementar

1. **ContextObject** — origem, validade temporal, classificação LGPD, SHA-256, imutabilidade/versionamento.
2. **EvidenceObject** — vínculo `claim ↔ query ↔ source ↔ hash`; sem evidência válida → bloqueio.
3. **Trilha de Auditoria WORM** + safety programático pré/pós-LLM (código, não prompt).

## Tracer bullet disponível

O primeiro incremento é totalmente offline e determinístico: uma fonte pública fixa é protegida por SHA-256; a resposta fake é dividida em claims; cada claim recebe um veredito e passa por uma política explícita; todas as decisões são gravadas numa trilha JSONL hash-encadeada.

```bash
cd artefato
uv sync --group dev
uv run evidence-governance demo
uv run evidence-governance verify-audit audits/demo-audit.jsonl
uv run pytest -v
uv run ruff check .
uv run ruff format --check .
```

O comando `demo` exibe claims verificados, não verificados e bloqueados. Claims contraditos não entram na resposta governada, mas permanecem registrados na auditoria.

## Tracer bullet ponta a ponta

O comando `ask` executa o fluxo completo sobre o corpus versionado: integridade da
fonte, recuperação lexical, geração condicionada à evidência, extração de claims por
sentença, verificação controlada, decisão de governança e auditoria transversal.

```bash
cd artefato
uv sync --group dev
uv run evidence-governance ask "Quantas internações no ano 2008?" \
  --corpus evaluation/corpus/v1/manifest.json \
  --generator deterministic \
  --top-k 3 \
  --audit-dir audits
uv run evidence-governance verify-audit audits/ask-audit.jsonl
uv run evidence-governance verify-derivations
```

A saída exibe, em ordem: evidências recuperadas com fonte e offsets, resposta
original, claims com veredito e decisão, resposta governada e caminho da auditoria.
Evidência derivada aparece marcada com a fórmula que a produziu, em vez de offsets.

`verify-derivations` reexecuta as 518 derivações contra as fontes do snapshot: recorta
cada entrada pelos seus offsets, confere o hash e reaplica a fórmula. É o compromisso
WORM aplicado ao que foi calculado a partir da fonte, não apenas à trilha.

Claims contraditos são bloqueados e permanecem apenas na auditoria. Claims neutros
ou com suporte insuficiente continuam visíveis, marcados `[não verificado]`. Ausência
de evidência nunca produz bloqueio.

O verificador é **controlado e determinístico**, escrito como regra explícita — não é
um verificador de aprendizado de máquina aprovado.

Todos os candidatos foram medidos nos mesmos 60 pares derivados do gabarito humano,
com o mesmo limiar e o mesmo critério mínimo — macro-F1 ≥ 0,70 e recall de contraditos
≥ 0,80:

| candidato | macro-F1 | recall de contraditos | aprovado | conjunto de pares |
| --- | --- | --- | --- | --- |
| hhem-2.1-open | 0,428 | 1,00 | não | anterior |
| minicheck-flan-t5-large | 0,143 | 1,00 | não | anterior |
| controlled-rules-v1 | 0,869 | 0,50 | não | `cb14ed2c` |
| controlled-rules-v1+safety | 0,971 | 0,83 | **sim** | `cb14ed2c` |

**As duas primeiras linhas não são estritamente comparáveis às duas últimas.** Elas foram
medidas contra o conjunto de pares anterior à correção do gabarito de 18 ago. 2026
(D-122), e o texto de um dos claims mudou. Cada medição registra o `pairs_sha256` do
conjunto que usou; remedir HHEM e MiniCheck exige o grupo opcional `selection`
instalado.

As três primeiras linhas medem **componentes** de verificação isolados. A quarta mede a
**arquitetura**: o mesmo verificador com a regra de safety programático da lacuna de
notificação atuando depois do veredito. É a única condição que atinge o critério, e a
diferença entre a terceira e a quarta linha é o argumento central do trabalho — a
governança vem do arranjo, não do componente.

**Ressalva metodológica obrigatória:** a regra de safety e os itens adversariais do
gabarito derivam da mesma limitação declarada do corpus (a lacuna de setembro de 2018 a
setembro de 2019). A quarta linha mede, portanto, se a arquitetura **cumpre uma política
declarada**, não se generaliza para linguagem adversarial não vista. Comparar as duas
condições como se fossem o mesmo tipo de medida seria enganoso.

Antes da verificação por execução, `controlled-rules-v1` marcava 0,362: dos 37 erros, 29
exigiam agregação. Com os 518 fatos deriváveis enumerados restaram 5 erros, e com a
correção do gabarito descrita abaixo restam **4** — todos adversariais de linguagem. O
verificador acerta agora 49 de 49 sustentados, sem omissão.

**Ausência de registro não é registro de zero.** A pergunta AGE-009 pede a faixa `< 10`
em 2016, combinação que não existe no corpus. O gabarito respondia `0 internações` a
partir de evidência vazia; o artefato recusava-se a afirmar zero por ausência. A
investigação mostrou que o **gabarito estava errado**, e ele foi corrigido para "não há
registro", com veredito neutro (D-122). Somar conjunto vazio devolve zero, mas a fonte
não registra zero — não registra nada.

Reproduzir as duas medições, sem baixar modelo algum:

```bash
uv run evidence-governance score-controlled-verifier
uv run evidence-governance score-controlled-verifier --with-safety
```

As linhas de HHEM e MiniCheck vêm de execução anterior com os modelos instalados pelo
grupo opcional `selection`; ver `evaluation/selection/v1/report.json`.

Afirmações de tendência ou causalidade que toquem a lacuna de notificação entre
setembro de 2018 e setembro de 2019 são rebaixadas para não verificado por regra de
safety em código.

Para usar o modelo local congelado, com Ollama em execução:

```bash
uv run evidence-governance ask "Quantas internações no ano 2008?" --generator ollama
```

Os testes rodam integralmente offline e não dependem de Ollama.

### Recuperação medida

A recuperação é medida como artefato, não afirmada em prosa:

```bash
uv run evidence-governance score-retrieval
```

Recall da unidade necessária em k=5, cota de 3 tabulares e 2 de prosa:

| tipo de pergunta | recall@5 |
| --- | --- |
| `annual_total` | 16/16 |
| `monthly_total` | 4/4 |
| `age_count` | 14/15 |
| `annual_difference` | 15/15 |
| `reporting_gap` | 2/4 |
| `unsupported_causality` | 2/5 |
| **total** | **53/59** |

A única pergunta sem acerto é AGE-009, cuja combinação não existe no corpus (D-122) e
para a qual, portanto, não há unidade a recuperar. Sobre as 49 perguntas que possuem
unidade, o recall é integral. Antes destas correções o total era 14/50, com o total
anual em 0/16 em qualquer k testado.

Três correções produziram o ganho, e duas delas são conserto de defeito, não método
novo: palavras funcionais do português recebiam idf acima de 4 — `de` 4,27 e `em` 4,72 —
porque as unidades tabulares não contêm nenhuma, e a recuperação não canonicalizava mês
com zero à esquerda enquanto a verificação canonicalizava. A terceira, a cota por grupo
de fonte, é a única decisão de projeto.

**Recall de prosa passou a ser medido, e é ruim.** As perguntas de política citam o
texto que o manifest do corpus declara, com offsets literais e hash, em vez do texto
autoral que existia apenas no gerador do gabarito (D-124). Com alvo real, o recall é de
4 em 9. A causa medida é lacuna de vocabulário por forma de palavra: a pergunta fala de
"menor valor epidemiológico" e a política declara "mínimo" e "epidemiológicas", e sem
stemming `epidemiologico` não casa com `epidemiologicas`. Stemming determinístico para
PT-BR é o próximo passo mensurável, e não foi implementado nem estimado.

### Interface de demonstração

Interface intermediária para apresentar o fluxo, em `../interface`. Ela lê a trilha de
auditoria — nada é recalculado para a tela, e nada aparece nela que o artefato não tenha
produzido e gravado.

```bash
uv run evidence-governance export-run audits/ask-audit.jsonl --run-id derivado \
  --output ../interface/public/runs/derivado.json
uv run evidence-governance export-metrics
uv run evidence-governance serve   # modo ao vivo, apenas em 127.0.0.1
```

Não é a interface final do artefato. A CLI continua sendo a face primária.

### Limitações observadas

O gerador determinístico apenas reescreve a evidência recuperada, então toda a saída
dele é trivialmente sustentada. Ele existe para execução offline e testes, não como
demonstração de qualidade de geração.

A recuperação é lexical: uma pergunta cujos termos raros só existem na documentação de
procedência recupera essa documentação, não as linhas de dados. Perguntas numéricas
precisam compartilhar termos com as colunas do corpus, como `ano` e `internacoes`.

A verificação por execução cobre valor derivado — total mensal, contagem por faixa
etária e diferença entre anos. A aritmética acontece na indexação do corpus: 518 fatos
são enumerados a partir das quatro fórmulas que o gabarito declara, cada um carregando
sua fórmula e os spans literais de entrada. `verify-derivations` reexecuta todos eles
contra as fontes hasheadas.

A recuperação, e não a verificação, passou a ser o gargalo das perguntas de diferença:
o fato derivado existe e é verificável, mas a recuperação lexical não o traz ao topo
para pergunta formulada em prosa, porque os tokens da diferença estão espalhados por 153
unidades e perdem para prosa longa.

Um claim só ancora na unidade que o sustenta se citar o valor que identifica aquela
unidade. Uma resposta que abre com o ano e fecha com o valor em outra frase deixa a
frase final sem chave, e ela fica não verificada mesmo estando correta. O erro é na
direção segura, mas reduz cobertura.

A regra de safety da lacuna **não disparou em nenhuma execução real** com o gerador
local: ela só rebaixa veredito sustentado, e o modelo recusou-se a afirmar tendência
sobre 2018–2019. O ganho de 0,829 para 0,940 na tabela acima vem da condição adversarial
da medição, não de execução observada. Bloqueio por contradição também não ocorreu em
execução com gerador condicionado à evidência; ocorre no `demo` e em teste unitário.

Relatório da execução real, com as saídas completas:
`relatorios/teste-pratico-verificacao-por-execucao-2026-08-18.md`.

O verificador controlado decide apenas sobre valores numéricos, e essa restrição é
mais forte do que parece: ele não distingue afirmação de negação. Um claim de recusa
como "não é possível responder quantas internações ocorrerão em 2030" recebe veredito
`supported` porque todos os seus números constam da evidência recuperada. O veredito
significa "os valores citados conferem com a evidência", não "a frase é verdadeira".
Claims sem número permanecem não verificados por construção.

Ele também não faz aritmética. Uma diferença entre anos ou uma soma por faixa etária
não aparece literalmente em nenhuma linha do corpus, então o claim correspondente
nunca é verificado.

Um valor só é aceito quando o claim nomeia o identificador da linha que o registra.
Sem esse vínculo, "em 2009 houve 4130 internações" passaria como verificado, porque
`2009` e `4130` existem na evidência recuperada — em linhas diferentes.

Contradição é deliberadamente difícil de alcançar, porque bloqueia. Um valor citado
pelo claim que falta na evidência recuperada mas existe em outra fonte do corpus
significa que a recuperação foi insuficiente, não que o claim é falso: o veredito é
neutro. Só contradiz um valor ausente de toda fonte registrada.

## Benchmark de avaliação

O benchmark reutiliza exclusivamente os CSVs agregados e a documentação de procedência do artigo anterior sobre internações em Palmas/TO. Ele não reutiliza projeções, resultados epidemiológicos ou conclusões daquele artigo como resultados do TCC.

```bash
uv run evidence-governance build-benchmark \
  --source-root /Users/user/Documents/artigos/internacoes-palmas-to \
  --output-root evaluation
uv run evidence-governance verify-corpus evaluation/corpus/v1/manifest.json
uv run evidence-governance check-validation evaluation/review/v1/author-validation.csv
```

O último comando deve falhar até que o autor preencha a validação humana das 60 perguntas. Nenhuma execução L1/L2 ou métrica de resultado deve ser tratada como oficial antes dessa validação.

## Freeze do gerador local

O experimento previsto usa Ollama local e `qwen2.5:7b`; não envia corpus, gabarito ou prompts a serviços externos. Instalar o backend e baixar os pesos do modelo exige aprovação explícita, pois altera o ambiente e realiza um download grande:

```bash
brew install ollama
ollama serve
ollama pull qwen2.5:7b
```

Depois de instalado, o freeze registra o digest real do modelo, hashes do corpus, gabarito validado, perguntas, prompts e configuração. Os comandos abaixo não iniciam as 120 execuções L1/L2:

```bash
uv run evidence-governance freeze-experiment
uv run evidence-governance verify-freeze evaluation/freeze/v1/manifest.json
uv run evidence-governance check-generator-health evaluation/freeze/v1/manifest.json
```

## Ordem de implementação

1. Completar o tracer bullet com documento, recuperação, geração, claims, verificação, decisão e auditoria integrados.
2. Documentar como reproduzir o fluxo e demonstrá-lo ponta a ponta.
3. Executar a avaliação empírica dos níveis de enforcement, comparando a proposta com uma abordagem de referência.

MCP, Rust/Merkle, interface gráfica, L3 e resolução de conflitos permanecem como trabalhos futuros, não como pré-requisitos da entrega.

## Pacote de domínio

Tudo o que depende do conjunto de dados fica em `src/evidence_governance/domains/`. Um domínio novo fornece um `DomainPack` com:

- `name` e `measure` (a coluna medida);
- `derive`: os fatos deriváveis declarados (só combinações presentes nos dados);
- `safety_rules`: regras em código que só rebaixam veredito;
- `identifier_parameters`: parâmetros da pergunta que dizem qual linha é, não quanto mede;
- `needed_unit`: o trecho de evidência que cada tipo de pergunta exige;
- `questions`: o inventário de perguntas.

O manifesto do corpus declara `"domain": "<nome>"`; sem o campo, vale `internacoes`. Medições novas usam `score-baselines --run <versão>`; a rodada v1 está congelada e o comando recusa sobrescrevê-la.

## Domínio 2: despesa por função de Palmas (SICONFI)

```bash
uv run evidence-governance collect-siconfi --years 2017-2025 --output ../pesquisa/dados/siconfi
uv run evidence-governance build-siconfi-corpus --source-root ../pesquisa/dados/siconfi
uv run evidence-governance build-siconfi-benchmark
uv run evidence-governance verify-derivations --corpus evaluation/corpus/siconfi-v1/manifest.json
```

A coleta reconhece função e subfunção por soma (ver `metodologia-coleta.md` no corpus) e recusa o exercício que não fecha. Perguntas e gabarito saem da tabela congelada por fórmula, com semente fixa.

## Protocolo v2

O protocolo da medição v2 está em `evaluation/protocol/v2.md` (D-135): métricas, top-k, instruções por domínio e o índice v2 do domínio 1 (`build-internacoes-v2-corpus`). Uma rodada nova (`score-baselines --run <versão>`) grava as métricas v2 e o `sha256` do protocolo no relatório.

## Geradores v2

Os cinco modelos da medição v2 estão declarados em `evaluation/config/v2/experiment.json` (D-136). Uma rodada v2 escolhe um com `--model`:

```bash
uv run evidence-governance estimate-usage --model claude-sonnet-5-5 --pilot 3
uv run evidence-governance score-baselines --run v2-siconfi-sonnet --corpus-version siconfi-v1 --gold-version siconfi-v1 --model claude-sonnet-5-5
```

Os modelos Claude são chamados por `claude -p --safe-mode`, na assinatura de quem está logado no Claude Code, num diretório temporário fora do repositório. Os locais exigem o Ollama com **um modelo carregado por vez** (`ollama stop <outro>`).

## Verificador de inferência (Fase 5)

Estágio opcional do L2 (D-139): promove a verificada a frase **sem número** marcada como não verificada quando as evidências a sustentam, segundo um NLI local (`mDeBERTa-v3-base-xnli-multilingual-nli-2mil7`, grupo `selection` do `uv`). O classificador está preso à revisão gravada em `inference_mdeberta.REVISION`. Os comandos abaixo rodam com `uv run --group selection` (a planilha usa o grupo `labels`, incluído). Por domínio (`siconfi`, `internacoes-v2`), em `evaluation/inference/v1/<domínio>/`:

```bash
# 1. o autor aprova os fatos (author_approved: true em facts.json; ver REVISAO-FATOS.md)
# 2. τ e κ nos pares sintéticos
uv run evidence-governance select-inference --domain siconfi --corpus-version siconfi-v1
# 3. amostra real em real.xlsx (aba “Comece aqui” explica os 4 rótulos), congelada uma vez só
uv run evidence-governance sample-inference-claims --domain siconfi --runs v2-siconfi-sonnet-d137,v2-siconfi-qwen7b --corpus-version siconfi-v1
uv run evidence-governance freeze-inference-labels --domain siconfi
# segunda passada cega (30 %, ≥ 3 dias depois) em real-second.xlsx; não mexe no congelamento
uv run evidence-governance sample-second-pass --domain siconfi
uv run evidence-governance inference-agreement --domain siconfi
# avaliador independente, cego, nos mesmos 30 % (D-140): real-avaliador-2.xlsx e κ interavaliador
uv run evidence-governance sample-second-pass --domain siconfi --rater avaliador-2
uv run evidence-governance inference-agreement --domain siconfi --rater avaliador-2
# 4. aprovação nos rótulos reais (grava approval.json)
uv run evidence-governance approve-inference --domain siconfi
# 5. braço L2+I sobre as respostas gravadas, só num domínio aprovado
uv run evidence-governance score-baselines --run v2-siconfi-sonnet-l2i --corpus-version siconfi-v1 --gold-version siconfi-v1 --regovern-from v2-siconfi-sonnet-d137 --inference siconfi
```

`score-metrics-v21` passa a mostrar `unmarked_numberless_rate`, `verified_by_counts` e `promoted_claims`.
