from evidence_governance.corpus import corpus_from_context
from evidence_governance.domain import Claim, Verdict
from evidence_governance.fakes import FakeGenerator, FakeVerifier
from evidence_governance.retrieval import LexicalRetriever


def retrieved(context, question: str):
    corpus = corpus_from_context(context)
    return LexicalRetriever(corpus.units).retrieve(question, top_k=3)


def test_fake_generator_returns_its_configured_answer() -> None:
    assert FakeGenerator("resposta fixa").generate("pergunta", []) == "resposta fixa"


def test_fake_verifier_returns_configured_evidence_for_supported_claim(context) -> None:
    claim = Claim("claim-001", "A meta nacional de cobertura contra sarampo é 95%.", context.id)
    verifier = FakeVerifier({claim.text: Verdict.SUPPORTED}, context.content)

    result = verifier.verify(claim, retrieved(context, "meta nacional de cobertura"))

    assert result.evidence is not None
    assert result.evidence.verdict is Verdict.SUPPORTED
    assert result.evidence.span_text == claim.text
    assert context.content[result.evidence.span_start : result.evidence.span_end] == claim.text


def test_fake_verifier_returns_no_evidence_for_neutral_claim(context) -> None:
    claim = Claim("claim-001", "A cobertura reflete uma tendência nacional de queda.", context.id)
    verifier = FakeVerifier({claim.text: Verdict.NEUTRAL}, context.content)

    result = verifier.verify(claim, retrieved(context, "tendência nacional de queda"))

    assert result.verdict is Verdict.NEUTRAL
    assert result.evidence is None
