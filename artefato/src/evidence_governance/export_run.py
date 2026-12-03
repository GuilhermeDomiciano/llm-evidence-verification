import json
from pathlib import Path

from evidence_governance.audit import AuditIntegrityError, verify_audit


class RunExportError(ValueError):
    """Raised when a trail does not describe a complete run."""


def _events(audit_path: Path) -> list[dict[str, object]]:
    try:
        lines = audit_path.read_text(encoding="utf-8").splitlines()
    except OSError as error:
        raise RunExportError(f"trilha ilegível: {error}") from error
    events = []
    for number, line in enumerate(lines, start=1):
        try:
            events.append(json.loads(line))
        except json.JSONDecodeError as error:
            raise RunExportError(f"evento {number} não é JSON válido") from error
    if not events:
        raise RunExportError("trilha vazia")
    return events


def _first(events: list[dict[str, object]], event_type: str) -> dict[str, object]:
    for event in events:
        if event["event_type"] == event_type:
            return event["payload"]
    raise RunExportError(f"trilha sem evento obrigatório: {event_type}")


def _all(events: list[dict[str, object]], event_type: str) -> list[dict[str, object]]:
    return [event["payload"] for event in events if event["event_type"] == event_type]


def _evidence(payload: dict[str, object]) -> dict[str, object]:
    """Describe a retrieved unit without inventing offsets it never had."""
    common = {
        "unit_id": payload["unit_id"],
        "source_name": payload["source_name"],
        "group": payload.get("group", "prose"),
        "score": payload["score"],
        "span_text": payload["span_text"],
    }
    if "formula" in payload:
        return {**common, "kind": "derived", "formula": payload["formula"]}
    return {
        **common,
        "kind": "literal",
        "span_start": payload["span_start"],
        "span_end": payload["span_end"],
    }


def _chain_verified(audit_path: Path) -> bool:
    try:
        verify_audit(audit_path)
    except AuditIntegrityError:
        return False
    return True


def export_run(audit_path: Path, run_id: str, source: str = "recorded") -> dict[str, object]:
    """Project one audit trail into the JSON the interface reads.

    The trail is the only input. Everything the screen needs was recorded when
    the run happened: span text, offsets, formulas, derivation inputs with their
    hashes, verdicts and rationales. Needing the corpus here would weaken the
    claim the artifact makes, that the trail alone reconstructs the decision.
    """
    events = _events(audit_path)
    starts = sum(1 for event in events if event["event_type"] == "corpus_loaded")
    if starts > 1:
        raise RunExportError(
            f"a trilha contém mais de uma execução ({starts}); uma trilha descreve uma decisão"
        )
    corpus = _first(events, "corpus_loaded")
    question = _first(events, "question_received")
    retrieved = _first(events, "evidence_retrieved")
    generated = _first(events, "answer_generated")
    rendered = _first(events, "response_rendered")
    integrity = _all(events, "source_integrity_verified")
    return {
        "run_id": run_id,
        "source": source,
        "question": question["question"],
        "effective_query": question.get("effective_query", []),
        "quota": question.get("quota", {}),
        "generator": generated["generator"],
        "corpus": {
            "corpus_id": corpus["corpus_id"],
            "literal_count": corpus.get("literal_count"),
            "derived_count": corpus.get("derived_count"),
            "sources": [
                {"name": item["source_name"], "sha256": item["sha256"]} for item in integrity
            ],
        },
        "evidences": [_evidence(item) for item in retrieved["evidences"]],
        "raw_answer": generated["answer"],
        "claims": _all(events, "claim_decided"),
        "governed_answer": rendered["answer"],
        "counts": rendered["counts"],
        "audit": {
            "path": str(audit_path),
            "event_count": len(events),
            "chain_verified": _chain_verified(audit_path),
            "events": [
                {
                    "event_type": event["event_type"],
                    "event_hash": event["event_hash"],
                    "previous_hash": event["previous_hash"],
                }
                for event in events
            ],
        },
    }


def write_run(path: Path, exported: dict[str, object]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(exported, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def export_metrics(retrieval_report: Path, selection_report: Path) -> dict[str, object]:
    """Bundle the two measurement reports for the interface, verbatim.

    Nothing is recomputed and nothing is filtered: what reproved shows up as it
    was measured, including the provenance marks that say which pair set each
    row was measured against.
    """
    try:
        return {
            "retrieval": json.loads(retrieval_report.read_text(encoding="utf-8")),
            "selection": json.loads(selection_report.read_text(encoding="utf-8")),
        }
    except (OSError, json.JSONDecodeError) as error:
        raise RunExportError(f"relatório de medição ilegível: {error}") from error
