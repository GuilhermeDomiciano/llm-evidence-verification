# How to contribute

This repository is a thesis built to be continued: another student takes the artifact, picks an extension and carries it forward as their own thesis. The rules below are the ones that supported the defense of the original work. They apply to whoever comes next.

Start by reading:

- [`README.md`](README.md): what the project is and where to start;
- [`artefato/README.md`](artefato/README.md): the artifact commands and what each measurement showed;
- [`docs/extending.md`](docs/extending.md): step by step for a new domain, a new model, a new metric and a small round;
- [`docs/follow-up-theses.md`](docs/follow-up-theses.md): extensions that fit in a thesis;
- [`pesquisa/decisoes.md`](pesquisa/decisoes.md): the decision log, with every decision already made (in Portuguese).

## 1. Every decision goes into the decision log

A decision about method, scope, stack, protocol or metric goes into `pesquisa/decisoes.md` before it becomes code or text, in the format used since D-001:

```markdown
## Decisão D-NNN — Título curto
**Data:** AAAA-MM-DD · **Etapa:** ...

**Decisão:** o que foi decidido.
**Justificativa:** por quê, com o número medido que levou a isso.
**Alternativas consideradas:** o que foi descartado e por quê.
**Trade-offs:** o que se perde.
**Exige aval do orientador:** SIM ou NÃO.
```

The fields are: decision, justification (with the measured number that led to it), alternatives considered, trade-offs, and whether the advisor's approval is required (yes or no).

Use the next free number (the last decision recorded today is D-146). Decisions are never deleted. If you change your mind, record a new one that cites the earlier one, as D-143 did with D-140.

Each work cycle also becomes a narrative in `relatorios/passo-a-passo-*.md`: we did X, ran into Y with these numbers, analyzed A, B and C, chose B for this reason, the numbers became Z, and that exposed W. Each link carries the number before and after.

## 2. R-IA-06: nothing invented

- A number goes into text, a table or a report only if the artifact actually produced it. No measurement, no number.
- A command cited in documentation must exist in the code (`artefato/src/evidence_governance/cli.py`) and must have been run.
- A reference is cited only with a validated status in `pesquisa/referencias.md` (URL or DOI actually accessed). Memory and slides do not count as sources.
- Anything still to be confirmed is marked `[A VERIFICAR]` (to be verified) or `[REQUER AVAL DO ORIENTADOR]` (requires the advisor's approval).

## 3. A negative finding is a result

A bug found, a measured limitation, a metric that could not be computed and a discarded alternative go into the record with the same weight as a gain. Examples from this project: the neural verifier that failed in both domains, the v2.1 rule that cut off the end of values and raised a rate from 2.8% to 12.8% (D-138), and the gold answer that said zero where the source recorded nothing (D-122). A test that pins an unwanted behavior as a finding (for example, `test_finding_an_amount_from_the_wrong_column_of_the_same_row_is_also_verified`) says so in its own name and docstring.

## 4. The frozen v1 and the v2 protocol are not touched

- `artefato/evaluation/runs/v1/` and the trails in `artefato/audits/baselines/` are the published round. The command `score-baselines --run v1` is refused by code, and `tests/acceptance/test_v1_regression.py` rebuilds the v1 report from the trails and compares it with the published one.
- `artefato/evaluation/protocol/v2.md`, `artefato/evaluation/config/v2/experiment.json` and `artefato/evaluation/prompts/v2/` go into the protocol `sha256` recorded in every v2 round (D-135). Editing any of them changes the hash of new rounds. A new metric goes in its own file and version, next to the previous one (D-138). Details in [`docs/extending.md`, part (c)](docs/extending.md#c-new-or-changed-metric-without-breaking-v1-and-the-v2-protocol).
- The frozen corpus, questions and gold answers have a `sha256` in the manifest and are not regenerated without `--force` and without a D-NNN.

## 5. Tests before a PR

```bash
cd artefato
uv run pytest -q        # roda offline; não depende de Ollama nem de rede
uv run ruff check .
uv run ruff format --check .
```

The test suite runs offline and does not depend on Ollama or on the network. From the root you can also run `./setup.sh test`. The suite must pass before you open a PR. New code comes with a test. Code that changes a measured behavior comes with the test that shows the change.

## 6. Models and data

- No corpus, gold answer or prompt is sent to an external service without a recorded decision. Local models run through Ollama on `localhost`. Claude models run through Claude Code, on the subscription of whoever runs them (D-136).
- Long measurements with a local model: run in the foreground, with the computer plugged in, and one model loaded at a time.
- New data comes with a `metodologia-coleta.md` (collection methodology) and the collection date.

## 7. Style

The monograph is written in direct Brazilian Portuguese, follows the ABNT standard and uses author-date citations. Code: Python 3.14 with `uv`, `pytest` and `ruff` (100-column lines).
