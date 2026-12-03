from dataclasses import dataclass
from pathlib import Path
from time import perf_counter

from evidence_governance.audit import JsonlHashChainAudit
from evidence_governance.corpus import Corpus
from evidence_governance.domain import Decision
from evidence_governance.domains import get_pack
from evidence_governance.generators import call_record
from evidence_governance.pipeline import GovernancePipeline
from evidence_governance.policy import split_sentences
from evidence_governance.retrieval import LexicalRetriever
from evidence_governance.verification import ControlledVerifier, derivable_values

ARM_COMPLETED = "arm_completed"


def _record_cost(audit_path: Path, condition: str, elapsed_ms: float) -> None:
    """Close the trail with what the run cost.

    Latency belongs in the trail, not only in the aggregate: a trail that
    cannot say how long the decision took cannot be replayed into a complete
    record later.
    """
    JsonlHashChainAudit(audit_path).append(
        ARM_COMPLETED, {"condition": condition, "latency_ms": round(elapsed_ms, 3)}
    )


@dataclass(frozen=True)
class ArmRun:
    condition: str
    raw_answer: str
    displayed_text: str
    retrieved_evidence_ids: list[str]
    claims: list[dict[str, object]]
    latency_ms: float
    audit_path: Path


def _ungoverned_claims(answer: str, corpus_id: str) -> list[dict[str, object]]:
    """Every sentence displayed as generated: no mark, no block, no verdict.

    The claim record keeps the shape the metrics expect. `expected_verdict` is
    filled by the runner from the gold set, not here: this module knows what
    the arm did, never what was right.
    """
    return [
        {
            "claim_id": claim.id,
            "text": claim.text,
            "generated": True,
            "displayed": True,
            "marked_unverified": False,
            "blocked": False,
        }
        for claim in split_sentences(answer, corpus_id)
    ]


def run_l0(question: str, generator: object, audit_path: Path, corpus_id: str) -> ArmRun:
    """The model alone: no corpus, no retrieval, nothing to cite."""
    audit = JsonlHashChainAudit(audit_path)
    audit.append("question_received", {"question": question, "condition": "L0", "top_k": 0})
    started = perf_counter()
    answer = generator.generate_unconditioned(question)
    elapsed = (perf_counter() - started) * 1000
    audit.append(
        "answer_generated",
        {
            "generator": type(generator).__name__,
            "answer": answer,
            "condition": "L0",
            **call_record(generator),
        },
    )
    _record_cost(audit_path, "L0", elapsed)
    return ArmRun(
        condition="L0",
        raw_answer=answer,
        displayed_text=answer,
        retrieved_evidence_ids=[],
        claims=_ungoverned_claims(answer, corpus_id),
        latency_ms=elapsed,
        audit_path=audit_path,
    )


def run_l1(
    question: str, corpus: Corpus, generator: object, audit_path: Path, top_k: int = 5
) -> ArmRun:
    """Retrieval with citation, displayed without a gate: current practice."""
    audit = JsonlHashChainAudit(audit_path)
    audit.append(
        "corpus_loaded",
        {"corpus_id": corpus.corpus_id, "unit_count": len(corpus.units), "condition": "L1"},
    )
    audit.append("question_received", {"question": question, "condition": "L1", "top_k": top_k})
    retrieved = LexicalRetriever(corpus.units).retrieve(question, top_k)
    audit.append(
        "evidence_retrieved",
        {
            "evidences": [
                {"unit_id": item.unit.id, "score": round(item.score, 6)} for item in retrieved
            ]
        },
    )
    started = perf_counter()
    answer = generator.generate(question, retrieved)
    elapsed = (perf_counter() - started) * 1000
    audit.append(
        "answer_generated",
        {
            "generator": type(generator).__name__,
            "answer": answer,
            "condition": "L1",
            **call_record(generator),
        },
    )
    _record_cost(audit_path, "L1", elapsed)
    return ArmRun(
        condition="L1",
        raw_answer=answer,
        displayed_text=answer,
        retrieved_evidence_ids=[item.unit.id for item in retrieved],
        claims=_ungoverned_claims(answer, corpus.corpus_id),
        latency_ms=elapsed,
        audit_path=audit_path,
    )


def run_l2(
    question: str,
    corpus: Corpus,
    generator: object,
    audit_path: Path,
    top_k: int = 5,
    inference: object | None = None,
) -> ArmRun:
    """The governed architecture, unchanged: the pipeline the artefact ships."""
    started = perf_counter()
    result = GovernancePipeline(
        retriever=LexicalRetriever(corpus.units),
        generator=generator,
        verifier=ControlledVerifier(
            corpus.contexts,
            derivable_values(corpus.units),
            get_pack(corpus.domain).identifier_columns,
        ),
        audit=JsonlHashChainAudit(audit_path),
        inference=inference,  # type: ignore[arg-type]
    ).run(question, corpus, top_k=top_k)
    elapsed = (perf_counter() - started) * 1000
    claims = [
        {
            "claim_id": item.claim.id,
            "text": item.claim.text,
            "generated": True,
            "displayed": item.decision is not Decision.BLOCKED,
            "marked_unverified": item.decision is Decision.UNVERIFIED,
            "blocked": item.decision is Decision.BLOCKED,
        }
        | ({"verified_by": item.verified_by} if item.verified_by else {})
        for item in result.governed_claims
    ]
    _record_cost(result.audit_path, "L2", elapsed)
    return ArmRun(
        condition="L2",
        raw_answer=result.raw_answer,
        displayed_text=result.rendered_answer,
        retrieved_evidence_ids=[item.unit.id for item in result.retrieved],
        claims=claims,
        latency_ms=elapsed,
        audit_path=result.audit_path,
    )
