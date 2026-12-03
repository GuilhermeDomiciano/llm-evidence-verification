import csv
import json
from pathlib import Path

FIELDS = [
    "question_id",
    "category",
    "question",
    "reference_answer",
    "expected_verdict",
    "formula",
    "evidence_source",
    "evidence_filters",
    "evidence_summary",
    "reviewer",
    "approved",
    "corrected_reference_answer",
    "corrected_verdict",
    "notes",
    "reviewed_at",
]
REVIEW_FIELDS = FIELDS[9:]


def _previous_reviews(path: Path) -> dict[str, dict[str, str]]:
    """Reviews already on disk, keyed by question, with what they reviewed.

    The reviewed reference answer and verdict travel with the review so a
    regenerated benchmark can tell whether the review still applies.
    """
    if not path.exists():
        return {}
    with path.open(encoding="utf-8", newline="") as file:
        return {
            row["question_id"]: {
                **{field: row.get(field, "") for field in REVIEW_FIELDS},
                "_reviewed_answer": row.get("reference_answer", ""),
                "_reviewed_verdict": row.get("expected_verdict", ""),
                "_reviewed_evidence": row.get("evidence_summary", ""),
            }
            for row in csv.DictReader(file)
        }


def _carried_review(previous: dict[str, str] | None, record: dict[str, object]) -> dict[str, str]:
    """Carry a review forward only when what it reviewed has not changed.

    Human approval belongs to the exact reference answer, verdict and evidence
    the author read. Letting it ride along after any of them changed would
    record an approval for something nobody reviewed: approving an answer means
    approving the evidence offered for it.
    """
    if previous is None:
        return {}
    same_answer = previous["_reviewed_answer"] == record["reference_answer"]
    same_verdict = previous["_reviewed_verdict"] == record["expected_verdict"]
    same_evidence = previous["_reviewed_evidence"] == record["evidence"]["evidence_text"]
    if not (same_answer and same_verdict and same_evidence):
        return {}
    return {field: previous[field] for field in REVIEW_FIELDS}


def write_benchmark(
    output_root: Path, records: list[dict[str, object]], questions: list[dict[str, object]]
) -> None:
    (output_root / "questions" / "v1").mkdir(parents=True, exist_ok=True)
    (output_root / "gold" / "v1").mkdir(parents=True, exist_ok=True)
    (output_root / "review" / "v1").mkdir(parents=True, exist_ok=True)
    (output_root / "questions" / "v1" / "questions.json").write_text(
        json.dumps(questions, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (output_root / "gold" / "v1" / "gold.jsonl").write_text(
        "".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in records),
        encoding="utf-8",
    )
    with (output_root / "gold" / "v1" / "gold.csv").open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=[
                "question_id",
                "category",
                "question",
                "reference_answer",
                "expected_verdict",
                "formula",
            ],
        )
        writer.writeheader()
        writer.writerows({field: row[field] for field in writer.fieldnames} for row in records)
    review_path = output_root / "review" / "v1" / "author-validation.csv"
    previous_reviews = _previous_reviews(review_path)
    with review_path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(
            {
                "question_id": row["question_id"],
                "category": row["category"],
                "question": row["question"],
                "reference_answer": row["reference_answer"],
                "expected_verdict": row["expected_verdict"],
                "formula": row["formula"],
                "evidence_source": row["evidence"]["source_file"],
                "evidence_filters": json.dumps(
                    row["evidence"]["filters"], ensure_ascii=False, sort_keys=True
                ),
                "evidence_summary": row["evidence"]["evidence_text"],
                **_carried_review(previous_reviews.get(row["question_id"]), row),
            }
            for row in records
        )


def check_validation(path: Path, expected_ids: set[str]) -> None:
    with path.open(encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))
    if {row["question_id"] for row in rows} != expected_ids or len(rows) != len(expected_ids):
        raise ValueError("validation must contain one row for every question")
    for row in rows:
        if not row["reviewer"] or row["approved"] not in {"yes", "no"}:
            raise ValueError(f"incomplete review: {row['question_id']}")
        if row["approved"] == "no" and not (
            row["corrected_reference_answer"] or row["corrected_verdict"] or row["notes"]
        ):
            raise ValueError(f"correction missing: {row['question_id']}")
