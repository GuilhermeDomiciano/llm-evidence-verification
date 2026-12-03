"""Palmas municipal spending by function, SICONFI RREO Anexo 02 (domain 2)."""

import json
from pathlib import Path

from evidence_governance.derivation import DerivedFact, SourceRow, difference_facts, sum_facts
from evidence_governance.domains.base import DomainPack

MEASURE = "liquidado"
QUESTIONS = Path(__file__).parents[3] / "evaluation" / "questions" / "siconfi-v1" / "questions.json"


def derive(rows: list[SourceRow]) -> list[DerivedFact]:
    """Total spending of each exercise, and each function's change between exercises."""
    usable = [
        r for r in rows if MEASURE in r.values and "exercicio" in r.values and "funcao" in r.values
    ]
    if not usable:
        return []
    return sum_facts(usable, ("exercicio",), ("exercicio",), MEASURE) + difference_facts(
        usable, MEASURE, key="exercicio", group=("funcao",)
    )


def needed_unit(question: dict[str, object]) -> str | None:
    kind = question["query_kind"]
    p = question["parameters"]
    if kind in ("function_total", "function_column"):
        return f"exercicio={p['year']} funcao={p['funcao']} dotacao_inicial="
    if kind == "annual_total":
        return f"exercicio={p['year']} liquidado="
    if kind == "function_difference":
        return (
            f"funcao={p['funcao']} exercicio_inicial={p['left_year']} "
            f"exercicio_final={p['right_year']} diferenca_liquidado="
        )
    return None


def questions() -> list[dict[str, object]]:
    return json.loads(QUESTIONS.read_text(encoding="utf-8"))


PACK = DomainPack(
    name="siconfi",
    measure=MEASURE,
    derive=derive,
    safety_rules=(),
    identifier_parameters=("year", "left_year", "right_year"),
    identifier_columns=frozenset({"exercicio", "exercicio_inicial", "exercicio_final"}),
    needed_unit=needed_unit,
    questions=questions,
)
