# How to extend the artifact

A guide for newcomers who want to continue the work without the author around. Each step cites the real file and command, checked against the code on 2 Dec 2026. Commands run from `artefato/` unless stated otherwise.

Before you start:

```bash
./setup.sh            # na raiz: prepara o ambiente, roda os testes e diz o que falta
cd artefato
uv run pytest -q      # a suíte inteira roda offline
uv run ruff check .
```

`./setup.sh`, run from the root, prepares the environment, runs the tests and reports what is missing. The whole test suite runs offline.

The rules that apply to every path below are in [`CONTRIBUTING.md`](../CONTRIBUTING.md): the D-NNN decision log, no fabricated numbers (R-IA-06), a negative finding is a result, and the frozen v1 is not touched.

The guide has four parts:

- (a) add a new domain through a domain pack;
- (b) add a new generator (model);
- (c) add or change a metric without breaking v1 and the v2 protocol;
- (d) run a matrix round at small scale.

---

## (a) New domain through a domain pack

### What a domain pack is

The governance core (claims, verification, policy, trail) is the same for any dataset. What changes from one dataset to another lives in a `DomainPack` (D-133), defined in `artefato/src/evidence_governance/domains/base.py`. The cleanest real example is `artefato/src/evidence_governance/domains/siconfi.py` (53 lines).

Fields the pack declares:

| field | what it is | in SICONFI |
| --- | --- | --- |
| `name` | domain name; the corpus manifest points to it | `"siconfi"` |
| `measure` | the measured column | `"liquidado"` |
| `derive(rows)` | derivable facts (sums, differences) from the CSV rows; only combinations present in the data | total per fiscal year and difference per function between fiscal years, with `sum_facts` and `difference_facts` from `derivation.py` |
| `safety_rules` | rules in code that only downgrade a verdict (from supported to neutral), never release one | `()` (none); domain 1 uses `apply_reporting_gap` from `safety.py` |
| `identifier_parameters` | question parameters that say which row it is, not how much it measures | `("year", "left_year", "right_year")` |
| `identifier_columns` | CSV columns that identify the row; the verifier requires the claim to cite the identifier of the row whose value it uses | `{"exercicio", "exercicio_inicial", "exercicio_final"}` |
| `needed_unit(question)` | the prefix of the evidence passage that each question type requires; it is the target of the retrieval measurement | `"exercicio=2022 funcao=Habitação dotacao_inicial="` |
| `questions()` | the question inventory | reads `evaluation/questions/siconfi-v1/questions.json` |

### Step 1: write the pack

Create `artefato/src/evidence_governance/domains/<nome>.py` by copying `siconfi.py`. Adjust `MEASURE`, `QUESTIONS`, `derive`, `needed_unit` and the `PACK`.

Constraints the code imposes:

- The CSV uses `;` as separator and the first line is the header (`corpus._csv_units`). Each row becomes an evidence unit projected as `coluna=valor coluna=valor ...`. The `needed_unit` must match the start of that projection, in the order of the CSV columns.
- `derive` receives only the rows whose number of fields matches the header. Filter the rows that have the columns the formula needs, as `siconfi.derive` does.
- Never derive zero for a missing combination: the absence of a record is not a record of zero (D-122).
- A *safety* rule has the signature `SafetyRule = Callable[[Claim, Verdict], tuple[Verdict, str | None]]` and must return the verdict unchanged when it does not apply. See `safety.apply_reporting_gap`.

### Step 2: register the pack

Registration is explicit, with no automatic discovery. Edit `get_pack` in `artefato/src/evidence_governance/domains/__init__.py`:

```python
from evidence_governance.domains import internacoes, internacoes_v2, meu_dominio, siconfi

packs = (internacoes.PACK, internacoes_v2.PACK, siconfi.PACK, meu_dominio.PACK)
```

An unregistered domain is an error (`UnknownDomainError`). It never falls back silently to domain 1.

For `score-retrieval` to work with the new domain, add its line to `BENCHMARK_VERSION`, in `artefato/src/evidence_governance/cli.py`:

```python
BENCHMARK_VERSION = {
    ...
    "meu_dominio": ("meu_dominio-v1", "meu_dominio-v1"),  # (perguntas, relatório de recuperação)
}
```

The tuple holds the question version and the retrieval report version. Without this line, `score-retrieval` fails with `KeyError` even when `--questions` and `--output` are passed (checked in the test with the toy pack, below).

### Step 3: freeze the corpus

The corpus is a directory `evaluation/corpus/<versão>/` with the copied source files and a `manifest.json` holding the `sha256` of each one. The manifest is written by `build_snapshot_from`, in `artefato/src/evidence_governance/evaluation/corpus.py`. SICONFI has its own command (`build-siconfi-corpus`); for a new domain, call the function:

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

`domain` is the pack name. `provenance` says where the data came from and when it was collected, `scope` gives the time and topic range, and `reporting_gap_rule` says what the corpus does not support. `reporting_gap_rule` is mandatory, because `load_corpus` reads that key. `provenance`, `scope` and `reporting_gap_rule` become citable evidence units (`corpus._manifest_units`), as long as they appear literally in the manifest. Without `domain`, the corpus is read as `internacoes`.

Then check:

```bash
uv run evidence-governance verify-corpus evaluation/corpus/meu_dominio-v1/manifest.json
uv run evidence-governance verify-derivations --corpus evaluation/corpus/meu_dominio-v1/manifest.json
```

If collection can be automated, follow the SICONFI model: a collector (`evaluation/siconfi.py`, command `collect-siconfi`) that refuses data that does not add up, and a `metodologia-coleta.md` (collection methodology) saved alongside.

### Step 4: questions and gold answers

**Questions** live in `evaluation/questions/<versão>/questions.json`. Each item has `id`, `category`, `question`, `query_kind`, `parameters` and `expected_claim_type`. A real example:

```json
{"id": "FIN-TOT-001", "category": "totals", "question": "Quanto o município de Palmas liquidou na função Habitação em 2022?", "query_kind": "function_total", "parameters": {"year": 2022, "funcao": "Habitação"}, "expected_claim_type": "supported"}
```

The `adversarial` category has its own treatment in the metrics (appropriate refusal); the others are answerable.

**Gold answers** live in `evaluation/gold/<versão>/gold.jsonl`, one line per question. The measurement reads `question_id`, `category`, `expected_verdict`, `reference_answer` and `evidence.matching_rows` (the CSV rows that support the answer). The SICONFI gold answers also record `formula`, `claims`, `source_file` and `source_sha256`, and it is good practice to copy that.

**Generate them by program, not by hand.** The SICONFI path (D-134) is the model: `evaluation/siconfi_benchmark.py` has `generate_questions(rows, seed)` with a fixed seed and `build_gold(rows, questions, nome, sha)`, and the `build-siconfi-benchmark` command writes both files and refuses to overwrite without `--force`. `validate_question_inventory` (in `evaluation/questions.py`) checks the count per category. For a new domain, write the equivalent (`evaluation/<nome>_benchmark.py`) and a subcommand in `cli.py`, following `build-siconfi-benchmark`.

Measure retrieval before measuring generation:

```bash
uv run evidence-governance score-retrieval --corpus evaluation/corpus/meu_dominio-v1/manifest.json
```

In SICONFI, top-5 brought the requested row in 26 of 50 questions and top-20 in 50 of 50 (D-134). That number decides the protocol's top-k, and it must be measured first.

### Step 5: tests to copy

| copy | what it guarantees |
| --- | --- |
| `artefato/tests/unit/test_siconfi_pack.py` | the pack is registered, the manifest declares the domain, the derivations combine only what they should |
| `artefato/tests/acceptance/test_siconfi_end_to_end.py` | the right value comes out verified through the full pipeline; an edge case is pinned as a finding |
| `artefato/tests/unit/test_siconfi_benchmark.py` | questions and gold answers reproducible from the seed |
| `artefato/tests/unit/test_domains.py` | an unknown domain is an error |

Run `uv run pytest -q && uv run ruff check .` before opening a PR.

### Step (a) was validated with a toy pack

On 2 Dec 2026, step (a) was run on a copy of `artefato/` **outside the repository** (in the session's temporary directory), with a fictitious domain `brinquedo` (toy): a CSV `ano;mes;chuva_mm` (year, month, rainfall in mm) with 6 made-up rows, 2 questions and 2 gold-answer lines. The toy was not left in the repository. Result:

| step | command | output |
| --- | --- | --- |
| pack + registration | test copied from `test_siconfi_pack.py` and `test_siconfi_end_to_end.py` | `5 passed` (registration, 2 intact derivations, recall 2/2, derived total verified, value absent from every source blocked) |
| corpus | `verify-corpus` | `CORPUS ÍNTEGRO` |
| derivations | `verify-derivations --corpus ...` | `DERIVAÇÕES ÍNTEGRAS: 2` |
| end-to-end question | `ask "Quanto choveu no ano 2020?" --corpus ... --generator deterministic --top-k 3` | derived sum `ano=2020 chuva_mm=540` retrieved and verified; `verify-audit` returned `AUDITORIA ÍNTEGRA` |
| retrieval | `score-retrieval --corpus ...` | `KeyError: 'brinquedo'` until the line in `BENCHMARK_VERSION` was added; then `RECUPERAÇÃO MEDIDA` |
| small round | `score-baselines` with `qwen2.5-7b`, 2 questions, 1 repetition (see part d) | `BRAÇOS MEDIDOS` in 59 s |
| whole suite | `pytest -q` on the copy | broke `tests/acceptance/test_estimate_usage.py`, which pins the domains declared in `config/v2` (see part c) |

The CLI messages are in Portuguese: `CORPUS ÍNTEGRO` (corpus intact), `DERIVAÇÕES ÍNTEGRAS` (derivations intact), `AUDITORIA ÍNTEGRA` (audit intact), `RECUPERAÇÃO MEDIDA` (retrieval measured), `BRAÇOS MEDIDOS` (arms measured).

Two ties to domain 1 showed up along the way. They are recorded as findings, with no fix made:

- `corpus.py` fixes `CORPUS_VALID_FROM = 2008-01-01` and `CORPUS_VALID_UNTIL = 2025-12-31` for every `ContextObject`, in any domain. The temporal validity of the Context Record does not come from the manifest.
- `evaluation/gold.py` (`DECLARED_FIELD_BY_QUESTION`) links domain 1 question ids (`ADV-001`...) to manifest fields. A new domain whose adversarial question should be answered by the declared policy must be added to that map.

---

## (b) New generator (model)

Generators live in `artefato/src/evidence_governance/generators.py`. A generator needs two methods:

- `generate(question, evidences) -> str`: arms L1 and L2;
- `generate_unconditioned(question) -> str`: arm L0, without evidence.

Optionally it exposes `last_call: dict`, which the trail records (the model that actually answered, tokens, duration). The minimal protocol is in `interfaces.Generator`.

### Case 1: new model from an existing backend (Ollama or Claude Code)

Declare the model in `artefato/evaluation/config/v2/experiment.json`, under the `models` key, like the five already there (D-136):

```json
"meu-modelo-7b": {
  "backend": "ollama",
  "model": "nome:tag",
  "endpoint": "http://localhost:11434",
  "options": {"temperature": 0, "seed": 42, "num_predict": 256}
}
```

`generator_for` reads the declaration and builds the generator. An undeclared `--model` is refused (`modelo X não está declarado em config/v2`, that is, model X is not declared in config/v2). For Ollama, keep **one model loaded at a time** (`ollama ps`, `ollama stop <outro>`).

Note: editing `experiment.json` changes the `protocol_sha256` of **all** new rounds (see part c), and breaks the test `tests/unit/test_v2_generators.py::test_the_five_v2_models_are_declared`, which pins the list of five models. This is intentional: changing the matrix is a protocol decision and calls for a D-NNN.

### Case 2: new backend

1. Write the class in `generators.py`, following `ClaudeCodeGenerator`: an injectable transport (`runner` or `transport`) so the tests run without network; a failure becomes an exception (never an answer); without evidence it returns `NO_EVIDENCE_ANSWER` without calling the model.
2. Add the branch in `generator_for`: `if declaration["backend"] == "meu-backend": ...`.
3. Catch the new exception in `cli.py`, next to `ClaudeCodeError` and `OllamaGenerationError`, so that an interrupted measurement says to run the same command to resume.
4. Copy the tests from `artefato/tests/unit/test_v2_generators.py`: the right instruction per domain, L0 with the question only, a failure never becomes an answer, no call without evidence, the model that answered is recorded.

Before running the matrix, estimate the cost with real pilot calls:

```bash
uv run evidence-governance estimate-usage --model meu-modelo-7b --pilot 3
```

### The deterministic generator does not run the matrix

`DeterministicGenerator` only rewrites the evidence. It serves `demo`, `ask` and the tests, and it **does not have** `generate_unconditioned`. That is why `score-baselines --generator deterministic` fails in arm L0 with `AttributeError: 'DeterministicGenerator' object has no attribute 'generate_unconditioned'` (checked on 2 Dec 2026). To test the matrix without a hosted model, use a small local model (part d) or `--regovern-from`, which reapplies governance to the recorded answers of a round without calling a model (D-137).

---

## (c) New or changed metric without breaking v1 and the v2 protocol

### What is frozen and how the code protects it

| what | where | protection |
| --- | --- | --- |
| round v1 | `evaluation/runs/v1/`, trails in `audits/baselines/` | `FROZEN_RUNS = {"v1"}` in `cli.py`; `score-baselines --run v1` returns `MEDIÇÃO RECUSADA: a rodada v1 está congelada` (measurement refused: round v1 is frozen; checked). `tests/acceptance/test_v1_regression.py` rebuilds the v1 report from the trails and compares it with the published one |
| v2 protocol | `evaluation/protocol/v2.md` + `evaluation/config/v2/experiment.json` + `evaluation/prompts/<domínio>/*.txt` | `protocol_digest` records a `sha256` over the three in the report of each round (`provenance.protocol_sha256`) |
| corpus + gold answers pair | `config/v2/experiment.json`, key `domains` | a round with an undeclared pair is refused (`corpus v1 com gabarito v1 não está declarado em config/v2`, that is, corpus v1 with gold answers v1 is not declared in config/v2; checked) |
| corpus, questions, gold answers | `evaluation/corpus/`, `questions/`, `gold/` | `sha256` in the manifest; the build commands refuse to overwrite without `--force` |

### Rules (D-135 and D-138)

1. **Do not edit `protocol/v2.md`, `config/v2/experiment.json` or the v2 prompts to change a metric.** One extra byte changes the `protocol_sha256`, and new rounds stop being comparable with the ten already measured. Measured on the test copy: just adding a domain to `experiment.json` changed the SICONFI hash from `1df3e804...` to `72e18e41...`.
2. **A new metric is a new version, next to the old one, never in its place.** This is what v2.1 did (D-138): the rules went into a separate file, `evaluation/protocol/v2.1-metricas.md`, precisely so as not to change the protocol hash. In the code, the version is a parameter: `summarize_v2(..., version="v2" | "v2.1")` in `evaluation/metrics_v2.py`, with the post hoc rules in `evaluation/metrics_v21.py`. An unknown version is an error.
3. **A metric declared after seeing the data is post hoc and says so.** The main metric does not change after the measurement. Changing the main metric after seeing the result would be moving the goalposts (D-138, rejected alternative a).
4. **The metric is recomputed from the records, without rewriting a round.** `score-metrics-v21` reads `runs/<rodada>/records.jsonl` and writes only to `evaluation/metrics-v21/<rodada>.json`. Follow that pattern: measured records and reports stay as they were published.
5. **Put a guard in the metric itself.** v2.1 can only remove values that v2 counted; `check_only_removes` stops the measurement if the rule creates a value. A new rule deserves an equivalent guard.
6. **Validate the metric against a manual check.** v2 reproduces the manual check of D-131 on the v1 records (`tests/acceptance/test_metrics_v2_against_d131.py`). A new metric needs an acceptance test like that.

### Roadmap

1. Write the rules in a new file, for example `evaluation/protocol/v2.2-<tema>.md`, dated, stating what changes and what does not.
2. Implement it as a new version in `summarize_v2` (or in its own module, like `metrics_v21.py`), with a guard.
3. Recompute for all rounds, v1 included, read-only, next to the previous version.
4. Acceptance test against a manual check; `uv run pytest -q`.
5. Record the D-NNN in `pesquisa/decisoes.md` with the numbers before and after, and the narrative in `relatorios/passo-a-passo-*.md`.

If the change is to the protocol (another top-k, another prompt, another domain or model in the matrix), it does not fit in v2. It is a new protocol, declared before measuring, as D-135 did with v2 relative to v1. Today the code reads `config/v2` and `protocol/v2.md` by fixed path (`declared_domain`, `protocol_digest`, `generator_for`), so a v3 requires parameterizing those paths first. That has not been done yet.

---

## (d) Matrix round at small scale

The full matrix has 1,080 calls per model (2 domains × 60 questions × 3 arms × 3 repetitions, D-136). To test, run on a **copy** of the `evaluation/` directory with trimmed gold answers. The code measures the questions that are in the gold answers (`_measure` iterates over `gold.jsonl`), and the gold answers are not part of the protocol hash.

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

Keep one local model loaded at a time (`ollama ps`).

Result on 2 Dec 2026, local Ollama with `qwen2.5:7b`: 6 calls (2 questions × 3 arms × 1 repetition) in 2 min; `BRAÇOS MEDIDOS`, `AUDITORIA ÍNTEGRA` and `MÉTRICAS v2 E v2.1` recorded on the copy. The report carried `protocol_sha256` `1df3e804...`, the same as the versioned v2 rounds, because nothing in the protocol changed. With two questions the numbers say nothing about the model; the round serves to prove that the path works.

Cautions:

- **Always pass `--audit-root`** when using another `--evaluation-root`. Without it, the trails go to `audits/runs/<rodada>` relative to the current directory, that is, into the repository. Complete trails the command finds are reused, not redone.
- **The v1 lock depends on `runs/v1/records.jsonl` existing in the evaluation root in use.** On a copy without `runs/`, `--run v1` is not refused. Do not use the name `v1` on any copy.
- **Round names** use lowercase letters, digits, `.`, `_` and `-`. A round is tied to the model it started with (`runs/<rodada>/model_id`); another model requires another `--run`.
- **An interruption does not lose work:** running the same command resumes from the last complete trail.
- Long measurement with a local model: run in the foreground and plugged in.

For a real round, in the repository, use the conventional name (`v2-<domínio>-<modelo>`) and record the D-NNN before measuring.
