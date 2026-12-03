import json
from hashlib import sha256
from pathlib import Path
from statistics import mean, median

THRESHOLD = 0.5
MIN_MACRO_F1 = 0.70
MIN_CONTRADICTED_RECALL = 0.80


def pairs_digest(path: Path) -> str:
    """Identify the pair set a measurement was taken against.

    Every reported number belongs to one version of the gold set. Recording the
    digest keeps a table from silently mixing measurements taken before and
    after the gold set changed.
    """
    return sha256(path.read_bytes()).hexdigest()


def derive_pairs(gold_records: list[dict[str, object]]) -> list[dict[str, object]]:
    pairs = []
    for record in gold_records:
        verdict = record["expected_verdict"]
        claim = record["reference_answer"]
        if verdict != "supported":
            claim = record["question"].rstrip("?") + "."
        pairs.append(
            {
                "question_id": record["question_id"],
                "claim": claim,
                "evidence_text": record["evidence"]["evidence_text"],
                "gold_verdict": verdict,
                "gold_binary": "supported" if verdict == "supported" else "not_supported",
                "source_hashes": record["source_hashes"],
            }
        )
    return pairs


def write_pairs(path: Path, pairs: list[dict[str, object]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "".join(json.dumps(pair, ensure_ascii=False, sort_keys=True) + "\n" for pair in pairs),
        encoding="utf-8",
    )


def load_pairs(path: Path) -> list[dict[str, object]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def rows_from_result(pairs: list[dict[str, object]], result: object) -> list[dict[str, object]]:
    return [
        {
            "question_id": pair["question_id"],
            "gold_binary": pair["gold_binary"],
            "gold_verdict": pair["gold_verdict"],
            "score": score,
            "latency_ms": latency,
        }
        for pair, score, latency in zip(pairs, result.scores, result.latency_ms, strict=True)
    ]


def summarize_scores(scores: list[dict[str, object]]) -> dict[str, object]:
    labels = ("supported", "not_supported")
    confusion = {actual: {predicted: 0 for predicted in labels} for actual in labels}
    for row in scores:
        predicted = "supported" if row["score"] >= THRESHOLD else "not_supported"
        confusion[row["gold_binary"]][predicted] += 1
    f1 = {}
    for label in labels:
        true_positive = confusion[label][label]
        false_positive = sum(confusion[other][label] for other in labels if other != label)
        false_negative = sum(confusion[label][other] for other in labels if other != label)
        denominator = 2 * true_positive + false_positive + false_negative
        f1[label] = 0.0 if denominator == 0 else 2 * true_positive / denominator
    contradicted = [row for row in scores if row["gold_verdict"] == "contradicted"]
    contradicted_recall = (
        sum(row["score"] < THRESHOLD for row in contradicted) / len(contradicted)
        if contradicted
        else 0.0
    )
    latencies = [row["latency_ms"] for row in scores]
    macro_f1 = mean(f1.values())
    return {
        "threshold": THRESHOLD,
        "confusion_matrix": confusion,
        "f1": f1,
        "macro_f1": macro_f1,
        "contradicted_recall": contradicted_recall,
        "mean_latency_ms": mean(latencies),
        "median_latency_ms": median(latencies),
        "approved": macro_f1 >= MIN_MACRO_F1 and contradicted_recall >= MIN_CONTRADICTED_RECALL,
    }
