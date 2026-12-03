from pathlib import Path
from typing import Protocol

from evidence_governance.domain import Claim, VerificationResult
from evidence_governance.retrieval import RetrievedEvidence


class Retriever(Protocol):
    def retrieve(self, question: str, top_k: int = 5) -> list[RetrievedEvidence]: ...


class Generator(Protocol):
    def generate(self, question: str, evidences: list[RetrievedEvidence]) -> str: ...


class EvidenceVerifier(Protocol):
    def verify(self, claim: Claim, evidences: list[RetrievedEvidence]) -> VerificationResult: ...


class AuditLog(Protocol):
    def append(self, event_type: str, payload: dict[str, object]) -> None: ...

    def verify(self, path: Path) -> None: ...
