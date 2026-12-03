import json
import subprocess
import sys
from pathlib import Path

from evidence_governance.audit import (
    GENESIS_HASH,
    JsonlHashChainAudit,
    audit_fingerprint,
    canonical_json,
    event_hash,
)


def make_run(root: Path, run_id: str) -> dict[str, str]:
    path = root / "audits" / f"{run_id}.jsonl"
    audit = JsonlHashChainAudit(path)
    audit.append("question_received", {"question": "Quantas internações em 2008?"})
    audit.append("response_rendered", {"answer": "Em 2008 houve 4130 internações."})
    return {"run_id": run_id, "audit_path": str(path), "audit_hash": audit_fingerprint(path)}


def run_verify(records: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [
            sys.executable,
            "-m",
            "evidence_governance.cli",
            "verify-anchors",
            "--records",
            str(records),
        ],
        capture_output=True,
        text=True,
        check=False,
    )


def write_records(path: Path, records: list[dict[str, str]]) -> None:
    path.write_text("".join(json.dumps(record) + "\n" for record in records), encoding="utf-8")


def test_every_trail_matching_its_record_is_reported_anchored(tmp_path: Path) -> None:
    records = tmp_path / "records.jsonl"
    write_records(records, [make_run(tmp_path, "TOT-001-L2-1"), make_run(tmp_path, "TOT-001-L1-1")])

    result = run_verify(records)

    assert result.returncode == 0
    assert "TRILHAS ANCORADAS: 2 de 2" in result.stdout


def test_a_trail_rewritten_after_its_record_is_named(tmp_path: Path) -> None:
    records = tmp_path / "records.jsonl"
    kept = make_run(tmp_path, "TOT-001-L1-1")
    rewritten = make_run(tmp_path, "TOT-001-L2-1")
    write_records(records, [kept, rewritten])
    path = Path(rewritten["audit_path"])
    events = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    events[1]["payload"]["answer"] = "Em 2008 houve 9999 internações."
    previous = GENESIS_HASH
    for event in events:
        event["previous_hash"] = previous
        event["event_hash"] = event_hash(event)
        previous = event["event_hash"]
    path.write_text("\n".join(canonical_json(event) for event in events) + "\n", encoding="utf-8")

    result = run_verify(records)

    assert result.returncode == 1
    assert "TOT-001-L2-1" in result.stdout
    assert "TOT-001-L1-1" not in result.stdout
    assert "TRILHAS ANCORADAS: 1 de 2" in result.stdout
