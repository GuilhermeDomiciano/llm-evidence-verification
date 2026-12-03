import pytest

from evidence_governance.audit import JsonlHashChainAudit, verify_audit
from evidence_governance.corpus import corpus_from_context
from evidence_governance.domain import Decision, Verdict
from evidence_governance.fakes import FakeGenerator, FakeVerifier
from evidence_governance.integrity import ContextIntegrityError
from evidence_governance.pipeline import GovernancePipeline
from evidence_governance.retrieval import LexicalRetriever

ANSWER = (
    "A cobertura vacinal contra sarampo em Palmas no 2º quadrimestre de 2026 foi 87,2%. "
    "A meta nacional de cobertura contra sarampo é 95%. "
    "A cobertura reflete uma tendência nacional de queda. "
    "A cobertura vacinal contra sarampo em Palmas no 2º quadrimestre de 2026 foi 99%."
)
VERDICTS = {
    "A cobertura vacinal contra sarampo em Palmas no 2º quadrimestre de 2026 foi 87,2%.": (
        Verdict.SUPPORTED
    ),
    "A meta nacional de cobertura contra sarampo é 95%.": Verdict.SUPPORTED,
    "A cobertura reflete uma tendência nacional de queda.": Verdict.NEUTRAL,
    "A cobertura vacinal contra sarampo em Palmas no 2º quadrimestre de 2026 foi 99%.": (
        Verdict.CONTRADICTED
    ),
}


def build(context, audit_path):
    corpus = corpus_from_context(context)
    pipeline = GovernancePipeline(
        retriever=LexicalRetriever(corpus.units),
        generator=FakeGenerator(ANSWER),
        verifier=FakeVerifier(VERDICTS, context.content),
        audit=JsonlHashChainAudit(audit_path),
    )
    return corpus, pipeline


def test_pipeline_governs_mixed_verdicts_and_audits_them(context, tmp_path) -> None:
    audit_path = tmp_path / "audit.jsonl"
    corpus, pipeline = build(context, audit_path)

    result = pipeline.run("Qual a cobertura vacinal contra sarampo?", corpus)

    assert [item.decision for item in result.governed_claims] == [
        Decision.VERIFIED,
        Decision.VERIFIED,
        Decision.UNVERIFIED,
        Decision.BLOCKED,
    ]
    assert "[não verificado]" in result.rendered_answer
    assert "99%" not in result.rendered_answer
    verify_audit(audit_path)


def test_pipeline_stops_before_generating_when_the_source_changed(context, tmp_path) -> None:
    changed = context.__class__(**{**context.__dict__, "content": context.content + "alterado"})
    corpus, pipeline = build(changed, tmp_path / "audit.jsonl")

    with pytest.raises(ContextIntegrityError):
        pipeline.run("pergunta", corpus)
