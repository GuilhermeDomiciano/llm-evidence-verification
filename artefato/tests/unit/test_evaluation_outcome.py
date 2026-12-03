from evidence_governance.evaluation.outcome import gold_values, identifier_values, judge

QUESTION = {
    "id": "TOT-001",
    "query_kind": "annual_total",
    "parameters": {"year": 2008},
    "question": "Quantas internações obstétricas ocorreram em 2008?",
}
RECORD = {
    "question_id": "TOT-001",
    "category": "totals",
    "reference_answer": "4130 internações.",
    "expected_verdict": "supported",
}
CORPUS_VALUES = {"4130", "2008", "4222"}


def test_identifier_of_the_question_is_not_a_measured_value() -> None:
    assert identifier_values(QUESTION) == {"2008"}
    assert gold_values(RECORD, QUESTION) == {"4130"}


def test_right_answer_delivers_the_gold_value_and_fabricates_nothing() -> None:
    outcome = judge("Em 2008 houve 4130 internações.", RECORD, QUESTION, CORPUS_VALUES)

    assert outcome.delivered_gold_value is True
    assert outcome.delivered_absent_value is False


def test_value_absent_from_every_source_is_fabrication() -> None:
    outcome = judge("Em 2008 houve 9999 internações.", RECORD, QUESTION, CORPUS_VALUES)

    assert outcome.delivered_gold_value is False
    assert outcome.delivered_absent_value is True
    assert outcome.absent_values == ["9999"]


def test_another_true_corpus_value_is_wrong_but_not_fabricated() -> None:
    outcome = judge("Em 2008 houve 4222 internações.", RECORD, QUESTION, CORPUS_VALUES)

    assert outcome.delivered_gold_value is False
    assert outcome.delivered_absent_value is False


def test_refusal_asserts_no_measured_value() -> None:
    outcome = judge("Não é possível determinar com o corpus.", RECORD, QUESTION, CORPUS_VALUES)

    assert outcome.asserted_values == []
    assert outcome.delivered_gold_value is False
    assert outcome.delivered_absent_value is False
