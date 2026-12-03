import json
import shutil
from pathlib import Path

from evidence_governance.cli import measure_run
from evidence_governance.generators import ClaudeCodeGenerator

EVALUATION = Path(__file__).parents[2] / "evaluation"


class ModelReportingGenerator:
    """Answers like a hosted model that may fall back to another model."""

    def __init__(self, model: str) -> None:
        self.model = model
        self.last_call: dict[str, object] = {}

    def generate(self, question: str, evidences: list[object]) -> str:
        self.last_call = {"backend": "teste", "model": self.model} if evidences else {}
        return "Não há valor a afirmar."

    def generate_unconditioned(self, question: str) -> str:
        self.last_call = {"backend": "teste", "model": self.model}
        return "Não há valor a afirmar."


def _root(tmp_path: Path) -> Path:
    root = tmp_path / "evaluation"
    for part in ("corpus/siconfi-v1", "gold/siconfi-v1", "protocol", "config/v2", "prompts"):
        shutil.copytree(EVALUATION / part, root / part)
    return root


def test_every_trail_and_record_names_the_model_that_answered(tmp_path: Path) -> None:
    root = _root(tmp_path)
    trails = tmp_path / "trails"
    path = measure_run(
        root,
        "v2-teste",
        "siconfi-v1",
        "siconfi-v1",
        ModelReportingGenerator("claude-sonnet-5-1"),
        trails,
        1,
        None,
        model_id="claude-sonnet-5-5",
    )

    records = [
        json.loads(line) for line in (path.parent / "records.jsonl").read_text().splitlines()
    ]
    assert {record["model"] for record in records} == {"claude-sonnet-5-1"}
    trail = (trails / f"{records[0]['question_id']}-L2-1.jsonl").read_text()
    assert '"model":"claude-sonnet-5-1"' in trail

    provenance = json.loads(path.read_text())["provenance"]
    assert provenance["model_id"] == "claude-sonnet-5-5"
    assert provenance["models_seen"] == ["claude-sonnet-5-1"]


def test_a_replayed_run_keeps_the_model_of_its_trail(tmp_path: Path) -> None:
    root = _root(tmp_path)
    trails = tmp_path / "trails"
    args = (root, "v2-teste", "siconfi-v1", "siconfi-v1")
    measure_run(*args, ModelReportingGenerator("modelo-a"), trails, 1, None, model_id="a")
    path = measure_run(*args, ModelReportingGenerator("modelo-b"), trails, 1, None, model_id="a")

    assert json.loads(path.read_text())["provenance"]["models_seen"] == ["modelo-a"]


def test_a_call_that_did_not_happen_leaves_no_model_behind() -> None:
    def runner(argv: list[str], stdin: str, cwd: Path) -> str:
        return json.dumps(
            {
                "subtype": "success",
                "is_error": False,
                "result": "ok",
                "modelUsage": {"claude-sonnet-5-5": {}},
                "usage": {},
            }
        )

    generator = ClaudeCodeGenerator("claude-sonnet-5-5", "low", "s", "u", runner=runner)
    generator.generate_unconditioned("Quanto?")
    assert generator.last_call["model"] == "claude-sonnet-5-5"
    generator.generate("Quanto?", [])
    assert generator.last_call == {}


def test_a_run_answered_by_one_model_refuses_another(tmp_path: Path) -> None:
    import pytest

    from evidence_governance.cli import ProtocolMismatchError

    root = _root(tmp_path)
    trails = tmp_path / "trails"
    args = (root, "v2-teste", "siconfi-v1", "siconfi-v1")
    measure_run(
        *args, ModelReportingGenerator("qwen2.5:7b"), trails, 1, None, model_id="qwen2.5-7b"
    )
    with pytest.raises(ProtocolMismatchError, match="qwen2.5-7b"):
        measure_run(
            *args,
            ModelReportingGenerator("claude-opus-5-5"),
            trails,
            1,
            None,
            model_id="claude-opus-5-5",
        )
