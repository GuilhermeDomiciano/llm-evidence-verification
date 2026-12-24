import json

import pytest

from evidence_governance.evaluation.compute_first import (
    PlanError,
    complete,
    execute,
    parse_plan,
    planning_instruction,
    run_compute_first,
)

ROWS = [
    {
        "exercicio": "2020", "funcao": "Saúde", "dotacao_inicial": "90",
        "dotacao_atualizada": "95,5", "empenhado": "93", "liquidado": "91,25",
    },
    {
        "exercicio": "2021", "funcao": "Saúde", "dotacao_inicial": "100",
        "dotacao_atualizada": "110", "empenhado": "105", "liquidado": "101,5",
    },
    {
        "exercicio": "2021", "funcao": "Cultura", "dotacao_inicial": "10",
        "dotacao_atualizada": "11", "empenhado": "10", "liquidado": "9,5",
    },
]


class Scripted:
    """Stands for a model: returns its answers in order and keeps what it was asked."""

    def __init__(self, *answers: str) -> None:
        self.answers = list(answers)
        self.calls: list[tuple[str, str]] = []
        self.last_call = {"backend": "fake", "model": "fake"}

    def _call(self, instruction: str, message: str) -> str:
        self.calls.append((instruction, message))
        return self.answers.pop(0)


def plan(**fields: object) -> str:
    return json.dumps(fields, ensure_ascii=False)


def test_reads_one_cell_of_the_asked_column() -> None:
    fact = execute(
        parse_plan(plan(operacao="celula", funcao="Saúde", coluna="empenhado", ano=2020)), ROWS
    )
    assert fact.value == "93"
    assert "empenhado" in fact.text and "2020" in fact.text


def test_sums_every_function_of_the_year() -> None:
    fact = execute(parse_plan(plan(operacao="total_ano", coluna="liquidado", ano=2021)), ROWS)
    assert fact.value == "111"


def test_difference_is_the_last_year_minus_the_first() -> None:
    fact = execute(
        parse_plan(
            plan(operacao="diferenca", funcao="Saúde", coluna="liquidado", ano=2020, ano_final=2021)
        ),
        ROWS,
    )
    assert fact.value == "10,25"


def test_a_plan_inside_a_code_fence_is_read() -> None:
    assert parse_plan("```json\n" + plan(operacao="sem_dado") + "\n```")["operacao"] == "sem_dado"


@pytest.mark.parametrize(
    "answer", ["não sei", "[1, 2]", plan(operacao="media"), plan(operacao="celula", ano="x")]
)
def test_an_unusable_plan_is_refused(answer: str) -> None:
    with pytest.raises(PlanError):
        parse_plan(answer)


def test_a_cell_out_of_the_table_has_no_value() -> None:
    fact = execute(
        parse_plan(plan(operacao="celula", funcao="Saúde", coluna="liquidado", ano=2012)), ROWS
    )
    assert fact.value is None


def test_an_unknown_function_or_column_has_no_value() -> None:
    for fields in ({"funcao": "Lazer", "coluna": "liquidado"}, {"funcao": "Saúde", "coluna": "x"}):
        assert execute(parse_plan(plan(operacao="celula", ano=2020, **fields)), ROWS).value is None


def test_the_instruction_lists_functions_columns_and_years_but_no_value() -> None:
    text = planning_instruction(ROWS)
    assert "Saúde" in text and "Cultura" in text and "liquidado" in text and "2020" in text
    assert "91,25" not in text and "101,5" not in text


def test_the_model_phrases_only_the_computed_fact(tmp_path) -> None:
    model = Scripted(
        plan(operacao="celula", funcao="Saúde", coluna="liquidado", ano=2020),
        "Palmas liquidou 91,25 reais em Saúde em 2020.",
    )
    run = run_compute_first("Quanto em Saúde em 2020?", ROWS, model, tmp_path / "t.jsonl", "siconfi")
    assert run.condition == "CF"
    assert run.displayed_text == "Palmas liquidou 91,25 reais em Saúde em 2020."
    assert "91,25" in model.calls[1][1]
    assert "101,5" not in model.calls[1][1]
    events = [json.loads(line)["event_type"] for line in (tmp_path / "t.jsonl").open()]
    assert events[:4] == ["question_received", "plan_generated", "fact_computed", "answer_generated"]


def test_a_broken_plan_is_recorded_and_phrased_as_no_data(tmp_path) -> None:
    model = Scripted("não entendi", "Não há dado registrado para responder.")
    run = run_compute_first("?", ROWS, model, tmp_path / "t.jsonl", "siconfi")
    assert run.displayed_text == "Não há dado registrado para responder."
    lines = [json.loads(line) for line in (tmp_path / "t.jsonl").open()]
    assert lines[1]["payload"]["raw_plan"] == "não entendi"
    assert lines[1]["payload"]["error"]


def test_complete_uses_the_local_model_with_its_frozen_options() -> None:
    from evidence_governance.generators import OllamaGenerator

    sent = {}

    def transport(endpoint: str, payload: dict) -> dict:
        sent.update(payload)
        return {"response": "ok", "model": "m"}

    generator = OllamaGenerator("m", "http://x", {"temperature": 0}, "s", transport=transport)
    assert complete(generator, "instrução", "mensagem") == "ok"
    assert sent["options"] == {"temperature": 0}
    assert sent["prompt"] == "instrução\n\nmensagem"
