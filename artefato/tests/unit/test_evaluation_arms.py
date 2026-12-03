from pathlib import Path

from evidence_governance.audit import verify_audit
from evidence_governance.corpus import Corpus
from evidence_governance.evaluation.arms import run_l0, run_l1, run_l2


class StubGenerator:
    """Answers with a fixed text; records whether evidence was offered."""

    def __init__(self, answer: str) -> None:
        self.answer = answer
        self.evidence_counts: list[int] = []

    def generate(self, question: str, evidences: list[object]) -> str:
        self.evidence_counts.append(len(evidences))
        return self.answer

    def generate_unconditioned(self, question: str) -> str:
        self.evidence_counts.append(0)
        return self.answer


def test_l0_runs_without_retrieval_and_keeps_its_own_trail(tmp_path: Path) -> None:
    generator = StubGenerator("Em 2008 houve 9999 internações.")

    result = run_l0("Quantas internações em 2008?", generator, tmp_path / "l0.jsonl", "sintetico")

    assert result.condition == "L0"
    assert result.retrieved_evidence_ids == []
    assert result.displayed_text == "Em 2008 houve 9999 internações."
    verify_audit(result.audit_path)


def test_l1_displays_everything_it_generated(tmp_path: Path, evaluation_corpus: Corpus) -> None:
    generator = StubGenerator("Em 2008 houve 4130 internações. Isso é preocupante.")

    result = run_l1(
        "Quantas internações em 2008?", evaluation_corpus, generator, tmp_path / "l1.jsonl"
    )

    assert result.condition == "L1"
    assert result.displayed_text == result.raw_answer
    assert len(result.claims) == 2
    assert all(claim["displayed"] for claim in result.claims)
    assert not any(claim["blocked"] for claim in result.claims)
    verify_audit(result.audit_path)


def test_l2_governs_and_may_withhold(tmp_path: Path, evaluation_corpus: Corpus) -> None:
    generator = StubGenerator("Em 2008 houve 9999 internações.")

    result = run_l2(
        "Quantas internações em 2008?", evaluation_corpus, generator, tmp_path / "l2.jsonl"
    )

    assert result.condition == "L2"
    assert result.displayed_text != result.raw_answer
    verify_audit(result.audit_path)


def test_the_two_retrieving_arms_see_the_same_evidence(
    tmp_path: Path, evaluation_corpus: Corpus
) -> None:
    generator = StubGenerator("Em 2008 houve 4130 internações.")

    first = run_l1(
        "Quantas internações em 2008?", evaluation_corpus, generator, tmp_path / "a.jsonl"
    )
    second = run_l2(
        "Quantas internações em 2008?", evaluation_corpus, generator, tmp_path / "b.jsonl"
    )

    assert first.retrieved_evidence_ids == second.retrieved_evidence_ids
