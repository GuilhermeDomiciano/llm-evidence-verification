import pytest

from evidence_governance.evaluation.inference import (
    approve,
    score_pairs,
    select_thresholds,
    wilson_upper,
)
from evidence_governance.inference import InferenceScores


def test_wilson_upper_matches_known_values() -> None:
    assert wilson_upper(0, 35) == pytest.approx(0.0989, abs=1e-4)
    assert wilson_upper(0, 35) <= 0.10
    assert wilson_upper(0, 34) > 0.10
    assert wilson_upper(0, 8) == pytest.approx(0.3244, abs=1e-4)
    assert wilson_upper(0, 0) == 1.0


def synthetic(label: str, entailment: float, contradiction: float = 0.01) -> dict:
    return {
        "pair_id": label,
        "label": label,
        "entailment": entailment,
        "contradiction": contradiction,
    }


def test_selection_keeps_precision_and_maximises_correct_promotions() -> None:
    scored = (
        [synthetic("supported", 0.85)] * 20
        + [synthetic("supported", 0.75)] * 10
        + [synthetic("unsupported", 0.72)] * 3
        + [synthetic("contradicted", 0.2, 0.9)] * 10
    )
    result = select_thresholds(scored)

    # τ 0,7 promove 30 certas + 3 erradas (precisão 0,91): não qualifica.
    # τ 0,8 promove 20 certas e nenhuma errada; τ 0,9 e 0,95 não promovem nada.
    assert result["selected"]["tau"] == 0.8
    assert len(result["grid"]) == 30


def test_tie_prefers_the_higher_tau() -> None:
    scored = [synthetic("supported", 0.99)] * 5 + [synthetic("unsupported", 0.3)] * 5
    assert select_thresholds(scored)["selected"]["tau"] == 0.95


def test_no_qualifying_point_selects_nothing() -> None:
    scored = [synthetic("unsupported", 0.99)] * 5
    assert select_thresholds(scored)["selected"] is None


def real(label: str, entailment: float, contradiction: float = 0.01) -> dict:
    return {
        "item_id": label,
        "label": label,
        "entailment": entailment,
        "contradiction": contradiction,
    }


def test_zero_promotions_fail() -> None:
    result = approve([real("sustentada", 0.5)] * 40 + [real("contradita", 0.1, 0.9)] * 10, 0.9, 0.1)
    assert result["promotions"] == 0
    assert result["approved"] is False


def test_approval_requires_all_three_criteria() -> None:
    good = (
        [real("sustentada", 0.95)] * 40
        + [real("sem base", 0.2)] * 20
        + [real("contradita", 0.1, 0.9)] * 10
    )
    assert approve(good, 0.9, 0.1)["approved"] is True

    few = (
        [real("sustentada", 0.95)] * 10
        + [real("sem base", 0.2)] * 20
        + [real("contradita", 0.1, 0.9)] * 10
    )
    result = approve(few, 0.9, 0.1)
    assert result["precision"] == 1.0 and result["false_promotion_upper"] > 0.10
    assert result["approved"] is False

    leaky = good + [real("contradita", 0.95, 0.05)] * 5
    assert approve(leaky, 0.9, 0.1)["approved"] is False


def test_unintelligible_items_are_counted_apart() -> None:
    items = (
        [real("sustentada", 0.95)] * 40
        + [real("ininteligível", 0.95)] * 3
        + [real("contradita", 0.1, 0.9)] * 5
    )
    result = approve(items, 0.9, 0.1)
    assert result["unintelligible"] == 3
    assert result["promotions"] == 40


class TableClassifier:
    model_id = "t"
    revision = "r"

    def classify(self, premise: str, hypothesis: str) -> InferenceScores:
        return (
            InferenceScores(0.9, 0.05, 0.05) if premise == "A" else InferenceScores(0.1, 0.5, 0.4)
        )


def test_scoring_takes_the_maximum_over_premises_and_drops_citations() -> None:
    scored = score_pairs(
        TableClassifier(),
        [
            {
                "pair_id": "p",
                "label": "supported",
                "hypothesis": "Frase [2].",
                "premises": ["A", "B"],
            }
        ],
    )
    assert scored[0]["entailment"] == 0.9
    assert scored[0]["contradiction"] == 0.4
