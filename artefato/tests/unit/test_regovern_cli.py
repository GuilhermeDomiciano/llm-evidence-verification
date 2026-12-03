from pathlib import Path

import pytest

from evidence_governance.cli import regovern_generator
from evidence_governance.evaluation.regovern import RecordedGenerator, RegovernError

QUESTIONS = [{"id": "Q1", "question": "Quanto?"}]
RECORD = (
    '{"question_id": "Q1", "condition": "L0", "repetition": 1, "raw_answer": "x",'
    ' "audit_path": "a.jsonl", "audit_hash": "h"}\n'
)


def source_run(root: Path, model: str | None = "claude-sonnet-5-5") -> None:
    run = root / "runs" / "fonte"
    run.mkdir(parents=True)
    (run / "records.jsonl").write_text(RECORD, encoding="utf-8")
    if model:
        (run / "model_id").write_text(model + "\n", encoding="utf-8")


def test_the_recorded_run_gives_its_answers_and_its_model(tmp_path: Path) -> None:
    source_run(tmp_path)
    generator, model = regovern_generator(tmp_path, "fonte", "fonte-d137", QUESTIONS)

    assert isinstance(generator, RecordedGenerator)
    assert model == "claude-sonnet-5-5"


def test_a_missing_source_run_is_refused(tmp_path: Path) -> None:
    with pytest.raises(RegovernError, match="fonte"):
        regovern_generator(tmp_path, "fonte", "fonte-d137", QUESTIONS)


def test_a_source_without_a_bound_model_is_refused(tmp_path: Path) -> None:
    source_run(tmp_path, model=None)
    with pytest.raises(RegovernError, match="modelo"):
        regovern_generator(tmp_path, "fonte", "fonte-d137", QUESTIONS)


def test_regoverning_into_the_source_run_is_refused(tmp_path: Path) -> None:
    source_run(tmp_path)
    with pytest.raises(RegovernError, match="outra"):
        regovern_generator(tmp_path, "fonte", "fonte", QUESTIONS)
