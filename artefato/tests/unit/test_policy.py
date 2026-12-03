from evidence_governance.domain import Claim, Decision, Verdict
from evidence_governance.policy import apply_policy, split_sentences


def test_split_sentences_preserves_order_and_ignores_blank_text() -> None:
    claims = split_sentences("Primeira.  Segunda!\n\n", "ctx-1")

    assert [claim.text for claim in claims] == ["Primeira.", "Segunda!"]
    assert [claim.id for claim in claims] == ["claim-001", "claim-002"]


def test_policy_maps_all_verdicts() -> None:
    claim = Claim("claim-001", "texto", "ctx-1")

    assert apply_policy(claim, None, Verdict.SUPPORTED).decision is Decision.VERIFIED
    assert apply_policy(claim, None, Verdict.NEUTRAL).decision is Decision.UNVERIFIED
    assert apply_policy(claim, None, Verdict.CONTRADICTED).decision is Decision.BLOCKED


def test_split_keeps_tabular_ellipsis_in_one_claim() -> None:
    claims = split_sentences("Período ............. 2008 a 2025.", "ctx-teste")

    assert len(claims) == 1
    assert claims[0].text == "Período ............. 2008 a 2025."


def test_split_merges_list_markers_into_the_following_claim() -> None:
    claims = split_sentences("As evidências incluem: 1. Registros de log. 2. Fluxograma.", "ctx-1")

    assert [claim.text for claim in claims] == [
        "As evidências incluem:",
        "1. Registros de log.",
        "2. Fluxograma.",
    ]


def test_split_treats_a_blank_line_as_a_claim_boundary() -> None:
    claims = split_sentences("De acordo com a evidência:\n\nano=2008 mes=1\n\nPortanto, 285.", "c")

    assert [claim.text for claim in claims] == [
        "De acordo com a evidência:",
        "ano=2008 mes=1",
        "Portanto, 285.",
    ]


def test_a_data_value_ending_in_a_dot_is_not_a_list_marker() -> None:
    claims = split_sentences(
        "Conforme x.csv, ano=2008 faixa_etaria=< 10 internacoes=1. "
        "Conforme x.csv, ano=2008 mes=2 internacoes=418.",
        "ctx",
    )

    assert claims[0].text.endswith("internacoes=1.")
    assert claims[1].text.startswith("Conforme")


def test_a_real_list_marker_is_still_merged_forward() -> None:
    claims = split_sentences("As evidências incluem: 1. Registros de log. 2. Fluxograma.", "ctx")

    assert [claim.text for claim in claims] == [
        "As evidências incluem:",
        "1. Registros de log.",
        "2. Fluxograma.",
    ]


def test_cents_ending_a_sentence_stay_in_their_value() -> None:
    claims = split_sentences("- dotação: R$ 9.039.040,00;\n- empenhado: R$ 38.913.145,56.", "c")

    assert [claim.text for claim in claims] == [
        "- dotação: R$ 9.039.040,00;\n- empenhado: R$ 38.913.145,56."
    ]


def test_a_small_value_ending_a_sentence_is_not_a_list_marker() -> None:
    claims = split_sentences("Em 2008 foram 12. Em 2009 foram 9.", "c")

    assert [claim.text for claim in claims] == ["Em 2008 foram 12.", "Em 2009 foram 9."]


def test_a_closing_parenthesis_is_not_a_list_marker() -> None:
    claims = split_sentences("- 2017 a 2025: −R$ 25.981.630,13 (evidência 10)\n\nFim.", "c")

    assert claims[0].text == "- 2017 a 2025: −R$ 25.981.630,13 (evidência 10)"


def test_a_marker_after_a_line_break_is_still_merged_forward() -> None:
    claims = split_sentences("Os dados incluem:\n1. Registros de log. 2. Fluxograma.", "c")

    assert [claim.text for claim in claims] == [
        "Os dados incluem:",
        "1. Registros de log.",
        "2. Fluxograma.",
    ]
