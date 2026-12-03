import pytest

from evidence_governance.corpus import Corpus
from evidence_governance.evaluation.usage import count_calls, extrapolate, pilot


class CountingGenerator:
    def __init__(self) -> None:
        self.calls = 0
        self.last_call: dict[str, object] = {}

    def generate(self, question: str, evidences: list[object]) -> str:
        self.calls += 1
        self.last_call = {"model": "m", "input_tokens": 1000, "output_tokens": 50}
        return "ok"

    def generate_unconditioned(self, question: str) -> str:
        self.calls += 1
        self.last_call = {"model": "m", "input_tokens": 100, "output_tokens": 50}
        return "ok"


QUESTIONS = [
    {"id": "Q1", "question": "Quantas internações em 2008?"},
    {"id": "Q2", "question": "xyzzy plugh"},
]


def test_a_question_without_evidence_costs_only_the_l0_call(evaluation_corpus: Corpus) -> None:
    counts = count_calls(evaluation_corpus, QUESTIONS, top_k=5, repetitions=3)

    # Q1: L0 + L1 + L2 em 3 repetições; Q2 sem evidência: só L0.
    assert counts == {"L0": 6, "L1": 3, "L2": 3, "total": 12, "without_evidence": ["Q2"]}


def test_the_pilot_calls_the_model_with_the_retrieved_evidence(evaluation_corpus: Corpus) -> None:
    generator = CountingGenerator()
    calls = pilot(generator, evaluation_corpus, QUESTIONS, top_k=5, size=2)

    assert generator.calls == 1
    assert calls[0]["question_id"] == "Q1"
    assert calls[0]["call"]["input_tokens"] == 1000


def test_the_estimate_is_the_pilot_mean_times_the_calls() -> None:
    calls = [
        {"call": {"input_tokens": 1000, "output_tokens": 40, "cost_usd_equivalent": 0.02}},
        {"call": {"input_tokens": 3000, "output_tokens": 60, "cost_usd_equivalent": 0.04}},
    ]
    estimate = extrapolate(calls, total_calls=100)

    assert estimate["per_call"]["input_tokens"] == pytest.approx(2000)
    assert estimate["total"]["input_tokens"] == pytest.approx(200_000)
    assert estimate["total"]["output_tokens"] == pytest.approx(5_000)
    assert estimate["total"]["cost_usd_equivalent"] == pytest.approx(3.0)
    assert estimate["pilot_size"] == 2


def test_an_estimate_without_pilot_calls_is_refused() -> None:
    with pytest.raises(ValueError):
        extrapolate([], total_calls=10)


def test_the_pilot_spreads_over_the_categories(evaluation_corpus: Corpus) -> None:
    questions = [{"id": f"Q{i}", "question": "Quantas internações em 2008?"} for i in range(10)]
    calls = pilot(CountingGenerator(), evaluation_corpus, questions, top_k=5, size=2)

    assert [call["question_id"] for call in calls] == ["Q0", "Q5"]
