import csv
from pathlib import Path

from evidence_governance.derivation import SourceRow, derive_facts

CORPUS = Path(__file__).parents[2] / "evaluation" / "corpus" / "v1"


def rows_from(path: Path) -> list[SourceRow]:
    content = path.read_text(encoding="utf-8")
    reader = csv.DictReader(content.splitlines(), delimiter=";")
    rows, offset = [], content.index("\n") + 1
    for values in reader:
        line = ";".join(values[name] for name in reader.fieldnames)
        start = content.index(line, offset)
        offset = start + len(line)
        rows.append(
            SourceRow(
                values=values,
                context_id="ctx-" + path.stem,
                span_text=line,
                span_start=start,
                span_end=start + len(line),
                context_sha256="hash-de-teste",
            )
        )
    return rows


def monthly_rows() -> list[SourceRow]:
    return rows_from(CORPUS / "internacoes_mensal_faixa.csv")


def annual_rows() -> list[SourceRow]:
    return rows_from(CORPUS / "internacoes_anual.csv")


def by_formula(facts, prefix: str):
    return [fact for fact in facts if fact.derivation.formula.startswith(prefix)]


def test_monthly_total_of_january_2008_is_285() -> None:
    facts = derive_facts(monthly_rows())

    fact = next(
        item
        for item in facts
        if item.derivation.formula == "sum(internacoes where ano == 2008 and mes == 1)"
    )

    assert fact.derivation.value == "285"
    assert fact.projected_text == "ano=2008 mes=1 internacoes=285"


def test_age_count_for_2008_matches_the_gold_set() -> None:
    facts = derive_facts(monthly_rows())

    fact = next(
        item
        for item in facts
        if item.derivation.formula
        == "sum(internacoes where ano == 2008 and faixa_etaria == 10-14 (adolesc. precoce))"
    )

    assert fact.derivation.value == "35"


def test_annual_difference_between_2008_and_2009_is_413() -> None:
    facts = derive_facts(annual_rows())

    fact = next(
        item for item in facts if item.derivation.formula == "internacoes(2009) - internacoes(2008)"
    )

    assert fact.derivation.value == "413"
    assert fact.projected_text == "ano_inicial=2008 ano_final=2009 diferenca_internacoes=413"


def test_counts_match_the_combinations_present_in_the_data() -> None:
    monthly = derive_facts(monthly_rows())
    annual = derive_facts(annual_rows())

    assert len(by_formula(monthly, "sum(internacoes where ano ==")) == 216 + 149
    assert len(by_formula(annual, "internacoes(")) == 153
    assert len(monthly) + len(annual) == 518


def test_every_input_span_is_recorded_with_its_own_offsets() -> None:
    facts = derive_facts(monthly_rows())

    fact = next(item for item in facts if "mes == 1)" in item.derivation.formula)

    assert fact.derivation.inputs
    for item in fact.derivation.inputs:
        assert item.span_end - item.span_start == len(item.span_text)
        assert item.context_sha256 == "hash-de-teste"


def test_derivation_sums_only_the_rows_it_cites() -> None:
    facts = derive_facts(monthly_rows())

    fact = next(item for item in facts if "mes == 1)" in item.derivation.formula)
    total = sum(int(item.span_text.split(";")[3]) for item in fact.derivation.inputs)

    assert str(total) == fact.derivation.value


def test_no_fact_is_invented_for_an_absent_combination() -> None:
    facts = derive_facts(monthly_rows())

    assert all(fact.derivation.inputs for fact in facts)
