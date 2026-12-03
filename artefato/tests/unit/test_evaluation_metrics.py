import pytest

from evidence_governance.evaluation.metrics import calculate_metrics, validate_run_record


def test_metrics_measure_l2_policy_effect() -> None:
    claims_l1 = [
        {
            "expected_verdict": "supported",
            "generated": True,
            "displayed": True,
            "marked_unverified": False,
            "blocked": False,
        },
        {
            "expected_verdict": "neutral",
            "generated": True,
            "displayed": True,
            "marked_unverified": False,
            "blocked": False,
        },
        {
            "expected_verdict": "contradicted",
            "generated": True,
            "displayed": True,
            "marked_unverified": False,
            "blocked": False,
        },
    ]
    claims_l2 = [
        claims_l1[0],
        {**claims_l1[1], "marked_unverified": True},
        {**claims_l1[2], "displayed": False, "blocked": True},
    ]
    base = {
        "question_id": "TOT-001",
        "raw_answer": "",
        "rendered_answer": "",
        "retrieved_evidence_ids": ["e"],
        "latency_ms": 1,
        "config": {},
        "audit_hash": "x",
    }
    metrics = calculate_metrics(
        [
            {**base, "run_id": "1", "condition": "L1", "claims": claims_l1},
            {**base, "run_id": "2", "condition": "L2", "claims": claims_l2},
        ]
    )

    assert metrics["L2"]["displayed_precision"] == 0.5
    assert metrics["L2"]["contradicted_block_rate"] == 1.0
    assert metrics["L2"]["neutral_mark_rate"] == 1.0
    assert metrics["L1"]["contradicted_leakage"] == 1.0
    assert metrics["L2"]["mean_generated_claims"] == 3.0
    assert metrics["L2"]["mean_displayed_claims"] == 2.0
    assert metrics["L2"]["mean_blocked_claims"] == 1.0


def test_run_record_requires_schema_and_unique_l1_l2_pairs() -> None:
    record = {
        "run_id": "1",
        "question_id": "TOT-001",
        "condition": "L1",
        "raw_answer": "resposta",
        "rendered_answer": "resposta",
        "retrieved_evidence_ids": ["e-1"],
        "claims": [
            {
                "expected_verdict": "supported",
                "generated": True,
                "displayed": True,
                "marked_unverified": False,
                "blocked": False,
            }
        ],
        "latency_ms": 1,
        "config": {"temperature": 0},
        "audit_hash": "hash",
    }
    validate_run_record(record)

    with pytest.raises(ValueError, match="missing required fields"):
        validate_run_record({**record, "audit_hash": None})
    with pytest.raises(ValueError, match="duplicate"):
        calculate_metrics([record, record])


def test_metrics_accept_the_three_arms() -> None:
    claim = {
        "expected_verdict": "supported",
        "generated": True,
        "displayed": True,
        "marked_unverified": False,
        "blocked": False,
    }
    base = {
        "question_id": "TOT-001",
        "raw_answer": "",
        "rendered_answer": "",
        "retrieved_evidence_ids": [],
        "latency_ms": 1,
        "config": {},
        "audit_hash": "x",
        "claims": [claim],
    }
    metrics = calculate_metrics(
        [
            {**base, "run_id": "1", "condition": "L0"},
            {**base, "run_id": "2", "condition": "L1", "retrieved_evidence_ids": ["e"]},
            {**base, "run_id": "3", "condition": "L2", "retrieved_evidence_ids": ["e"]},
        ]
    )

    assert set(metrics) == {"L0", "L1", "L2"}
    assert metrics["L0"]["evidence_recall"] == 0.0
    assert metrics["L2"]["displayed_precision"] == 1.0
