from evidence_governance.domain import Claim, EvidenceObject, Verdict, VerificationResult
from evidence_governance.retrieval import RetrievedEvidence


class FakeGenerator:
    def __init__(self, answer: str) -> None:
        self.answer = answer

    def generate(self, question: str, evidences: list[RetrievedEvidence]) -> str:
        return self.answer


class FakeVerifier:
    """Returns a pre-arranged verdict per claim text, for demos and tests."""

    def __init__(self, verdicts: dict[str, Verdict], content: str = "") -> None:
        self.verdicts = verdicts
        self.content = content

    def verify(self, claim: Claim, evidences: list[RetrievedEvidence]) -> VerificationResult:
        verdict = self.verdicts[claim.text]
        consulted = [item.unit.id for item in evidences]
        if verdict is Verdict.NEUTRAL or not evidences:
            return VerificationResult(Verdict.NEUTRAL, None, consulted, "veredito fixo do fake")
        span_text = claim.text
        if verdict is Verdict.CONTRADICTED:
            span_text = (
                "A cobertura vacinal contra sarampo em Palmas no 2º quadrimestre de 2026 foi 87,2%."
            )
        unit = evidences[0].unit
        start = self.content.index(span_text) if span_text in self.content else unit.span_start
        evidence = EvidenceObject(
            claim_id=claim.id,
            context_id=unit.context_id,
            context_sha256="",
            span_text=span_text,
            span_start=start,
            span_end=start + len(span_text),
            verdict=verdict,
        )
        return VerificationResult(
            verdict,
            evidence,
            consulted,
            "veredito fixo do fake",
            cited_unit_id=unit.id,
        )
