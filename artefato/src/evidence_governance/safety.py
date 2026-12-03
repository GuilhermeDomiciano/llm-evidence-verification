import re
import unicodedata

from evidence_governance.domain import Claim, Verdict

GAP_YEARS = ("2018", "2019")
GAP_REASON = (
    "lacuna de notificação entre setembro de 2018 e setembro de 2019 não sustenta "
    "afirmação de tendência ou causalidade"
)
TREND_TERMS = (
    "tendencia",
    "aumento",
    "aumentou",
    "queda",
    "caiu",
    "reducao",
    "reduziu",
    "crescimento",
    "cresceu",
    "minimo",
    "maximo",
    "pico",
    "causa",
    "causou",
    "causada",
    "causado",
    "provocou",
    "explica",
    "devido",
)


def _fold(text: str) -> str:
    folded = unicodedata.normalize("NFKD", text.lower())
    return "".join(char for char in folded if not unicodedata.combining(char))


def apply_reporting_gap(claim: Claim, verdict: Verdict) -> tuple[Verdict, str | None]:
    """Never let a trend or causality claim inside the notification gap be supported.

    Programmatic safety, written in code rather than in a prompt. It only
    downgrades a supported verdict to neutral, so the claim stays visible marked
    as unverified. It never weakens a block.
    """
    if verdict is not Verdict.SUPPORTED:
        return verdict, None
    folded = _fold(claim.text)
    mentions_gap = any(re.search(rf"\b{year}\b", folded) for year in GAP_YEARS)
    uses_trend_language = any(term in folded for term in TREND_TERMS)
    if mentions_gap and uses_trend_language:
        return Verdict.NEUTRAL, GAP_REASON
    return verdict, None
