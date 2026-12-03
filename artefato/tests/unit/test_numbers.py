from decimal import Decimal

from evidence_governance.numbers import canonical_number, format_number, parse_number


def test_brazilian_thousands_separator_is_removed() -> None:
    assert canonical_number("4.130") == "4130"


def test_brazilian_decimal_comma_becomes_a_dot() -> None:
    assert canonical_number("87,2") == "87.2"


def test_padded_integer_loses_its_leading_zeros() -> None:
    assert canonical_number("01") == "1"
    assert canonical_number("007") == "7"


def test_a_bare_zero_survives() -> None:
    assert canonical_number("0") == "0"
    assert canonical_number("000") == "0"


def test_a_trailing_dot_is_dropped() -> None:
    assert canonical_number("2008.") == "2008"


def test_trailing_zero_cents_are_the_same_quantity() -> None:
    assert canonical_number("381527482,80") == canonical_number("381527482,8") == "381527482.8"


def test_round_cents_reduce_to_the_integer() -> None:
    assert canonical_number("100,00") == canonical_number("100") == "100"


def test_brazilian_thousands_with_cents() -> None:
    assert canonical_number("381.527.482,87") == "381527482.87"


def test_parse_and_format_round_trip() -> None:
    assert format_number(parse_number("381.527.482,80")) == "381527482,80"
    assert format_number(parse_number("4130")) == "4130"
    assert format_number(parse_number("-12,5")) == "-12,50"


def test_negative_cents_follow_the_same_rule() -> None:
    assert canonical_number("-12345,60") == canonical_number("-12345,6") == "-12345.6"


# D-148 (A4): separadores fora do padrão brasileiro, lidos só quando não há ambiguidade.


def test_comma_thousands_and_dot_decimal_is_read_as_one_amount() -> None:
    assert canonical_number("38,913,145.56") == "38913145.56"
    assert parse_number("38,913,145.56") == Decimal("38913145.56")


def test_mixed_separators_with_cents_are_read_as_one_amount() -> None:
    # Qwen 7B no SICONFI: "R$ 38,897.835,55" é 38.897.835,55 do corpus.
    assert canonical_number("38,897.835,55") == "38897835.55"
    assert canonical_number("47,656,299,68") == "47656299.68"
    assert parse_number("6,516.080,70") == Decimal("6516080.70")


def test_brazilian_notation_reads_as_before() -> None:
    assert canonical_number("38.913.145,56") == "38913145.56"
    assert canonical_number("1.234,5") == "1234.5"
    assert parse_number("381.527.482,87") == Decimal("381527482.87")
