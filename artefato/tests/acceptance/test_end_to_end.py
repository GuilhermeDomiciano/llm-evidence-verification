import json
from pathlib import Path

import pytest

from evidence_governance.audit import JsonlHashChainAudit, verify_audit
from evidence_governance.corpus import load_corpus
from evidence_governance.domain import Decision
from evidence_governance.generators import DeterministicGenerator
from evidence_governance.integrity import ContextIntegrityError
from evidence_governance.pipeline import GovernancePipeline
from evidence_governance.retrieval import LexicalRetriever
from evidence_governance.verification import ControlledVerifier, derivable_values

MANIFEST = Path(__file__).parents[2] / "evaluation" / "corpus" / "v1" / "manifest.json"


def build_pipeline(corpus, audit_path: Path) -> GovernancePipeline:
    return GovernancePipeline(
        retriever=LexicalRetriever(corpus.units),
        generator=DeterministicGenerator(),
        verifier=ControlledVerifier(corpus.contexts, derivable_values(corpus.units)),
        audit=JsonlHashChainAudit(audit_path),
    )


def test_full_flow_governs_a_real_question_and_audits_every_stage(tmp_path) -> None:
    corpus = load_corpus(MANIFEST)
    audit_path = tmp_path / "audit.jsonl"

    result = build_pipeline(corpus, audit_path).run(
        "Quantas internações no ano 2008?", corpus, top_k=3
    )

    assert result.retrieved
    assert result.raw_answer
    assert result.governed_claims
    assert any(item.decision is Decision.VERIFIED for item in result.governed_claims)
    assert "4130" in result.rendered_answer

    verify_audit(audit_path)
    events = [
        json.loads(line)["event_type"]
        for line in audit_path.read_text(encoding="utf-8").splitlines()
    ]
    assert events[0] == "corpus_loaded"
    assert "source_integrity_verified" in events
    assert events.index("question_received") < events.index("evidence_retrieved")
    assert events.index("evidence_retrieved") < events.index("answer_generated")
    assert events.index("answer_generated") < events.index("claims_extracted")
    assert events.index("claims_extracted") < events.index("claim_decided")
    assert events[-1] == "response_rendered"


def test_audit_records_evidence_offsets_and_source_hash(tmp_path) -> None:
    corpus = load_corpus(MANIFEST)
    audit_path = tmp_path / "audit.jsonl"

    build_pipeline(corpus, audit_path).run("Quantas internações no ano 2008?", corpus, top_k=3)

    events = [json.loads(line) for line in audit_path.read_text(encoding="utf-8").splitlines()]
    retrieved = next(item for item in events if item["event_type"] == "evidence_retrieved")
    first = retrieved["payload"]["evidences"][0]
    context = corpus.contexts[first["context_id"]]
    assert context.content[first["span_start"] : first["span_end"]] == first["span_text"]


def test_flow_stops_before_retrieval_when_a_source_was_changed(tmp_path) -> None:
    corpus = load_corpus(MANIFEST)
    context = next(iter(corpus.contexts.values()))
    tampered = context.__class__(**{**context.__dict__, "content": context.content + "x"})
    broken = corpus.__class__(
        corpus_id=corpus.corpus_id,
        reporting_gap_rule=corpus.reporting_gap_rule,
        contexts={**corpus.contexts, context.id: tampered},
        units=corpus.units,
    )

    with pytest.raises(ContextIntegrityError):
        build_pipeline(broken, tmp_path / "audit.jsonl").run("pergunta", broken)


def test_unsupported_claim_stays_visible_as_unverified(tmp_path) -> None:
    corpus = load_corpus(MANIFEST)

    result = build_pipeline(corpus, tmp_path / "audit.jsonl").run(
        "Qual a metodologia de coleta do corpus?", corpus, top_k=3
    )

    decisions = {item.decision for item in result.governed_claims}
    assert Decision.BLOCKED not in decisions
    if Decision.UNVERIFIED in decisions:
        assert "[não verificado]" in result.rendered_answer


def test_audit_records_the_derivation_behind_a_derived_verdict(tmp_path) -> None:
    corpus = load_corpus(MANIFEST)
    audit_path = tmp_path / "audit.jsonl"

    build_pipeline(corpus, audit_path).run(
        "Quantas internações no ano 2008 e mes 1?", corpus, top_k=5
    )

    events = [json.loads(line) for line in audit_path.read_text(encoding="utf-8").splitlines()]
    loaded = next(item for item in events if item["event_type"] == "corpus_loaded")
    assert loaded["payload"]["derived_count"] == 518
    assert loaded["payload"]["literal_count"] == loaded["payload"]["unit_count"] - 518

    retrieved = next(item for item in events if item["event_type"] == "evidence_retrieved")
    kinds = {item["kind"] for item in retrieved["payload"]["evidences"]}
    assert kinds <= {"literal", "derived"}

    derived = [item for item in retrieved["payload"]["evidences"] if item["kind"] == "derived"]
    assert derived
    assert derived[0]["formula"]
    assert "span_start" not in derived[0]
    verify_audit(audit_path)


def test_derived_evidence_records_its_inputs_in_the_claim_decision(tmp_path) -> None:
    corpus = load_corpus(MANIFEST)
    audit_path = tmp_path / "audit.jsonl"

    build_pipeline(corpus, audit_path).run(
        "Quantas internações no ano 2008 e mes 1?", corpus, top_k=5
    )

    events = [json.loads(line) for line in audit_path.read_text(encoding="utf-8").splitlines()]
    decided = [item for item in events if item["event_type"] == "claim_decided"]
    derived = [item for item in decided if "derivation" in item["payload"]]
    assert derived
    provenance = derived[0]["payload"]["derivation"]
    assert provenance["formula"]
    assert provenance["inputs"]
    assert "span_start" not in derived[0]["payload"]
    for entry in provenance["inputs"]:
        content = corpus.contexts[entry["context_id"]].content
        assert content[entry["span_start"] : entry["span_end"]] == entry["span_text"]


def test_audit_records_the_effective_query_and_the_quota(tmp_path) -> None:
    corpus = load_corpus(MANIFEST)
    audit_path = tmp_path / "audit.jsonl"

    build_pipeline(corpus, audit_path).run(
        "Quantas internações obstétricas de residentes de Palmas ocorreram em 2008?",
        corpus,
        top_k=5,
    )

    events = [json.loads(line) for line in audit_path.read_text(encoding="utf-8").splitlines()]
    received = next(item for item in events if item["event_type"] == "question_received")

    assert received["payload"]["effective_query"] == [
        "internacoes",
        "obstetricas",
        "residentes",
        "palmas",
        "2008",
    ]
    assert received["payload"]["quota"] == {"tabular": 3, "prose": 2}

    retrieved = next(item for item in events if item["event_type"] == "evidence_retrieved")
    groups = {item["group"] for item in retrieved["payload"]["evidences"]}
    assert groups <= {"tabular", "prose"}
    verify_audit(audit_path)


def test_audit_records_which_unit_the_verdict_cited(tmp_path) -> None:
    corpus = load_corpus(MANIFEST)
    audit_path = tmp_path / "audit.jsonl"

    build_pipeline(corpus, audit_path).run(
        "Quantas internações no ano 2008 e mes 1?", corpus, top_k=5
    )

    events = [json.loads(line) for line in audit_path.read_text(encoding="utf-8").splitlines()]
    decided = [item["payload"] for item in events if item["event_type"] == "claim_decided"]
    supported = [item for item in decided if item["decision"] == "verified"]

    assert supported, "esta execução precisa de pelo menos um claim verificado"
    for payload in supported:
        assert payload["cited_unit_id"] in payload["consulted_unit_ids"]
    assert any(len(payload["consulted_unit_ids"]) > 1 for payload in supported), (
        "consultar várias e citar uma é justamente o caso que precisa ficar distinguível"
    )
