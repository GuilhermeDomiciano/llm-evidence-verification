import pytest

from evidence_governance.corpus import EvidenceUnit
from evidence_governance.domain import Claim
from evidence_governance.inference import (
    InferenceScores,
    InferenceVerifier,
    cited_premises,
    numberless,
)
from evidence_governance.retrieval import RetrievedEvidence


def unit(uid: str, text: str) -> RetrievedEvidence:
    return RetrievedEvidence(
        unit=EvidenceUnit(
            id=uid,
            context_id="ctx",
            source_name="metodologia.md",
            span_text=text,
            span_start=0,
            span_end=len(text),
            projected_text=text,
        ),
        score=1.0,
    )


RETRIEVED = [
    unit("u1", "Recorte: despesas exceto intraorçamentárias."),
    unit("u2", "Fonte: API do SICONFI."),
    unit("u3", "Relatório: RREO Anexo 02."),
]


class FakeClassifier:
    model_id = "fake"
    revision = "r0"

    def __init__(self, scores: dict[str, InferenceScores] | None = None) -> None:
        self.scores = scores or {}
        self.calls: list[tuple[str, str]] = []

    def classify(self, premise: str, hypothesis: str) -> InferenceScores:
        self.calls.append((premise, hypothesis))
        return self.scores.get(premise, InferenceScores(0.1, 0.85, 0.05))


def claim(text: str) -> Claim:
    return Claim(id="claim-001", text=text, source_context_id="ctx")


def test_a_sentence_with_a_number_never_reaches_the_classifier() -> None:
    classifier = FakeClassifier()
    verifier = InferenceVerifier(classifier, tau=0.9, kappa=0.1)

    assert verifier.judge(claim("Foram 473 internações [2]."), RETRIEVED) is None
    assert classifier.calls == []


def test_a_citation_alone_is_not_a_number() -> None:
    assert numberless("O recorte exclui despesas intraorçamentárias [3].")
    assert numberless("Ver evidências [1, 2] e [3].")
    assert not numberless("Em 2022 o recorte mudou [3].")


def test_cited_units_are_the_premises() -> None:
    assert [item.unit.id for item in cited_premises("Fonte oficial [2].", RETRIEVED)] == ["u2"]


def test_an_out_of_range_citation_falls_back_to_all_retrieved() -> None:
    premises = cited_premises("Fonte oficial [25].", RETRIEVED)
    assert [item.unit.id for item in premises] == ["u1", "u2", "u3"]


def test_without_evidence_nothing_is_judged() -> None:
    classifier = FakeClassifier()
    assert InferenceVerifier(classifier, 0.9, 0.1).judge(claim("Sem número."), []) is None
    assert classifier.calls == []


@pytest.mark.parametrize(
    ("other_contradiction", "promoted"),
    [(0.05, True), (0.2, False)],
)
def test_promotes_only_above_tau_and_below_kappa(
    other_contradiction: float, promoted: bool
) -> None:
    classifier = FakeClassifier(
        {
            RETRIEVED[0].unit.projected_text: InferenceScores(0.91, 0.04, 0.05),
            RETRIEVED[1].unit.projected_text: InferenceScores(
                0.1, 0.9 - other_contradiction, other_contradiction
            ),
        }
    )
    judgment = InferenceVerifier(classifier, tau=0.9, kappa=0.1).judge(
        claim("O recorte exclui despesas intraorçamentárias [1][2]."), RETRIEVED
    )

    assert judgment is not None
    assert judgment.promoted is promoted
    assert judgment.premise_unit_ids == ["u1", "u2"]


def test_entailment_below_tau_is_not_promoted() -> None:
    classifier = FakeClassifier(
        {RETRIEVED[0].unit.projected_text: InferenceScores(0.89, 0.1, 0.01)}
    )
    judgment = InferenceVerifier(classifier, tau=0.9, kappa=0.1).judge(
        claim("O recorte exclui despesas intraorçamentárias [1]."), RETRIEVED
    )
    assert judgment is not None and not judgment.promoted


def test_the_judgment_names_the_unit_and_records_truncation() -> None:
    classifier = FakeClassifier(
        {
            RETRIEVED[2].unit.projected_text: InferenceScores(0.95, 0.04, 0.01, truncated=True),
        }
    )
    judgment = InferenceVerifier(classifier, tau=0.9, kappa=0.1).judge(
        claim("O relatório é o RREO."), RETRIEVED
    )

    assert judgment is not None
    assert judgment.unit_id == "u3"
    assert judgment.truncated
    payload = judgment.payload()
    assert payload["model_id"] == "fake" and payload["revision"] == "r0"
    assert payload["tau"] == 0.9 and payload["kappa"] == 0.1
    assert payload["promoted"] is True


@pytest.mark.parametrize(
    "text",
    [
        "Os dados de [2019] excluem intraorçamentárias.",
        "Vale para [3, 2019].",
        "Em [4] o recorte excluía intraorçamentárias.",
        "O recorte vale desde ²⁰²⁰.",
        "Metade de ½ das despesas.",
    ],
)
def test_a_bracketed_or_unusual_number_never_reaches_the_classifier(text: str) -> None:
    # [n] só é citação quando todo índice aponta uma das evidências mostradas (aqui, 3)
    classifier = FakeClassifier()
    assert InferenceVerifier(classifier, 0.9, 0.1).judge(claim(text), RETRIEVED) is None
    assert classifier.calls == []
    assert not numberless(text, shown=len(RETRIEVED))


def test_a_valid_citation_still_reaches_the_classifier() -> None:
    classifier = FakeClassifier()
    InferenceVerifier(classifier, 0.9, 0.1).judge(claim("Fonte oficial [2, 3]."), RETRIEVED)
    assert classifier.calls and all("[" not in h for _, h in classifier.calls)
