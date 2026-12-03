import re
from dataclasses import dataclass
from decimal import Decimal
from itertools import combinations

from evidence_governance.domain import Derivation, DerivationInput
from evidence_governance.numbers import format_number, parse_number


@dataclass(frozen=True)
class SourceRow:
    values: dict[str, str]
    context_id: str
    span_text: str
    span_start: int
    span_end: int
    context_sha256: str


@dataclass(frozen=True)
class DerivedFact:
    projected_text: str
    derivation: Derivation


def as_input(row: SourceRow) -> DerivationInput:
    return DerivationInput(
        context_id=row.context_id,
        span_text=row.span_text,
        span_start=row.span_start,
        span_end=row.span_end,
        context_sha256=row.context_sha256,
    )


def _total(rows: list[SourceRow], measure: str) -> Decimal:
    return sum((parse_number(row.values[measure]) for row in rows), Decimal(0))


def _grouped(
    rows: list[SourceRow], keys: tuple[str, ...]
) -> dict[tuple[str, ...], list[SourceRow]]:
    groups: dict[tuple[str, ...], list[SourceRow]] = {}
    for row in rows:
        groups.setdefault(tuple(row.values[key] for key in keys), []).append(row)
    return groups


def sum_facts(
    rows: list[SourceRow], keys: tuple[str, ...], labels: tuple[str, ...], measure: str
) -> list[DerivedFact]:
    """One summed fact per combination of `keys` present in the rows."""
    facts = []
    for values, group in _grouped(rows, keys).items():
        conditions = " and ".join(
            f"{key} == {value}" for key, value in zip(keys, values, strict=True)
        )
        projected = " ".join(
            f"{label}={value}" for label, value in zip(labels, values, strict=True)
        )
        total = format_number(_total(group, measure))
        facts.append(
            DerivedFact(
                projected_text=f"{projected} {measure}={total}",
                derivation=Derivation(
                    formula=f"sum({measure} where {conditions})",
                    value=total,
                    inputs=[as_input(row) for row in group],
                ),
            )
        )
    return facts


def difference_facts(
    rows: list[SourceRow], measure: str, key: str = "ano", group: tuple[str, ...] = ()
) -> list[DerivedFact]:
    """The difference of `measure` between every unordered pair of `key` values.

    With `group`, only rows sharing the same `group` values are paired, and
    those values lead the projected text, so a difference never mixes two
    functions or two categories.
    """
    groups: dict[tuple[str, ...], list[SourceRow]] = {}
    for row in rows:
        groups.setdefault(tuple(row.values[name] for name in group), []).append(row)
    facts = []
    for group_values, members in groups.items():
        prefix = "".join(
            f"{name}={value} " for name, value in zip(group, group_values, strict=True)
        )
        by_key = {row.values[key]: row for row in members}
        for left, right in combinations(sorted(by_key), 2):
            value = format_number(
                parse_number(by_key[right].values[measure])
                - parse_number(by_key[left].values[measure])
            )
            facts.append(
                DerivedFact(
                    projected_text=(
                        f"{prefix}{key}_inicial={left} {key}_final={right} "
                        f"diferenca_{measure}={value}"
                    ),
                    derivation=Derivation(
                        formula=f"{measure}({right}) - {measure}({left})",
                        value=value,
                        inputs=[as_input(by_key[left]), as_input(by_key[right])],
                    ),
                )
            )
    return facts


def derive_facts(rows: list[SourceRow]) -> list[DerivedFact]:
    """The hospital-admissions derivations, kept here for existing callers.

    The rules themselves live in the `internacoes` domain pack.
    """
    from evidence_governance.domains.internacoes import PACK

    return PACK.derive(rows)


class DerivationIntegrityError(ValueError):
    """Raised when a recorded derivation no longer matches its sources."""


SUM_FORMULA = re.compile(r"sum\((\w+) where ")
DIFFERENCE_FORMULA = re.compile(r"(\w+)\(")


def _measure_of(formula: str) -> tuple[str, bool]:
    """The measured column named by a formula, and whether the formula is a sum."""
    summed = SUM_FORMULA.match(formula)
    if summed:
        return summed.group(1), True
    difference = DIFFERENCE_FORMULA.match(formula)
    if difference is None:
        raise DerivationIntegrityError(f"fórmula sem medida reconhecível: {formula}")
    return difference.group(1), False


def _header(content: str) -> list[str]:
    return next((line.strip().split(";") for line in content.split("\n") if line.strip()), [])


def check_derivations(units: list[object], contexts: dict[str, object]) -> int:
    """Re-execute every recorded derivation against the sources.

    This is the WORM commitment applied to what was computed: an auditor cuts
    each input by its offsets, checks its hash, reapplies the formula and must
    obtain the recorded value.
    """
    checked = 0
    for unit in units:
        derivation = getattr(unit, "derivation", None)
        if derivation is None:
            continue
        measure, is_sum = _measure_of(derivation.formula)
        values = []
        for entry in derivation.inputs:
            context = contexts[entry.context_id]
            span = context.content[entry.span_start : entry.span_end]
            if span != entry.span_text:
                raise DerivationIntegrityError(f"span deslocado em {derivation.formula}")
            if entry.context_sha256 != context.sha256:
                raise DerivationIntegrityError(f"hash divergente em {derivation.formula}")
            header = _header(context.content)
            if measure not in header:
                raise DerivationIntegrityError(f"coluna {measure} ausente em {entry.context_id}")
            values.append(parse_number(entry.span_text.split(";")[header.index(measure)]))
        if is_sum:
            expected = format_number(sum(values, Decimal(0)))
        else:
            left, right = values
            expected = format_number(right - left)
        if expected != derivation.value:
            raise DerivationIntegrityError(
                f"valor divergente em {derivation.formula}: {derivation.value} != {expected}"
            )
        checked += 1
    return checked
