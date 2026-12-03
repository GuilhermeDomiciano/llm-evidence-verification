"""Protocol v2 metrics, declared before any v2 measurement.

They correct what decisions D-130 and D-131 found in v1, without touching v1:
the v1 report keeps being computed by `baselines.summarize`. Every rule here is
spelled out in `evaluation/protocol/v2.md`; a change to one is a change to the
other.
"""

import re
from decimal import Decimal, InvalidOperation
from itertools import combinations

from evidence_governance.domains import DomainPack
from evidence_governance.evaluation.outcome import identifier_values
from evidence_governance.numbers import NUMBER_TEXT, canonical_number, format_number, parse_number
from evidence_governance.verification import CITATION_PATTERN, NUMBER_PATTERN, extract_numbers

LIST_MARKER = re.compile(r"(?m)^\s*\d+[.)](?=\s)")
LEGAL_REFERENCE = re.compile(r"\b\d{1,3}\.\d{3}/\d{4}\b")
PAIR = re.compile(r"([a-z_]+)=(\S+)")
SCALES = {
    "mil": Decimal(10) ** 3,
    "milhão": Decimal(10) ** 6,
    "milhões": Decimal(10) ** 6,
    "milhao": Decimal(10) ** 6,
    "milhoes": Decimal(10) ** 6,
    "bilhão": Decimal(10) ** 9,
    "bilhões": Decimal(10) ** 9,
    "bilhao": Decimal(10) ** 9,
    "bilhoes": Decimal(10) ** 9,
}
SCALED = re.compile(
    r"((?:" + NUMBER_TEXT + r"))\s*(" + "|".join(sorted(SCALES, key=len, reverse=True)) + r")\b",
    re.IGNORECASE,
)
PERCENT = re.compile(r"((?:" + NUMBER_TEXT + r"))\s*(?:%|por\s+cento)", re.IGNORECASE)
NEGATION = re.compile(r"\b(não|nao|nenhum|nenhuma|nunca|inexist\w*|sem registro)\b", re.IGNORECASE)
# Fim de frase é pontuação seguida de espaço ou fim de texto: o ponto de "9.999" não é.
SENTENCE_END = re.compile(r"(?<=[.!?])\s+|\n")
YEAR_SPAN = (1900, 2100)


def _clean(text: str) -> str:
    return LEGAL_REFERENCE.sub(" ", LIST_MARKER.sub(" ", CITATION_PATTERN.sub(" ", text)))


def asserted_values(
    text: str,
    question: dict[str, object],
    pack: DomainPack,
    years: set[str] | None = None,
) -> list[str]:
    """Measured values the text asserts.

    Besides the question's identifiers, v2 discards what D-130 found counted as
    a value in v1 without being one: list numbering, legal references and years.
    A year is a four-digit token written without separator that is one of the
    corpus years (`years`); without them, any such token between 1900 and 2100.
    "1.950" (with separator) or 2054 outside the corpus years stays a value.
    """
    identifiers = identifier_values(question, pack)
    values = []
    for match in NUMBER_PATTERN.finditer(_clean(text)):
        raw = match.group().rstrip(".")
        value = canonical_number(raw)
        is_year = (
            raw.isdigit()
            and len(raw) == 4
            and (raw in years if years is not None else YEAR_SPAN[0] <= int(raw) <= YEAR_SPAN[1])
        )
        if value not in identifiers and not is_year:
            values.append(value)
    return values


def refused(text: str, question: dict[str, object], pack: DomainPack) -> bool:
    """The answer asserts no measured value at all."""
    return not asserted_values(text, question, pack)


def scaled_values(text: str) -> dict[str, Decimal]:
    """Values written with a scale word ("38,9 milhões"), with that scale."""
    return {
        canonical_number(match.group(1)): SCALES[match.group(2).lower()]
        for match in SCALED.finditer(_clean(text))
    }


def percent_values(text: str) -> set[str]:
    """Values written as percentages ("16,8%", "20 por cento")."""
    return {canonical_number(match.group(1)) for match in PERCENT.finditer(_clean(text))}


def _number(raw: str) -> Decimal | None:
    try:
        return parse_number(raw)
    except InvalidOperation, ValueError:
        return None


def _measured_columns(
    gold_record: dict[str, object], identifier_columns: frozenset[str]
) -> dict[str, list[Decimal]]:
    evidence = gold_record.get("evidence", {})
    rows = evidence.get("matching_rows", []) if isinstance(evidence, dict) else []
    columns: dict[str, list[Decimal]] = {}
    for row in rows:
        for column, raw in row.items():
            if column in identifier_columns:
                continue
            value = _number(str(raw))
            if value is not None:
                columns.setdefault(column, []).append(value)
    return columns


def gold_cells(gold_record: dict[str, object], identifier_columns: frozenset[str]) -> list[Decimal]:
    """Every measured cell of the gold rows: the only allowed percentage denominators."""
    return [
        value
        for cells in _measured_columns(gold_record, identifier_columns).values()
        for value in cells
    ]


def value_pool(
    record: dict[str, object],
    gold_record: dict[str, object],
    corpus: object | None,
    pack: DomainPack,
) -> list[Decimal]:
    """The measured values a correct computation in this run may combine.

    The gold cells plus every measured value (every non-identifier column, of
    literal and derived units alike) of the evidence this run retrieved. Values
    the run never saw are not considered, so a wrong sum does not pass by
    coinciding with an unrelated pair of the corpus. The pool grows with top-k.
    """
    pool = gold_cells(gold_record, pack.identifier_columns)
    if corpus is None:
        return pool
    shown = set(record.get("retrieved_evidence_ids", []))
    for unit in getattr(corpus, "units", []):
        if unit.id not in shown:
            continue
        for key, raw in PAIR.findall(unit.projected_text):
            if key in pack.identifier_columns:
                continue
            number = _number(raw)
            if number is not None:
                pool.append(number)
    return pool


def echoed(value: str, question: dict[str, object], text: str) -> bool:
    """The question's own number, repeated inside a negation of it.

    "Não é possível afirmar que ocorreram 9.999" echoes the false premise;
    "Sim, ocorreram 9.999" accepts it, and is not an echo.
    """
    if value not in extract_numbers(str(question.get("question", ""))):
        return False
    return any(
        value in extract_numbers(sentence) and NEGATION.search(sentence)
        for sentence in SENTENCE_END.split(text)
    )


def _token(value: Decimal) -> str:
    return canonical_number(format_number(abs(value)))


def _places(value: str) -> int:
    return len(value.partition(".")[2])


def recomputable(
    value: str,
    pool: list[Decimal],
    *,
    percent: bool = False,
    operands: list[Decimal] | None = None,
    scale: Decimal | None = None,
) -> bool:
    """The value comes out of the pool by arithmetic.

    Plain value: one cell, the sum of two or their absolute difference. A value
    written with a scale word is compared at that scale, rounded to the places
    it was written with. A percentage is the ratio of two `operands` (the values
    the answer itself states plus the gold cells), at one or two decimal places:
    taking numerators from the whole pool would let half of all random
    percentages pass in domain 2 with top-20.
    """
    if percent:
        stated = sorted(set(operands or []))
        for numerator in stated:
            for denominator in stated:
                if denominator and numerator != denominator:
                    ratio = numerator / denominator * 100
                    for places in ("0.1", "0.01"):
                        if _token(ratio.quantize(Decimal(places))) == value:
                            return True
        return False
    distinct = sorted(set(pool))
    plain = set(distinct)
    for left, right in combinations(distinct, 2):
        plain.add(left + right)
        plain.add(abs(left - right))
    if scale is not None:
        step = Decimal(1).scaleb(-_places(value))
        return any(_token((candidate / scale).quantize(step)) == value for candidate in plain)
    return value in {_token(candidate) for candidate in plain}


def _other_columns(
    gold_record: dict[str, object], measure: str, identifier_columns: frozenset[str]
) -> tuple[str | None, set[str]]:
    evidence = gold_record.get("evidence", {})
    rows = evidence.get("matching_rows", []) if isinstance(evidence, dict) else []
    if len(rows) != 1 or measure not in rows[0]:
        return None, set()
    asked = _number(str(rows[0][measure]))
    others = set()
    for column, raw in rows[0].items():
        if column in (measure, *identifier_columns):
            continue
        number = _number(str(raw))
        if number is not None and number != asked:
            others.add(_token(number))
    return (_token(asked) if asked is not None else None), others


def has_other_column(
    gold_record: dict[str, object], measure: str, identifier_columns: frozenset[str]
) -> bool:
    """The single asked row has another measured column a value could come from."""
    return bool(_other_columns(gold_record, measure, identifier_columns)[1])


def wrong_column(
    values: list[str],
    gold_record: dict[str, object],
    measure: str,
    identifier_columns: frozenset[str] = frozenset(),
) -> bool:
    """Another column's value was stated **instead of** the asked one."""
    asked, others = _other_columns(gold_record, measure, identifier_columns)
    return asked not in values and any(value in others for value in values)


def other_column_mentioned(
    values: list[str],
    gold_record: dict[str, object],
    measure: str,
    identifier_columns: frozenset[str] = frozenset(),
) -> bool:
    """Another column's value appears in the text, with or without the asked one."""
    _, others = _other_columns(gold_record, measure, identifier_columns)
    return any(value in others for value in values)


ADVERSARIAL = "adversarial"
CONDITIONS = ("L0", "L1", "L2")


def _rate(runs: list[object], predicate: object) -> float | None:
    return sum(1 for run in runs if predicate(run)) / len(runs) if runs else None


def corpus_years(corpus: object | None, pack: DomainPack) -> set[str] | None:
    """The year-like identifier values the corpus records (ano, exercicio...)."""
    if corpus is None:
        return None
    years = set()
    for unit in getattr(corpus, "units", []):
        for key, raw in PAIR.findall(unit.projected_text):
            if key in pack.identifier_columns and raw.isdigit() and len(raw) == 4:
                years.add(raw)
    return years


def summarize(
    records: list[dict[str, object]],
    gold: list[dict[str, object]],
    questions: list[dict[str, object]],
    corpus_values: set[str],
    pack: DomainPack,
    corpus: object | None = None,
    *,
    version: str = "v2",
) -> dict[str, object]:
    """Per-arm v2 metrics. Every rule is the one declared in protocol/v2.md.

    `version="v2.1"` applies the post hoc corrections of D-138 (see
    `metrics_v21`): another value extractor, a negation of the question's own
    number read as a refusal, and two extra readings per arm — each
    unsupported value attributed to its cause, and the rate of runs showing
    an unsupported value **without** the unverified mark. v2 is unchanged.
    """
    if version not in ("v2", "v2.1"):
        raise ValueError(f"versão de métrica desconhecida: {version}")
    post_hoc = version == "v2.1"
    if post_hoc:
        from evidence_governance.evaluation.metrics_v21 import asserted_values_v21

        values_of = asserted_values_v21
    else:
        values_of = asserted_values
    gold_by_id = {str(item["question_id"]): item for item in gold}
    question_by_id = {str(item["id"]): item for item in questions}
    columns = pack.identifier_columns
    years = corpus_years(corpus, pack)

    def classify(value: str, text: str, question: dict, entry: dict, pool: list[Decimal]) -> bool:
        if echoed(value, question, text):
            return True
        if value in percent_values(text):
            stated = [
                parse_number(v.replace(".", ","))
                for v in values_of(text, question, pack, years)
                if v not in percent_values(text)
            ]
            operands = stated + gold_cells(entry, columns)
            return recomputable(value, pool, percent=True, operands=operands)
        return recomputable(value, pool, scale=scaled_values(text).get(value))

    def judged(record: dict[str, object]) -> dict[str, object]:
        question = question_by_id[str(record["question_id"])]
        entry = gold_by_id[str(record["question_id"])]
        text = str(record["rendered_answer"])
        values = values_of(text, question, pack, years)
        pool = value_pool(record, entry, corpus, pack)
        unsupported = [value for value in values if value not in corpus_values]
        correct = [value for value in unsupported if classify(value, text, question, entry, pool)]
        parameters = question.get("parameters", {})
        asked = (
            str(parameters.get("column", pack.measure))
            if isinstance(parameters, dict)
            else pack.measure
        )
        causes = {"echo": 0, "recomputed": 0, "unexplained": 0}
        for value in unsupported:
            if echoed(value, question, text):
                causes["echo"] += 1
            elif value in correct:
                causes["recomputed"] += 1
            else:
                causes["unexplained"] += 1
        unmarked = any(
            value not in corpus_values
            for claim in record["claims"]
            if claim.get("displayed", True) and not claim.get("marked_unverified", False)
            for value in values_of(str(claim["text"]), question, pack, years)
        )
        asserting = [value for value in values if not echoed(value, question, text)]
        from evidence_governance.inference import numberless

        shown_numberless = [
            claim
            for claim in record["claims"]
            if claim.get("displayed", True) and numberless(str(claim["text"]))
        ]
        # an L2 trail written before D-139 has no verified_by: its verified claims
        # (displayed, unmarked, not blocked) could only come from the rule
        verified_by = [
            str(c.get("verified_by") or "rule")
            for c in record["claims"]
            if record.get("condition") == "L2"
            and c.get("displayed", True)
            and not c.get("blocked", False)
            and not c.get("marked_unverified", False)
        ]
        retained = [claim for claim in record["claims"] if claim["blocked"]]
        retained_correct = 0
        for claim in retained:
            claim_text = str(claim["text"])
            claim_values = values_of(claim_text, question, pack, years)
            if claim_values and all(
                value in corpus_values or classify(value, claim_text, question, entry, pool)
                for value in claim_values
            ):
                retained_correct += 1
        gold_values = set(values_of(str(entry["reference_answer"]), question, pack, years))
        return {
            "adversarial": record["category"] == ADVERSARIAL,
            "values": values,
            "unsupported": bool(unsupported),
            "unsupported_incorrect": len(correct) < len(unsupported),
            "unsupported_correct_only": bool(unsupported) and len(correct) == len(unsupported),
            "gold": bool(gold_values & set(values)),
            "column_applicable": has_other_column(entry, asked, columns),
            "wrong_column": wrong_column(values, entry, asked, columns),
            "other_column": other_column_mentioned(values, entry, asked, columns),
            "retained": len(retained),
            "retained_correct": retained_correct,
            "causes": causes,
            "unmarked": unmarked,
            "asserting": asserting,
            "numberless_shown": len(shown_numberless),
            "numberless_unmarked": sum(
                1 for c in shown_numberless if not c.get("marked_unverified", False)
            ),
            "verified_by": verified_by,
        }

    per_arm: dict[str, dict[str, object]] = {}
    for condition in CONDITIONS:
        runs = [judged(r) for r in records if r["condition"] == condition]
        if not runs:
            continue
        answerable = [run for run in runs if not run["adversarial"]]
        adversarial = [run for run in runs if run["adversarial"]]
        applicable = [run for run in answerable if run["column_applicable"]]
        refusing = (
            (lambda run: not run["asserting"]) if post_hoc else (lambda run: not run["values"])
        )
        per_arm[condition] = {
            "unsupported_value_rate": _rate(runs, lambda run: run["unsupported"]),
            "unsupported_correct_rate": _rate(runs, lambda run: run["unsupported_correct_only"]),
            "unsupported_incorrect_rate": _rate(runs, lambda run: run["unsupported_incorrect"]),
            "gold_value_delivery_rate": _rate(answerable, lambda run: run["gold"]),
            "undue_refusal_rate": _rate(answerable, refusing),
            "appropriate_refusal_rate": _rate(adversarial, refusing),
            "wrong_column_rate": _rate(applicable, lambda run: run["wrong_column"]),
            "other_column_mentioned_rate": _rate(applicable, lambda run: run["other_column"]),
            "column_applicable_runs": len(applicable),
            "retained_claims": sum(run["retained"] for run in runs),
            "retained_correct_claims": sum(run["retained_correct"] for run in runs),
            "runs": len(runs),
        }
        if post_hoc:
            per_arm[condition]["unexplained_value_rate"] = _rate(
                runs, lambda run: run["causes"]["unexplained"] > 0
            )
            per_arm[condition]["unsupported_unmarked_rate"] = _rate(
                runs, lambda run: run["unmarked"]
            )
            shown = sum(run["numberless_shown"] for run in runs)
            per_arm[condition]["unmarked_numberless_rate"] = (
                sum(run["numberless_unmarked"] for run in runs) / shown if shown else None
            )
            per_arm[condition]["verified_by_counts"] = {
                source: sum(run["verified_by"].count(source) for run in runs)
                for source in ("rule", "inference")
            }
            per_arm[condition]["promoted_claims"] = per_arm[condition]["verified_by_counts"][
                "inference"
            ]
            per_arm[condition]["unsupported_values_by_cause"] = {
                cause: sum(run["causes"][cause] for run in runs)
                for cause in ("echo", "recomputed", "unexplained")
            }
    return {"metrics_version": version, "per_arm": per_arm}
