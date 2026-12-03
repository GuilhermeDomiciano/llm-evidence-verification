# Artifact: Evidence-Governed AI Architecture

## Frozen scope

The artifact will be completed in **Python**. The priority deliverable is a working, reproducible tracer bullet, in the flow below:

```text
documento → recuperação de evidência → geração → extração de claims
          → verificação claim a claim → decisão → auditoria
```

The flow is: document, evidence retrieval, generation, claim extraction, claim-by-claim verification, decision, audit.

Until this demonstration works end to end, no MCP, Rust, graphical interface, L3 or new modules will be added. Claim decomposition and the comparison between enforcement levels are the scientific focus of the later evaluation, which must include at least one baseline approach.

Prototype of the three pillars. The current tracer bullet uses **Python 3.14**, `uv`, `pytest` and `ruff`.

## Pillars to implement

1. **ContextObject** (Context Record): origin, temporal validity, LGPD classification, SHA-256, immutability and versioning.
2. **EvidenceObject** (Evidence Contract): the link `claim ↔ query ↔ source ↔ hash`; no valid evidence means blocking.
3. **WORM Audit Trail** plus programmatic safety before and after the LLM (code, not prompt).

## Available tracer bullet

The first increment is fully offline and deterministic. A fixed public source is protected by SHA-256; the fake answer is split into claims; each claim receives a verdict and goes through an explicit policy; every decision is recorded in a hash-chained JSONL trail.

```bash
cd artefato
uv sync --group dev
uv run evidence-governance demo
uv run evidence-governance verify-audit audits/demo-audit.jsonl
uv run pytest -v
uv run ruff check .
uv run ruff format --check .
```

The `demo` command shows verified, unverified and blocked claims. Contradicted claims do not enter the governed answer, but remain recorded in the audit.

## End-to-end tracer bullet

The `ask` command runs the full flow over the versioned corpus: source integrity, lexical retrieval, evidence-conditioned generation, sentence-level claim extraction, controlled verification, governance decision and cross-cutting audit.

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

The output shows, in order: retrieved evidence with source and offsets, original answer, claims with verdict and decision, governed answer and audit path. Derived evidence is marked with the formula that produced it, instead of offsets.

`verify-derivations` re-runs the 518 derivations against the snapshot sources. It slices each input by its offsets, checks the hash and reapplies the formula. This is the WORM commitment applied to what was computed from the source, not only to the trail.

Contradicted claims are blocked and remain only in the audit. Neutral claims, or claims with insufficient support, stay visible, marked `[não verificado]` (unverified). Absence of evidence never produces a block.

The verifier is **controlled and deterministic**, written as an explicit rule. It is not an approved machine-learning verifier.

All candidates were measured on the same 60 pairs derived from the human gold answers, with the same threshold and the same minimum criterion: macro-F1 ≥ 0.70 and contradicted recall ≥ 0.80.

| candidate | macro-F1 | contradicted recall | approved | pair set |
| --- | --- | --- | --- | --- |
| hhem-2.1-open | 0.428 | 1.00 | no | previous |
| minicheck-flan-t5-large | 0.143 | 1.00 | no | previous |
| controlled-rules-v1 | 0.869 | 0.50 | no | `cb14ed2c` |
| controlled-rules-v1+safety | 0.971 | 0.83 | **yes** | `cb14ed2c` |

**The first two rows are not strictly comparable with the last two.** They were measured against the pair set that predates the gold-answer correction of 18 Aug 2026 (D-122), and the text of one of the claims changed. Each measurement records the `pairs_sha256` of the set it used. Re-measuring HHEM and MiniCheck requires the optional `selection` group to be installed.

The first three rows measure isolated verification **components**. The fourth measures the **architecture**: the same verifier with the programmatic safety rule for the reporting gap acting after the verdict. It is the only condition that meets the criterion, and the difference between the third and fourth rows is the central argument of the work: governance comes from the arrangement, not from the component.

**Mandatory methodological caveat:** the safety rule and the adversarial items of the gold answers derive from the same declared limitation of the corpus (the gap from September 2018 to September 2019). The fourth row therefore measures whether the architecture **complies with a declared policy**, not whether it generalizes to unseen adversarial language. Comparing the two conditions as if they were the same kind of measure would be misleading.

Before verification by execution, `controlled-rules-v1` scored 0.362: of the 37 errors, 29 required aggregation. With the 518 derivable facts enumerated, 5 errors remained, and with the gold-answer correction described below, **4** remain, all of them adversarial language. The verifier now gets 49 of 49 supported claims right, with no omission.

**The absence of a record is not a record of zero.** Question AGE-009 asks for the `< 10` age band in 2016, a combination that does not exist in the corpus. The gold answer said `0 internações` (0 admissions) from empty evidence; the artifact refused to state zero from absence. The investigation showed that the **gold answer was wrong**, and it was corrected to "no record", with a neutral verdict (D-122). Summing an empty set returns zero, but the source does not record zero. It records nothing.

To reproduce the two measurements, without downloading any model:

```bash
uv run evidence-governance score-controlled-verifier
uv run evidence-governance score-controlled-verifier --with-safety
```

The HHEM and MiniCheck rows come from an earlier run with the models installed through the optional `selection` group; see `evaluation/selection/v1/report.json`.

Claims of trend or causality that touch the reporting gap between September 2018 and September 2019 are downgraded to unverified by a safety rule in code.

To use the frozen local model, with Ollama running:

```bash
uv run evidence-governance ask "Quantas internações no ano 2008?" --generator ollama
```

The tests run fully offline and do not depend on Ollama.

### Measured retrieval

Retrieval is measured as an artifact, not claimed in prose:

```bash
uv run evidence-governance score-retrieval
```

Recall of the needed unit at k=5, with a quota of 3 tabular and 2 prose units:

| question type | recall@5 |
| --- | --- |
| `annual_total` | 16/16 |
| `monthly_total` | 4/4 |
| `age_count` | 14/15 |
| `annual_difference` | 15/15 |
| `reporting_gap` | 2/4 |
| `unsupported_causality` | 2/5 |
| **total** | **53/59** |

The only question with no hit is AGE-009, whose combination does not exist in the corpus (D-122), so there is no unit to retrieve. Over the 49 questions that have a unit, recall is complete. Before these fixes the total was 14/50, with the annual total at 0/16 for every k tested.

Three fixes produced the gain, and two of them are defect fixes, not a new method. Portuguese function words received an idf above 4 (`de` 4.27 and `em` 4.72), because the tabular units contain none of them. And retrieval did not canonicalize months with a leading zero while verification did. The third, the quota per source group, is the only design decision.

**Prose recall is now measured, and it is poor.** The policy questions cite the text that the corpus manifest declares, with literal offsets and hash, instead of the authored text that existed only in the gold-answer generator (D-124). With a real target, recall is 4 out of 9. The measured cause is a vocabulary gap due to word form: the question speaks of "menor valor epidemiológico" and the policy declares "mínimo" and "epidemiológicas", and without stemming `epidemiologico` does not match `epidemiologicas`. Deterministic stemming for Brazilian Portuguese is the next measurable step, and it has been neither implemented nor estimated.

### Demonstration interface

An intermediate interface to present the flow, in `../interface`. It reads the audit trail. Nothing is recomputed for the screen, and nothing appears on it that the artifact did not produce and record.

```bash
uv run evidence-governance export-run audits/ask-audit.jsonl --run-id derivado \
  --output ../interface/public/runs/derivado.json
uv run evidence-governance export-metrics
uv run evidence-governance serve   # modo ao vivo, apenas em 127.0.0.1
```

`serve` runs live mode, on 127.0.0.1 only. This is not the final interface of the artifact. The CLI remains the primary face.

### Observed limitations

The deterministic generator only rewrites the retrieved evidence, so all of its output is trivially supported. It exists for offline execution and tests, not as a demonstration of generation quality.

Retrieval is lexical: a question whose rare terms exist only in the provenance documentation retrieves that documentation, not the data rows. Numeric questions need to share terms with the corpus columns, such as `ano` and `internacoes`.

Verification by execution covers derived values: monthly total, count per age band and difference between years. The arithmetic happens when the corpus is indexed: 518 facts are enumerated from the four formulas that the gold answers declare, each one carrying its formula and the literal input spans. `verify-derivations` re-runs all of them against the hashed sources.

Retrieval, not verification, became the bottleneck for difference questions. The derived fact exists and is verifiable, but lexical retrieval does not bring it to the top for a question phrased in prose, because the tokens of the difference are spread across 153 units and lose to long prose.

A claim only anchors on the unit that supports it if it cites the value that identifies that unit. An answer that opens with the year and closes with the value in another sentence leaves the final sentence without a key, and it stays unverified even when correct. The error is in the safe direction, but it reduces coverage.

The reporting-gap safety rule **did not fire in any real run** with the local generator. It only downgrades a supported verdict, and the model refused to state a trend for 2018 to 2019. The gain from 0.829 to 0.940 in the table above comes from the adversarial condition of the measurement, not from an observed run. Blocking by contradiction also did not occur in a run with an evidence-conditioned generator; it occurs in `demo` and in a unit test.

Report of the real run, with the full outputs: `relatorios/teste-pratico-verificacao-por-execucao-2026-08-18.md`.

The controlled verifier decides only on numeric values, and this restriction is stronger than it looks: it does not distinguish an assertion from a negation. A refusal claim such as "não é possível responder quantas internações ocorrerão em 2030" (it is not possible to say how many admissions will occur in 2030) receives a `supported` verdict because all of its numbers appear in the retrieved evidence. The verdict means "the cited values match the evidence", not "the sentence is true". Claims without numbers stay unverified by construction.

It also does no arithmetic. A difference between years or a sum per age band does not appear literally in any row of the corpus, so the corresponding claim is never verified.

A value is accepted only when the claim names the identifier of the row that records it. Without this link, "em 2009 houve 4130 internações" (in 2009 there were 4130 admissions) would pass as verified, because `2009` and `4130` exist in the retrieved evidence, in different rows.

Contradiction is deliberately hard to reach, because it blocks. A value cited by the claim that is missing from the retrieved evidence but exists in another source of the corpus means retrieval was insufficient, not that the claim is false: the verdict is neutral. Only a value absent from every recorded source contradicts.

## Evaluation benchmark

The benchmark reuses only the aggregated CSVs and the provenance documentation from the earlier article on hospital admissions in Palmas, TO. It does not reuse projections, epidemiological results or conclusions from that article as results of the thesis.

```bash
uv run evidence-governance build-benchmark \
  --source-root /Users/user/Documents/artigos/internacoes-palmas-to \
  --output-root evaluation
uv run evidence-governance verify-corpus evaluation/corpus/v1/manifest.json
uv run evidence-governance check-validation evaluation/review/v1/author-validation.csv
```

The last command must fail until the author completes the human validation of the 60 questions. No L1/L2 run or result metric should be treated as official before that validation.

## Local generator freeze

The planned experiment uses local Ollama and `qwen2.5:7b`; it does not send the corpus, gold answers or prompts to external services. Installing the backend and downloading the model weights requires explicit approval, because it changes the environment and involves a large download:

```bash
brew install ollama
ollama serve
ollama pull qwen2.5:7b
```

Once installed, the freeze records the real model digest and the hashes of the corpus, validated gold answers, questions, prompts and configuration. The commands below do not start the 120 L1/L2 runs:

```bash
uv run evidence-governance freeze-experiment
uv run evidence-governance verify-freeze evaluation/freeze/v1/manifest.json
uv run evidence-governance check-generator-health evaluation/freeze/v1/manifest.json
```

## Implementation order

1. Complete the tracer bullet with document, retrieval, generation, claims, verification, decision and audit integrated.
2. Document how to reproduce the flow and demonstrate it end to end.
3. Run the empirical evaluation of the enforcement levels, comparing the proposal with a baseline approach.

MCP, Rust/Merkle, graphical interface, L3 and conflict resolution remain future work, not prerequisites of the deliverable.

## Domain pack

Everything that depends on the dataset lives in `src/evidence_governance/domains/`. A new domain provides a `DomainPack` with:

- `name` and `measure` (the measured column);
- `derive`: the declared derivable facts (only combinations present in the data);
- `safety_rules`: rules in code that only downgrade a verdict;
- `identifier_parameters`: question parameters that say which row it is, not how much it measures;
- `needed_unit`: the evidence passage that each question type requires;
- `questions`: the question inventory.

The corpus manifest declares `"domain": "<nome>"`; without the field, `internacoes` applies. New measurements use `score-baselines --run <versão>`; round v1 is frozen and the command refuses to overwrite it.

## Domain 2: expenditure by function in Palmas (SICONFI)

```bash
uv run evidence-governance collect-siconfi --years 2017-2025 --output ../pesquisa/dados/siconfi
uv run evidence-governance build-siconfi-corpus --source-root ../pesquisa/dados/siconfi
uv run evidence-governance build-siconfi-benchmark
uv run evidence-governance verify-derivations --corpus evaluation/corpus/siconfi-v1/manifest.json
```

The collection recognizes function and subfunction by sum (see `metodologia-coleta.md` in the corpus) and refuses a fiscal year that does not add up. Questions and gold answers come from the frozen table by formula, with a fixed seed.

## v2 protocol

The protocol of the v2 measurement is in `evaluation/protocol/v2.md` (D-135): metrics, top-k, instructions per domain and the v2 index of domain 1 (`build-internacoes-v2-corpus`). A new round (`score-baselines --run <versão>`) records the v2 metrics and the `sha256` of the protocol in the report.

## v2 generators

The five models of the v2 measurement are declared in `evaluation/config/v2/experiment.json` (D-136). A v2 round picks one with `--model`:

```bash
uv run evidence-governance estimate-usage --model claude-sonnet-5-5 --pilot 3
uv run evidence-governance score-baselines --run v2-siconfi-sonnet --corpus-version siconfi-v1 --gold-version siconfi-v1 --model claude-sonnet-5-5
```

The Claude models are called through `claude -p --safe-mode`, on the subscription of whoever is logged in to Claude Code, in a temporary directory outside the repository. The local models require Ollama with **one model loaded at a time** (`ollama stop <outro>`).

## Inference verifier (Phase 5)

An optional L2 stage (D-139): it promotes to verified a sentence **without numbers** that was marked as unverified, when the evidence supports it, according to a local NLI model (`mDeBERTa-v3-base-xnli-multilingual-nli-2mil7`, `uv` group `selection`). The classifier is pinned to the revision recorded in `inference_mdeberta.REVISION`. The commands below run with `uv run --group selection` (the spreadsheet uses the `labels` group, which is included). Per domain (`siconfi`, `internacoes-v2`), in `evaluation/inference/v1/<domínio>/`:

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

The steps in the block are:

1. The author approves the facts (`author_approved: true` in `facts.json`; see `REVISAO-FATOS.md`).
2. Select τ and κ on the synthetic pairs.
3. Draw a real sample into `real.xlsx` (the "Comece aqui" tab, meaning "start here", explains the 4 labels) and freeze it once. A blind second pass (30%, at least 3 days later) goes into `real-second.xlsx` and does not touch the frozen labels. An independent, blind rater works on the same 30% (D-140): `real-avaliador-2.xlsx` and inter-rater κ.
4. Approval on the real labels (writes `approval.json`).
5. The L2+I arm over the recorded answers, only in an approved domain.

`score-metrics-v21` then shows `unmarked_numberless_rate`, `verified_by_counts` and `promoted_claims`.
