import hashlib
from pathlib import Path

from evidence_governance.cli import metrics_side_by_side

EVALUATION = Path(__file__).parents[2] / "evaluation"


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_v1_gets_both_readings_without_touching_its_files() -> None:
    frozen = [EVALUATION / "runs" / "v1" / name for name in ("records.jsonl", "report.json")]
    before = [digest(path) for path in frozen]

    result = metrics_side_by_side(EVALUATION, "v1", "v1", "v1")

    assert [digest(path) for path in frozen] == before
    assert result["run"] == "v1"
    assert result["metrics_v2"]["metrics_version"] == "v2"
    assert result["metrics_v21"]["metrics_version"] == "v2.1"
    for arm, v2 in result["metrics_v2"]["per_arm"].items():
        v21 = result["metrics_v21"]["per_arm"][arm]
        assert v21["unsupported_value_rate"] <= v2["unsupported_value_rate"]
        assert v21["runs"] == v2["runs"] == 180
