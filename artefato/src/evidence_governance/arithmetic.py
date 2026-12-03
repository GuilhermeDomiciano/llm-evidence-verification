"""Conferência aritmética interna da frase (D-148, A5).

Uma frase que escreve a própria conta ("72 + 88 + ... + 70 = 843") afirma um
resultado que se confere sem fonte nenhuma: basta refazer a conta. O
verificador só contradiz o que liga a uma linha do corpus, e uma conta sem
identificador não se liga a linha alguma, então chegava ao leitor apenas
marcada. Esta regra fecha esse caso: resultado errado é contradição, venha a
frase ligada ao corpus ou não. Resultado certo não muda nada; a frase segue
para a verificação de sempre.

Os números são lidos com a regra única de `numbers` (a mesma do verificador e
da aferição). O sinal de menos só é operador entre espaços ("a - b") ou na
forma tipográfica ("a − b"): "30-34" é faixa etária, não subtração.
"""

import re
from dataclasses import dataclass
from decimal import Decimal

from evidence_governance.numbers import NUMBER_TEXT, parse_number

TOLERANCE = Decimal("0.01")  # um centavo de arredondamento
_OPERAND = r"(?:R\$\s*)?(?:" + NUMBER_TEXT + r")"
_OPERATOR = r"(?:\s*\+\s*|\s*−\s*|\s+[-–]\s+)"
EQUATION = re.compile(
    rf"(?<![\w.,/-])(?P<open>\(\s*)?(?P<lhs>{_OPERAND}(?:{_OPERATOR}{_OPERAND})+)"
    rf"(?(open)\s*\))\s*=\s*(?P<rhs>{_OPERAND})"
)
_TERM = re.compile(rf"(?P<op>{_OPERATOR})?(?P<number>{_OPERAND})")


@dataclass(frozen=True)
class WrongArithmetic:
    expression: str
    stated: Decimal
    computed: Decimal


def _value(operand: str) -> Decimal:
    return parse_number(operand.replace("R$", "").strip())


def _evaluate(lhs: str) -> Decimal:
    total = Decimal(0)
    for term in _TERM.finditer(lhs):
        value = _value(term.group("number"))
        operator = (term.group("op") or "+").strip()
        total += -value if operator in {"-", "−", "–"} else value
    return total


def wrong_arithmetic(text: str) -> WrongArithmetic | None:
    """The first sum or difference in the text whose written result is wrong."""
    for match in EQUATION.finditer(text):
        stated = _value(match.group("rhs"))
        computed = _evaluate(match.group("lhs"))
        if abs(computed - stated) > TOLERANCE:
            return WrongArithmetic(match.group().strip(), stated, computed)
    return None
