from collections.abc import Callable
from dataclasses import dataclass

from evidence_governance.derivation import DerivedFact, SourceRow
from evidence_governance.domain import Claim, Verdict

SafetyRule = Callable[[Claim, Verdict], tuple[Verdict, str | None]]


@dataclass(frozen=True)
class DomainPack:
    """Everything the architecture needs to know about one data domain.

    The governance core (claims, verification, policy, audit trail) is the same
    for every domain. What changes from one public dataset to another lives
    here: which column is measured and what may be derived from it, which
    safety rules the data's own limits demand, which question parameters
    identify a row rather than measure it, where the evidence for each kind of
    question is, and the question inventory itself.
    """

    name: str
    measure: str
    derive: Callable[[list[SourceRow]], list[DerivedFact]]
    safety_rules: tuple[SafetyRule, ...]
    identifier_parameters: tuple[str, ...]
    identifier_columns: frozenset[str]
    needed_unit: Callable[[dict[str, object]], str | None]
    questions: Callable[[], list[dict[str, object]]]
    # D-160: como a frase nomeia cada coluna medida, e quais colunas identificam a
    # linha por texto. Vazios, a ligação à célula fica desligada no domínio.
    measure_labels: tuple[tuple[str, frozenset[str]], ...] = ()
    text_identifier_columns: frozenset[str] = frozenset()
