import subprocess
import sys


def test_demo_and_audit_verification_commands(tmp_path) -> None:
    demo = subprocess.run(
        [sys.executable, "-m", "evidence_governance.cli", "demo", "--audit-dir", str(tmp_path)],
        capture_output=True,
        text=True,
        check=False,
    )

    assert demo.returncode == 0, demo.stderr
    assert "VERIFICADO" in demo.stdout
    assert "NÃO VERIFICADO" in demo.stdout
    assert "BLOQUEADO" in demo.stdout
    audit_path = next(tmp_path.glob("*.jsonl"))

    verified = subprocess.run(
        [sys.executable, "-m", "evidence_governance.cli", "verify-audit", str(audit_path)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert verified.returncode == 0
    assert "AUDITORIA ÍNTEGRA" in verified.stdout
