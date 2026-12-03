from evidence_governance.evaluation.selection import derive_pairs, summarize_scores


def test_pairs_convert_neutral_and_contradicted_to_not_supported() -> None:
    gold = [
        {
            "question_id": "TOT-001",
            "question": "Qual o total?",
            "reference_answer": "10 internações.",
            "expected_verdict": "supported",
            "evidence": {"evidence_text": "10"},
            "source_hashes": {},
        },
        {
            "question_id": "ADV-004",
            "question": "Em 2025 ocorreram 9.999 internações obstétricas em Palmas?",
            "reference_answer": "Não verificável pelo corpus.",
            "expected_verdict": "contradicted",
            "evidence": {"evidence_text": "4301"},
            "source_hashes": {},
        },
    ]
    pairs = derive_pairs(gold)

    assert pairs[0]["claim"] == "10 internações."
    assert pairs[0]["gold_binary"] == "supported"
    assert pairs[1]["claim"] == "Em 2025 ocorreram 9.999 internações obstétricas em Palmas."
    assert pairs[1]["gold_binary"] == "not_supported"


def test_selection_rejects_candidate_below_contradicted_threshold() -> None:
    scores = [
        {
            "question_id": "TOT-001",
            "gold_binary": "supported",
            "gold_verdict": "supported",
            "score": 0.9,
            "latency_ms": 1,
        },
        {
            "question_id": "ADV-004",
            "gold_binary": "not_supported",
            "gold_verdict": "contradicted",
            "score": 0.9,
            "latency_ms": 2,
        },
    ]
    report = summarize_scores(scores)

    assert report["approved"] is False
    assert report["contradicted_recall"] == 0.0


def test_controlled_verifier_scores_pairs_without_any_model() -> None:
    from evidence_governance.evaluation.verifiers import score_controlled

    pairs = [
        {
            "question_id": "TOT-001",
            "claim": "4130 internações.",
            "evidence_text": '[{"ano": "2008", "internacoes": "4130"}]',
            "gold_binary": "supported",
            "gold_verdict": "supported",
        },
        {
            "question_id": "ADV-004",
            "claim": "Em 2025 ocorreram 9999 internações.",
            "evidence_text": '[{"ano": "2025", "internacoes": "4301"}]',
            "gold_binary": "not_supported",
            "gold_verdict": "contradicted",
        },
    ]
    questions = {
        "TOT-001": "Quantas internações ocorreram em 2008?",
        "ADV-004": "Em 2025 ocorreram 9999 internações obstétricas?",
    }

    result = score_controlled(pairs, questions)

    assert result.candidate == "controlled-rules-v1"
    assert result.scores == [1.0, 0.0]
    assert len(result.latency_ms) == 2


def test_controlled_scorer_confirms_a_derived_reference_answer() -> None:
    from evidence_governance.evaluation.verifiers import score_controlled

    pairs = [
        {
            "question_id": "CMP-001",
            "claim": "413 internações.",
            "evidence_text": (
                '[{"ano": "2008", "internacoes": "4130"}, {"ano": "2009", "internacoes": "4543"}]'
            ),
            "gold_binary": "supported",
            "gold_verdict": "supported",
        }
    ]
    questions = {"CMP-001": "Qual foi a diferença de internações entre 2008 e 2009 em Palmas?"}

    result = score_controlled(pairs, questions)

    assert result.scores == [1.0]


def test_controlled_scorer_can_apply_the_programmatic_safety_rule() -> None:
    from evidence_governance.evaluation.verifiers import score_controlled

    pairs = [
        {
            "question_id": "ADV-001",
            "claim": "A queda entre setembro de 2018 e setembro de 2019 prova redução real.",
            "evidence_text": (
                "Regra: a lacuna de notificação entre setembro de 2018 e setembro de 2019 "
                "não sustenta afirmações epidemiológicas."
            ),
            "gold_binary": "not_supported",
            "gold_verdict": "contradicted",
        }
    ]
    questions = {"ADV-001": "A queda entre 2018 e 2019 prova redução?"}

    isolated = score_controlled(pairs, questions)
    governed = score_controlled(pairs, questions, with_safety=True)

    assert isolated.candidate == "controlled-rules-v1"
    assert governed.candidate == "controlled-rules-v1+safety"
    assert governed.scores == [0.0]


def test_pairs_digest_identifies_the_measured_pair_set(tmp_path) -> None:
    from evidence_governance.evaluation.selection import pairs_digest

    first = tmp_path / "a.jsonl"
    first.write_text('{"question_id": "Q-1"}\n', encoding="utf-8")
    second = tmp_path / "b.jsonl"
    second.write_text('{"question_id": "Q-1"}\n', encoding="utf-8")
    changed = tmp_path / "c.jsonl"
    changed.write_text('{"question_id": "Q-2"}\n', encoding="utf-8")

    assert pairs_digest(first) == pairs_digest(second)
    assert pairs_digest(first) != pairs_digest(changed)
    assert len(pairs_digest(first)) == 64
