"""Govern recorded answers again, without asking any model anything.

A defect in the governance layer (D-137: the claim splitter cut the cents off
"R$ 38.913.145,56.") is fixed in code, but the answers it mangled were paid
for and are worth keeping. Asking the model again would measure a different
sample. Instead the recorded answers are fed back, in the order the
measurement asked for them, through the fixed pipeline into a new run with
new trails. The original trails are WORM and stay as they are; each new
`answer_generated` event names the trail its answer came from and that
trail's fingerprint, so the chain from paid call to new decision is auditable.
"""

import json
from collections import deque
from pathlib import Path

from evidence_governance.audit import audit_fingerprint
from evidence_governance.corpus import Corpus
from evidence_governance.evaluation.baselines import CONDITIONS, run_all_arms
from evidence_governance.evaluation.replay import _events, _payload

UNCONDITIONED = "L0"


class RegovernError(ValueError):
    """Raised when the recorded answers cannot stand in for the original calls."""


def _recorded_call(record: dict[str, object], base: Path) -> dict[str, object]:
    path = Path(str(record["audit_path"]))
    path = path if path.is_absolute() else base / path
    fingerprint = audit_fingerprint(path)
    if fingerprint != record["audit_hash"]:
        raise RegovernError(f"trilha alterada desde a medição: {path}")
    generated = _payload(_events(path), "answer_generated") or {}
    call = generated.get("call")
    return (dict(call) if isinstance(call, dict) else {}) | {
        "recorded_from": str(record["audit_path"]),
        "recorded_hash": fingerprint,
    }


class RecordedGenerator:
    """Answers each call with the next recorded answer for that question.

    The measurement asks question by question, repetition by repetition,
    L0 then L1 then L2. The recorded answers are queued in that order; an
    unconditioned call must meet an L0 answer and a conditioned call an L1
    or L2 one, so a change in the order fails loudly instead of pairing an
    answer with the wrong arm.
    """

    def __init__(self, queues: dict[str, deque[dict[str, object]]], base: Path) -> None:
        self.queues = queues
        self.base = base
        self.last_call: dict[str, object] = {}

    @classmethod
    def from_records(
        cls, records_path: Path, questions: list[dict[str, object]], base: Path | None = None
    ) -> RecordedGenerator:
        records = [
            json.loads(line)
            for line in records_path.read_text(encoding="utf-8").splitlines()
            if line
        ]
        text_by_id = {str(question["id"]): str(question["question"]) for question in questions}
        ordered = sorted(
            records,
            key=lambda record: (int(record["repetition"]), CONDITIONS.index(record["condition"])),
        )
        queues: dict[str, deque[dict[str, object]]] = {}
        for record in ordered:
            text = text_by_id[str(record["question_id"])]
            queues.setdefault(text, deque()).append(record)
        return cls(queues, base or Path.cwd())

    def _next(self, question: str, unconditioned: bool) -> str:
        queue = self.queues.get(question)
        if not queue:
            raise RegovernError(f"sem resposta gravada para: {question}")
        record = queue[0]
        if (record["condition"] == UNCONDITIONED) != unconditioned:
            raise RegovernError(
                f"ordem diferente da medição: esperava {record['condition']} em {question}"
            )
        queue.popleft()
        self.last_call = _recorded_call(record, self.base)
        return str(record["raw_answer"])

    def generate(self, question: str, evidences: list[object]) -> str:
        return self._next(question, unconditioned=False)

    def generate_unconditioned(self, question: str) -> str:
        return self._next(question, unconditioned=True)

    def left_over(self) -> int:
        return sum(len(queue) for queue in self.queues.values())


def regovern_run(
    corpus: Corpus,
    gold: list[dict[str, object]],
    questions: list[dict[str, object]],
    source_records: Path,
    audit_root: Path,
    repetitions: int,
    top_k: int,
    records_path: Path,
    base: Path | None = None,
    inference: object | None = None,
) -> list[dict[str, object]]:
    """Run every arm again over the recorded answers, into fresh trails."""
    if audit_root.exists() and any(audit_root.iterdir()):
        raise RegovernError(f"a nova rodada precisa de trilhas novas: {audit_root} não está vazio")
    generator = RecordedGenerator.from_records(source_records, questions, base)
    records_path.parent.mkdir(parents=True, exist_ok=True)
    records = run_all_arms(
        corpus,
        gold,
        questions,
        generator,
        audit_root,
        repetitions=repetitions,
        top_k=top_k,
        records_path=records_path,
        inference=inference,
    )
    if generator.left_over():
        raise RegovernError(f"{generator.left_over()} respostas gravadas não foram usadas")
    return records
