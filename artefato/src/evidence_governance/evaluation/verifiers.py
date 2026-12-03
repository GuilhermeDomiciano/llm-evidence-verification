import json
import time
from dataclasses import dataclass


@dataclass(frozen=True)
class CandidateResult:
    candidate: str
    scores: list[float]
    latency_ms: list[float]


HHEM_REPOSITORY = "vectara/hallucination_evaluation_model"
HHEM_REVISION = "8e4a2e6e96c708cc76c2344f7e4757df2515292c"


def score_hhem(pairs: list[dict[str, object]]) -> CandidateResult:
    """Score the rejected HHEM candidate.

    HHEM ships custom modelling code, so loading it runs Python from the model
    repository. The revision is pinned to a reviewed commit so the executed code
    cannot change under us. This candidate was rejected and is not part of the
    tracer bullet; the function exists only to reproduce the selection report.
    """
    from transformers import AutoModelForSequenceClassification

    model = AutoModelForSequenceClassification.from_pretrained(
        HHEM_REPOSITORY, revision=HHEM_REVISION, trust_remote_code=True
    )
    scores, latencies = [], []
    for pair in pairs:
        start = time.perf_counter()
        scores.append(float(model.predict([(pair["evidence_text"], pair["claim"])])[0]))
        latencies.append((time.perf_counter() - start) * 1000)
    return CandidateResult("hhem-2.1-open", scores, latencies)


def score_minicheck(pairs: list[dict[str, object]]) -> CandidateResult:
    from minicheck.minicheck import MiniCheck

    verifier = MiniCheck(model_name="flan-t5-large", batch_size=1)
    scores, latencies = [], []
    for pair in pairs:
        start = time.perf_counter()
        _, support_probabilities, _, _ = verifier.score([pair["evidence_text"]], [pair["claim"]])
        scores.append(float(support_probabilities[0]))
        latencies.append((time.perf_counter() - start) * 1000)
    return CandidateResult("minicheck-flan-t5-large", scores, latencies)


def score_controlled(
    pairs: list[dict[str, object]], questions: dict[str, str], with_safety: bool = False
) -> CandidateResult:
    """Score the controlled verifier on the same pairs as the model candidates.

    The controlled verifier reads a claim written in context, so the question is
    prepended to the terse reference answer: the gold claims carry the measured
    value but not the key that identifies its row, which the generated sentence
    does carry in a real run. Scores are binary because the verifier returns a
    verdict, not a probability.

    The evidence stays exactly what the gold set records. What is added is the
    declared derivations applied to those same rows, so a derived reference
    answer can be confirmed. No new evidence is introduced.

    With ``with_safety`` the programmatic reporting-gap rule runs after the
    verdict, which measures the architecture rather than the component alone.
    Both conditions are reported separately, because the model candidates were
    measured as components.
    """
    from datetime import date

    from evidence_governance.corpus import EvidenceUnit
    from evidence_governance.derivation import derive_facts
    from evidence_governance.domain import Claim, ContextObject, LgpdClassification, Verdict
    from evidence_governance.integrity import sha256_text
    from evidence_governance.retrieval import RetrievedEvidence
    from evidence_governance.safety import apply_reporting_gap
    from evidence_governance.verification import ControlledVerifier, derivable_values

    scores, latencies = [], []
    for pair in pairs:
        evidence_text = str(pair["evidence_text"])
        context = ContextObject(
            id="ctx-evaluation",
            source_name="evidence",
            content=evidence_text,
            sha256=sha256_text(evidence_text),
            version="selection-v1",
            valid_from=date(2008, 1, 1),
            valid_until=date(2025, 12, 31),
            lgpd_classification=LgpdClassification.PUBLIC,
        )
        units = [
            EvidenceUnit(
                id="unit-001",
                context_id=context.id,
                source_name=context.source_name,
                span_text=evidence_text,
                span_start=0,
                span_end=len(evidence_text),
                projected_text=evidence_text,
            )
        ]
        for index, fact in enumerate(derive_facts(_rows_from_evidence(evidence_text, context)), 1):
            units.append(
                EvidenceUnit(
                    id=f"unit-d{index:03d}",
                    context_id=context.id,
                    source_name=context.source_name,
                    span_text=fact.projected_text,
                    span_start=0,
                    span_end=0,
                    projected_text=fact.projected_text,
                    derivation=fact.derivation,
                )
            )
        question = questions.get(str(pair["question_id"]), "").rstrip("?")
        claim = Claim(
            id="claim-001", text=f"{question}: {pair['claim']}", source_context_id=context.id
        )
        verifier = ControlledVerifier({context.id: context}, derivable_values(units))
        start = time.perf_counter()
        result = verifier.verify(claim, [RetrievedEvidence(unit=unit, score=1.0) for unit in units])
        verdict = result.verdict
        if with_safety:
            verdict, _ = apply_reporting_gap(claim, verdict)
        latencies.append((time.perf_counter() - start) * 1000)
        scores.append(1.0 if verdict is Verdict.SUPPORTED else 0.0)
    candidate = "controlled-rules-v1+safety" if with_safety else "controlled-rules-v1"
    return CandidateResult(candidate, scores, latencies)


def _rows_from_evidence(evidence_text: str, context: object) -> list[object]:
    """Read the gold evidence rows so the declared derivations can run on them.

    The gold set stores tabular evidence as a JSON list of row objects. Prose
    evidence yields no rows, and therefore no derivations.
    """
    from evidence_governance.derivation import SourceRow

    try:
        parsed = json.loads(evidence_text)
    except json.JSONDecodeError:
        return []
    if not isinstance(parsed, list):
        return []
    rows = []
    for entry in parsed:
        if not isinstance(entry, dict):
            continue
        values = {str(key): str(value) for key, value in entry.items()}
        rows.append(
            SourceRow(
                values=values,
                context_id=context.id,
                span_text=";".join(values.values()),
                span_start=0,
                span_end=0,
                context_sha256=context.sha256,
            )
        )
    return rows
