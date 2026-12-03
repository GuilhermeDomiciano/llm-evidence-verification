import json
from pathlib import Path

from evidence_governance.evaluation.arms import ARM_COMPLETED, ArmRun
from evidence_governance.policy import split_sentences

GOVERNED = "L2"


class ReplayError(ValueError):
    """Raised when a trail cannot describe the run it was supposed to record."""


def _events(path: Path) -> list[dict[str, object]]:
    if not path.is_file():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def _payload(events: list[dict[str, object]], event_type: str) -> dict[str, object] | None:
    for event in events:
        if event["event_type"] == event_type:
            return dict(event["payload"])
    return None


def is_complete(path: Path) -> bool:
    """Whether the trail records a run that reached its answer.

    An interrupted run leaves a trail that stops mid-flow. Replaying it would
    invent a decision that never happened, so it is discarded and generated
    again.
    """
    events = _events(path)
    if _payload(events, "answer_generated") is None:
        return False
    governed = any(event["event_type"] == "claim_decided" for event in events)
    return _payload(events, "response_rendered") is not None if governed else True


def trail_model(path: Path) -> str | None:
    """The model the trail says answered, or None when the trail does not say."""
    generated = _payload(_events(path), "answer_generated") or {}
    call = generated.get("call")
    model = call.get("model") if isinstance(call, dict) else None
    return str(model) if model else None


def replay_trail(path: Path, condition: str, corpus_id: str) -> ArmRun:
    """Rebuild a run from its trail alone, without generating anything again.

    This is the property the architecture claims about its own trail, applied
    to the experiment that measures it: what was recorded when the decision
    happened is enough to describe the decision afterwards. Latency is the one
    exception — a trail written before the cost event existed cannot report it,
    and reports nothing instead of a guess.
    """
    events = _events(path)
    generated = _payload(events, "answer_generated")
    if generated is None:
        raise ReplayError(f"trail has no generated answer: {path}")
    answer = str(generated["answer"])
    retrieved = _payload(events, "evidence_retrieved") or {"evidences": []}
    evidence_ids = [str(item["unit_id"]) for item in retrieved.get("evidences", [])]
    completed = _payload(events, ARM_COMPLETED)
    latency = float(completed["latency_ms"]) if completed is not None else None

    if condition == GOVERNED:
        decided = [event["payload"] for event in events if event["event_type"] == "claim_decided"]
        rendered = _payload(events, "response_rendered")
        if rendered is None:
            raise ReplayError(f"governed trail has no rendered answer: {path}")
        claims = [
            {
                "claim_id": str(payload["claim_id"]),
                "text": str(payload["text"]),
                "generated": True,
                "displayed": payload["decision"] != "blocked",
                "marked_unverified": payload["decision"] == "unverified",
                "blocked": payload["decision"] == "blocked",
            }
            | ({"verified_by": payload["verified_by"]} if payload.get("verified_by") else {})
            for payload in decided
        ]
        displayed = str(rendered["answer"])
    else:
        claims = [
            {
                "claim_id": claim.id,
                "text": claim.text,
                "generated": True,
                "displayed": True,
                "marked_unverified": False,
                "blocked": False,
            }
            for claim in split_sentences(answer, corpus_id)
        ]
        displayed = answer

    return ArmRun(
        condition=condition,
        raw_answer=answer,
        displayed_text=displayed,
        retrieved_evidence_ids=evidence_ids,
        claims=claims,
        latency_ms=latency,
        audit_path=path,
    )
