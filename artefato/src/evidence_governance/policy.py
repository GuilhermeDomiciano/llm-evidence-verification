import re

from evidence_governance.domain import Claim, Decision, EvidenceObject, GovernedClaim, Verdict

SENTENCE_BOUNDARY = re.compile(r"(?<!\.\.\.)(?<=[.!?])[ \t]+")
PARAGRAPH_BOUNDARY = re.compile(r"\n\s*\n")
LIST_MARKER = re.compile(r"^(?:\d{1,2}|[a-z])[.)]$")
TRAILING_MARKER = re.compile(r"\s*\b(?:\d{1,2}|[a-z])[.)]$")
DATA_VALUE_END = re.compile(r"[a-z_]+=\S*$")


def _opens_list(text: str, trailing: re.Match[str]) -> bool:
    """Whether the trailing marker sits where an enumeration can start."""
    return "\n" in trailing.group() or text[: trailing.start()].rstrip().endswith(":")


def _merge_list_markers(parts: list[str]) -> list[str]:
    """Attach an enumeration marker to the item it introduces.

    A generated list yields markers such as "1." that carry no assertion. They
    may arrive as a fragment of their own or stuck to the end of the fragment
    that introduces the list. Either way they belong to the following claim.

    A measured value is not a marker. A trailing marker only opens a list
    where a list can open: after a colon or at the start of a line. Anywhere
    else the trailing number is the quantity the claim asserts — the cents of
    "R$ 38.913.145,56.", the count in "foram 12.", the evidence in
    "(evidência 10)" — and moving it to the next claim would strip the claim
    of what it says (D-137; the key=value case was the first sighting, D-125).
    """
    merged: list[str] = []
    pending = ""
    for part in parts:
        text = part
        if LIST_MARKER.match(text):
            pending = f"{pending} {text}".strip()
            continue
        if pending:
            text = f"{pending} {text}".strip()
            pending = ""
        trailing = TRAILING_MARKER.search(text)
        head = text[: trailing.start()].strip() if trailing else ""
        if trailing and head and _opens_list(text, trailing) and not DATA_VALUE_END.search(head):
            pending = trailing.group().strip()
            text = head
        merged.append(text)
    if pending:
        merged.append(pending)
    return merged


def split_sentences(answer: str, source_context_id: str) -> list[Claim]:
    """Split an answer into ordered claims, one per sentence.

    A blank line ends a claim, because a generated answer separates unrelated
    assertions that way and a whole answer must never collapse into one claim.
    A run of repeated dots is not a boundary: tabular text such as
    "Período ............. 2008 a 2025" is one claim, not two.
    """
    parts = [
        part.strip()
        for block in PARAGRAPH_BOUNDARY.split(answer.strip())
        for part in SENTENCE_BOUNDARY.split(block.strip())
        if part.strip()
    ]
    texts = _merge_list_markers(parts)
    return [
        Claim(id=f"claim-{index:03d}", text=text, source_context_id=source_context_id)
        for index, text in enumerate(texts, start=1)
    ]


def apply_policy(claim: Claim, evidence: EvidenceObject | None, verdict: Verdict) -> GovernedClaim:
    decision = {
        Verdict.SUPPORTED: Decision.VERIFIED,
        Verdict.NEUTRAL: Decision.UNVERIFIED,
        Verdict.CONTRADICTED: Decision.BLOCKED,
    }[verdict]
    return GovernedClaim(claim=claim, evidence=evidence, verdict=verdict, decision=decision)
