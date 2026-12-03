from datetime import date

from evidence_governance.corpus import EvidenceUnit
from evidence_governance.domain import Claim, ContextObject, LgpdClassification, Verdict
from evidence_governance.domains.internacoes import PACK
from evidence_governance.integrity import sha256_text
from evidence_governance.retrieval import RetrievedEvidence
from evidence_governance.verification import IDENTIFIER_KEYS, ControlledVerifier

CONTENT = "exercicio;funcao;liquidado\n2024;Saúde;381527482,87\n"
ROW = "2024;Saúde;381527482,87"


def _context() -> ContextObject:
    return ContextObject(
        id="ctx-despesa-csv",
        source_name="despesa_funcao_anual.csv",
        content=CONTENT,
        sha256=sha256_text(CONTENT),
        version="t",
        valid_from=date(2017, 1, 1),
        valid_until=date(2025, 12, 31),
        lgpd_classification=LgpdClassification.PUBLIC,
    )


def _evidence() -> list[RetrievedEvidence]:
    start = CONTENT.index(ROW)
    unit = EvidenceUnit(
        id="ctx-despesa-csv#L0002",
        context_id="ctx-despesa-csv",
        source_name="despesa_funcao_anual.csv",
        span_text=ROW,
        span_start=start,
        span_end=start + len(ROW),
        projected_text="exercicio=2024 funcao=Saúde liquidado=381527482,87",
    )
    return [RetrievedEvidence(unit=unit, score=2.0)]


def _claim(text: str) -> Claim:
    return Claim(id="claim-001", text=text, source_context_id="ctx-despesa-csv")


def test_exercise_year_alone_is_not_a_measured_value_when_the_pack_says_so() -> None:
    verifier = ControlledVerifier(
        {"ctx-despesa-csv": _context()}, identifier_columns=frozenset({"exercicio"})
    )
    result = verifier.verify(_claim("Em 2024 a Saúde teve despesa liquidada."), _evidence())
    assert result.verdict is Verdict.NEUTRAL
    assert not result.checkable


def test_the_amount_is_still_supported_with_the_pack_columns() -> None:
    verifier = ControlledVerifier(
        {"ctx-despesa-csv": _context()}, identifier_columns=frozenset({"exercicio"})
    )
    result = verifier.verify(_claim("Em 2024 a Saúde liquidou 381.527.482,87."), _evidence())
    assert result.verdict is Verdict.SUPPORTED


def test_default_identifier_columns_are_the_v1_ones() -> None:
    assert ControlledVerifier({}).identifier_columns == IDENTIFIER_KEYS


def test_internacoes_pack_declares_the_v1_identifier_columns() -> None:
    assert PACK.identifier_columns == IDENTIFIER_KEYS
