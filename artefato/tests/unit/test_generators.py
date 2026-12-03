from evidence_governance.corpus import EvidenceUnit
from evidence_governance.generators import DeterministicGenerator
from evidence_governance.retrieval import RetrievedEvidence


def evidence(projected: str, identifier: str = "u1") -> RetrievedEvidence:
    unit = EvidenceUnit(
        id=identifier,
        context_id="ctx-teste",
        source_name="internacoes_anual.csv",
        span_text=projected,
        span_start=0,
        span_end=len(projected),
        projected_text=projected,
    )
    return RetrievedEvidence(unit=unit, score=1.0)


def test_generator_writes_one_sentence_per_evidence() -> None:
    answer = DeterministicGenerator().generate(
        "Quantas internações em 2008?",
        [evidence("ano=2008 internacoes=4130"), evidence("ano=2009 internacoes=4543", "u2")],
    )

    assert answer.count("Conforme") == 2
    assert answer.endswith(".")
    assert "4130" in answer
    assert "4543" in answer


def test_generator_without_evidence_says_so() -> None:
    answer = DeterministicGenerator().generate("Pergunta sem evidência", [])

    assert "não" in answer.lower()


def test_generator_is_reproducible() -> None:
    generator = DeterministicGenerator()
    evidences = [evidence("ano=2008 internacoes=4130")]

    assert generator.generate("pergunta", evidences) == generator.generate("pergunta", evidences)
