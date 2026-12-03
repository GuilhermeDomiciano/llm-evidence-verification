from evidence_governance.domain import Claim, Verdict
from evidence_governance.safety import apply_reporting_gap


def claim(text: str) -> Claim:
    return Claim(id="claim-001", text=text, source_context_id="ctx-teste")


def test_trend_claim_inside_the_gap_is_downgraded_to_neutral() -> None:
    verdict, reason = apply_reporting_gap(
        claim("Houve queda das internações entre 2018 e 2019."), Verdict.SUPPORTED
    )

    assert verdict is Verdict.NEUTRAL
    assert reason is not None
    assert "lacuna" in reason


def test_causality_claim_inside_the_gap_is_downgraded() -> None:
    verdict, _ = apply_reporting_gap(
        claim("A redução de 2018 foi causada pela subnotificação."), Verdict.SUPPORTED
    )

    assert verdict is Verdict.NEUTRAL


def test_plain_count_claim_inside_the_gap_is_untouched() -> None:
    verdict, reason = apply_reporting_gap(
        claim("Em 2018 foram registradas 2729 internações."), Verdict.SUPPORTED
    )

    assert verdict is Verdict.SUPPORTED
    assert reason is None


def test_trend_claim_outside_the_gap_is_untouched() -> None:
    verdict, reason = apply_reporting_gap(
        claim("Houve queda das internações entre 2021 e 2022."), Verdict.SUPPORTED
    )

    assert verdict is Verdict.SUPPORTED
    assert reason is None


def test_safety_never_unblocks_a_contradicted_claim() -> None:
    verdict, reason = apply_reporting_gap(
        claim("Houve queda das internações entre 2018 e 2019."), Verdict.CONTRADICTED
    )

    assert verdict is Verdict.CONTRADICTED
    assert reason is None
