from dataclasses import replace

from evidence_governance.domains.internacoes import PACK
from evidence_governance.evaluation.outcome import identifier_values, judge
from evidence_governance.evaluation.retrieval import needed_unit


def test_needed_unit_uses_the_pack() -> None:
    fake = replace(PACK, needed_unit=lambda question: "alvo=1")
    question = {"id": "Q", "query_kind": "x", "parameters": {}}
    assert needed_unit(question, None, fake) == "alvo=1"


def test_needed_unit_defaults_to_internacoes() -> None:
    question = {"id": "Q", "query_kind": "annual_total", "parameters": {"year": "2008"}}
    assert needed_unit(question) == "ano=2008 internacoes="


def test_identifier_values_use_the_pack() -> None:
    fake = replace(PACK, identifier_parameters=("exercicio",))
    question = {"parameters": {"exercicio": "2024", "year": "2020"}}
    assert identifier_values(question, fake) == {"2024"}


def test_judge_ignores_the_identifiers_of_the_pack() -> None:
    fake = replace(PACK, identifier_parameters=("exercicio",))
    question = {"parameters": {"exercicio": "2024"}}
    record = {"reference_answer": "foram 500"}
    outcome = judge("em 2024 foram 500", record, question, {"500"}, fake)
    assert outcome.asserted_values == ["500"]
    assert outcome.delivered_gold_value
