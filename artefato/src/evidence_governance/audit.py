import json
from hashlib import sha256
from pathlib import Path

GENESIS_HASH = "0" * 64


class AuditIntegrityError(ValueError):
    """Raised when a JSONL audit trail is malformed or has been altered."""


def canonical_json(value: object) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), sort_keys=True)


def audit_fingerprint(path: Path) -> str:
    """SHA-256 of the whole trail file, meant to be kept somewhere the trail is not.

    The chain alone proves no single event was edited in place. It cannot prove the
    file was not rewritten from the first event, nor that its tail was not cut:
    anyone holding the file can recompute every hash. A fingerprint stored outside
    the trail closes both gaps.
    """
    return sha256(path.read_bytes()).hexdigest()


def event_hash(event: dict[str, object]) -> str:
    unsigned = {key: value for key, value in event.items() if key != "event_hash"}
    return sha256(canonical_json(unsigned).encode("utf-8")).hexdigest()


class JsonlHashChainAudit:
    def __init__(self, path: Path) -> None:
        self.path = path

    def append(self, event_type: str, payload: dict[str, object]) -> None:
        previous_hash = GENESIS_HASH
        if self.path.exists() and self.path.stat().st_size:
            previous_hash = json.loads(self.path.read_text(encoding="utf-8").splitlines()[-1])[
                "event_hash"
            ]
        event: dict[str, object] = {
            "event_type": event_type,
            "payload": payload,
            "previous_hash": previous_hash,
        }
        event["event_hash"] = event_hash(event)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8") as audit_file:
            audit_file.write(canonical_json(event) + "\n")

    def verify(self, path: Path) -> None:
        verify_audit(path)


def verify_audit(path: Path, expected_fingerprint: str | None = None) -> None:
    previous_hash = GENESIS_HASH
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        try:
            event = json.loads(line)
            if not {"event_type", "payload", "previous_hash", "event_hash"} <= event.keys():
                raise AuditIntegrityError(f"audit event {line_number} is missing required fields")
            if event["previous_hash"] != previous_hash:
                raise AuditIntegrityError(
                    f"audit event {line_number} has an unexpected previous hash"
                )
            if event["event_hash"] != event_hash(event):
                raise AuditIntegrityError(f"audit event {line_number} has an invalid hash")
        except (json.JSONDecodeError, TypeError) as error:
            raise AuditIntegrityError(f"audit event {line_number} is invalid JSON") from error
        previous_hash = event["event_hash"]

    if expected_fingerprint is not None and audit_fingerprint(path) != expected_fingerprint:
        raise AuditIntegrityError(
            "audit file does not match its anchor: rewritten or truncated after it was recorded"
        )
