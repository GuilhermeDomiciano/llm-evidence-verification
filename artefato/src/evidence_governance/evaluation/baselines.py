import json
import os
from collections.abc import Iterator
from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path

from evidence_governance.audit import audit_fingerprint
from evidence_governance.corpus import Corpus
from evidence_governance.domains import DomainPack, get_pack
from evidence_governance.evaluation.arms import ArmRun, run_l0, run_l1, run_l2
from evidence_governance.evaluation.metrics import CONDITIONS, calculate_metrics
from evidence_governance.evaluation.outcome import judge
from evidence_governance.evaluation.replay import is_complete, replay_trail, trail_model
from evidence_governance.verification import extract_numbers

ADVERSARIAL = "adversarial"


class MeasurementInProgress(RuntimeError):
    """Raised when another measurement is already writing the same records."""


def _alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except OSError, ProcessLookupError:
        return False
    return True


@contextmanager
def _exclusive(records_path: Path) -> Iterator[None]:
    """One measurement at a time writes one records file.

    Two runs appending to the same file wrote the last question twice, which is
    the records-level form of the shared-trail defect: a file that describes two
    measurements describes neither. A lock left behind by a run that was killed
    is taken over, because an interrupted measurement must never make the next
    one impossible.
    """
    lock = records_path.with_name(records_path.name + ".lock")
    lock.parent.mkdir(parents=True, exist_ok=True)
    if lock.is_file():
        holder = lock.read_text(encoding="utf-8").strip()
        if holder.isdigit() and _alive(int(holder)):
            raise MeasurementInProgress(
                f"outra medição está em curso (pid {holder}); aguarde ou encerre-a"
            )
        lock.unlink(missing_ok=True)
    descriptor = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    try:
        os.write(descriptor, str(os.getpid()).encode("utf-8"))
        os.close(descriptor)
        yield
    finally:
        lock.unlink(missing_ok=True)


AGGREGATE_ONLY_FIELDS = frozenset({"audit_path", "outcome", "repetition", "category"})


def corpus_values(corpus: Corpus) -> set[str]:
    """Every number a registered source records, plus what the derivations produce."""
    literal = {
        number
        for context in corpus.contexts.values()
        for number in extract_numbers(context.content)
    }
    derived = {
        number
        for unit in corpus.units
        if getattr(unit, "derivation", None) is not None
        for number in extract_numbers(unit.derivation.value)
    }
    return literal | derived


def _record(
    run: ArmRun,
    question: dict[str, object],
    entry: dict[str, object],
    repetition: int,
    values: set[str],
    pack: DomainPack,
) -> dict[str, object]:
    outcome = judge(run.displayed_text, entry, question, values, pack)
    claims = [{**claim, "expected_verdict": str(entry["expected_verdict"])} for claim in run.claims]
    # Só a trilha que registrou a chamada diz o modelo; o v1 não muda.
    model = trail_model(run.audit_path)
    return ({"model": model} if model else {}) | {
        "run_id": f"{entry['question_id']}-{run.condition}-{repetition}",
        "question_id": str(entry["question_id"]),
        "category": str(entry["category"]),
        "condition": run.condition,
        "repetition": repetition,
        "raw_answer": run.raw_answer,
        "rendered_answer": run.displayed_text,
        "retrieved_evidence_ids": run.retrieved_evidence_ids,
        "claims": claims,
        "latency_ms": run.latency_ms,
        "latency_measured": run.latency_ms is not None,
        "config": {"top_k": len(run.retrieved_evidence_ids)},
        "audit_hash": audit_fingerprint(run.audit_path),
        "audit_path": str(run.audit_path),
        "outcome": {
            "delivered_gold_value": outcome.delivered_gold_value,
            "delivered_absent_value": outcome.delivered_absent_value,
            "asserted_values": outcome.asserted_values,
            "absent_values": outcome.absent_values,
        },
    }


def _generate(
    condition: str,
    text: str,
    corpus: Corpus,
    generator: object,
    path: Path,
    top_k: int,
    inference: object | None = None,
) -> ArmRun:
    if condition == "L0":
        return run_l0(text, generator, path, corpus.corpus_id)
    if condition == "L1":
        return run_l1(text, corpus, generator, path, top_k=top_k)
    return run_l2(text, corpus, generator, path, top_k=top_k, inference=inference)


def run_all_arms(
    corpus: Corpus,
    gold: list[dict[str, object]],
    questions: list[dict[str, object]],
    generator: object,
    audit_root: Path,
    repetitions: int,
    top_k: int = 5,
    records_path: Path | None = None,
    inference: object | None = None,
) -> list[dict[str, object]]:
    """Every question, every arm, every repetition — each with its own trail.

    Resumable by construction. A combination whose trail already reached an
    answer is replayed from that trail instead of generated again, and every
    record is written as soon as it exists. An interrupted measurement then
    costs the run it was in the middle of, never the ones already finished.
    """
    if records_path is None:
        return _measure(
            corpus, gold, questions, generator, audit_root, repetitions, top_k, None, inference
        )
    with _exclusive(records_path):
        records_path.write_text("", encoding="utf-8")
        return _measure(
            corpus,
            gold,
            questions,
            generator,
            audit_root,
            repetitions,
            top_k,
            records_path,
            inference,
        )


def _measure(
    corpus: Corpus,
    gold: list[dict[str, object]],
    questions: list[dict[str, object]],
    generator: object,
    audit_root: Path,
    repetitions: int,
    top_k: int,
    records_path: Path | None,
    inference: object | None = None,
) -> list[dict[str, object]]:
    values = corpus_values(corpus)
    pack = get_pack(corpus.domain)
    by_id = {str(question["id"]): question for question in questions}
    records = []
    for entry in gold:
        question = by_id[str(entry["question_id"])]
        text = str(question["question"])
        for repetition in range(1, repetitions + 1):
            for condition in CONDITIONS:
                path = audit_root / f"{entry['question_id']}-{condition}-{repetition}.jsonl"
                if is_complete(path):
                    run = replay_trail(path, condition, corpus.corpus_id)
                else:
                    # Uma trilha interrompida descreve meia decisão. Apagá-la é
                    # o que impede que a execução nova se misture à antiga.
                    path.unlink(missing_ok=True)
                    run = _generate(condition, text, corpus, generator, path, top_k, inference)
                record = _record(run, question, entry, repetition, values, pack)
                records.append(record)
                if records_path is not None:
                    with records_path.open("a", encoding="utf-8") as stream:
                        stream.write(json.dumps(record, ensure_ascii=False) + "\n")
    return records


def _rate(chosen: list[dict[str, object]], predicate: object) -> float:
    return sum(bool(predicate(record)) for record in chosen) / len(chosen) if chosen else 0.0


def summarize(records: list[dict[str, object]], gold: list[dict[str, object]]) -> dict[str, object]:
    """Aggregate per arm, keeping the cost of governance beside its benefit."""
    for_metrics = [
        {key: value for key, value in record.items() if key not in AGGREGATE_ONLY_FIELDS}
        for record in records
        if record["repetition"] == 1
    ]
    per_arm: dict[str, dict[str, float]] = {}
    for condition in CONDITIONS:
        chosen = [record for record in records if record["condition"] == condition]
        if not chosen:
            continue
        answerable = [record for record in chosen if record["category"] != ADVERSARIAL]
        adversarial = [record for record in chosen if record["category"] == ADVERSARIAL]
        per_arm[condition] = {
            "undetected_fabrication_rate": _rate(
                chosen, lambda record: record["outcome"]["delivered_absent_value"]
            ),
            "gold_value_delivery_rate": _rate(
                answerable, lambda record: record["outcome"]["delivered_gold_value"]
            ),
            "undue_refusal_rate": _rate(
                answerable, lambda record: not record["outcome"]["asserted_values"]
            ),
            "appropriate_refusal_rate": _rate(
                adversarial, lambda record: not record["outcome"]["asserted_values"]
            ),
            "runs": len(chosen),
        }
    return {
        "per_arm": per_arm,
        "policy_metrics": calculate_metrics(for_metrics),
        "repetitions": max(int(record["repetition"]) for record in records),
        "questions": len({record["question_id"] for record in records}),
        "gold_sha256": sha256(
            "\n".join(
                json.dumps(item, ensure_ascii=False, sort_keys=True) for item in gold
            ).encode()
        ).hexdigest(),
    }
