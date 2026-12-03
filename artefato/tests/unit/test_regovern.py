import json
from pathlib import Path

import pytest

from evidence_governance.corpus import Corpus
from evidence_governance.evaluation.baselines import run_all_arms
from evidence_governance.evaluation.regovern import (
    RecordedGenerator,
    RegovernError,
    regovern_run,
)

QUESTIONS = [
    {
        "id": "TOT-001",
        "category": "totals",
        "question": "Quantas internações em 2008?",
        "query_kind": "annual_total",
        "parameters": {"year": 2008},
    }
]
GOLD = [
    {
        "question_id": "TOT-001",
        "category": "totals",
        "reference_answer": "4130 internações.",
        "expected_verdict": "supported",
    }
]


class CountingModel:
    """Stands in for a paid model: every call is counted and carries its own metadata."""

    def __init__(self) -> None:
        self.calls = 0
        self.last_call: dict[str, object] = {}

    def _answer(self) -> str:
        self.calls += 1
        self.last_call = {"backend": "claude-code", "model": "m-1", "session_id": f"s-{self.calls}"}
        return f"Em 2008 houve 4130 internações, resposta {self.calls}."

    def generate(self, question: str, evidences: list[object]) -> str:
        return self._answer()

    def generate_unconditioned(self, question: str) -> str:
        return self._answer()


def measured(corpus: Corpus, tmp_path: Path) -> Path:
    records = tmp_path / "src" / "records.jsonl"
    records.parent.mkdir(parents=True)
    run_all_arms(
        corpus,
        GOLD,
        QUESTIONS,
        CountingModel(),
        tmp_path / "src-audits",
        repetitions=2,
        records_path=records,
    )
    return records


def test_the_recorded_answers_come_back_in_measurement_order(
    tmp_path: Path, evaluation_corpus: Corpus
) -> None:
    source = measured(evaluation_corpus, tmp_path)
    generator = RecordedGenerator.from_records(source, QUESTIONS)
    question = "Quantas internações em 2008?"

    assert generator.generate_unconditioned(question).endswith("resposta 1.")
    assert generator.generate(question, []).endswith("resposta 2.")
    assert generator.generate(question, []).endswith("resposta 3.")
    assert generator.generate_unconditioned(question).endswith("resposta 4.")


def test_the_call_metadata_of_the_original_answer_is_carried_with_its_origin(
    tmp_path: Path, evaluation_corpus: Corpus
) -> None:
    source = measured(evaluation_corpus, tmp_path)
    generator = RecordedGenerator.from_records(source, QUESTIONS)
    generator.generate_unconditioned("Quantas internações em 2008?")

    assert generator.last_call["model"] == "m-1"
    assert generator.last_call["session_id"] == "s-1"
    assert str(generator.last_call["recorded_from"]).endswith("TOT-001-L0-1.jsonl")
    assert len(str(generator.last_call["recorded_hash"])) == 64


def test_an_arm_out_of_order_is_refused(tmp_path: Path, evaluation_corpus: Corpus) -> None:
    source = measured(evaluation_corpus, tmp_path)
    generator = RecordedGenerator.from_records(source, QUESTIONS)

    with pytest.raises(RegovernError):
        generator.generate("Quantas internações em 2008?", [])


def test_a_question_without_recorded_answers_is_refused(
    tmp_path: Path, evaluation_corpus: Corpus
) -> None:
    source = measured(evaluation_corpus, tmp_path)
    generator = RecordedGenerator.from_records(source, QUESTIONS)

    with pytest.raises(RegovernError):
        generator.generate_unconditioned("Quantas internações em 2009?")


def test_regoverning_writes_new_trails_and_leaves_the_original_ones_intact(
    tmp_path: Path, evaluation_corpus: Corpus
) -> None:
    source = measured(evaluation_corpus, tmp_path)
    before = {path.name: path.read_bytes() for path in (tmp_path / "src-audits").iterdir()}

    records = regovern_run(
        evaluation_corpus,
        GOLD,
        QUESTIONS,
        source,
        tmp_path / "new-audits",
        repetitions=2,
        top_k=5,
        records_path=tmp_path / "new" / "records.jsonl",
    )

    after = {path.name: path.read_bytes() for path in (tmp_path / "src-audits").iterdir()}
    assert after == before
    originals = [json.loads(line) for line in source.read_text("utf-8").splitlines()]
    assert [r["raw_answer"] for r in records] == [r["raw_answer"] for r in originals]
    assert {r["model"] for r in records} == {"m-1"}
    trail = (tmp_path / "new-audits" / "TOT-001-L2-1.jsonl").read_text("utf-8")
    assert '"generator":"RecordedGenerator"' in trail
    assert "recorded_from" in trail


def test_regoverning_refuses_when_answers_are_left_over(
    tmp_path: Path, evaluation_corpus: Corpus
) -> None:
    source = measured(evaluation_corpus, tmp_path)

    with pytest.raises(RegovernError):
        regovern_run(
            evaluation_corpus,
            GOLD,
            QUESTIONS,
            source,
            tmp_path / "new-audits",
            repetitions=1,
            top_k=5,
            records_path=tmp_path / "new" / "records.jsonl",
        )


def test_a_trail_changed_after_the_measurement_is_refused(
    tmp_path: Path, evaluation_corpus: Corpus
) -> None:
    source = measured(evaluation_corpus, tmp_path)
    trail = tmp_path / "src-audits" / "TOT-001-L0-1.jsonl"
    trail.write_text(trail.read_text("utf-8").replace("resposta 1", "resposta X"), "utf-8")
    generator = RecordedGenerator.from_records(source, QUESTIONS)

    with pytest.raises(RegovernError, match="alterada"):
        generator.generate_unconditioned("Quantas internações em 2008?")
