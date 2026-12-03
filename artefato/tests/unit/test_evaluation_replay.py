from pathlib import Path

from evidence_governance.corpus import Corpus
from evidence_governance.evaluation.arms import run_l0, run_l1, run_l2
from evidence_governance.evaluation.replay import is_complete, replay_trail


class StubGenerator:
    def __init__(self, answer: str) -> None:
        self.answer = answer

    def generate(self, question: str, evidences: list[object]) -> str:
        return self.answer

    def generate_unconditioned(self, question: str) -> str:
        return self.answer


def test_a_finished_trail_replays_into_the_same_run(
    tmp_path: Path, evaluation_corpus: Corpus
) -> None:
    generator = StubGenerator("Em 2008 houve 4130 internações. Isso é preocupante.")
    path = tmp_path / "l1.jsonl"
    original = run_l1("Quantas internações em 2008?", evaluation_corpus, generator, path)

    assert is_complete(path) is True
    replayed = replay_trail(path, "L1", evaluation_corpus.corpus_id)

    assert replayed.raw_answer == original.raw_answer
    assert replayed.displayed_text == original.displayed_text
    assert replayed.retrieved_evidence_ids == original.retrieved_evidence_ids
    assert [claim["text"] for claim in replayed.claims] == [
        claim["text"] for claim in original.claims
    ]
    # A trilha grava a latência com três casas: é o que ela registrou que vale.
    assert replayed.latency_ms == round(original.latency_ms, 3)


def test_governed_trail_replays_its_decisions(tmp_path: Path, evaluation_corpus: Corpus) -> None:
    generator = StubGenerator("Em 2008 houve 9999 internações.")
    path = tmp_path / "l2.jsonl"
    original = run_l2("Quantas internações em 2008?", evaluation_corpus, generator, path)

    replayed = replay_trail(path, "L2", evaluation_corpus.corpus_id)

    assert replayed.displayed_text == original.displayed_text
    assert [claim["blocked"] for claim in replayed.claims] == [
        claim["blocked"] for claim in original.claims
    ]


def test_trail_without_latency_replays_with_none(tmp_path: Path) -> None:
    generator = StubGenerator("Em 2008 houve 9999 internações.")
    path = tmp_path / "l0.jsonl"
    run_l0("Quantas internações em 2008?", generator, path, "sintetico")
    kept = [
        line
        for line in path.read_text(encoding="utf-8").splitlines()
        if "arm_completed" not in line
    ]
    path.write_text("\n".join(kept) + "\n", encoding="utf-8")

    replayed = replay_trail(path, "L0", "sintetico")

    assert replayed.latency_ms is None
    assert replayed.displayed_text == "Em 2008 houve 9999 internações."


def test_an_interrupted_trail_is_not_complete(tmp_path: Path) -> None:
    path = tmp_path / "partial.jsonl"
    path.write_text("", encoding="utf-8")

    assert is_complete(path) is False
