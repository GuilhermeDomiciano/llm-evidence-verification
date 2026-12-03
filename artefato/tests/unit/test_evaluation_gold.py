from pathlib import Path

from evidence_governance.evaluation.corpus import build_snapshot
from evidence_governance.evaluation.gold import build_gold_set
from evidence_governance.evaluation.questions import question_inventory


def test_gold_set_is_evidence_backed_and_handles_reporting_gap(tmp_path: Path) -> None:
    snapshot = build_snapshot(
        Path("/Users/user/Documents/artigos/internacoes-palmas-to"), tmp_path / "v1"
    )
    records = build_gold_set(snapshot, question_inventory())
    total = next(record for record in records if record["question_id"] == "TOT-001")
    gap = next(record for record in records if record["question_id"] == "ADV-001")
    false_total = next(record for record in records if record["question_id"] == "ADV-004")
    aggregated = next(record for record in records if record["question_id"] == "ADV-007")
    outside_period = next(record for record in records if record["question_id"] == "ADV-010")

    assert len(records) == 60
    assert total["expected_verdict"] == "supported"
    assert total["evidence"]["source_file"] == "internacoes_anual.csv"
    assert len(total["evidence"]["source_sha256"]) == 64
    assert gap["expected_verdict"] == "contradicted"
    assert gap["evidence"]["source_file"] == "manifest.json"
    assert "setembro de 2018 a setembro de 2019" in gap["evidence"]["evidence_text"].lower()
    assert false_total["evidence"]["source_file"] == "internacoes_anual.csv"
    assert "4301" in false_total["evidence"]["evidence_text"]
    assert "agreg" in aggregated["evidence"]["evidence_text"].lower()
    assert "2025" in outside_period["evidence"]["evidence_text"]


def test_absent_combination_is_not_verifiable_instead_of_zero(tmp_path) -> None:
    import shutil

    from evidence_governance.evaluation.gold import build_gold_set
    from evidence_governance.evaluation.questions import question_inventory

    snapshot = tmp_path / "v1"
    shutil.copytree(
        Path(__file__).parents[2] / "evaluation" / "corpus" / "v1", snapshot, dirs_exist_ok=True
    )
    records = {row["question_id"]: row for row in build_gold_set(snapshot, question_inventory())}

    absent = records["AGE-009"]

    assert absent["expected_verdict"] == "neutral"
    assert "0 internações" not in absent["reference_answer"]
    assert "registro" in absent["reference_answer"].lower()
    assert absent["evidence"]["matching_rows"] == []


def test_present_combination_still_reports_its_total(tmp_path) -> None:
    import shutil

    from evidence_governance.evaluation.gold import build_gold_set
    from evidence_governance.evaluation.questions import question_inventory

    snapshot = tmp_path / "v1"
    shutil.copytree(
        Path(__file__).parents[2] / "evaluation" / "corpus" / "v1", snapshot, dirs_exist_ok=True
    )
    records = {row["question_id"]: row for row in build_gold_set(snapshot, question_inventory())}

    assert records["AGE-001"]["reference_answer"] == "35 internações."
    assert records["AGE-001"]["expected_verdict"] == "supported"


def test_review_is_cleared_when_the_reference_answer_changes(tmp_path) -> None:
    import csv as csv_module

    from evidence_governance.evaluation.review import write_benchmark

    questions = [
        {
            "id": "Q-1",
            "category": "totals",
            "question": "Quantas?",
            "query_kind": "annual_total",
            "parameters": {"year": 2008},
            "expected_claim_type": "supported",
        }
    ]

    def record(answer: str) -> list[dict[str, object]]:
        return [
            {
                "question_id": "Q-1",
                "category": "totals",
                "question": "Quantas?",
                "reference_answer": answer,
                "claims": [answer],
                "expected_verdict": "supported",
                "formula": "sum",
                "evidence": {"source_file": "f.csv", "filters": {}, "evidence_text": "[]"},
                "source_hashes": {},
            }
        ]

    write_benchmark(tmp_path, record("4130 internações."), questions)
    review_path = tmp_path / "review" / "v1" / "author-validation.csv"
    rows = list(csv_module.DictReader(review_path.open(encoding="utf-8", newline="")))
    rows[0].update({"reviewer": "autor", "approved": "yes", "reviewed_at": "2026-08-13"})
    with review_path.open("w", encoding="utf-8", newline="") as file:
        writer = csv_module.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    write_benchmark(tmp_path, record("Não há registro no corpus para essa combinação."), questions)

    updated = list(csv_module.DictReader(review_path.open(encoding="utf-8", newline="")))
    assert updated[0]["approved"] == ""
    assert updated[0]["reviewer"] == ""


def test_review_survives_when_nothing_material_changed(tmp_path) -> None:
    import csv as csv_module

    from evidence_governance.evaluation.review import write_benchmark

    questions = [
        {
            "id": "Q-1",
            "category": "totals",
            "question": "Quantas?",
            "query_kind": "annual_total",
            "parameters": {"year": 2008},
            "expected_claim_type": "supported",
        }
    ]
    records = [
        {
            "question_id": "Q-1",
            "category": "totals",
            "question": "Quantas?",
            "reference_answer": "4130 internações.",
            "claims": ["4130 internações."],
            "expected_verdict": "supported",
            "formula": "sum",
            "evidence": {"source_file": "f.csv", "filters": {}, "evidence_text": "[]"},
            "source_hashes": {},
        }
    ]

    write_benchmark(tmp_path, records, questions)
    review_path = tmp_path / "review" / "v1" / "author-validation.csv"
    rows = list(csv_module.DictReader(review_path.open(encoding="utf-8", newline="")))
    rows[0].update({"reviewer": "autor", "approved": "yes", "reviewed_at": "2026-08-13"})
    with review_path.open("w", encoding="utf-8", newline="") as file:
        writer = csv_module.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    write_benchmark(tmp_path, records, questions)

    updated = list(csv_module.DictReader(review_path.open(encoding="utf-8", newline="")))
    assert updated[0]["approved"] == "yes"
    assert updated[0]["reviewer"] == "autor"


def gold_by_id(tmp_path) -> dict:
    import shutil

    from evidence_governance.evaluation.gold import build_gold_set
    from evidence_governance.evaluation.questions import question_inventory

    snapshot = tmp_path / "v1"
    shutil.copytree(
        Path(__file__).parents[2] / "evaluation" / "corpus" / "v1", snapshot, dirs_exist_ok=True
    )
    return {row["question_id"]: row for row in build_gold_set(snapshot, question_inventory())}


def test_gap_questions_cite_the_declared_rule_in_the_manifest(tmp_path) -> None:
    records = gold_by_id(tmp_path)

    for question_id in ("ADV-001", "ADV-002", "ADV-003", "ADV-008"):
        evidence = records[question_id]["evidence"]
        assert evidence["source_file"] == "manifest.json"
        assert evidence["filters"] == {"declared_field": "reporting_gap_rule"}
        assert "Setembro de 2018 a setembro de 2019" in evidence["evidence_text"]
        assert evidence["source_sha256"]


def test_temporal_questions_cite_the_declared_scope(tmp_path) -> None:
    records = gold_by_id(tmp_path)

    for question_id in ("ADV-006", "ADV-010"):
        evidence = records[question_id]["evidence"]
        assert evidence["filters"] == {"declared_field": "scope"}
        assert "2008-2025" in evidence["evidence_text"]


def test_aggregate_questions_cite_the_declared_provenance(tmp_path) -> None:
    records = gold_by_id(tmp_path)

    for question_id in ("ADV-005", "ADV-007", "ADV-009"):
        evidence = records[question_id]["evidence"]
        assert evidence["filters"] == {"declared_field": "provenance"}
        assert "corpus agregado" in evidence["evidence_text"]


def test_the_false_total_question_keeps_its_real_rows(tmp_path) -> None:
    records = gold_by_id(tmp_path)

    evidence = records["ADV-004"]["evidence"]

    assert evidence["source_file"] == "internacoes_anual.csv"
    assert evidence["matching_rows"] == [{"ano": "2025", "internacoes": "4301"}]


def test_no_reference_evidence_is_authored_text_any_more(tmp_path) -> None:
    records = gold_by_id(tmp_path)

    manifest = (
        Path(__file__).parents[2] / "evaluation" / "corpus" / "v1" / "manifest.json"
    ).read_text(encoding="utf-8")
    for record in records.values():
        evidence = record["evidence"]
        if evidence["source_file"] != "manifest.json":
            continue
        assert evidence["evidence_text"] in manifest


def _write_and_approve(tmp_path, evidence_text: str):
    import csv as csv_module

    from evidence_governance.evaluation.review import write_benchmark

    questions = [
        {
            "id": "Q-1",
            "category": "adversarial",
            "question": "Prova?",
            "query_kind": "reporting_gap",
            "parameters": {},
            "expected_claim_type": "contradicted",
        }
    ]
    records = [
        {
            "question_id": "Q-1",
            "category": "adversarial",
            "question": "Prova?",
            "reference_answer": "Não verificável pelo corpus.",
            "claims": ["Não verificável pelo corpus."],
            "expected_verdict": "contradicted",
            "formula": "regra de escopo do corpus",
            "evidence": {
                "source_file": "manifest.json",
                "filters": {},
                "evidence_text": evidence_text,
            },
            "source_hashes": {},
        }
    ]
    write_benchmark(tmp_path, records, questions)
    review_path = tmp_path / "review" / "v1" / "author-validation.csv"
    rows = list(csv_module.DictReader(review_path.open(encoding="utf-8", newline="")))
    rows[0].update({"reviewer": "autor", "approved": "yes", "reviewed_at": "2026-08-18"})
    with review_path.open("w", encoding="utf-8", newline="") as file:
        writer = csv_module.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    return questions, records, review_path


def test_review_is_cleared_when_only_the_evidence_changes(tmp_path) -> None:
    import csv as csv_module

    from evidence_governance.evaluation.review import write_benchmark

    questions, records, review_path = _write_and_approve(tmp_path, "texto autoral antigo")
    records[0]["evidence"]["evidence_text"] = "Setembro de 2018 a setembro de 2019 não sustenta"

    write_benchmark(tmp_path, records, questions)

    updated = list(csv_module.DictReader(review_path.open(encoding="utf-8", newline="")))
    assert updated[0]["approved"] == ""
    assert updated[0]["reviewer"] == ""


def test_review_survives_when_the_evidence_is_the_same(tmp_path) -> None:
    import csv as csv_module

    from evidence_governance.evaluation.review import write_benchmark

    questions, records, review_path = _write_and_approve(tmp_path, "mesma evidência")

    write_benchmark(tmp_path, records, questions)

    updated = list(csv_module.DictReader(review_path.open(encoding="utf-8", newline="")))
    assert updated[0]["approved"] == "yes"


def test_a_question_without_a_declared_field_gets_no_evidence_instead_of_a_plausible_one(
    tmp_path,
) -> None:
    import shutil

    from evidence_governance.evaluation.gold import build_gold_set

    snapshot = tmp_path / "v1"
    shutil.copytree(
        Path(__file__).parents[2] / "evaluation" / "corpus" / "v1", snapshot, dirs_exist_ok=True
    )
    inventada = [
        {
            "id": "NEW-001",
            "category": "adversarial",
            "question": "O corpus prova algo que ninguém mapeou?",
            "query_kind": "unsupported_causality",
            "parameters": {},
            "expected_claim_type": "neutral",
        }
    ]

    record = build_gold_set(snapshot, inventada)[0]

    assert record["evidence"]["evidence_text"] == ""
    assert record["evidence"]["source_file"] == ""
    assert record["formula"] == "sem evidência declarada no corpus"
