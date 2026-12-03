import json
from pathlib import Path

import pytest

from evidence_governance.cli import InferenceGateError, inference_gate
from evidence_governance.corpus import Corpus
from evidence_governance.domains import get_pack
from evidence_governance.evaluation.baselines import run_all_arms
from evidence_governance.evaluation.metrics_v2 import summarize
from evidence_governance.evaluation.regovern import regovern_run
from evidence_governance.inference import InferenceScores, InferenceVerifier

QUESTIONS = [
    {
        "id": "TOT-001",
        "category": "totals",
        "question": "Quantas internações em 2008?",
        "query_kind": "annual_total",
        "parameters": {"year": 2008},
    }
]
GOLD = [
    {
        "question_id": "TOT-001",
        "category": "totals",
        "reference_answer": "4130 internações.",
        "expected_verdict": "supported",
    }
]
ANSWER = "Em 2008 houve 4130 internações. Os dados seguem a competência de processamento."


class Model:
    def __init__(self) -> None:
        self.last_call: dict[str, object] = {}

    def generate(self, question: str, evidences: list[object]) -> str:
        self.last_call = {"backend": "x", "model": "m"}
        return ANSWER

    def generate_unconditioned(self, question: str) -> str:
        self.last_call = {"backend": "x", "model": "m"}
        return ANSWER


class EntailsAll:
    model_id = "fake"
    revision = "r"

    def __init__(self) -> None:
        self.hypotheses: list[str] = []

    def classify(self, premise: str, hypothesis: str) -> InferenceScores:
        self.hypotheses.append(hypothesis)
        return InferenceScores(0.99, 0.005, 0.005)


def approval(root: Path, domain: str, approved: bool) -> None:
    path = root / "inference" / "v1" / domain / "approval.json"
    path.parent.mkdir(parents=True)
    path.write_text(
        json.dumps(
            {"approved": approved, "tau": 0.9, "kappa": 0.1, "model_id": "f", "revision": "r"}
        ),
        "utf-8",
    )


def test_l2i_is_refused_without_an_approval(tmp_path: Path) -> None:
    with pytest.raises(InferenceGateError):
        inference_gate(tmp_path, "siconfi", "siconfi")
    approval(tmp_path, "siconfi", approved=False)
    with pytest.raises(InferenceGateError, match="reprovad"):
        inference_gate(tmp_path, "siconfi", "siconfi")


def test_l2i_is_refused_with_another_domains_approval(tmp_path: Path) -> None:
    approval(tmp_path, "siconfi", approved=True)
    with pytest.raises(InferenceGateError, match="domínio"):
        inference_gate(tmp_path, "siconfi", "internacoes-v2")
    assert inference_gate(tmp_path, "siconfi", "siconfi")["tau"] == 0.9


def test_l2i_changes_only_l2_and_only_numberless_unverified_sentences(
    tmp_path: Path, evaluation_corpus: Corpus
) -> None:
    source = tmp_path / "src" / "records.jsonl"
    source.parent.mkdir()
    run_all_arms(
        evaluation_corpus, GOLD, QUESTIONS, Model(), tmp_path / "a", 1, records_path=source
    )
    classifier = EntailsAll()
    records = regovern_run(
        evaluation_corpus,
        GOLD,
        QUESTIONS,
        source,
        tmp_path / "b",
        repetitions=1,
        top_k=5,
        records_path=tmp_path / "new" / "records.jsonl",
        inference=InferenceVerifier(classifier, 0.9, 0.1),
    )
    before = {r["condition"]: r for r in map(json.loads, source.read_text("utf-8").splitlines())}
    after = {r["condition"]: r for r in records}

    for arm in ("L0", "L1"):
        assert after[arm]["rendered_answer"] == before[arm]["rendered_answer"]
        assert after[arm]["claims"] == before[arm]["claims"]
    # uma chamada por premissa (sem [n], todas as unidades recuperadas): só essa frase é julgada
    assert set(classifier.hypotheses) == {"Os dados seguem a competência de processamento."}
    changed = [
        (old, new)
        for old, new in zip(before["L2"]["claims"], after["L2"]["claims"], strict=True)
        if old != new
    ]
    assert [new["text"] for _, new in changed] == [
        "Os dados seguem a competência de processamento."
    ]
    old, new = changed[0]
    assert old["marked_unverified"] and not new["marked_unverified"]
    assert new["verified_by"] == "inference"


def test_unmarked_numberless_rate_counts_displayed_numberless_sentences_without_mark() -> None:
    def record(marked: bool, by: str | None) -> dict:
        claims = [
            {
                "text": "Foram 473.",
                "blocked": False,
                "displayed": True,
                "marked_unverified": False,
                "verified_by": "rule",
            },
            {
                "text": "Os dados seguem a competência.",
                "blocked": False,
                "displayed": True,
                "marked_unverified": marked,
            }
            | ({"verified_by": by} if by else {}),
        ]
        return {
            "question_id": "Q1",
            "category": "totals",
            "condition": "L2",
            "repetition": 1,
            "rendered_answer": "Foram 473.",
            "claims": claims,
        }

    gold = [{"question_id": "Q1", "category": "totals", "reference_answer": "473.", "evidence": {}}]
    questions = [{"id": "Q1", "category": "totals", "question": "Quantas?", "parameters": {}}]
    arm = summarize(
        [record(True, None), record(False, "inference")],
        gold,
        questions,
        {"473"},
        get_pack("internacoes"),
        version="v2.1",
    )["per_arm"]["L2"]

    assert arm["unmarked_numberless_rate"] == 0.5
    assert arm["promoted_claims"] == 1
    assert arm["verified_by_counts"] == {"rule": 2, "inference": 1}


def test_a_record_from_before_phase_5_counts_its_verified_claims_as_rule() -> None:
    claims = [
        {"text": "Foram 473.", "blocked": False, "displayed": True, "marked_unverified": False},
        {"text": "Sem fonte.", "blocked": False, "displayed": True, "marked_unverified": True},
        {"text": "Foram 9.", "blocked": True, "displayed": False, "marked_unverified": False},
    ]
    record = {
        "question_id": "Q1",
        "category": "totals",
        "condition": "L2",
        "repetition": 1,
        "rendered_answer": "Foram 473.",
        "claims": claims,
    }
    gold = [{"question_id": "Q1", "category": "totals", "reference_answer": "473.", "evidence": {}}]
    questions = [{"id": "Q1", "category": "totals", "question": "Quantas?", "parameters": {}}]
    arm = summarize([record], gold, questions, {"473"}, get_pack("internacoes"), version="v2.1")

    assert arm["per_arm"]["L2"]["verified_by_counts"] == {"rule": 1, "inference": 0}
