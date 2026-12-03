import re
from decimal import Decimal

# D-148 (A4). Um valor em reais escrito fora da notação brasileira, mas sem
# ambiguidade: grupos de três algarismos depois do primeiro, separados por
# vírgula ou ponto, e um último separador seguido de exatamente dois algarismos,
# que só podem ser os centavos ("38,913,145.56", "38,897.835,55",
# "47,656,299,68"). Sem os centavos ("1,234,567") a vírgula pode separar milhar
# ou itens de lista, e a leitura brasileira de antes continua valendo.
GROUPED_AMOUNT = r"\d{1,3}(?:[.,]\d{3})+[.,]\d{2}"
_GROUPED_AMOUNT = re.compile(rf"(-?)({GROUPED_AMOUNT})")
# A leitura brasileira: ponto de milhar, vírgula decimal.
BRAZILIAN_NUMBER = r"\d[\d.]*(?:,\d+)?"
# A regra única de leitura de um número no texto. O valor agrupado vem antes e
# só vale quando não está colado a outro algarismo ou separador, dos dois lados.
NUMBER_TEXT = rf"(?<![\d.,]){GROUPED_AMOUNT}(?!\d)(?![.,]\d)|{BRAZILIAN_NUMBER}"


def _grouped_amount(raw: str) -> str | None:
    """Read "38,897.835,55" as "38897835.55"; None when it is not such an amount."""
    match = _GROUPED_AMOUNT.fullmatch(raw.strip())
    if match is None:
        return None
    sign, body = match.groups()
    return f"{sign}{re.sub(r'[.,]', '', body[:-3])}.{body[-2:]}"


def canonical_number(raw: str) -> str:
    """Normalise a numeric token so equal quantities compare equal.

    Brazilian notation uses "." for thousands and "," for decimals, and a
    written date such as 01/2008 pads the month. A padded integer and its bare
    form are the same quantity, so both reduce to the same token. So are an
    amount written with round cents and the same amount without them:
    "100,00" is 100 and "381527482,80" is 381527482,8.

    This is the single place the rule lives. Retrieval and verification both
    import it: two copies of a rule that must agree would diverge at the first
    change to either one.
    """
    grouped = _grouped_amount(raw)
    cleaned = grouped if grouped is not None else raw.replace(".", "").replace(",", ".")
    cleaned = cleaned.rstrip(".")
    if cleaned.startswith("-") and cleaned[1:2].isdigit():
        return "-" + canonical_number(raw.lstrip("-"))
    if cleaned.isdigit():
        return cleaned.lstrip("0") or "0"
    whole, dot, fraction = cleaned.partition(".")
    if dot and whole.isdigit() and fraction.isdigit():
        fraction = fraction.rstrip("0")
        whole = whole.lstrip("0") or "0"
        return f"{whole}.{fraction}" if fraction else whole
    return cleaned


def parse_number(raw: str) -> Decimal:
    """Read a Brazilian-notation number ("381.527.482,87", "-12,5") exactly.

    An unambiguous grouped amount with foreign separators is read too (D-148).
    """
    grouped = _grouped_amount(raw)
    if grouped is not None:
        return Decimal(grouped)
    text = raw.strip()
    sign = "-" if text.startswith("-") else ""
    return Decimal(sign + text.lstrip("-").replace(".", "").replace(",", "."))


def format_number(value: Decimal) -> str:
    """Write a number the way the corpus tables record it.

    Comma for decimals, no thousands separator, two places whenever the value
    is not whole, so a table of amounts never mixes "12,5" and "12,50".
    """
    if value == value.to_integral_value():
        return str(int(value))
    return f"{value:.2f}".replace(".", ",")
