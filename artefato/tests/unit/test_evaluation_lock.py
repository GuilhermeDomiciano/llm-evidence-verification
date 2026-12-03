import os
from pathlib import Path

import pytest

from evidence_governance.corpus import Corpus
from evidence_governance.evaluation.baselines import MeasurementInProgress, run_all_arms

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


class StubGenerator:
    def generate(self, question: str, evidences: list[object]) -> str:
        return "Em 2008 houve 4130 internações."

    def generate_unconditioned(self, question: str) -> str:
        return "Em 2008 houve 4130 internações."


def _run(corpus: Corpus, tmp_path: Path) -> list[dict[str, object]]:
    return run_all_arms(
        corpus,
        GOLD,
        QUESTIONS,
        StubGenerator(),
        tmp_path / "audits",
        repetitions=1,
        records_path=tmp_path / "runs" / "records.jsonl",
    )


def test_a_live_measurement_refuses_a_second_one(tmp_path: Path, evaluation_corpus: Corpus) -> None:
    lock = tmp_path / "runs" / "records.jsonl.lock"
    lock.parent.mkdir(parents=True, exist_ok=True)
    lock.write_text(str(os.getpid()), encoding="utf-8")

    with pytest.raises(MeasurementInProgress):
        _run(evaluation_corpus, tmp_path)


def test_a_lock_left_by_a_dead_run_does_not_block(
    tmp_path: Path, evaluation_corpus: Corpus
) -> None:
    lock = tmp_path / "runs" / "records.jsonl.lock"
    lock.parent.mkdir(parents=True, exist_ok=True)
    # Processo que não existe mais: matar a medição não pode inutilizar a próxima.
    lock.write_text("999999", encoding="utf-8")

    records = _run(evaluation_corpus, tmp_path)

    assert len(records) == 3
    assert not lock.exists()


def test_the_lock_is_released_when_the_run_ends(tmp_path: Path, evaluation_corpus: Corpus) -> None:
    _run(evaluation_corpus, tmp_path)

    assert not (tmp_path / "runs" / "records.jsonl.lock").exists()
