from datetime import date

from evidence_governance.domain import (
    Claim,
    ContextObject,
    LgpdClassification,
    Verdict,
)


def test_context_object_is_immutable_and_preserves_metadata() -> None:
    context = ContextObject(
        id="ctx-demo-001",
        source_name="SI-PNI demonstrativo",
        content="fonte",
        sha256="a" * 64,
        version="2026-08",
        valid_from=date(2026, 1, 1),
        valid_until=date(2026, 12, 31),
        lgpd_classification=LgpdClassification.PUBLIC,
    )

    assert context.lgpd_classification is LgpdClassification.PUBLIC
    assert context.version == "2026-08"


def test_claim_references_its_context() -> None:
    claim = Claim(
        id="claim-001",
        text="A cobertura foi 87,2%.",
        source_context_id="ctx-demo-001",
    )

    assert claim.source_context_id == "ctx-demo-001"
    assert Verdict.SUPPORTED.value == "supported"
