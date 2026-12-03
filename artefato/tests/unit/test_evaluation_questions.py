from collections import Counter

from evidence_governance.evaluation.questions import question_inventory, validate_question_inventory


def test_question_inventory_has_approved_strata() -> None:
    questions = question_inventory()

    validate_question_inventory(questions)
    assert Counter(question["category"] for question in questions) == {
        "totals": 20,
        "comparisons": 15,
        "age_distribution": 15,
        "adversarial": 10,
    }
