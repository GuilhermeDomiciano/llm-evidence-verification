import json

from evidence_governance.corpus import Corpus
from evidence_governance.domains import DEFAULT_DOMAIN, DomainPack, get_pack
from evidence_governance.evaluation.gold import DECLARED_FIELD_BY_QUESTION
from evidence_governance.retrieval import LexicalRetriever

MANIFEST_CONTEXT = "ctx-manifest-json"


def declared_values(corpus: Corpus) -> dict[str, str]:
    """What the corpus declares about itself, read from its manifest."""
    context = corpus.contexts.get(MANIFEST_CONTEXT)
    if context is None:
        return {}
    manifest = json.loads(context.content)
    return {key: value for key, value in manifest.items() if isinstance(value, str)}


def needed_unit(
    question: dict[str, object],
    declared: dict[str, str] | None = None,
    pack: DomainPack | None = None,
) -> str | None:
    """The span the question requires, whether tabular or declared by the corpus.

    A question about what the corpus cannot support is answered by the policy the
    manifest declares, so it has a real target and its recall is measurable. Every
    other target depends on the domain, so the domain pack names it.
    """
    question_id = str(question.get("id", ""))
    field = DECLARED_FIELD_BY_QUESTION.get(question_id)
    if field is not None and declared:
        return declared.get(field)
    return (pack or get_pack(DEFAULT_DOMAIN)).needed_unit(question)


def score_retrieval(
    corpus: Corpus, questions: list[dict[str, object]], top_k: int = 5
) -> dict[str, object]:
    """Recall of the unit each question needs, per question type.

    A question whose unit does not exist in the corpus at all is counted in the
    total and listed apart, because no retriever could find it.
    """
    retriever = LexicalRetriever(corpus.units)
    declared = declared_values(corpus)
    pack = get_pack(corpus.domain)
    available = {unit.projected_text for unit in corpus.units} | {
        unit.span_text for unit in corpus.units
    }
    recall: dict[str, dict[str, int]] = {}
    without_unit: list[str] = []
    for question in questions:
        target = needed_unit(question, declared, pack)
        if target is None:
            continue
        kind = str(question["query_kind"])
        entry = recall.setdefault(kind, {"hits": 0, "total": 0})
        entry["total"] += 1
        if not any(text.startswith(target) for text in available):
            without_unit.append(str(question["id"]))
            continue
        retrieved = retriever.retrieve(str(question["question"]), top_k=top_k)
        if any(
            item.unit.projected_text.startswith(target) or item.unit.span_text == target
            for item in retrieved
        ):
            entry["hits"] += 1
    return {
        "top_k": top_k,
        "quota": {group.value: slots for group, slots in retriever.quota(top_k).items()},
        "recall": recall,
        "total": {
            "hits": sum(entry["hits"] for entry in recall.values()),
            "total": sum(entry["total"] for entry in recall.values()),
        },
        "questions_without_unit": sorted(without_unit),
        "note": (
            "Perguntas respondidas por política citam o texto que o manifest do corpus "
            "declara, com offsets literais, e por isso têm recall medível."
        ),
    }
