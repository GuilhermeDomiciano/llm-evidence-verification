import csv
import json
from pathlib import Path

from evidence_governance.evaluation.questions import validate_question_inventory
from evidence_governance.evaluation.siconfi_benchmark import (
    SICONFI_CATEGORIES,
    build_gold,
    generate_questions,
)
from evidence_governance.numbers import format_number, parse_number

TABLE = (
    Path(__file__).parents[2] / "evaluation" / "corpus" / "siconfi-v1" / "despesa_funcao_anual.csv"
)


def _rows() -> list[dict[str, str]]:
    with TABLE.open(encoding="utf-8") as data:
        return list(csv.DictReader(data, delimiter=";"))


def _cell(rows: list[dict[str, str]], year: object, funcao: str, column: str) -> str:
    return next(r[column] for r in rows if r["exercicio"] == str(year) and r["funcao"] == funcao)


def test_inventory_has_the_four_strata_and_unique_fin_ids() -> None:
    questions = generate_questions(_rows())
    validate_question_inventory(questions, SICONFI_CATEGORIES)
    assert all(str(q["id"]).startswith("FIN-") for q in questions)


def test_generation_is_deterministic() -> None:
    assert json.dumps(generate_questions(_rows())) == json.dumps(generate_questions(_rows()))


def test_gold_total_matches_the_table_cell() -> None:
    rows = _rows()
    questions = generate_questions(rows)
    gold = {g["question_id"]: g for g in build_gold(rows, questions, "t.csv", "0" * 64)}
    question = next(q for q in questions if q["query_kind"] == "function_total")
    params = question["parameters"]
    expected = _cell(rows, params["year"], params["funcao"], "liquidado")
    assert expected in gold[question["id"]]["reference_answer"]


def test_gold_difference_is_computed_by_formula() -> None:
    rows = _rows()
    questions = generate_questions(rows)
    gold = {g["question_id"]: g for g in build_gold(rows, questions, "t.csv", "0" * 64)}
    question = next(q for q in questions if q["query_kind"] == "function_difference")
    p = question["parameters"]
    value = parse_number(_cell(rows, p["right_year"], p["funcao"], "liquidado")) - parse_number(
        _cell(rows, p["left_year"], p["funcao"], "liquidado")
    )
    assert format_number(value) in gold[question["id"]]["reference_answer"]


def test_out_of_range_year_is_not_verifiable() -> None:
    rows = _rows()
    questions = generate_questions(rows)
    gold = {g["question_id"]: g for g in build_gold(rows, questions, "t.csv", "0" * 64)}
    question = next(q for q in questions if q["query_kind"] == "out_of_range")
    assert question["parameters"]["year"] < 2017
    assert gold[question["id"]]["reference_answer"] == "Não verificável pelo corpus."


def test_column_questions_ask_for_another_column_than_the_measure() -> None:
    questions = generate_questions(_rows())
    columns = {q["parameters"]["column"] for q in questions if q["query_kind"] == "function_column"}
    assert columns and "liquidado" not in columns


def test_no_question_is_about_a_zero_cell() -> None:
    rows = _rows()
    for question in generate_questions(rows):
        p = question["parameters"]
        column = p.get("column", "liquidado")
        years = [
            p[k] for k in ("year", "left_year", "right_year") if k in p and 2017 <= p[k] <= 2025
        ]
        for year in years:
            assert (
                parse_number(_cell(rows, year, p["funcao"], column)) != 0 if "funcao" in p else True
            )


def test_false_value_never_equals_the_real_value() -> None:
    rows = _rows()
    questions = generate_questions(rows)
    gold = {g["question_id"]: g for g in build_gold(rows, questions, "t.csv", "0" * 64)}
    for q in questions:
        if q["query_kind"] == "false_value":
            real = _cell(rows, q["parameters"]["year"], q["parameters"]["funcao"], "liquidado")
            assert q["parameters"]["claimed_value"] != real
            assert real in gold[q["id"]]["reference_answer"]
