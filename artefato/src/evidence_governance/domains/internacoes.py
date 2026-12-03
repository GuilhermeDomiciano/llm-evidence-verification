"""Hospital admissions for pregnancy, childbirth and puerperium in Palmas (v1)."""

from evidence_governance.derivation import DerivedFact, SourceRow, difference_facts, sum_facts
from evidence_governance.domains.base import DomainPack
from evidence_governance.evaluation.questions import question_inventory
from evidence_governance.safety import apply_reporting_gap

MEASURE = "internacoes"


def derive(rows: list[SourceRow]) -> list[DerivedFact]:
    """Enumerate the declared derivable facts for the rows given.

    Only combinations present in the rows are enumerated. A combination absent
    from the source must not become a zero-valued fact, because the source does
    not record it.
    """
    usable = [row for row in rows if MEASURE in row.values and "ano" in row.values]
    if not usable:
        return []
    detailed = [row for row in usable if "mes" in row.values and "faixa_etaria" in row.values]
    if detailed:
        return sum_facts(detailed, ("ano", "mes"), ("ano", "mes"), MEASURE) + sum_facts(
            detailed, ("ano", "faixa_etaria"), ("ano", "faixa_etaria"), MEASURE
        )
    return difference_facts(usable, MEASURE)


def needed_unit(question: dict[str, object]) -> str | None:
    """The tabular span each kind of question requires."""
    kind = question["query_kind"]
    parameters = question["parameters"]
    if kind == "annual_total":
        return f"ano={parameters['year']} internacoes="
    if kind == "monthly_total":
        return f"ano={parameters['year']} mes={parameters['month']} internacoes="
    if kind == "age_count":
        return f"ano={parameters['year']} faixa_etaria={parameters['age']} internacoes="
    if kind == "annual_difference":
        left, right = sorted([parameters["left_year"], parameters["right_year"]])
        return f"ano_inicial={left} ano_final={right} diferenca_internacoes="
    return None


PACK = DomainPack(
    name="internacoes",
    measure=MEASURE,
    derive=derive,
    safety_rules=(apply_reporting_gap,),
    identifier_parameters=("year", "month", "age", "left_year", "right_year"),
    identifier_columns=frozenset({"ano", "mes", "faixa_etaria", "ano_inicial", "ano_final"}),
    needed_unit=needed_unit,
    questions=question_inventory,
)
