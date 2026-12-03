"""Domain 1 for protocol v2: the v1 pack plus cumulative sums within the year.

Decision D-131 found that most correct numbers the v1 architecture retained
were sums of consecutive months from January ("January and February of 2024").
Indexing them as declared derivations lets the verifier confirm them. The
corpus files are the v1 files; only the derivations and the manifest change.
"""

from dataclasses import replace

from evidence_governance.derivation import DerivedFact, SourceRow, as_input
from evidence_governance.domain import Derivation
from evidence_governance.domains.internacoes import MEASURE
from evidence_governance.domains.internacoes import PACK as V1
from evidence_governance.numbers import format_number, parse_number


def _cumulative(rows: list[SourceRow]) -> list[DerivedFact]:
    detailed = [r for r in rows if {"ano", "mes", "faixa_etaria", MEASURE} <= set(r.values)]
    by_year: dict[str, dict[int, list[SourceRow]]] = {}
    for row in detailed:
        by_year.setdefault(row.values["ano"], {}).setdefault(int(row.values["mes"]), []).append(row)
    facts = []
    for year, months in sorted(by_year.items()):
        for last in range(2, 13):
            if any(month not in months for month in range(1, last + 1)):
                break
            inputs = [row for month in range(1, last + 1) for row in months[month]]
            total = format_number(
                sum((parse_number(r.values[MEASURE]) for r in inputs), start=parse_number("0"))
            )
            facts.append(
                DerivedFact(
                    projected_text=f"ano={year} mes_inicial=1 mes_final={last} {MEASURE}={total}",
                    derivation=Derivation(
                        formula=f"sum({MEASURE} where ano == {year} and 1 <= mes <= {last})",
                        value=total,
                        inputs=[as_input(row) for row in inputs],
                    ),
                )
            )
    return facts


def derive(rows: list[SourceRow]) -> list[DerivedFact]:
    return V1.derive(rows) + _cumulative(rows)


PACK = replace(
    V1,
    name="internacoes-v2",
    derive=derive,
    identifier_columns=V1.identifier_columns | {"mes_inicial", "mes_final"},
)
