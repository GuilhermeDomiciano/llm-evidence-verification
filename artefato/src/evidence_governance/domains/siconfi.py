"""Palmas municipal spending by function, SICONFI RREO Anexo 02 (domain 2)."""

import json
import os
from pathlib import Path

from evidence_governance.derivation import DerivedFact, SourceRow, difference_facts, sum_facts
from evidence_governance.domains.base import DomainPack

MEASURE = "liquidado"
QUESTIONS_ROOT = Path(__file__).parents[3] / "evaluation" / "questions"
DEFAULT_QUESTIONS = "siconfi-v1"
# D-161: a rodada confirmatória (protocolo v3) declara outro conjunto de perguntas.
QUESTIONS_ENV = "EG_SICONFI_QUESTIONS"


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
    """The question set in use: the v2 one unless a declared protocol names another."""
    version = os.environ.get(QUESTIONS_ENV, DEFAULT_QUESTIONS)
    path = QUESTIONS_ROOT / version / "questions.json"
    return json.loads(path.read_text(encoding="utf-8"))


PACK = DomainPack(
    name="siconfi",
    measure=MEASURE,
    derive=derive,
    safety_rules=(),
    identifier_parameters=("year", "left_year", "right_year"),
    identifier_columns=frozenset({"exercicio", "exercicio_inicial", "exercicio_final"}),
    needed_unit=needed_unit,
    questions=questions,
    measure_labels=(
        (
            (
                r"dotac\w+[ _]inicial\w*|orcament\w+ inicial\w*|\w+ inicialmente"
                r"|credito\w* inicia\w+|previst\w+ inicial\w*|inicialmente previst\w+"
                r"|orcad\w+ no inicio|antes de (?:qualquer )?alterac\w+"
            ),
            frozenset({"dotacao_inicial"}),
        ),
        (
            (
                r"dotac\w+[ _]atualizad\w+|orcament\w+ atualizad\w+|credito\w* autorizad\w+"
                r"|apos (?:as )?alterac\w+|apos (?:os )?creditos adicionais"
            ),
            frozenset({"dotacao_atualizada"}),
        ),
        (r"dotac\w+", frozenset({"dotacao_inicial", "dotacao_atualizada"})),
        (r"empenh\w+", frozenset({"empenhado"})),
        (r"liquid\w+", frozenset({"liquidado"})),
    ),
    text_identifier_columns=frozenset({"funcao"}),
)
