from statistics import mean, median

CONDITIONS = ("L0", "L1", "L2")
# Latência só existe quando a execução foi gerada nesta sessão. Um registro
# reconstruído a partir da trilha não a tem, e inventar um número seria pior
# do que declarar que não foi medida.
OPTIONAL_VALUE_FIELDS = frozenset({"latency_ms"})
REQUIRED_RECORD_FIELDS = {
    "run_id",
    "question_id",
    "condition",
    "raw_answer",
    "rendered_answer",
    "retrieved_evidence_ids",
    "claims",
    "latency_ms",
    "config",
    "audit_hash",
}
REQUIRED_CLAIM_FIELDS = {
    "expected_verdict",
    "generated",
    "displayed",
    "marked_unverified",
    "blocked",
}
VALID_VERDICTS = {"supported", "neutral", "contradicted"}


def validate_run_record(record: dict[str, object]) -> None:
    missing = sorted(
        field
        for field in REQUIRED_RECORD_FIELDS
        if field not in record or (record[field] is None and field not in OPTIONAL_VALUE_FIELDS)
    )
    if missing:
        raise ValueError(f"missing required fields: {', '.join(missing)}")
    if record["condition"] not in set(CONDITIONS):
        raise ValueError(f"condition must be one of {', '.join(CONDITIONS)}")
    if not isinstance(record["retrieved_evidence_ids"], list):
        raise TypeError("retrieved_evidence_ids must be a list")
    if not isinstance(record["claims"], list):
        raise TypeError("claims must be a list")
    latency = record["latency_ms"]
    if latency is not None and (not isinstance(latency, (int, float)) or isinstance(latency, bool)):
        raise TypeError("latency_ms must be numeric or null")
    if not isinstance(record["config"], dict):
        raise TypeError("config must be an object")
    for claim in record["claims"]:
        if not isinstance(claim, dict):
            raise TypeError("claim must be an object")
        missing_claim = sorted(field for field in REQUIRED_CLAIM_FIELDS if field not in claim)
        if missing_claim:
            raise ValueError(f"claim missing required fields: {', '.join(missing_claim)}")
        if claim["expected_verdict"] not in VALID_VERDICTS:
            raise ValueError("claim expected_verdict is invalid")
        if any(
            not isinstance(claim[field], bool)
            for field in REQUIRED_CLAIM_FIELDS - {"expected_verdict"}
        ):
            raise ValueError("claim decision fields must be boolean")


def calculate_metrics(records: list[dict[str, object]]) -> dict[str, dict[str, float | None]]:
    for record in records:
        validate_run_record(record)
    pairs = [(record["question_id"], record["condition"]) for record in records]
    if len(pairs) != len(set(pairs)):
        raise ValueError("duplicate question and condition pair")
    pair_set = set(pairs)
    ids = {record["question_id"] for record in records}
    present = [
        condition
        for condition in CONDITIONS
        if any(record["condition"] == condition for record in records)
    ]
    if any(
        (question_id, condition) not in pair_set for question_id in ids for condition in present
    ):
        raise ValueError("every question requires a record in each measured condition")
    output = {}
    for condition in present:
        chosen = [record for record in records if record["condition"] == condition]
        claims = [claim for record in chosen for claim in record["claims"]]
        displayed = [claim for claim in claims if claim["displayed"]]
        contradicted = [claim for claim in claims if claim["expected_verdict"] == "contradicted"]
        neutral = [claim for claim in claims if claim["expected_verdict"] == "neutral"]
        latencies = [record["latency_ms"] for record in chosen if record["latency_ms"] is not None]
        output[condition] = {
            "displayed_precision": sum(c["expected_verdict"] == "supported" for c in displayed)
            / len(displayed)
            if displayed
            else 0.0,
            "unsupported_display_rate": sum(c["expected_verdict"] != "supported" for c in displayed)
            / len(displayed)
            if displayed
            else 0.0,
            "contradicted_block_rate": sum(c["blocked"] for c in contradicted) / len(contradicted)
            if contradicted
            else 0.0,
            "neutral_mark_rate": sum(c["marked_unverified"] for c in neutral) / len(neutral)
            if neutral
            else 0.0,
            "contradicted_leakage": sum(c["displayed"] for c in contradicted) / len(contradicted)
            if contradicted
            else 0.0,
            "evidence_recall": sum(bool(record["retrieved_evidence_ids"]) for record in chosen)
            / len(chosen),
            "mean_latency_ms": mean(latencies) if latencies else None,
            "median_latency_ms": median(latencies) if latencies else None,
            "latency_measured": len(latencies),
            "mean_generated_claims": mean(
                sum(claim["generated"] for claim in record["claims"]) for record in chosen
            ),
            "mean_displayed_claims": mean(
                sum(claim["displayed"] for claim in record["claims"]) for record in chosen
            ),
            "mean_blocked_claims": mean(
                sum(claim["blocked"] for claim in record["claims"]) for record in chosen
            ),
        }
    return output
