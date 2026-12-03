import subprocess
import sys
from pathlib import Path


def test_freeze_command_creates_manifest_without_benchmark_run(tmp_path) -> None:
    artifact_root = Path(__file__).parents[2]
    output = tmp_path / "manifest.json"
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "evidence_governance.cli",
            "freeze-experiment",
            "--evaluation-root",
            str(artifact_root / "evaluation"),
            "--output",
            str(output),
        ],
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0, result.stdout
    assert "FREEZE CRIADO" in result.stdout
    assert output.is_file()
    assert not list((artifact_root / "evaluation" / "runs").glob("*.jsonl"))
