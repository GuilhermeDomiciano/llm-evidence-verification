from dataclasses import replace

import pytest

from evidence_governance.derivation import (
    DerivationIntegrityError,
    SourceRow,
    check_derivations,
    difference_facts,
)
from evidence_governance.domain import ContextObject, LgpdClassification
from evidence_governance.integrity import sha256_text

CONTENT = (
    "exercicio;funcao;liquidado;empenhado\n"
    "2019;Saúde;100,10;200,00\n"
    "2024;Saúde;150,35;250,00\n"
    "2019;Educação;300,00;310,00\n"
    "2024;Educação;280,80;290,00\n"
)


def _context() -> ContextObject:
    from datetime import date

    return ContextObject(
        id="ctx-teste-csv",
        source_name="teste.csv",
        content=CONTENT,
        sha256=sha256_text(CONTENT),
        version="t",
        valid_from=date(2017, 1, 1),
        valid_until=date(2025, 12, 31),
        lgpd_classification=LgpdClassification.PUBLIC,
    )


def _rows(context: ContextObject) -> list[SourceRow]:
    lines = context.content.split("\n")
    header = lines[0].split(";")
    rows, offset = [], len(lines[0]) + 1
    for line in lines[1:]:
        if line:
            rows.append(
                SourceRow(
                    values=dict(zip(header, line.split(";"), strict=True)),
                    context_id=context.id,
                    span_text=line,
                    span_start=offset,
                    span_end=offset + len(line),
                    context_sha256=context.sha256,
                )
            )
        offset += len(line) + 1
    return rows


def test_difference_pairs_only_within_the_same_group() -> None:
    facts = difference_facts(_rows(_context()), "liquidado", key="exercicio", group=("funcao",))
    assert len(facts) == 2


def test_difference_projects_the_group_first() -> None:
    facts = difference_facts(_rows(_context()), "liquidado", key="exercicio", group=("funcao",))
    saude = next(fact for fact in facts if "Saúde" in fact.projected_text)
    assert saude.projected_text == (
        "funcao=Saúde exercicio_inicial=2019 exercicio_final=2024 diferenca_liquidado=50,25"
    )


def test_check_derivations_finds_the_measure_by_name_not_position() -> None:
    context = _context()
    facts = difference_facts(_rows(context), "liquidado", key="exercicio", group=("funcao",))
    assert check_derivations(facts, {context.id: context}) == 2


def test_check_derivations_catches_a_wrong_cent() -> None:
    context = _context()
    fact = difference_facts(_rows(context), "liquidado", key="exercicio", group=("funcao",))[0]
    tampered = replace(fact, derivation=replace(fact.derivation, value="50,26"))
    with pytest.raises(DerivationIntegrityError):
        check_derivations([tampered], {context.id: context})
