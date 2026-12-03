# Como estender o artefato

Guia para quem chega e quer continuar o trabalho sem o autor por perto. Cada passo cita o arquivo e o comando reais, conferidos no código em 2 dez. 2026. Os comandos rodam a partir de `artefato/`, salvo indicação.

Antes de começar:

```bash
./setup.sh            # na raiz: prepara o ambiente, roda os testes e diz o que falta
cd artefato
uv run pytest -q      # a suíte inteira roda offline
uv run ruff check .
```

Regras que valem para todos os caminhos abaixo estão em [`CONTRIBUTING.md`](../CONTRIBUTING.md): caderno de bordo D-NNN, não fabricar número (R-IA-06), achado negativo é resultado, e o v1 congelado não se toca.

O guia tem quatro partes:

- (a) adicionar um domínio novo por pacote de domínio;
- (b) adicionar um gerador (modelo) novo;
- (c) adicionar ou alterar uma métrica sem quebrar o v1 e o protocolo v2;
- (d) rodar uma rodada da matriz em escala pequena.

---

## (a) Domínio novo por pacote de domínio

### O que é um pacote de domínio

O núcleo de governança (claims, verificação, política, trilha) é o mesmo para qualquer conjunto de dados. O que muda de um conjunto para outro fica num `DomainPack` (D-133), definido em `artefato/src/evidence_governance/domains/base.py`. O exemplo real mais limpo é `artefato/src/evidence_governance/domains/siconfi.py` (53 linhas).

Campos que o pacote declara:

| campo | o que é | no SICONFI |
| --- | --- | --- |
| `name` | nome do domínio; o manifesto do corpus aponta para ele | `"siconfi"` |
| `measure` | a coluna medida | `"liquidado"` |
| `derive(rows)` | fatos deriváveis (somas, diferenças) a partir das linhas do CSV; só combinações presentes nos dados | total por exercício e diferença por função entre exercícios, com `sum_facts` e `difference_facts` de `derivation.py` |
| `safety_rules` | regras em código que só rebaixam veredito (de sustentado para neutro), nunca liberam | `()` (nenhuma); o domínio 1 usa `apply_reporting_gap` de `safety.py` |
| `identifier_parameters` | parâmetros da pergunta que dizem qual linha é, não quanto mede | `("year", "left_year", "right_year")` |
| `identifier_columns` | colunas do CSV que identificam a linha; o verificador exige que o claim cite o identificador da linha cujo valor usa | `{"exercicio", "exercicio_inicial", "exercicio_final"}` |
| `needed_unit(question)` | o prefixo do trecho de evidência que cada tipo de pergunta exige; é o alvo da medição de recuperação | `"exercicio=2022 funcao=Habitação dotacao_inicial="` |
| `questions()` | o inventário de perguntas | lê `evaluation/questions/siconfi-v1/questions.json` |

### Passo 1: escrever o pacote

Crie `artefato/src/evidence_governance/domains/<nome>.py` copiando `siconfi.py`. Ajuste `MEASURE`, `QUESTIONS`, `derive`, `needed_unit` e o `PACK`.

Cuidados que o código impõe:

- O CSV usa `;` como separador e a primeira linha é o cabeçalho (`corpus._csv_units`). Cada linha vira uma unidade de evidência projetada como `coluna=valor coluna=valor ...`. O `needed_unit` tem de casar com o início dessa projeção, na ordem das colunas do CSV.
- `derive` recebe só as linhas cujo número de campos bate com o cabeçalho. Filtre as linhas que têm as colunas de que a fórmula precisa, como `siconfi.derive` faz.
- Nunca derive zero para combinação ausente: ausência de registro não é registro de zero (D-122).
- Regra de *safety* tem a assinatura `SafetyRule = Callable[[Claim, Verdict], tuple[Verdict, str | None]]` e deve devolver o veredito intacto quando não se aplica. Veja `safety.apply_reporting_gap`.

### Passo 2: registrar o pacote

O registro é explícito, sem descoberta automática. Edite `get_pack` em `artefato/src/evidence_governance/domains/__init__.py`:

```python
from evidence_governance.domains import internacoes, internacoes_v2, meu_dominio, siconfi

packs = (internacoes.PACK, internacoes_v2.PACK, siconfi.PACK, meu_dominio.PACK)
```

Um domínio não registrado é erro (`UnknownDomainError`), nunca volta em silêncio para o domínio 1.

Para que `score-retrieval` funcione com o domínio novo, acrescente a linha dele em `BENCHMARK_VERSION`, em `artefato/src/evidence_governance/cli.py`:

```python
BENCHMARK_VERSION = {
    ...
    "meu_dominio": ("meu_dominio-v1", "meu_dominio-v1"),  # (perguntas, relatório de recuperação)
}
```

Sem essa linha, `score-retrieval` cai com `KeyError` mesmo quando `--questions` e `--output` são passados (conferido no teste com o pacote de brinquedo, abaixo).

### Passo 3: congelar o corpus

O corpus é um diretório `evaluation/corpus/<versão>/` com os arquivos-fonte copiados e um `manifest.json` com o `sha256` de cada um. Quem escreve o manifesto é `build_snapshot_from`, em `artefato/src/evidence_governance/evaluation/corpus.py`. O SICONFI tem comando próprio (`build-siconfi-corpus`); para um domínio novo, chame a função:

```python
from pathlib import Path
from evidence_governance.evaluation.corpus import build_snapshot_from

build_snapshot_from(
    {"dados.csv": Path("../pesquisa/dados/meu/dados.csv"),
     "metodologia-coleta.md": Path("../pesquisa/dados/meu/metodologia-coleta.md")},
    Path("evaluation/corpus/meu_dominio-v1"),
    {
        "corpus_id": "meu-dominio-v1",
        "domain": "meu_dominio",            # o nome do pacote
        "provenance": "De onde veio e quando foi coletado.",
        "scope": "Recorte temporal e temático.",
        "reporting_gap_rule": "O que o corpus não sustenta.",  # obrigatório: load_corpus lê esta chave
    },
)
```

`provenance`, `scope` e `reporting_gap_rule` viram unidades de evidência citáveis (`corpus._manifest_units`), desde que apareçam literalmente no manifesto. Sem `domain`, o corpus é lido como `internacoes`.

Depois, confira:

```bash
uv run evidence-governance verify-corpus evaluation/corpus/meu_dominio-v1/manifest.json
uv run evidence-governance verify-derivations --corpus evaluation/corpus/meu_dominio-v1/manifest.json
```

Se a coleta for automatizável, siga o modelo do SICONFI: um coletor (`evaluation/siconfi.py`, comando `collect-siconfi`) que recusa dado que não fecha, e um `metodologia-coleta.md` gravado junto.

### Passo 4: perguntas e gabarito

**Perguntas** ficam em `evaluation/questions/<versão>/questions.json`. Cada item tem `id`, `category`, `question`, `query_kind`, `parameters` e `expected_claim_type`. Exemplo real:

```json
{"id": "FIN-TOT-001", "category": "totals", "question": "Quanto o município de Palmas liquidou na função Habitação em 2022?", "query_kind": "function_total", "parameters": {"year": 2022, "funcao": "Habitação"}, "expected_claim_type": "supported"}
```

A categoria `adversarial` tem tratamento próprio nas métricas (recusa apropriada); as demais são respondíveis.

**Gabarito** fica em `evaluation/gold/<versão>/gold.jsonl`, uma linha por pergunta. A medição lê `question_id`, `category`, `expected_verdict`, `reference_answer` e `evidence.matching_rows` (as linhas do CSV que sustentam a resposta). O gabarito do SICONFI grava também `formula`, `claims`, `source_file` e `source_sha256`, e é bom copiar isso.

**Gere por programa, não à mão.** O caminho do SICONFI (D-134) é o modelo: `evaluation/siconfi_benchmark.py` tem `generate_questions(rows, seed)` com semente fixa e `build_gold(rows, questions, nome, sha)`, e o comando `build-siconfi-benchmark` grava os dois arquivos e recusa sobrescrever sem `--force`. `validate_question_inventory` (em `evaluation/questions.py`) confere a contagem por categoria. Para um domínio novo, escreva o equivalente (`evaluation/<nome>_benchmark.py`) e um subcomando em `cli.py`, seguindo `build-siconfi-benchmark`.

Meça a recuperação antes de medir a geração:

```bash
uv run evidence-governance score-retrieval --corpus evaluation/corpus/meu_dominio-v1/manifest.json
```

No SICONFI, top-5 trazia a linha pedida em 26 de 50 perguntas e top-20 em 50 de 50 (D-134). É esse número que decide o top-k do protocolo, e precisa ser medido antes.

### Passo 5: testes a copiar

| copiar | o que garante |
| --- | --- |
| `artefato/tests/unit/test_siconfi_pack.py` | o pacote está registrado, o manifesto declara o domínio, as derivações só combinam o que devem |
| `artefato/tests/acceptance/test_siconfi_end_to_end.py` | o valor certo sai verificado pelo pipeline completo; um caso de limite fica fixado como achado |
| `artefato/tests/unit/test_siconfi_benchmark.py` | perguntas e gabarito reproduzíveis pela semente |
| `artefato/tests/unit/test_domains.py` | domínio desconhecido é erro |

Rode `uv run pytest -q && uv run ruff check .` antes de abrir PR.

### O passo (a) foi validado com um pacote de brinquedo

Em 2 dez. 2026 o passo (a) foi executado numa cópia do `artefato/` **fora do repositório** (no diretório temporário da sessão), com um domínio fictício `brinquedo`: um CSV `ano;mes;chuva_mm` de 6 linhas inventadas, 2 perguntas e 2 linhas de gabarito. O brinquedo não foi deixado no repositório. Resultado:

| passo | comando | saída |
| --- | --- | --- |
| pacote + registro | teste copiado de `test_siconfi_pack.py` e `test_siconfi_end_to_end.py` | `5 passed` (registro, 2 derivações íntegras, recall 2/2, total derivado verificado, valor ausente de toda fonte bloqueado) |
| corpus | `verify-corpus` | `CORPUS ÍNTEGRO` |
| derivações | `verify-derivations --corpus ...` | `DERIVAÇÕES ÍNTEGRAS: 2` |
| pergunta ponta a ponta | `ask "Quanto choveu no ano 2020?" --corpus ... --generator deterministic --top-k 3` | soma derivada `ano=2020 chuva_mm=540` recuperada e verificada; `verify-audit` devolveu `AUDITORIA ÍNTEGRA` |
| recuperação | `score-retrieval --corpus ...` | `KeyError: 'brinquedo'` até a linha em `BENCHMARK_VERSION`; depois, `RECUPERAÇÃO MEDIDA` |
| rodada pequena | `score-baselines` com `qwen2.5-7b`, 2 perguntas, 1 repetição (ver parte d) | `BRAÇOS MEDIDOS` em 59 s |
| suíte inteira | `pytest -q` na cópia | quebrou `tests/acceptance/test_estimate_usage.py`, que fixa os domínios declarados em `config/v2` (ver parte c) |

Duas amarras ao domínio 1 apareceram no caminho e ficam como achado, sem correção feita:

- `corpus.py` fixa `CORPUS_VALID_FROM = 2008-01-01` e `CORPUS_VALID_UNTIL = 2025-12-31` para todo `ContextObject`, de qualquer domínio. A validade temporal do Registro de Contexto não vem do manifesto.
- `evaluation/gold.py` (`DECLARED_FIELD_BY_QUESTION`) liga ids de pergunta do domínio 1 (`ADV-001`...) a campos do manifesto. Um domínio novo cuja pergunta adversarial deva ser respondida pela política declarada precisa entrar nesse mapa.

---

## (b) Gerador (modelo) novo

Os geradores ficam em `artefato/src/evidence_governance/generators.py`. Um gerador precisa de dois métodos:

- `generate(question, evidences) -> str`: braços L1 e L2;
- `generate_unconditioned(question) -> str`: braço L0, sem evidência.

Opcionalmente expõe `last_call: dict`, que a trilha grava (modelo que de fato respondeu, tokens, duração). O protocolo mínimo está em `interfaces.Generator`.

### Caso 1: modelo novo de um backend que já existe (Ollama ou Claude Code)

Basta declarar o modelo em `artefato/evaluation/config/v2/experiment.json`, na chave `models`, como os cinco que já estão lá (D-136):

```json
"meu-modelo-7b": {
  "backend": "ollama",
  "model": "nome:tag",
  "endpoint": "http://localhost:11434",
  "options": {"temperature": 0, "seed": 42, "num_predict": 256}
}
```

`generator_for` lê a declaração e monta o gerador; um `--model` não declarado é recusado (`modelo X não está declarado em config/v2`). Para Ollama, mantenha **um modelo carregado por vez** (`ollama ps`, `ollama stop <outro>`).

Atenção: editar `experiment.json` muda o `protocol_sha256` de **todas** as rodadas novas (ver parte c), e quebra o teste `tests/unit/test_v2_generators.py::test_the_five_v2_models_are_declared`, que fixa a lista dos cinco modelos. Isso é intencional: mudar a matriz é decisão de protocolo e pede um D-NNN.

### Caso 2: backend novo

1. Escreva a classe em `generators.py`, seguindo `ClaudeCodeGenerator`: transporte injetável (`runner` ou `transport`) para que os testes rodem sem rede, falha vira exceção (nunca resposta), sem evidência devolve `NO_EVIDENCE_ANSWER` sem chamar o modelo.
2. Acrescente o ramo em `generator_for`: `if declaration["backend"] == "meu-backend": ...`.
3. Capture a exceção nova em `cli.py`, junto de `ClaudeCodeError` e `OllamaGenerationError`, para que a medição interrompida diga "rode o mesmo comando para retomar".
4. Copie os testes de `artefato/tests/unit/test_v2_generators.py`: instrução certa por domínio, L0 só com a pergunta, falha nunca vira resposta, sem evidência não há chamada, modelo que respondeu fica gravado.

Antes de rodar a matriz, estime o custo com chamadas reais de piloto:

```bash
uv run evidence-governance estimate-usage --model meu-modelo-7b --pilot 3
```

### O gerador determinístico não roda a matriz

`DeterministicGenerator` só reescreve a evidência, serve para `demo`, `ask` e testes, e **não tem** `generate_unconditioned`. Por isso `score-baselines --generator deterministic` cai no braço L0 com `AttributeError: 'DeterministicGenerator' object has no attribute 'generate_unconditioned'` (conferido em 2 dez. 2026). Para testar a matriz sem modelo hospedado, use um modelo local pequeno (parte d) ou `--regovern-from`, que reaplica a governança às respostas gravadas de uma rodada sem chamar modelo (D-137).

---

## (c) Métrica nova ou alterada sem quebrar o v1 e o protocolo v2

### O que está congelado e como o código protege

| o quê | onde | proteção |
| --- | --- | --- |
| rodada v1 | `evaluation/runs/v1/`, trilhas em `audits/baselines/` | `FROZEN_RUNS = {"v1"}` em `cli.py`; `score-baselines --run v1` devolve `MEDIÇÃO RECUSADA: a rodada v1 está congelada` (conferido). `tests/acceptance/test_v1_regression.py` reconstrói o relatório v1 das trilhas e compara com o publicado |
| protocolo v2 | `evaluation/protocol/v2.md` + `evaluation/config/v2/experiment.json` + `evaluation/prompts/<domínio>/*.txt` | `protocol_digest` grava um `sha256` sobre os três no relatório de cada rodada (`provenance.protocol_sha256`) |
| par corpus + gabarito | `config/v2/experiment.json`, chave `domains` | rodada com par não declarado é recusada (`corpus v1 com gabarito v1 não está declarado em config/v2`, conferido) |
| corpus, perguntas, gabarito | `evaluation/corpus/`, `questions/`, `gold/` | `sha256` no manifesto; os comandos de construção recusam sobrescrever sem `--force` |

### Regras (D-135 e D-138)

1. **Não edite `protocol/v2.md`, `config/v2/experiment.json` nem os prompts v2 para mudar uma métrica.** Qualquer byte a mais muda o `protocol_sha256`, e as rodadas novas deixam de ser comparáveis às dez já medidas. Medido na cópia de teste: só acrescentar um domínio em `experiment.json` mudou o hash do SICONFI de `1df3e804...` para `72e18e41...`.
2. **Métrica nova é versão nova, ao lado da antiga, nunca no lugar.** É o que a v2.1 fez (D-138): as regras ficaram em arquivo separado, `evaluation/protocol/v2.1-metricas.md`, justamente "para não mudar o hash do protocolo". No código, a versão é um parâmetro: `summarize_v2(..., version="v2" | "v2.1")` em `evaluation/metrics_v2.py`, com as regras post hoc em `evaluation/metrics_v21.py`. Uma versão desconhecida é erro.
3. **Métrica declarada depois de ver os dados é post hoc e diz isso.** A métrica principal não muda depois da medição; trocar a principal depois de ver o resultado seria mover a régua (D-138, alternativa a rejeitada).
4. **A métrica se recalcula dos registros, sem regravar rodada.** `score-metrics-v21` lê `runs/<rodada>/records.jsonl` e escreve só em `evaluation/metrics-v21/<rodada>.json`. Siga esse padrão: os registros e relatórios medidos ficam como foram publicados.
5. **Ponha uma guarda na própria métrica.** A v2.1 só pode remover valores que a v2 contou; `check_only_removes` interrompe a medição se a regra criar um valor. Uma regra nova merece guarda equivalente.
6. **Valide a métrica contra uma conferência manual.** A v2 reproduz a conferência manual da D-131 sobre os registros do v1 (`tests/acceptance/test_metrics_v2_against_d131.py`). Uma métrica nova precisa de um teste de aceitação assim.

### Roteiro

1. Escreva as regras num arquivo novo, `evaluation/protocol/v2.2-<tema>.md` por exemplo, datado, com o que muda e o que não muda.
2. Implemente como versão nova em `summarize_v2` (ou módulo próprio, como `metrics_v21.py`), com guarda.
3. Recalcule para todas as rodadas, v1 incluído, só leitura, ao lado da versão anterior.
4. Teste de aceitação contra conferência manual; `uv run pytest -q`.
5. Registre o D-NNN em `pesquisa/decisoes.md` com os números antes e depois, e a narrativa em `relatorios/passo-a-passo-*.md`.

Se a mudança for de protocolo (outro top-k, outro prompt, outro domínio ou modelo na matriz), ela não cabe na v2: é um protocolo novo, declarado antes de medir, como a D-135 fez com o v2 em relação ao v1. Hoje o código lê `config/v2` e `protocol/v2.md` por caminho fixo (`declared_domain`, `protocol_digest`, `generator_for`), então um v3 exige parametrizar esses caminhos primeiro. Isso ainda não foi feito.

---

## (d) Rodada da matriz em escala pequena

A matriz completa tem 1.080 chamadas por modelo (2 domínios × 60 perguntas × 3 braços × 3 repetições, D-136). Para testar, rode numa **cópia** do diretório `evaluation/` com o gabarito cortado. O código mede as perguntas que estão no gabarito (`_measure` percorre `gold.jsonl`), e o gabarito não entra no hash do protocolo.

```bash
cd artefato
S=$(mktemp -d)
rsync -a --exclude runs evaluation/ "$S/evaluation/"
head -2 evaluation/gold/siconfi-v1/gold.jsonl > "$S/evaluation/gold/siconfi-v1/gold.jsonl"

ollama ps    # um modelo local carregado por vez
uv run evidence-governance score-baselines \
  --evaluation-root "$S/evaluation" --audit-root "$S/audits" \
  --run teste-pequeno --corpus-version siconfi-v1 --gold-version siconfi-v1 \
  --model qwen2.5-7b --repetitions 1

uv run evidence-governance verify-audit "$S/audits/FIN-TOT-001-L2-1.jsonl"
uv run evidence-governance score-metrics-v21 --evaluation-root "$S/evaluation" \
  --run teste-pequeno --corpus-version siconfi-v1 --gold-version siconfi-v1
```

Resultado em 2 dez. 2026, Ollama local com `qwen2.5:7b`: 6 chamadas (2 perguntas × 3 braços × 1 repetição) em 2 min; `BRAÇOS MEDIDOS`, `AUDITORIA ÍNTEGRA` e `MÉTRICAS v2 E v2.1` gravados na cópia. O relatório trouxe `protocol_sha256` `1df3e804...`, o mesmo das rodadas v2 versionadas, porque nada do protocolo mudou. Com duas perguntas os números não dizem nada sobre o modelo; a rodada serve para provar que o caminho funciona.

Cuidados:

- **Passe sempre `--audit-root`** quando usar outra `--evaluation-root`. Sem ele, as trilhas vão para `audits/runs/<rodada>` relativo ao diretório atual, ou seja, para dentro do repositório. E as trilhas completas que o comando encontra são reaproveitadas, não refeitas.
- **A trava do v1 depende de `runs/v1/records.jsonl` existir na raiz de avaliação usada.** Numa cópia sem `runs/`, `--run v1` não é recusado. Não use o nome `v1` em cópia nenhuma.
- **Nomes de rodada** são minúsculas, dígitos, `.`, `_` e `-`. Uma rodada fica presa ao modelo com que começou (`runs/<rodada>/model_id`); outro modelo exige outro `--run`.
- **Interrupção não perde trabalho:** rodar o mesmo comando retoma da última trilha completa.
- Medição longa com modelo local: rode em primeiro plano e na tomada.

Para uma rodada de verdade, no repositório, use o nome da convenção (`v2-<domínio>-<modelo>`) e registre o D-NNN antes de medir.
