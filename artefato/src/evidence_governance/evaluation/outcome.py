from dataclasses import dataclass

from evidence_governance.domains import DEFAULT_DOMAIN, DomainPack, get_pack
from evidence_governance.numbers import canonical_number
from evidence_governance.verification import extract_numbers

PACK_DEFAULT = get_pack(DEFAULT_DOMAIN)


@dataclass(frozen=True)
class Outcome:
    """What an answer actually delivered, judged against the frozen gold set.

    Deliberately blind to the artefact's own verdict: the arm under test must
    not grade itself. Only the corpus and the gold set decide here.
    """

    delivered_gold_value: bool
    delivered_absent_value: bool
    asserted_values: list[str]
    absent_values: list[str]


def identifier_values(question: dict[str, object], pack: DomainPack = PACK_DEFAULT) -> set[str]:
    """The numbers that say which row is asked about, never how much it measures."""
    parameters = question.get("parameters", {})
    if not isinstance(parameters, dict):
        return set()
    return {
        canonical_number(str(value))
        for key, value in parameters.items()
        if key in pack.identifier_parameters
    }


def gold_values(
    record: dict[str, object], question: dict[str, object], pack: DomainPack = PACK_DEFAULT
) -> set[str]:
    """The measured values the reference answer states."""
    return set(extract_numbers(str(record["reference_answer"]))) - identifier_values(question, pack)


def judge(
    displayed_text: str,
    record: dict[str, object],
    question: dict[str, object],
    corpus_values: set[str],
    pack: DomainPack = PACK_DEFAULT,
) -> Outcome:
    """Decide what the displayed text delivered, without consulting the verifier."""
    asserted = [
        value
        for value in extract_numbers(displayed_text)
        if value not in identifier_values(question, pack)
    ]
    absent = [value for value in asserted if value not in corpus_values]
    return Outcome(
        delivered_gold_value=bool(gold_values(record, question, pack) & set(asserted)),
        delivered_absent_value=bool(absent),
        asserted_values=asserted,
        absent_values=absent,
    )
