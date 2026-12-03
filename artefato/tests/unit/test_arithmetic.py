"""D-148 (A5): a conta escrita na própria frase é conferida por código."""

from decimal import Decimal

from evidence_governance.arithmetic import wrong_arithmetic


def test_a_wrong_sum_is_found_with_the_right_result() -> None:
    found = wrong_arithmetic("72 + 88 + 75 + 77 + 96 + 72 + 91 + 78 + 78 + 68 + 70 = 843")
    assert found is not None
    assert found.stated == Decimal(843)
    assert found.computed == Decimal(865)


def test_a_correct_sum_is_not_wrong() -> None:
    assert wrong_arithmetic("72 + 88 + 75 + 77 + 96 + 72 + 91 + 78 + 78 + 68 + 70 = 865") is None


def test_a_difference_in_reais_is_checked() -> None:
    right = "R$ 35.175.179,65 - R$ 17.477.722,35 = R$ 17.697.457,30"
    wrong = "35.175.179,65 − 17.477.722,35 = 35.175.179,65"
    assert wrong_arithmetic(right) is None
    found = wrong_arithmetic(wrong)
    assert found is not None
    assert found.computed == Decimal("17697457.30")


def test_one_cent_of_rounding_is_tolerated() -> None:
    assert wrong_arithmetic("1,004 + 2,004 = 3,01") is None
    assert wrong_arithmetic("1,00 + 2,00 = 3,02") is not None


def test_foreign_separators_are_read_before_checking() -> None:
    assert wrong_arithmetic("38,897.835,55 + 1.000,00 = 38.898.835,55") is None


def test_text_without_an_equation_is_not_checked() -> None:
    assert wrong_arithmetic("Foram 72 internações em janeiro e 88 em fevereiro.") is None
    assert wrong_arithmetic("A soma de janeiro a novembro é 865.") is None
    assert wrong_arithmetic("internacoes=75") is None


def test_an_age_range_is_not_a_subtraction() -> None:
    assert wrong_arithmetic("Na faixa 30-34 = 120 internações.") is None
    assert wrong_arithmetic("faixa_etaria=15-19 internacoes=75") is None


def test_a_single_number_before_the_equal_sign_is_not_a_sum() -> None:
    assert wrong_arithmetic("total = 843") is None
    assert wrong_arithmetic("2024 = 843") is None


def test_a_parenthesised_difference_is_checked() -> None:
    assert wrong_arithmetic("(35.175.179,65 - 17.477.722,35) = 17.697.457,30") is None
    assert wrong_arithmetic("(35.175.179,65 - 17.477.722,35) = 35.175.179,65") is not None


def test_a_product_or_a_quotient_is_not_read_as_a_sum() -> None:
    assert wrong_arithmetic("1 + 2 × 3 = 7") is None
    assert wrong_arithmetic("100/2 + 3 = 53") is None
