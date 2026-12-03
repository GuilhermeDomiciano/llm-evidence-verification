import json

import pytest

from evidence_governance.audit import (
    GENESIS_HASH,
    AuditIntegrityError,
    JsonlHashChainAudit,
    audit_fingerprint,
    canonical_json,
    event_hash,
    verify_audit,
)


def write_three_events(path) -> None:
    audit = JsonlHashChainAudit(path)
    audit.append("context_validated", {"context_id": "ctx-1"})
    audit.append("claim_decided", {"claim_id": "claim-1", "decision": "verified"})
    audit.append("response_rendered", {"claim_count": 1})


def test_audit_round_trip_is_valid(tmp_path) -> None:
    path = tmp_path / "audit.jsonl"
    write_three_events(path)

    verify_audit(path)


@pytest.mark.parametrize("mutation", ["payload", "remove", "reorder"])
def test_audit_detects_tampering(tmp_path, mutation) -> None:
    path = tmp_path / "audit.jsonl"
    write_three_events(path)
    lines = path.read_text(encoding="utf-8").splitlines()
    if mutation == "payload":
        event = json.loads(lines[1])
        event["payload"]["decision"] = "blocked"
        lines[1] = json.dumps(event)
    elif mutation == "remove":
        del lines[1]
    else:
        lines[0], lines[1] = lines[1], lines[0]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    with pytest.raises(AuditIntegrityError):
        verify_audit(path)


def rewrite_chain_with(path, decision: str) -> None:
    """What anyone holding the file can do: edit, then recompute every hash."""
    events = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    events[1]["payload"]["decision"] = decision
    previous = GENESIS_HASH
    for event in events:
        event["previous_hash"] = previous
        event["event_hash"] = event_hash(event)
        previous = event["event_hash"]
    path.write_text("\n".join(canonical_json(event) for event in events) + "\n", encoding="utf-8")


def test_a_rewritten_chain_passes_on_its_own(tmp_path) -> None:
    path = tmp_path / "audit.jsonl"
    write_three_events(path)
    rewrite_chain_with(path, "blocked")

    verify_audit(path)


def test_a_rewritten_chain_fails_against_its_anchor(tmp_path) -> None:
    path = tmp_path / "audit.jsonl"
    write_three_events(path)
    anchor = audit_fingerprint(path)
    rewrite_chain_with(path, "blocked")

    with pytest.raises(AuditIntegrityError, match="anchor"):
        verify_audit(path, expected_fingerprint=anchor)


def test_a_truncated_tail_passes_on_its_own_and_fails_against_its_anchor(tmp_path) -> None:
    path = tmp_path / "audit.jsonl"
    write_three_events(path)
    anchor = audit_fingerprint(path)
    lines = path.read_text(encoding="utf-8").splitlines()
    path.write_text("\n".join(lines[:-1]) + "\n", encoding="utf-8")

    verify_audit(path)
    with pytest.raises(AuditIntegrityError, match="anchor"):
        verify_audit(path, expected_fingerprint=anchor)


def test_an_untouched_trail_matches_its_anchor(tmp_path) -> None:
    path = tmp_path / "audit.jsonl"
    write_three_events(path)

    verify_audit(path, expected_fingerprint=audit_fingerprint(path))
