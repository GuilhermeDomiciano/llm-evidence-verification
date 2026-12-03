# Menu of follow-up theses

This file lists follow-up projects that a student can take on, built on the artifact of this thesis. It replaces the provisional draft in Part 2 of `pesquisa/avaliacao-critica-e-estrategia.md`, which predates scope A (second domain, five models, inference stage).

Each item starts from a limitation or a piece of future work stated in the monograph (sections 4.11, 5.9, 6.2 and 6.3), or from a component that scope discipline left off the critical path (D-110). The items are ordered from easiest to hardest to take on. "Easy to take on" means fewer open design decisions and more code and protocol ready to reuse.

Rules that apply to every item, inherited from the project:

- declare the metric, criterion and sample **before** measuring, as in the v2 protocol (`artefato/evaluation/protocol/v2.md`, D-135);
- never rewrite a recorded trail; when a rule changes, reapply governance to the recorded answers (`score-baselines --regovern-from`, D-137) and show the old number next to the new one;
- record each decision in the D-NNN format and each cycle as a step-by-step narrative with the number before and after (R-DOC-01); a negative finding is a result.

## Common starting point

Commands checked on 2 Dec 2026, from `artefato/`:

```bash
uv sync --group dev
uv run evidence-governance demo                    # VERIFICADO / NÃO VERIFICADO / BLOQUEADO
uv run evidence-governance verify-audit <trilha>   # AUDITORIA ÍNTEGRA
uv run evidence-governance verify-derivations      # DERIVAÇÕES ÍNTEGRAS: 518
uv run evidence-governance verify-derivations --corpus evaluation/corpus/siconfi-v1/manifest.json   # DERIVAÇÕES ÍNTEGRAS: 817
uv run evidence-governance verify-derivations --corpus evaluation/corpus/v2/manifest.json          # DERIVAÇÕES ÍNTEGRAS: 716
uv run evidence-governance verify-anchors --records evaluation/runs/v2-siconfi-opus/records.jsonl  # TRILHAS ANCORADAS: 540 de 540
uv run evidence-governance verify-freeze evaluation/freeze/v1/manifest.json                        # FREEZE ÍNTEGRO
uv run pytest -q
```

The comments show the expected CLI output, in Portuguese (for example `AUDITORIA ÍNTEGRA` means audit intact and `TRILHAS ANCORADAS: 540 de 540` means 540 of 540 trails anchored).

The raw answers of the ten v2 matrix rounds (two domains, five models, three arms, three repetitions) are recorded in `artefato/evaluation/runs/v2-*/`. Almost every item below can be evaluated on them, without generating new answers.

## Summary

| # | Project | Area | Size |
| --- | --- | --- | --- |
| 1 | Reproducibility of the local rounds | SE, data | small |
| 2 | Reading numbers: written-out scale and citations | SE, AI | small |
| 3 | Third domain through the domain pack | data, SE | medium |
| 4 | Linking the value to the column | AI, SE | medium |
| 5 | Negation and false premise | AI | medium |
| 6 | Third-party audit | security, HCI | medium |
| 7 | Trail with an external anchor (Merkle, timestamp) | security | medium to large |
| 8 | Inference verifier that passes the criterion | AI | large |
| 9 | Evaluation with public managers | HCI | large |
| 10 | Constrained decoding (level L3) | AI | large |

Areas: SE is software engineering, AI is artificial intelligence, HCI is human-computer interaction.

Size: **small** fits in a one-semester thesis with room for writing; **medium** takes the whole thesis; **large** has an open design and may yield more than one project. No deadline is promised.

---

## 1. Reproducibility of the local rounds

**Research question.** Do the rounds with local models (Qwen 7B, Qwen 14B, Granite 8B, with `temperature 0` and `seed 42`), regenerated from the declared configuration, produce the same answers? When they do not, how much does the difference change the metrics?

**Why it matters.** The monograph states that the local rounds were not regenerated and that the trail does not record the Ollama version (sections 3.7.7, 5.9 and 6.2). Without this, reproducibility is claimed but not measured.

**What already exists.**
- `evaluation/config/v2/experiment.json`: models, generation options, top-k 20, three repetitions, domains and instructions.
- `generators.OllamaGenerator`: the answer event already records `backend`, `model`, `eval_count` and `prompt_eval_count` (field `last_call`), but not the server version nor the *digest* of the model image.
- Original rounds: `evaluation/runs/v2-{internacoes,siconfi}-{qwen7b,qwen14b,granite8b}/`.
- Measurement command: `uv run evidence-governance score-baselines --run <nova> --corpus-version siconfi-v1 --gold-version siconfi-v1 --model qwen2.5-7b`.
- Machine cost from the D-136 pilot: about 5 h per matrix for the 7B, 11 h for Granite and 19 h for the 14B, with one local model loaded at a time.

**What needs to be done.**
1. Record in `last_call` the Ollama version and the model image identifier, with a test (the transport is already injectable in the tests).
2. Write the comparison of two rounds: same question, arm and repetition, raw answer equal or different.
3. Regenerate at least one local round per domain and compare it with the original.
4. Optional, with cost at the limit of the subscription: measure the effect of the `--effort` option of the Claude models, which section 5.9 states was not measured.

**How to evaluate.** Proportion of byte-for-byte identical answers, per model and domain. For the ones that differ, the v2 and v2.1 metrics recomputed side by side with the originals. Criterion to declare beforehand: for example, "full reproduction" only with 100% identical answers.

**Prerequisites.** Python, command line, Ollama; a machine that runs Qwen 14B (9.1 GB, D-136).

**Size.** Small (more machine time than design). **Area.** SE, data.

---

## 2. Reading numbers: written-out scale and citations

**Research question.** Can the single number-reading rule recognize values with a scale word ("38,9 milhões", that is, 38.9 million), ranges and citation references ("[14–19]", "evidência 18") and separators outside the Brazilian convention, without accepting ambiguous values and without loosening the guarantee?

**Why it matters.** The verifier and the metric share this rule (section 5.9, shared instrument). With Qwen 7B on SICONFI, L2's undue refusal reached 24.0%, partly because of correct values written with swapped separators (section 5.6.2). With Opus and Granite, citation ranges and reference numbers were counted as unsourced values (section 5.6.3).

**What already exists.**
- `numbers.py` (`canonical_number`, `parse_number`): the single rule, imported by retrieval and by verification.
- `verification.py` (`extract_numbers`, `CITATION_PATTERN`): the citation pattern only recognizes "[2]", "[2, 3]" and "[2 e 3]".
- `evaluation/metrics_v2.py` (`SCALES`, `scaled_values`): the **metric** already reads "mil", "milhões" and "bilhões" (thousand, million, billion) at the written scale (D-135, item d); the **verifier** does not.
- Tests: `tests/unit/test_numbers.py`, `tests/unit/test_metrics_v2.py`.
- Current behavior, checked on 2 Dec 2026 with `extract_numbers`:

| Text | Values read today |
| --- | --- |
| `liquidou R$ 38,9 milhões em 2022 [3]` | `38.9`, `2022` |
| `faixas [14–19] e [12-14]` | `14`, `19`, `12`, `14` |
| `ponto 17 da evidência 18` | `17`, `18` |
| `R$ 38,913,145.56` | `38.913`, `14556` |

**What needs to be done.**
1. One test case per class (scale, citation range, written-out reference, swapped separator, ambiguous case such as "1,234").
2. Decide the semantics of the rounded value: when "38,9 milhões" counts as proven by the exact value 38,913,145.56 (written 38.913.145,56 in Brazilian notation). The rule must be written and declared, because rounding is an approximate claim.
3. Bring the scale into the verifier without duplicating the rule (the comment in `canonical_number` explains why it lives in one place only).
4. Reapply governance to the recorded rounds with `score-baselines --regovern-from <rodada>`.

**How to evaluate.** Reapply to the ten rounds and compare with the originals: undue refusal, correct sentences withheld and unsourced number (v2 and v2.1). Criterion: the "unmarked" reading of L2 stays at zero, and the acceptance rate of a random value does not exceed a limit declared beforehand (D-135 measured 9.8% for the scale in the metric; the same test applies here). Because the rule is shared, the metric must also be reported with the old rule, or the project joins one on independent measurement (section 6.3).

**Prerequisites.** Python, regular expressions, pytest.

**Size.** Small. **Area.** SE, AI (NLP).

---

## 3. Third domain through the domain pack

**Research question.** Do the difference between the arm that only cites (L1) and the governed arm (L2), and the absence of unmarked unsourced numbers in L2, repeat in a third domain, without changing the core?

**Why it matters.** Generalization to other municipalities, other domains and non-tabular data has not been shown (section 5.9). The domain pack was designed for this (section 4.6, D-133), and SICONFI was the first real case.

**What already exists.**
- `domains/base.py`: `DomainPack` with eight fields (`name`, `measure`, `derive`, `safety_rules`, `identifier_parameters`, `identifier_columns`, `needed_unit`, `questions`).
- `domains/siconfi.py` (53 lines) as a model and `domains/__init__.get_pack` as the registry; an unknown name fails, without falling back to `internacoes`.
- The full domain 2 path to copy: `collect-siconfi`, `build-siconfi-corpus`, `build-siconfi-benchmark`, `verify-derivations --corpus ...` (artifact README, section "Domain 2").
- Reference tests: `tests/unit/test_domains.py`, `tests/acceptance/test_siconfi_end_to_end.py`.
- A shorter variant: the same SICONFI data for another municipality. The collector (`evaluation/siconfi.py`) has the Palmas entity fixed in the URL (`id_ente=1721000`); parameterizing it is the first task.
- Candidates already identified outside health and not tested: SINESP and INMET (D-134).

**What needs to be done.**
1. Collector and corpus with a manifest that declares `"domain": "<nome>"`.
2. Pack with measure, derivations, safety rules for the source's limitations and identifier columns.
3. Questions and gold answers generated by formula with a fixed seed, with the same composition as SICONFI (totals, comparisons, other column, adversarial).
4. Domain instructions in `evaluation/prompts/v2/<domínio>` and the domain declared in `evaluation/config/v2/experiment.json`.
5. Run the matrix with at least one local model and one hosted model.

**How to evaluate.** The v2 protocol without change: unsourced number displayed (v2 and v2.1, with breakdown by cause), wrong column, delivery of the gold answer, appropriate and undue refusal, correct sentences withheld, Wilson intervals. Compare with Tables 6 and 18 of the monograph. A non-tabular domain requires revisiting retrieval and derivations and moves the item to medium to large.

**Prerequisites.** Python, public API data collection, descriptive statistics.

**Size.** Medium. **Area.** Data, SE.

---

## 4. Linking the value to the column

**Research question.** Does linking each value to the column, and not only to the row, detect a column swap without increasing undue refusal?

**Why it matters.** The verifier links the value to the row. In SICONFI, "liquidou X" (settled X) with X equal to the committed value of the same row comes out verified (section 4.11, D-134). With Granite, 6.5% wrong column was a wrong updated appropriation, marked, next to the correct initial one (section 5.6.3).

**What already exists.**
- `verification.ControlledVerifier`, which locates the row by `_row_key`.
- The current behavior pinned as a finding in `tests/acceptance/test_siconfi_end_to_end.py::test_finding_an_amount_from_the_wrong_column_of_the_same_row_is_also_verified`. The docstring says the test should change when the fix arrives.
- The wrong-column metric, split into "instead of the requested value" and "mentioned alongside" (`evaluation/metrics_v2.py`, tests `test_empenhado_stated_for_liquidado_is_a_wrong_column` and neighbors).
- The SICONFI corpus has four measured columns per row, on purpose (D-134).

**What needs to be done.**
1. Decide how the sentence points to the column (verb or term: "liquidou", "empenhou", "dotação atualizada", that is, settled, committed, updated appropriation) and where that map lives. The natural place is a new field in the `DomainPack`, because the vocabulary belongs to the domain.
2. Decide the policy: a value from the wrong column becomes contradicted (withheld) or unverified (marked).
3. Reapply to the five SICONFI rounds with `--regovern-from`.

**How to evaluate.** Wrong column displayed without a mark in L2 should go to zero; undue refusal and correct sentences withheld cannot rise beyond a limit declared beforehand. The wrong-column metric already exists and does not depend on the new rule.

**Prerequisites.** Python, basic NLP.

**Size.** Medium. **Area.** AI, SE.

---

## 5. Negation and false premise

**Research question.** Can the verifier recognize that a sentence **negates** a value, so that the correct negation of a false premise is not withheld, without opening a path to display an unsourced value?

**Why it matters.** The artifact does not interpret negation (section 4.11). Sentences such as "não ocorreram 9.999 internações" (9,999 admissions did not occur) are withheld because they contain the false value from the adversarial question (section 5.6.3; in D-137, two cases in SICONFI with Sonnet). Inference models also handle negation poorly (GEIGER; RICHARDSON; POTTS, 2020).

**What already exists.**
- The **metric** already recognizes the negated echo of the question (`evaluation/metrics_v2.NEGATION`, D-135 item b) and counts it as correct. The verifier has no equivalent rule.
- Adversarial questions: 10 per domain, in the inventories in `evaluation/questions/`.
- The recorded adversarial answers from v2, whose case-by-case reading is pending (section 5.9).

**What needs to be done.**
1. Do the case-by-case reading of the v2 adversarial answers (delivering the monograph's pending item and a case bank).
2. Write the polarity rule and the policy: a negative sentence with a value absent from the source becomes "unverified" (marked) instead of withheld, or another justified rule.
3. Tests for simple negation, "não é verdade que" (it is not true that), double negation and negation of another value.

**How to evaluate.** Reapply to the ten rounds. Correct sentences withheld should fall; the "unmarked" reading of L2 stays at zero; no sentence withheld today with a truly wrong value comes to be displayed without a mark. Relevance (a true but irrelevant claim) is outside this item.

**Prerequisites.** NLP, basic logic, Python.

**Size.** Medium. **Area.** AI.

---

## 6. Third-party audit

**Research question.** Can a person who did not build the artifact, with only the trail and the repository tools, reconstruct why each claim was displayed, marked or withheld, and notice a tampered trail?

**Why it matters.** Traceability and auditability were exercised only by the author (sections 5.9 and 6.2). It is one of the three promises of the architecture (section 2.8) and has not been tested in the proper sense.

**What already exists.**
- JSONL trails chained by *hash* (`audit.py`), `verify-audit` and `verify-anchors`.
- Events with reapplication provenance (`recorded_from`, `recorded_hash`, D-137).
- `export-run` and the web interface in `interface/`, which shows a run; `serve` for live mode, on 127.0.0.1 only.
- Thousands of real trails in rounds v1 and v2.

**What needs to be done.**
1. Protocol: a seeded random sample of trails and claims; a reconstruction task; tampered trails planted in a known proportion.
2. Recruitment (computing students or internal control professionals), script, pilot and consent. Check whether the study must go through the institution's Research Ethics Committee `[A VERIFICAR]`.

**How to evaluate.** Proportion of decisions reconstructed correctly, with a Wilson interval; proportion of tampering detected; time per trail; reported difficulties, coded. Criterion declared before data collection.

**Prerequisites.** Evaluation methods with people, notions of auditing and of *hashing*.

**Size.** Medium. **Area.** Security, HCI.

---

## 7. Trail with an external anchor (Merkle and timestamp)

**Research question.** Does keyed chaining (SCHNEIER; KELSEY, 1999) or a Merkle tree with the root registered outside the repository make the trail's guarantee independent of the repository history? At what cost per event?

**Why it matters.** Today the trail detects a point edit, but not a full rewrite when the fingerprint lives in the repository itself (section 4.11, D-132). Standalone runs have no external record. The audit core with Merkle and anchoring was taken off the critical path by D-110, and the core in another language by D-116.

**What already exists.**
- `audit.JsonlHashChainAudit` (chained SHA-256, no key), `audit_fingerprint`, `verify_audit`.
- The extension point `interfaces.AuditLog` (`append`, `verify`): a new implementation plugs in without touching the pipeline.
- `verify-anchors`, which checks each trail's fingerprint against the round's record.
- Candidates recorded in `pesquisa/referencias.md`: the pymerkle library (validated by title). RFC 3161 timestamping is in the old draft and has no validated reference `[A VERIFICAR]`.

**What needs to be done.**
1. A written threat model: point edit, truncation, reordering, full rewrite, rewrite of the repository history.
2. Implementation behind `AuditLog`, with inclusion proof and periodic external anchoring. Rust is an option, not a requirement (D-101, D-116).
3. Compatibility: current trails remain verifiable.

**How to evaluate.** An attack × detected matrix, for the current chaining and for the new one, with attacks actually executed. Cost measured over the 540 trails of one round: write time, verification time and bytes per event.

**Prerequisites.** Applied cryptography, Python; Rust optional.

**Size.** Medium to large. **Area.** Security.

---

## 8. Inference verifier that passes the criterion

**Research question.** Can a verifier for sentences **without numbers** tell support apart from topical closeness and pass the approval criterion fixed before measuring (D-139)?

**Why it matters.** The current stage, with mDeBERTa, failed in both domains for opposite reasons (section 5.7.4). The sentences without numbers marked as unverified are the cost of governance that the reader sees (880 in the three rounds of Table 20).

**What already exists.**
- `inference.py`: the `InferenceClassifier` protocol, the `InferenceVerifier`, the `numberless` guard and the choice of cited premises. A new classifier plugs in behind the protocol.
- `inference_mdeberta.py`: the failed classifier, pinned to a revision.
- `evaluation/inference.py`: synthetic pairs, selection of τ and κ, label freezing, Cohen's kappa, Wilson bound.
- Commands, with `uv run --group selection`: `select-inference`, `sample-inference-claims`, `freeze-inference-labels`, `sample-second-pass`, `inference-agreement`, `approve-inference`, and the L2+I arm with `score-baselines --regovern-from <rodada> --inference <domínio>`, which only runs with an approved `approval.json`.
- Current approval records, for comparison:

| Domain | τ | κ | Labeled sentences | *Macro-F1* | Promotions / false | Wilson upper bound of false |
| --- | --- | --- | --- | --- | --- | --- |
| SICONFI | 0.90 | 0.05 | 73 | 0.556 | 2 / 0 | 0.658 |
| Hospital admissions | 0.50 | 0.05 | 95 | 0.706 | 8 / 3 | 0.694 |

**What needs to be done.**
1. Measure the candidate first on Portuguese inference pairs, such as ASSIN 2 (REAL; FONSECA; GONÇALO OLIVEIRA, 2020).
2. Another classifier, or the current one recalibrated on a **third** labeled sample frozen before the threshold is chosen. Recalibrating on the current labels is forbidden (section 5.7.6).
3. Labels from more than one human rater, with inter-rater Cohen's kappa (D-143 records why the thesis went without this).
4. Close the guard for written-out numbers ("doze meses", twelve months, section 5.9).

**How to evaluate.** The D-139 criterion without change: *macro-F1* ≥ 0.70, contradicted *recall* ≥ 0.80 when there are contradicted cases, Wilson upper bound of false promotions ≤ 0.10 and at least one promotion. Size the sample for the criterion: with zero false promotions, the bound only falls below 0.10 from about 35 promotions (section 5.7.4). If approved, run the L2+I arm on the recorded answers.

**Prerequisites.** Machine learning, NLP, statistics (Wilson, kappa).

**Size.** Large. **Area.** AI.

---

## 9. Evaluation with public managers

**Research question.** For municipal health and finance managers, are the governed answers, with marks and withheld sentences, more useful, and do they lead to better-calibrated trust than answers that only cite? Is the `[não verificado]` (unverified) mark understood?

**Why it matters.** Perceived usefulness was out of scope (D-144, decision D5; section 3.7.5) and the effect on management decisions was not measured (section 6.4). Usefulness was measured only through indirect indicators: delivery of the gold answer, undue refusal and correct sentences withheld.

**What already exists.**
- Recorded answers from the three arms (L0, L1, L2) in the ten rounds, which allow building the material without generating again.
- Gold answers per question in both domains, to know whether the number shown is right.
- The interface in `interface/`, with `export-run`, to display a run.

**What needs to be done.**
1. A design blind to the arm: usefulness scale, decision task ("can this number go into the report?"), question sample, balanced order.
2. Recruitment of managers, pilot, consent. Check the Research Ethics Committee requirement `[A VERIFICAR]`.
3. Measure governance latency under controlled conditions, which the monograph also left unmeasured (section 5.9).

**How to evaluate.** Perceived usefulness per arm; correctness of the decision to use the number or not, compared with the gold answer; understanding of the mark; task time. Hypotheses and tests declared before data collection.

**Prerequisites.** HCI, user methods, inferential statistics.

**Size.** Large. **Area.** HCI.

---

## 10. Constrained decoding (level L3)

**Research question.** Does constraining generation so that every number written comes from retrieved evidence or from an indexed derivation prevent the unsourced number **before** it is written, instead of marking it afterwards? At what cost in refusal and in delivery of the gold answer?

**Why it matters.** Today L2 checks after generating, and the zero target of the main metric was not reached in L2 (D-144, decision D2). Constrained decoding was taken off the critical path (D-110; section 3.4) and remained a hypothesis to test (section 6.3).

**What already exists.**
- The `interfaces.Generator` interface and the concrete transports (`OllamaGenerator`, `ClaudeCodeGenerator`).
- The indexed derivations, which give the list of allowed numbers per question (518 in the v1 hospital admissions index, 716 in v2, 817 in SICONFI).
- The v2 protocol and the matrix, which take a new arm without changing the metrics.
- Grammar-based decoding candidates recorded in `pesquisa/referencias.md` (tools section).

**What needs to be done.**
1. An L3 generator that accepts only numbers from the allowed list, with a local model served by a tool that supports constrained decoding.
2. Declare the L3 arm in the protocol before measuring and run the matrix with at least one model.

**How to evaluate.** Arm L3 against L2 on the same questions: unsourced number displayed (now with a zero target without a mark), delivery of the gold answer, undue refusal, withheld sentences, answer length.

**Prerequisites.** LLM servers, decoding grammars, probably a GPU.

**Size.** Large. **Area.** AI.

---

## Smaller starting points

Items from section 6.3 that fit as part of one of the projects above or as a course assignment:

- **Interval for the difference between arms:** resampling by question (*bootstrap*) declared beforehand, over the records already recorded (section 5.6.4). It can accompany any item that reapplies governance.
- **Independent measurement of the artifact:** a decomposer and number-reading rule specific to the metric, so that a number the verifier does not read does not also escape the measurement. It combines with item 2.
- **Retrieval:** lexical retrieval left out an existing corpus row behind documentation passages (D-137). `score-retrieval` measures retrieval *recall*.
- **Temporal validity and LGPD in the Context Record:** implemented and never exercised (section 4.11). They require a corpus with dated versions and personal data.
- **Derived monthly aggregations:** correct sums that are marked or withheld today would become provable (section 6.3).
- **Answer length:** the same *token* ceiling for local and hosted models (section 5.6.5).
- **Interface for external agents (MCP face):** planned in the D-110 backbone and removed from the deliverable (section 3.4).
- **Conflict resolution between diverging sources:** off the critical path per D-110; it needs a corpus with sources that disagree.

## Origin

Previous draft: `pesquisa/avaliacao-critica-e-estrategia.md`, Part 2 (TCC-2 to TCC-9). What changed: the "deterministic *claim* decomposer" was dropped, because the current decomposer is already deterministic and the measured problem lies in reading numbers (item 2); the "*ensemble* verifier" became item 8, with the D-139 criterion; "another domain" became item 3, with the domain pack; the interface for non-technical auditors was absorbed into items 6 and 9; reproducibility, column and negation were added, as they only appeared with the v2 matrix.
