from evidence_governance.domain import Claim, Verdict
from evidence_governance.domains.internacoes import PACK
from evidence_governance.pipeline import apply_safety
from evidence_governance.safety import GAP_REASON


def claim(text: str) -> Claim:
    return Claim(id="claim-001", text=text, source_context_id="ctx-teste")


def test_no_rules_keeps_the_verdict() -> None:
    assert apply_safety(claim("em 2018 houve aumento"), Verdict.SUPPORTED, ()) == (
        Verdict.SUPPORTED,
        None,
    )


def test_internacoes_rules_keep_the_gap_downgrade() -> None:
    verdict, reason = apply_safety(
        claim("em 2018 houve aumento"), Verdict.SUPPORTED, PACK.safety_rules
    )
    assert verdict is Verdict.NEUTRAL
    assert reason == GAP_REASON


def test_safety_never_promotes() -> None:
    verdict, _ = apply_safety(claim("x"), Verdict.CONTRADICTED, PACK.safety_rules)
    assert verdict is Verdict.CONTRADICTED


def test_first_downgrading_rule_gives_the_reason() -> None:
    first = lambda c, v: (Verdict.NEUTRAL, "primeira")
    second = lambda c, v: (Verdict.NEUTRAL, "segunda")
    assert apply_safety(claim("x"), Verdict.SUPPORTED, (first, second)) == (
        Verdict.NEUTRAL,
        "primeira",
    )
