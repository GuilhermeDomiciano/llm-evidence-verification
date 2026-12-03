from dataclasses import dataclass
from datetime import date
from enum import Enum


class LgpdClassification(str, Enum):
    PUBLIC = "public"
    PERSONAL = "personal"
    SENSITIVE = "sensitive"


class Verdict(str, Enum):
    SUPPORTED = "supported"
    NEUTRAL = "neutral"
    CONTRADICTED = "contradicted"


class Decision(str, Enum):
    VERIFIED = "verified"
    UNVERIFIED = "unverified"
    BLOCKED = "blocked"


@dataclass(frozen=True)
class ContextObject:
    id: str
    source_name: str
    content: str
    sha256: str
    version: str
    valid_from: date
    valid_until: date
    lgpd_classification: LgpdClassification


@dataclass(frozen=True)
class Claim:
    id: str
    text: str
    source_context_id: str


@dataclass(frozen=True)
class EvidenceObject:
    claim_id: str
    context_id: str
    context_sha256: str
    span_text: str
    span_start: int
    span_end: int
    verdict: Verdict


@dataclass(frozen=True)
class GovernedClaim:
    claim: Claim
    evidence: EvidenceObject | None
    verdict: Verdict
    decision: Decision
    # Quem verificou: a regra numérica ("rule") ou o estágio de inferência
    # ("inference", D-139). None para frase não verificada ou bloqueada.
    verified_by: str | None = None


@dataclass(frozen=True)
class VerificationResult:
    verdict: Verdict
    evidence: EvidenceObject | None
    consulted_unit_ids: list[str]
    rationale: str
    # Qual unidade sustentou o veredito. Consultar várias e citar uma são coisas
    # diferentes, e sem registrar a citada a trilha não permite distinguir.
    cited_unit_id: str | None = None
    # Havia algo para conferir? Uma frase sem valor algum não é "não verificada":
    # ela é não verificável, e misturar as duas engana quem lê a decisão.
    checkable: bool = True


@dataclass(frozen=True)
class DerivationInput:
    context_id: str
    span_text: str
    span_start: int
    span_end: int
    context_sha256: str


@dataclass(frozen=True)
class Derivation:
    formula: str
    value: str
    inputs: list[DerivationInput]
