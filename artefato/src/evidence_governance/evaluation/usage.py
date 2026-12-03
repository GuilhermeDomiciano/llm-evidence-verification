"""How many model calls a v2 matrix makes, and what a pilot says they weigh.

Before any Claude run the author sees the number of calls and the weight on
the plan (spec, anti-goal "gasto de uso sem estimativa aprovada"). The count
comes from the same retrieval the measurement uses: a question with nothing
retrieved never reaches the model in L1 or L2. The weight comes from a few
real calls, extrapolated by their mean.
"""

from evidence_governance.corpus import Corpus
from evidence_governance.retrieval import LexicalRetriever

INPUT_FIELDS = (
    "input_tokens",
    "cache_read_input_tokens",
    "cache_creation_input_tokens",
    "prompt_eval_count",
)
OUTPUT_FIELDS = ("output_tokens", "eval_count")


def count_calls(
    corpus: Corpus, questions: list[dict[str, object]], top_k: int, repetitions: int
) -> dict[str, object]:
    """Calls per arm for every question and repetition."""
    retriever = LexicalRetriever(corpus.units)
    without = [
        str(question["id"])
        for question in questions
        if not retriever.retrieve(str(question["question"]), top_k)
    ]
    answerable = len(questions) - len(without)
    counts: dict[str, object] = {
        "L0": len(questions) * repetitions,
        "L1": answerable * repetitions,
        "L2": answerable * repetitions,
    }
    counts["total"] = sum(int(value) for value in counts.values())
    counts["without_evidence"] = without
    return counts


def pilot(
    generator: object,
    corpus: Corpus,
    questions: list[dict[str, object]],
    top_k: int,
    size: int,
) -> list[dict[str, object]]:
    """Real L2-shaped calls on `size` questions spread over the list, with their cost.

    L2 sends the largest message (instruction plus the top-k evidence), the
    same one as L1; using it for every arm overestimates L0, never
    underestimates.
    """
    retriever = LexicalRetriever(corpus.units)
    calls: list[dict[str, object]] = []
    chosen = [
        questions[index * len(questions) // size] for index in range(min(size, len(questions)))
    ]
    for question in chosen:
        text = str(question["question"])
        retrieved = retriever.retrieve(text, top_k)
        if not retrieved:
            continue
        answer = generator.generate(text, retrieved)  # type: ignore[attr-defined]
        calls.append(
            {
                "question_id": str(question["id"]),
                "answer": answer,
                "call": dict(getattr(generator, "last_call", {}) or {}),
            }
        )
    return calls


def _tokens(call: dict[str, object], fields: tuple[str, ...]) -> float:
    return float(sum(int(call.get(field) or 0) for field in fields))


def extrapolate(calls: list[dict[str, object]], total_calls: int) -> dict[str, object]:
    """Mean per pilot call, times the calls of the matrix."""
    if not calls:
        raise ValueError("estimativa sem chamada de piloto")
    records = [dict(item["call"]) for item in calls]  # type: ignore[arg-type]
    per_call = {
        "input_tokens": sum(_tokens(call, INPUT_FIELDS) for call in records) / len(records),
        "output_tokens": sum(_tokens(call, OUTPUT_FIELDS) for call in records) / len(records),
        "cost_usd_equivalent": sum(float(call.get("cost_usd_equivalent") or 0) for call in records)
        / len(records),
    }
    return {
        "pilot_size": len(records),
        "calls": total_calls,
        "per_call": per_call,
        "total": {key: value * total_calls for key, value in per_call.items()},
    }
