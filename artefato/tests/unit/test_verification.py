from datetime import date

from evidence_governance.corpus import EvidenceUnit
from evidence_governance.domain import Claim, ContextObject, LgpdClassification, Verdict
from evidence_governance.integrity import sha256_text
from evidence_governance.retrieval import RetrievedEvidence
from evidence_governance.verification import ControlledVerifier, extract_numbers

CONTENT = "ano;internacoes\n2008;4130\n2009;4543\n"


def build_context() -> ContextObject:
    return ContextObject(
        id="ctx-internacoes-anual-csv",
        source_name="internacoes_anual.csv",
        content=CONTENT,
        sha256=sha256_text(CONTENT),
        version="v1",
        valid_from=date(2008, 1, 1),
        valid_until=date(2025, 12, 31),
        lgpd_classification=LgpdClassification.PUBLIC,
    )


def build_evidence() -> list[RetrievedEvidence]:
    start = CONTENT.index("2008;4130")
    unit = EvidenceUnit(
        id="ctx-internacoes-anual-csv#L0002",
        context_id="ctx-internacoes-anual-csv",
        source_name="internacoes_anual.csv",
        span_text="2008;4130",
        span_start=start,
        span_end=start + len("2008;4130"),
        projected_text="ano=2008 internacoes=4130",
    )
    return [RetrievedEvidence(unit=unit, score=2.0)]


def claim(text: str) -> Claim:
    return Claim(id="claim-001", text=text, source_context_id="ctx-internacoes-anual-csv")


def test_extract_numbers_canonicalises_brazilian_notation() -> None:
    assert extract_numbers("Foram 4.130 internações em 2008, ou 87,2%.") == [
        "4130",
        "2008",
        "87.2",
    ]


def test_matching_numbers_are_supported() -> None:
    verifier = ControlledVerifier({"ctx-internacoes-anual-csv": build_context()})

    result = verifier.verify(claim("Em 2008 houve 4130 internações."), build_evidence())

    assert result.verdict is Verdict.SUPPORTED
    assert result.evidence is not None
    assert result.evidence.span_text == "2008;4130"
    assert result.consulted_unit_ids == ["ctx-internacoes-anual-csv#L0002"]


def test_supported_evidence_offsets_point_at_the_source() -> None:
    context = build_context()
    verifier = ControlledVerifier({context.id: context})

    result = verifier.verify(claim("Em 2008 houve 4130 internações."), build_evidence())

    assert result.evidence is not None
    span = context.content[result.evidence.span_start : result.evidence.span_end]
    assert span == result.evidence.span_text
    assert result.evidence.context_sha256 == context.sha256


def test_wrong_value_for_a_known_key_is_contradicted() -> None:
    verifier = ControlledVerifier({"ctx-internacoes-anual-csv": build_context()})

    result = verifier.verify(claim("Em 2008 houve 4200 internações."), build_evidence())

    assert result.verdict is Verdict.CONTRADICTED
    assert result.evidence is not None
    assert result.evidence.verdict is Verdict.CONTRADICTED


def test_claim_without_numbers_is_neutral() -> None:
    verifier = ControlledVerifier({"ctx-internacoes-anual-csv": build_context()})

    result = verifier.verify(claim("O sistema registra internações obstétricas."), build_evidence())

    assert result.verdict is Verdict.NEUTRAL
    assert result.evidence is None


def test_missing_evidence_is_neutral_never_contradicted() -> None:
    verifier = ControlledVerifier({"ctx-internacoes-anual-csv": build_context()})

    result = verifier.verify(claim("Em 2008 houve 4130 internações."), [])

    assert result.verdict is Verdict.NEUTRAL
    assert result.consulted_unit_ids == []


def test_claim_covering_two_retrieved_units_is_supported_not_contradicted() -> None:
    context = build_context()
    start = CONTENT.index("2009;4543")
    second = RetrievedEvidence(
        unit=EvidenceUnit(
            id="ctx-internacoes-anual-csv#L0003",
            context_id="ctx-internacoes-anual-csv",
            source_name="internacoes_anual.csv",
            span_text="2009;4543",
            span_start=start,
            span_end=start + len("2009;4543"),
            projected_text="ano=2009 internacoes=4543",
        ),
        score=1.0,
    )
    verifier = ControlledVerifier({context.id: context})

    result = verifier.verify(
        claim("Em 2008 houve 4130 internações e em 2009, 4543."), [*build_evidence(), second]
    )

    assert result.verdict is Verdict.SUPPORTED


def test_unsupported_number_outside_the_evidence_is_neutral() -> None:
    verifier = ControlledVerifier({"ctx-internacoes-anual-csv": build_context()})

    result = verifier.verify(claim("Foram 78403 internações no período."), build_evidence())

    assert result.verdict is Verdict.NEUTRAL


def test_numbers_written_literally_in_a_text_span_count_as_evidence() -> None:
    context = build_context()
    line = "Período ............. 2008 a 2025"
    evidences = [
        RetrievedEvidence(
            unit=EvidenceUnit(
                id="ctx-resumo-extracao-txt#P0003",
                context_id="ctx-internacoes-anual-csv",
                source_name="resumo_extracao.txt",
                span_text=line,
                span_start=0,
                span_end=len(line),
                projected_text=line,
            ),
            score=1.0,
        )
    ]
    verifier = ControlledVerifier({context.id: context})

    result = verifier.verify(claim("Período ............. 2008 a 2025."), evidences)

    assert result.verdict is not Verdict.CONTRADICTED
    assert result.verdict is Verdict.SUPPORTED


def test_value_recorded_elsewhere_in_the_corpus_is_neutral_not_contradicted() -> None:
    context = build_context()
    verifier = ControlledVerifier({context.id: context})

    result = verifier.verify(
        claim("Não é possível somar as internações do ano 2008 com o ano 2009."),
        build_evidence(),
    )

    assert result.verdict is Verdict.NEUTRAL
    assert "2009" in context.content


def test_value_absent_from_the_whole_corpus_is_still_contradicted() -> None:
    context = build_context()
    verifier = ControlledVerifier({context.id: context})

    result = verifier.verify(claim("Em 2008 houve 4200 internações."), build_evidence())

    assert result.verdict is Verdict.CONTRADICTED


def second_row_evidence() -> RetrievedEvidence:
    start = CONTENT.index("2009;4543")
    return RetrievedEvidence(
        unit=EvidenceUnit(
            id="ctx-internacoes-anual-csv#L0003",
            context_id="ctx-internacoes-anual-csv",
            source_name="internacoes_anual.csv",
            span_text="2009;4543",
            span_start=start,
            span_end=start + len("2009;4543"),
            projected_text="ano=2009 internacoes=4543",
        ),
        score=1.0,
    )


def test_value_taken_from_another_row_is_not_supported() -> None:
    context = build_context()
    verifier = ControlledVerifier({context.id: context})

    result = verifier.verify(
        claim("Em 2009 houve 4130 internações."), [*build_evidence(), second_row_evidence()]
    )

    assert result.verdict is not Verdict.SUPPORTED
    assert result.verdict is Verdict.NEUTRAL


def test_year_and_value_swapped_between_rows_is_not_supported() -> None:
    context = build_context()
    verifier = ControlledVerifier({context.id: context})

    result = verifier.verify(
        claim("Em 2008 houve 4543 internações."), [*build_evidence(), second_row_evidence()]
    )

    assert result.verdict is not Verdict.SUPPORTED


def test_claim_without_a_row_key_cannot_be_supported() -> None:
    context = build_context()
    verifier = ControlledVerifier({context.id: context})

    result = verifier.verify(claim("Foram 4130 internações."), build_evidence())

    assert result.verdict is Verdict.NEUTRAL


def test_extract_numbers_strips_leading_zeros() -> None:
    assert extract_numbers("Em 01/2008 houve 285 internações.") == ["1", "2008", "285"]


def test_extract_numbers_keeps_a_bare_zero_and_decimals() -> None:
    assert extract_numbers("Diferença de 0,4% sobre 0 casos.") == ["0.4", "0"]


def test_derivable_value_absent_from_the_sources_is_not_contradicted() -> None:
    context = build_context()
    verifier = ControlledVerifier({context.id: context}, derivable_values={"413"})

    result = verifier.verify(claim("Entre 2008 e 2009 a diferença foi de 413."), build_evidence())

    assert result.verdict is not Verdict.CONTRADICTED
    assert result.verdict is Verdict.NEUTRAL


def test_value_absent_from_sources_and_from_the_derivable_space_is_contradicted() -> None:
    context = build_context()
    verifier = ControlledVerifier({context.id: context}, derivable_values={"413"})

    result = verifier.verify(claim("Em 2008 houve 4200 internações."), build_evidence())

    assert result.verdict is Verdict.CONTRADICTED


def test_citation_markers_are_not_read_as_claim_values() -> None:
    verifier = ControlledVerifier({"ctx-internacoes-anual-csv": build_context()})

    result = verifier.verify(
        claim("[2] Conforme a evidência, em 2008 houve 4130 internações."), build_evidence()
    )

    assert result.verdict is Verdict.SUPPORTED


def test_the_cited_evidence_is_the_one_that_best_covers_the_claim() -> None:
    """Two units can share a row key; the cited one must be the one that fits.

    Both units below are identified by 2008, so anchoring alone cannot choose.
    Citing the first one would attach a formula that does not belong to the
    claim, which on screen reads as false provenance.
    """
    context = build_context()

    def unit(identifier: str, projected: str) -> RetrievedEvidence:
        return RetrievedEvidence(
            unit=EvidenceUnit(
                id=identifier,
                context_id=context.id,
                source_name="internacoes_mensal_faixa.csv",
                span_text=projected,
                span_start=0,
                span_end=0,
                projected_text=projected,
            ),
            score=1.0,
        )

    monthly = unit("#D0001", "ano=2008 mes=1 internacoes=285")
    by_age = unit("#D0400", "ano=2008 faixa_etaria=10-14 internacoes=35")
    verifier = ControlledVerifier({context.id: context})

    result = verifier.verify(
        claim("Conforme o corpus, ano=2008 faixa_etaria=10-14 internacoes=35."),
        [monthly, by_age],
    )

    assert result.verdict is Verdict.SUPPORTED
    assert result.evidence is not None
    assert result.evidence.span_text == "ano=2008 faixa_etaria=10-14 internacoes=35"


def test_a_claim_without_any_value_is_marked_as_nothing_to_check() -> None:
    verifier = ControlledVerifier({"ctx-internacoes-anual-csv": build_context()})

    result = verifier.verify(
        claim("Com base nas evidências, não é possível determinar isso."), build_evidence()
    )

    assert result.verdict is Verdict.NEUTRAL
    assert result.checkable is False


def test_a_claim_with_values_is_checkable_even_when_unsupported() -> None:
    verifier = ControlledVerifier({"ctx-internacoes-anual-csv": build_context()})

    result = verifier.verify(claim("Foram 78403 internações no período."), build_evidence())

    assert result.verdict is Verdict.NEUTRAL
    assert result.checkable is True


def test_a_sentence_that_only_names_the_year_asserts_no_measurement() -> None:
    verifier = ControlledVerifier({"ctx-internacoes-anual-csv": build_context()})

    result = verifier.verify(
        claim("Não é possível determinar quem foi o campeão brasileiro de 2008."),
        build_evidence(),
    )

    assert result.checkable is False
    assert result.verdict is Verdict.NEUTRAL


def test_a_sentence_asserting_a_measured_value_stays_checkable() -> None:
    verifier = ControlledVerifier({"ctx-internacoes-anual-csv": build_context()})

    result = verifier.verify(claim("Em 2008 houve 4130 internações."), build_evidence())

    assert result.checkable is True
    assert result.verdict is Verdict.SUPPORTED


# D-148 (A4): a leitura de números aceita vírgula de milhar e ponto decimal sem ambiguidade.


def test_extract_numbers_reads_comma_thousands_and_dot_decimal() -> None:
    assert extract_numbers("O liquidado foi R$ 38,913,145.56.") == ["38913145.56"]


def test_extract_numbers_reads_mixed_separators_with_cents() -> None:
    assert extract_numbers("Foram R$ 38,897.835,55 em 2022.") == ["38897835.55", "2022"]
    assert extract_numbers("Total de 47,656,299,68.") == ["47656299.68"]


def test_extract_numbers_keeps_what_is_not_unambiguous() -> None:
    assert extract_numbers("R$ 38.913.145,56 em 2008 e 2009.") == ["38913145.56", "2008", "2009"]
    assert extract_numbers("Itens 1, 2, 3 e 4.130.") == ["1", "2", "3", "4130"]
    assert extract_numbers("Conforme [12, 14], foram 87,2%.") == ["87.2"]
    # sem centavos não há como saber se a vírgula separa milhar ou lista
    assert extract_numbers("1,234,567") == ["1.234", "567"]
    assert extract_numbers("faixa 30-34 e 12,50") == ["30", "34", "12.5"]


def test_a_value_written_with_foreign_separators_is_supported() -> None:
    verifier = ControlledVerifier({"ctx-internacoes-anual-csv": build_context()})

    result = verifier.verify(claim("Em 2008 houve 4,130.00 internações."), build_evidence())

    assert result.verdict is Verdict.SUPPORTED


# D-148 (A5): conferência aritmética interna da frase.


def test_a_wrong_sum_in_the_claim_is_contradicted_without_any_evidence() -> None:
    verifier = ControlledVerifier({"ctx-internacoes-anual-csv": build_context()})
    text = "72 + 88 + 75 + 77 + 96 + 72 + 91 + 78 + 78 + 68 + 70 = 843."

    result = verifier.verify(claim(text), [])

    assert result.verdict is Verdict.CONTRADICTED
    assert result.evidence is None
    assert "865" in result.rationale


def test_a_wrong_sum_is_contradicted_even_when_the_row_would_support_it() -> None:
    verifier = ControlledVerifier({"ctx-internacoes-anual-csv": build_context()})

    # todos os números da frase constam da linha: sem a conferência, seria sustentada
    result = verifier.verify(claim("Em 2008: 4130 + 4130 = 4130."), build_evidence())

    assert result.verdict is Verdict.CONTRADICTED


def test_a_correct_sum_changes_nothing() -> None:
    verifier = ControlledVerifier({"ctx-internacoes-anual-csv": build_context()})
    text = "72 + 88 + 75 + 77 + 96 + 72 + 91 + 78 + 78 + 68 + 70 = 865."

    assert verifier.verify(claim(text), []).verdict is Verdict.NEUTRAL
