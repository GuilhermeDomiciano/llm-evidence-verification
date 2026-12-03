import json
import shutil
from pathlib import Path

from evidence_governance.cli import estimate_usage

EVALUATION = Path(__file__).parents[2] / "evaluation"


class PilotGenerator:
    def __init__(self) -> None:
        self.prompts: list[str] = []
        self.last_call: dict[str, object] = {}

    def generate(self, question: str, evidences: list[object]) -> str:
        self.last_call = {"model": "m", "input_tokens": 2000, "output_tokens": 80}
        return "ok"


def test_the_estimate_covers_both_domains_with_the_declared_protocol(tmp_path: Path) -> None:
    root = tmp_path / "evaluation"
    for part in ("corpus", "gold", "questions", "protocol", "config/v2", "prompts"):
        shutil.copytree(EVALUATION / part, root / part)
    used: list[tuple[str, str]] = []

    def factory(evaluation_root: Path, model_id: str, prompts: str) -> PilotGenerator:
        used.append((model_id, prompts))
        return PilotGenerator()

    path = estimate_usage(root, "claude-sonnet-5-5", 2, factory)
    report = json.loads(path.read_text(encoding="utf-8"))

    assert path == root / "generators" / "v2" / "estimate" / "claude-sonnet-5-5.json"
    assert sorted(used) == [
        ("claude-sonnet-5-5", "v2/internacoes"),
        ("claude-sonnet-5-5", "v2/siconfi"),
    ]
    siconfi = report["domains"]["siconfi"]
    # 60 perguntas, 3 repetições, top-20: todas com evidência no domínio 2.
    assert siconfi["calls"]["total"] == 60 * 3 * 3
    assert siconfi["estimate"]["pilot_size"] == 2
    assert report["total_calls"] == sum(d["calls"]["total"] for d in report["domains"].values())
    assert report["total"]["input_tokens"] == 2000 * report["total_calls"]
