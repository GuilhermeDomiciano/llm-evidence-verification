from pathlib import Path

from evidence_governance.corpus import Corpus
from evidence_governance.evaluation.baselines import run_all_arms, summarize


class StubGenerator:
    def generate(self, question: str, evidences: list[object]) -> str:
        return "Em 2008 houve 4130 internações."

    def generate_unconditioned(self, question: str) -> str:
        return "Em 2008 houve 9999 internações."


def test_every_question_produces_a_record_in_each_arm(
    tmp_path: Path, evaluation_corpus: Corpus
) -> None:
    questions = [
        {
            "id": "TOT-001",
            "category": "totals",
            "question": "Quantas internações em 2008?",
            "query_kind": "annual_total",
            "parameters": {"year": 2008},
        }
    ]
    gold = [
        {
            "question_id": "TOT-001",
            "category": "totals",
            "reference_answer": "4130 internações.",
            "expected_verdict": "supported",
        }
    ]

    records = run_all_arms(
        evaluation_corpus, gold, questions, StubGenerator(), tmp_path, repetitions=2
    )

    assert len(records) == 6
    assert {record["condition"] for record in records} == {"L0", "L1", "L2"}
    assert {record["repetition"] for record in records} == {1, 2}
    trails = {record["audit_path"] for record in records}
    assert len(trails) == 6

    report = summarize(records, gold)
    assert report["per_arm"]["L0"]["undetected_fabrication_rate"] == 1.0
    assert report["per_arm"]["L1"]["undetected_fabrication_rate"] == 0.0
    assert report["per_arm"]["L1"]["gold_value_delivery_rate"] == 1.0
