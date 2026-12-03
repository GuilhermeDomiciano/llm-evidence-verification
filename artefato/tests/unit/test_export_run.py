import json
from pathlib import Path

import pytest

from evidence_governance.audit import JsonlHashChainAudit
from evidence_governance.corpus import load_corpus
from evidence_governance.export_run import RunExportError, export_run
from evidence_governance.generators import DeterministicGenerator
from evidence_governance.pipeline import GovernancePipeline
from evidence_governance.retrieval import LexicalRetriever
from evidence_governance.verification import ControlledVerifier, derivable_values

MANIFEST = Path(__file__).parents[2] / "evaluation" / "corpus" / "v1" / "manifest.json"


def real_trail(tmp_path: Path, question: str = "Quantas internações no ano 2008 e mes 1?") -> Path:
    corpus = load_corpus(MANIFEST)
    audit_path = tmp_path / "audit.jsonl"
    GovernancePipeline(
        retriever=LexicalRetriever(corpus.units),
        generator=DeterministicGenerator(),
        verifier=ControlledVerifier(corpus.contexts, derivable_values(corpus.units)),
        audit=JsonlHashChainAudit(audit_path),
    ).run(question, corpus, top_k=5)
    return audit_path


def test_export_carries_every_field_the_interface_consumes(tmp_path) -> None:
    exported = export_run(real_trail(tmp_path), run_id="004")

    assert exported["run_id"] == "004"
    assert exported["source"] == "recorded"
    assert exported["question"]
    assert exported["effective_query"]
    assert exported["quota"] == {"tabular": 3, "prose": 2}
    assert exported["generator"] == "DeterministicGenerator"
    assert exported["raw_answer"]
    assert exported["governed_answer"] is not None
    assert set(exported["counts"]) == {"verified", "unverified", "blocked"}
    assert exported["corpus"]["corpus_id"] == "internacoes-palmas-to-v1"
    assert len(exported["corpus"]["sources"]) == 5
    assert all(item["sha256"] for item in exported["corpus"]["sources"])
    assert exported["corpus"]["derived_count"] == 518


def test_export_describes_each_retrieved_unit_by_its_kind(tmp_path) -> None:
    exported = export_run(real_trail(tmp_path), run_id="004")

    assert exported["evidences"]
    for evidence in exported["evidences"]:
        assert evidence["unit_id"] and evidence["source_name"] and evidence["span_text"]
        assert evidence["group"] in {"tabular", "prose"}
        if evidence["kind"] == "literal":
            assert isinstance(evidence["span_start"], int)
            assert "formula" not in evidence
        else:
            assert evidence["formula"]
            assert "span_start" not in evidence


def test_export_keeps_claim_reasoning_and_derivation_inputs(tmp_path) -> None:
    exported = export_run(real_trail(tmp_path), run_id="004")

    assert exported["claims"]
    for claim in exported["claims"]:
        assert claim["claim_id"] and claim["text"]
        assert claim["verdict"] in {"supported", "neutral", "contradicted"}
        assert claim["decision"] in {"verified", "unverified", "blocked"}
        assert claim["rationale"]
    derived = [claim for claim in exported["claims"] if "derivation" in claim]
    assert derived, "esta execução precisa de pelo menos um claim sustentado por derivação"
    provenance = derived[0]["derivation"]
    assert provenance["formula"] and provenance["value"] and provenance["inputs"]
    for entry in provenance["inputs"]:
        assert entry["span_text"] and entry["context_sha256"]
        assert entry["span_end"] - entry["span_start"] == len(entry["span_text"])


def test_export_reports_the_trail_integrity_it_measured(tmp_path) -> None:
    audit_path = real_trail(tmp_path)

    exported = export_run(audit_path, run_id="004")

    assert exported["audit"]["event_count"] == 16
    assert exported["audit"]["chain_verified"] is True
    assert len(exported["audit"]["events"]) == 16
    assert exported["audit"]["events"][0]["event_type"] == "corpus_loaded"
    assert all(event["event_hash"] for event in exported["audit"]["events"])


def test_export_reports_a_tampered_trail_instead_of_hiding_it(tmp_path) -> None:
    audit_path = real_trail(tmp_path)
    lines = audit_path.read_text(encoding="utf-8").splitlines()
    event = json.loads(lines[9])
    event["payload"]["text"] = "ADULTERADO"
    lines[9] = json.dumps(event, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
    audit_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    exported = export_run(audit_path, run_id="004")

    assert exported["audit"]["chain_verified"] is False


def test_export_refuses_a_trail_that_is_not_a_run(tmp_path) -> None:
    empty = tmp_path / "vazio.jsonl"
    empty.write_text("", encoding="utf-8")

    with pytest.raises(RunExportError):
        export_run(empty, run_id="004")


def test_metrics_export_carries_both_tables_and_their_provenance() -> None:
    from evidence_governance.export_run import export_metrics

    root = Path(__file__).parents[2] / "evaluation"
    metrics = export_metrics(root / "retrieval/v1/report.json", root / "selection/v1/report.json")

    assert metrics["retrieval"]["total"]["total"] == 59
    assert metrics["retrieval"]["questions_without_unit"] == ["AGE-009"]
    assert "controlled-rules-v1" in metrics["selection"]
    assert metrics["selection"]["hhem-2.1-open"]["pairs_sha256"] == "desconhecido"


def test_export_refuses_a_trail_holding_more_than_one_run(tmp_path) -> None:
    first = real_trail(tmp_path / "a")
    second = real_trail(tmp_path / "b")
    merged = tmp_path / "duas.jsonl"
    merged.write_text(
        first.read_text(encoding="utf-8") + second.read_text(encoding="utf-8"), encoding="utf-8"
    )

    with pytest.raises(RunExportError) as raised:
        export_run(merged, run_id="004")

    assert "mais de uma execução" in str(raised.value)
