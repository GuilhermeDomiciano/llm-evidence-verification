from dataclasses import dataclass, replace
from pathlib import Path

from evidence_governance.corpus import Corpus
from evidence_governance.domain import Claim, Decision, EvidenceObject, GovernedClaim, Verdict
from evidence_governance.domains import SafetyRule, get_pack
from evidence_governance.generators import call_record
from evidence_governance.inference import InferenceVerifier
from evidence_governance.integrity import validate_context
from evidence_governance.interfaces import AuditLog, EvidenceVerifier, Generator, Retriever
from evidence_governance.policy import apply_policy, split_sentences
from evidence_governance.retrieval import RetrievedEvidence, normalize


@dataclass(frozen=True)
class PipelineResult:
    governed_claims: list[GovernedClaim]
    raw_answer: str
    retrieved: list[RetrievedEvidence]
    rendered_answer: str
    audit_path: Path


def apply_safety(
    claim: Claim, verdict: Verdict, rules: tuple[SafetyRule, ...]
) -> tuple[Verdict, str | None]:
    """Apply the domain's programmatic safety rules, in order.

    The first rule that changes the verdict gives the reason. Rules only
    downgrade a supported verdict, so the result is never more permissive than
    the verifier's.
    """
    for rule in rules:
        downgraded, reason = rule(claim, verdict)
        if downgraded is not verdict:
            return downgraded, reason
    return verdict, None


class GovernancePipeline:
    """Runs the governed flow and records every stage in the audit trail."""

    def __init__(
        self,
        retriever: Retriever,
        generator: Generator,
        verifier: EvidenceVerifier,
        audit: AuditLog,
        inference: InferenceVerifier | None = None,
    ) -> None:
        self.retriever = retriever
        self.generator = generator
        self.verifier = verifier
        self.audit = audit
        self.inference = inference
        self._contexts: dict[str, object] = {}

    def run(self, question: str, corpus: Corpus, top_k: int = 5) -> PipelineResult:
        self._check_sources(corpus)
        self._contexts = dict(corpus.contexts)
        retrieved = self._retrieve(question, top_k)
        answer = self.generator.generate(question, retrieved)
        self.audit.append(
            "answer_generated",
            {
                "generator": type(self.generator).__name__,
                "answer": answer,
                **call_record(self.generator),
            },
        )
        claims = split_sentences(answer, corpus.corpus_id)
        self.audit.append(
            "claims_extracted",
            {"claims": [{"claim_id": claim.id, "text": claim.text} for claim in claims]},
        )
        rules = get_pack(corpus.domain).safety_rules
        governed_claims = [self._decide(claim, retrieved, rules) for claim in claims]
        rendered = self._render(governed_claims)
        self.audit.append(
            "response_rendered",
            {
                "answer": rendered,
                "counts": {
                    decision.value: sum(1 for item in governed_claims if item.decision is decision)
                    for decision in Decision
                },
            },
        )
        return PipelineResult(
            governed_claims=governed_claims,
            raw_answer=answer,
            retrieved=retrieved,
            rendered_answer=rendered,
            audit_path=self.audit.path,  # type: ignore[attr-defined]
        )

    def _check_sources(self, corpus: Corpus) -> None:
        self.audit.append(
            "corpus_loaded",
            {
                "corpus_id": corpus.corpus_id,
                "sources": sorted(context.source_name for context in corpus.contexts.values()),
                "unit_count": len(corpus.units),
                "literal_count": len(corpus.units) - corpus.derived_count,
                "derived_count": corpus.derived_count,
            },
        )
        for context in corpus.contexts.values():
            validate_context(context)
            self.audit.append(
                "source_integrity_verified",
                {
                    "context_id": context.id,
                    "source_name": context.source_name,
                    "sha256": context.sha256,
                },
            )

    def _retrieve(self, question: str, top_k: int) -> list[RetrievedEvidence]:
        quota = getattr(self.retriever, "quota", None)
        received: dict[str, object] = {
            "question": question,
            "top_k": top_k,
            "effective_query": normalize(question),
        }
        if callable(quota):
            received["quota"] = {group.value: slots for group, slots in quota(top_k).items()}
        self.audit.append("question_received", received)
        retrieved = self.retriever.retrieve(question, top_k)
        self.audit.append(
            "evidence_retrieved",
            {"evidences": [self._evidence_payload(item) for item in retrieved]},
        )
        return retrieved

    @staticmethod
    def _evidence_payload(item: RetrievedEvidence) -> dict[str, object]:
        """Describe a retrieved unit without claiming offsets it does not have.

        A derived unit has no span of its own, so it reports its formula instead
        of offsets. Its verifiable offsets belong to the derivation inputs.
        """
        payload: dict[str, object] = {
            "unit_id": item.unit.id,
            "context_id": item.unit.context_id,
            "source_name": item.unit.source_name,
            "span_text": item.unit.span_text,
            "group": item.unit.group.value,
            "score": round(item.score, 6),
        }
        if item.unit.derivation is None:
            payload["kind"] = "literal"
            payload["span_start"] = item.unit.span_start
            payload["span_end"] = item.unit.span_end
        else:
            payload["kind"] = "derived"
            payload["formula"] = item.unit.derivation.formula
        return payload

    def _decide(
        self,
        claim: Claim,
        retrieved: list[RetrievedEvidence],
        rules: tuple[SafetyRule, ...],
    ) -> GovernedClaim:
        result = self.verifier.verify(claim, retrieved)
        verdict, safety_reason = apply_safety(claim, result.verdict, rules)
        evidence = result.evidence if verdict is result.verdict else None
        governed = apply_policy(claim, evidence, verdict)
        payload: dict[str, object] = {
            "claim_id": claim.id,
            "text": claim.text,
            "consulted_unit_ids": result.consulted_unit_ids,
            "verdict": verdict.value,
            "decision": governed.decision.value,
            "rationale": result.rationale,
            "cited_unit_id": result.cited_unit_id,
            "checkable": result.checkable,
        }
        if safety_reason is not None:
            payload["safety_downgrade"] = safety_reason
        if evidence is not None:
            payload["span_start"] = evidence.span_start
            payload["span_end"] = evidence.span_end
            payload["context_sha256"] = evidence.context_sha256
            cited = next(
                (
                    item.unit
                    for item in retrieved
                    if item.unit.span_text == evidence.span_text
                    and item.unit.context_id == evidence.context_id
                ),
                None,
            )
            if cited is not None and cited.derivation is not None:
                payload.pop("span_start", None)
                payload.pop("span_end", None)
                payload["derivation"] = {
                    "formula": cited.derivation.formula,
                    "value": cited.derivation.value,
                    "inputs": [
                        {
                            "context_id": entry.context_id,
                            "span_text": entry.span_text,
                            "span_start": entry.span_start,
                            "span_end": entry.span_end,
                            "context_sha256": entry.context_sha256,
                        }
                        for entry in cited.derivation.inputs
                    ],
                }
        # a programmatic safety downgrade is final: no NLI score overrides it
        if (
            governed.decision is Decision.UNVERIFIED
            and self.inference is not None
            and safety_reason is None
        ):
            governed = self._infer(claim, retrieved, governed, payload)
        if governed.decision is Decision.VERIFIED:
            governed = replace(governed, verified_by=governed.verified_by or "rule")
            payload["verified_by"] = governed.verified_by
        self.audit.append("claim_decided", payload)
        return governed

    def _infer(
        self,
        claim: Claim,
        retrieved: list[RetrievedEvidence],
        governed: GovernedClaim,
        payload: dict[str, object],
    ) -> GovernedClaim:
        """The D-139 stage: an unverified number-less sentence the evidence entails.

        Only a literal unit can carry the promotion, because the promoted sentence
        points to a span of a registered source, as a rule-verified one does.
        """
        judgment = self.inference.judge(claim, retrieved)  # type: ignore[union-attr]
        if judgment is None:
            return governed
        record = judgment.payload()
        unit = next((item.unit for item in retrieved if item.unit.id == judgment.unit_id), None)
        context = self._contexts.get(unit.context_id) if unit is not None else None
        promotable = (
            judgment.promoted
            and unit is not None
            and unit.derivation is None
            and context is not None
        )
        if judgment.promoted and not promotable:
            record["promoted"] = False
            record["refused"] = "a unidade de maior implicação não é trecho literal de fonte"
        payload["inference"] = record
        if not promotable:
            return governed
        evidence = EvidenceObject(
            claim_id=claim.id,
            context_id=unit.context_id,  # type: ignore[union-attr]
            context_sha256=context.sha256,  # type: ignore[union-attr]
            span_text=unit.span_text,  # type: ignore[union-attr]
            span_start=unit.span_start,  # type: ignore[union-attr]
            span_end=unit.span_end,  # type: ignore[union-attr]
            verdict=Verdict.SUPPORTED,
        )
        payload["verdict"] = Verdict.SUPPORTED.value
        payload["decision"] = Decision.VERIFIED.value
        payload["cited_unit_id"] = unit.id  # type: ignore[union-attr]
        payload["span_start"] = evidence.span_start
        payload["span_end"] = evidence.span_end
        payload["context_sha256"] = evidence.context_sha256
        return GovernedClaim(
            claim=claim,
            evidence=evidence,
            verdict=Verdict.SUPPORTED,
            decision=Decision.VERIFIED,
            verified_by="inference",
        )

    @staticmethod
    def _render(claims: list[GovernedClaim]) -> str:
        parts = []
        for item in claims:
            if item.decision is Decision.VERIFIED:
                parts.append(item.claim.text)
            elif item.decision is Decision.UNVERIFIED:
                parts.append(f"{item.claim.text} [não verificado]")
        return " ".join(parts)
