import shutil
import subprocess
import sys
from pathlib import Path

MANIFEST = Path(__file__).parents[2] / "evaluation" / "corpus" / "v1" / "manifest.json"


def run_verify(manifest: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [
            sys.executable,
            "-m",
            "evidence_governance.cli",
            "verify-derivations",
            "--corpus",
            str(manifest),
        ],
        capture_output=True,
        text=True,
        check=False,
    )


def test_verify_derivations_passes_on_the_intact_snapshot() -> None:
    completed = run_verify(MANIFEST)

    assert completed.returncode == 0, completed.stdout + completed.stderr
    assert "DERIVAÇÕES ÍNTEGRAS: 518" in completed.stdout


def test_verify_derivations_rejects_a_changed_source(tmp_path) -> None:
    snapshot = tmp_path / "v1"
    shutil.copytree(MANIFEST.parent, snapshot)
    target = snapshot / "internacoes_mensal_faixa.csv"
    content = target.read_text(encoding="utf-8")
    target.write_text(content.replace("2008;1;10-14", "2008;1;99-99", 1), encoding="utf-8")

    completed = run_verify(snapshot / "manifest.json")

    assert completed.returncode == 1
    assert "INVÁLID" in completed.stdout or "CORPUS" in completed.stdout
