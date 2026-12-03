import sys
from pathlib import Path

import pytest

from evidence_governance import cli
from evidence_governance.cli import (
    FrozenRunError,
    audit_root_for,
    retrieval_paths,
    run_dir_for,
    run_provenance,
)


def test_frozen_v1_run_is_refused(tmp_path: Path) -> None:
    (tmp_path / "runs" / "v1").mkdir(parents=True)
    (tmp_path / "runs" / "v1" / "records.jsonl").write_text("x", encoding="utf-8")
    with pytest.raises(FrozenRunError, match="v1"):
        run_dir_for(tmp_path, "v1")


def test_new_run_gets_its_own_directory(tmp_path: Path) -> None:
    assert run_dir_for(tmp_path, "v2-teste") == tmp_path / "runs" / "v2-teste"


def test_score_baselines_refuses_the_frozen_run_before_measuring(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "runs" / "v1").mkdir(parents=True)
    (tmp_path / "runs" / "v1" / "records.jsonl").write_text("intocado", encoding="utf-8")
    monkeypatch.setattr(
        sys,
        "argv",
        ["evidence-governance", "score-baselines", "--evaluation-root", str(tmp_path)],
    )
    assert cli.main() == 1
    assert "MEDIÇÃO RECUSADA" in capsys.readouterr().out
    assert (tmp_path / "runs" / "v1" / "records.jsonl").read_text(encoding="utf-8") == "intocado"


def test_v1_keeps_its_frozen_trail_directory() -> None:
    assert audit_root_for("v1", None) == Path("audits/baselines")


def test_a_new_run_never_reuses_the_v1_trails() -> None:
    assert audit_root_for("v2-teste", None) == Path("audits/runs/v2-teste")


def test_an_explicit_audit_root_wins() -> None:
    assert audit_root_for("v2-teste", Path("x")) == Path("x")


@pytest.mark.parametrize("name", ["v1/", "./v1", "V1", "../runs/v1", "runs/v1", ""])
def test_variants_of_the_frozen_run_name_are_refused(tmp_path: Path, name: str) -> None:
    (tmp_path / "runs" / "v1").mkdir(parents=True)
    (tmp_path / "runs" / "v1" / "records.jsonl").write_text("x", encoding="utf-8")
    with pytest.raises(FrozenRunError):
        run_dir_for(tmp_path, name)


def test_run_provenance_names_what_was_measured() -> None:
    provenance = run_provenance("v2-teste", "corpus-x", "siconfi", "v2", "v3")
    assert provenance == {
        "run": "v2-teste",
        "corpus_id": "corpus-x",
        "domain": "siconfi",
        "corpus_version": "v2",
        "gold_version": "v3",
    }


def test_retrieval_defaults_follow_the_corpus_domain() -> None:
    questions, output = retrieval_paths("siconfi", None, None)
    assert questions == Path("evaluation/questions/siconfi-v1/questions.json")
    assert output == Path("evaluation/retrieval/siconfi-v1/report.json")


def test_retrieval_defaults_of_v1_are_unchanged() -> None:
    assert retrieval_paths("internacoes", None, None) == (
        Path("evaluation/questions/v1/questions.json"),
        Path("evaluation/retrieval/v1/report.json"),
    )


def test_explicit_retrieval_paths_win() -> None:
    assert retrieval_paths("siconfi", Path("q"), Path("o")) == (Path("q"), Path("o"))
