# Demonstration interface

An **intermediate** interface, built to show the advisor the pipeline that already exists.
It is not the final interface of the artifact and adds no capability to it. Everything shown
here was produced by the artifact in `../artefato` and recorded in the audit trail.

The screen reads **only the trail**. Nothing is recomputed for display, and nothing appears
that the artifact did not record when the run happened.

## Run

```bash
cd interface
npm install
npm run dev
```

The screen opens on a recorded run, in `public/runs/`. To generate runs:

```bash
cd ../artefato
uv run evidence-governance ask "Quantas internações no ano 2008 e mes 1?" --audit-dir /tmp/eg
uv run evidence-governance export-run /tmp/eg/ask-audit.jsonl --run-id derivado \
  --output ../interface/public/runs/derivado.json
uv run evidence-governance export-metrics
```

## The two screens

**Run** shows the six stages of the flow, in the order they happened: corpus and integrity,
question, retrieved evidence, raw answer, claims and governed answer. The spine on the left
is used for navigation and shows the integrity of the trail. The blocked claim appears
redacted in the governed answer and opens when activated, with its verdict and reason.
Governance that hides content without letting anyone audit it would be censorship.

**Measured numbers** shows the retrieval and verifier tables, including the one that failed
and the comparability caveat from D-122. These numbers come from the set of 60 questions,
not from the run on screen: a run is an event, a measurement is an aggregate.

## Live mode

Runs the real pipeline, with the real corpus, and requires the local server:

```bash
cd ../artefato
uv run evidence-governance serve
```

The server listens **only on 127.0.0.1** and refuses any other address in code. With the
Ollama generator the answer takes tens of seconds; the default path for a presentation is
the recorded run.

## Tests

```bash
npm test
```
