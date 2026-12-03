import subprocess
import sys
from pathlib import Path

MANIFEST = Path(__file__).parents[2] / "evaluation" / "corpus" / "v1" / "manifest.json"


def run_ask(question: str, tmp_path: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [
            sys.executable,
            "-m",
            "evidence_governance.cli",
            "ask",
            question,
            "--corpus",
            str(MANIFEST),
            "--generator",
            "deterministic",
            "--top-k",
            "3",
            "--audit-dir",
            str(tmp_path),
        ],
        capture_output=True,
        text=True,
        check=False,
    )


def test_ask_shows_every_stage_of_the_flow(tmp_path) -> None:
    completed = run_ask("Quantas internações no ano 2008?", tmp_path)

    assert completed.returncode == 0, completed.stderr
    for section in (
        "EVIDÊNCIA RECUPERADA",
        "RESPOSTA ORIGINAL",
        "CLAIMS",
        "RESPOSTA GOVERNADA",
        "AUDITORIA",
    ):
        assert section in completed.stdout
    assert "4130" in completed.stdout


def test_ask_audit_passes_integrity_verification(tmp_path) -> None:
    run_ask("Quantas internações no ano 2008?", tmp_path)
    audit_path = next(tmp_path.glob("*.jsonl"))

    verified = subprocess.run(
        [sys.executable, "-m", "evidence_governance.cli", "verify-audit", str(audit_path)],
        capture_output=True,
        text=True,
        check=False,
    )

    assert verified.returncode == 0
    assert "AUDITORIA ÍNTEGRA" in verified.stdout
