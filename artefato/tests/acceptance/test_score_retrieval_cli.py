import json
import subprocess
import sys
from pathlib import Path

MANIFEST = Path(__file__).parents[2] / "evaluation" / "corpus" / "v1" / "manifest.json"
QUESTIONS = Path(__file__).parents[2] / "evaluation" / "questions" / "v1" / "questions.json"


def test_score_retrieval_writes_a_report_with_its_provenance(tmp_path) -> None:
    output = tmp_path / "report.json"

    completed = subprocess.run(
        [
            sys.executable,
            "-m",
            "evidence_governance.cli",
            "score-retrieval",
            "--corpus",
            str(MANIFEST),
            "--questions",
            str(QUESTIONS),
            "--top-k",
            "5",
            "--output",
            str(output),
        ],
        capture_output=True,
        text=True,
        check=False,
    )

    assert completed.returncode == 0, completed.stdout + completed.stderr
    assert "RECUPERAÇÃO MEDIDA" in completed.stdout
    report = json.loads(output.read_text(encoding="utf-8"))
    assert report["total"]["hits"] == 53
    assert report["questions_without_unit"] == ["AGE-009"]
    assert len(report["questions_sha256"]) == 64
