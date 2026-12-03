"""Inference stage for number-less sentences (D-139).

The numeric rule leaves every sentence without a number "unverified": there
is no value to check. Many of those sentences are caveats the evidence does
state ("the scope excludes intra-budget spending"). This stage asks a small
NLI model whether the evidence the sentence cites entails it, and promotes it
to "verified" only when entailment is high and no premise contradicts it.

It can never touch the guarantee: a sentence with any number never reaches
the model, and only an "unverified" sentence can be promoted. The model sits
behind `InferenceClassifier`, so nothing here imports torch.
"""

import re
from dataclasses import dataclass, field
from typing import Protocol

from evidence_governance.domain import Claim
from evidence_governance.retrieval import RetrievedEvidence
from evidence_governance.verification import CITATION_PATTERN, extract_numbers

CITED_INDEX = re.compile(r"\d+")


@dataclass(frozen=True)
class InferenceScores:
    entailment: float
    neutral: float
    contradiction: float
    truncated: bool = False


class InferenceClassifier(Protocol):
    model_id: str
    revision: str

    def classify(self, premise: str, hypothesis: str) -> InferenceScores: ...


@dataclass(frozen=True)
class InferenceJudgment:
    promoted: bool
    entailment: float
    contradiction: float
    neutral: float
    unit_id: str | None
    premise_unit_ids: list[str] = field(default_factory=list)
    truncated: bool = False
    tau: float = 0.0
    kappa: float = 0.0
    model_id: str = ""
    revision: str = ""

    def payload(self) -> dict[str, object]:
        return {
            "promoted": self.promoted,
            "entailment": round(self.entailment, 6),
            "contradiction": round(self.contradiction, 6),
            "neutral": round(self.neutral, 6),
            "unit_id": self.unit_id,
            "premise_unit_ids": self.premise_unit_ids,
            "truncated": self.truncated,
            "tau": self.tau,
            "kappa": self.kappa,
            "model_id": self.model_id,
            "revision": self.revision,
        }


def strip_citations(text: str, shown: int | None = None) -> str:
    """Drop the [n] markers that are citations, keeping any other bracketed number.

    With ``shown`` (how many evidence items the generator saw), a marker is a
    citation only when every index in it points at one of them: "[2019]" after
    20 items is a year in brackets, not a reference.
    """

    def replace(match: re.Match[str]) -> str:
        indexes = [int(raw) for raw in CITED_INDEX.findall(match.group())]
        if shown is None or all(1 <= index <= shown for index in indexes):
            return " "
        return " " + " ".join(str(index) for index in indexes) + " "

    return CITATION_PATTERN.sub(replace, text)


def numberless(text: str, shown: int | None = None) -> bool:
    """No quantity once the citation markers are gone (the numeric rule's own reading).

    Any numeric character (superscript, fraction, other scripts) also counts,
    because the guard must refuse what the numeric rule might not read.
    """
    cleaned = strip_citations(text, shown)
    return not extract_numbers(cleaned) and not any(char.isnumeric() for char in cleaned)


def cited_premises(text: str, retrieved: list[RetrievedEvidence]) -> list[RetrievedEvidence]:
    """The units the sentence cites as [n], in retrieval order; all of them if none is valid.

    [n] is 1-based in the order the evidence was shown to the generator.
    """
    indexes: list[int] = []
    for marker in CITATION_PATTERN.findall(text):
        for raw in CITED_INDEX.findall(marker):
            index = int(raw)
            if 1 <= index <= len(retrieved) and index not in indexes:
                indexes.append(index)
    if not indexes:
        return list(retrieved)
    return [retrieved[index - 1] for index in sorted(indexes)]


class InferenceVerifier:
    """Promote a number-less sentence when its premises entail it and none contradicts it."""

    def __init__(self, classifier: InferenceClassifier, tau: float, kappa: float) -> None:
        self.classifier = classifier
        self.tau = tau
        self.kappa = kappa

    def judge(self, claim: Claim, retrieved: list[RetrievedEvidence]) -> InferenceJudgment | None:
        if not retrieved or not numberless(claim.text, shown=len(retrieved)):
            return None
        hypothesis = strip_citations(claim.text, len(retrieved)).strip()
        premises = cited_premises(claim.text, retrieved)
        scored = [
            (item, self.classifier.classify(item.unit.projected_text, hypothesis))
            for item in premises
        ]
        best_item, best = max(scored, key=lambda pair: pair[1].entailment)
        contradiction = max(scores.contradiction for _, scores in scored)
        promoted = best.entailment >= self.tau and contradiction < self.kappa
        return InferenceJudgment(
            promoted=promoted,
            entailment=best.entailment,
            contradiction=contradiction,
            neutral=best.neutral,
            unit_id=best_item.unit.id,
            premise_unit_ids=[item.unit.id for item in premises],
            truncated=any(scores.truncated for _, scores in scored),
            tau=self.tau,
            kappa=self.kappa,
            model_id=self.classifier.model_id,
            revision=self.classifier.revision,
        )
