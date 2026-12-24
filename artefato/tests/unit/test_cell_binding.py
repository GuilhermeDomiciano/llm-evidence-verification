"""D-160: o valor só sai verificado na célula que a frase nomeia."""

from pathlib import Path

import pytest

from evidence_governance.corpus import load_corpus
from evidence_governance.domain import Claim, Verdict
from evidence_governance.numbers import canonical_number
from evidence_governance.retrieval import RetrievedEvidence
from evidence_governance.verification import extract_numbers, governed_verifier

CORPUS = Path(__file__).parents[2] / "evaluation" / "corpus" / "siconfi-v1" / "manifest.json"


@pytest.fixture(scope="module")
def corpus():
    return load_corpus(CORPUS)


def _row(corpus, year, funcao):
    return next(
        u
        for u in corpus.units
        if u.derivation is None
        and u.projected_text.startswith(f"exercicio={year} funcao={funcao} ")
    )


def _verdict(corpus, text, *units):
    verifier = governed_verifier(corpus)
    evidence = [RetrievedEvidence(unit=u, score=1.0) for u in units]
    return verifier.verify(Claim("c", text, "ctx"), evidence).verdict


# 2017;Legislativa;34200000;36163457,30;34962391,87;34667412,87
def test_right_column_stays_verified(corpus):
    row = _row(corpus, 2017, "Legislativa")
    text = "Em 2017, a função Legislativa liquidou R$ 34.667.412,87."
    assert _verdict(corpus, text, row) is Verdict.SUPPORTED


def test_other_column_of_the_same_row_is_not_verified(corpus):
    row = _row(corpus, 2017, "Legislativa")
    text = "Em 2017, a função Legislativa liquidou R$ 34.962.391,87."  # é o empenhado
    assert _verdict(corpus, text, row) is Verdict.NEUTRAL


def test_dotacao_alone_accepts_either_dotacao(corpus):
    row = _row(corpus, 2017, "Legislativa")
    assert (
        _verdict(corpus, "A dotação da Legislativa em 2017 foi 34200000.", row) is Verdict.SUPPORTED
    )
    assert (
        _verdict(corpus, "A dotação da Legislativa em 2017 foi 36163457,30.", row)
        is Verdict.SUPPORTED
    )


def test_other_function_of_the_same_year_is_not_verified(corpus):
    legislativa = _row(corpus, 2017, "Legislativa")
    justica = _row(corpus, 2017, "Essencial à Justiça")
    swapped = (
        "Em 2017 a função Legislativa liquidou 9276331,62 e a Essencial à Justiça, 34667412,87."
    )
    right = "Em 2017 a função Legislativa liquidou 34667412,87 e a Essencial à Justiça, 9276331,62."
    assert _verdict(corpus, swapped, legislativa, justica) is Verdict.NEUTRAL
    assert _verdict(corpus, right, legislativa, justica) is Verdict.SUPPORTED


def test_sentence_naming_nothing_is_unchanged(corpus):
    row = _row(corpus, 2017, "Legislativa")
    assert _verdict(corpus, "Em 2017 o valor foi 34962391,87.", row) is Verdict.SUPPORTED


def test_transcribed_row_stays_verified(corpus):
    row = _row(corpus, 2017, "Legislativa")
    assert _verdict(corpus, row.projected_text, row) is Verdict.SUPPORTED


def test_cut_number_is_not_read_as_thousands():
    assert canonical_number("4.8") == "4.8"
    assert canonical_number("4.830") == "4830"
    assert canonical_number("1.2.3") == "1.2.3"
    assert canonical_number("38.913.145,56") == "38913145.56"


def test_citation_range_is_not_a_value():
    assert extract_numbers("como as da função Legislativa [8][14–19].") == []


def test_list_marker_does_not_anchor(corpus):
    row = _row(corpus, 2017, "Legislativa")
    assert _verdict(corpus, "2. O exercício em questão é 2017.", row) is not Verdict.SUPPORTED


def test_listed_row_with_commas_stays_verified(corpus):
    row = _row(corpus, 2017, "Legislativa")
    text = (
        "O registro de 2017 mostra dotação inicial de R$ 34.200.000, dotação atualizada de "
        "R$ 36.163.457,30 e empenhado de R$ 34.962.391,87."
    )
    assert _verdict(corpus, text, row) is Verdict.SUPPORTED


def test_difference_of_another_period_is_not_verified(corpus):
    """Rodada confirmatória, Qwen 7B, FIN-CMP-012: o valor de 2018 a 2025 dado para 2018 a 2021."""

    def unit(suffix):
        return next(u for u in corpus.units if u.id.endswith(suffix))

    asked, other = unit("#D0524"), unit("#D0528")
    wrong = "A diferença da despesa liquidada na função Gestão Ambiental entre 2018 e 2021 é de R$ 9.741.435,70."
    right = "A diferença da despesa liquidada na função Gestão Ambiental entre 2018 e 2021 é de R$ 778.383,22."
    assert _verdict(corpus, wrong, asked, other) is not Verdict.SUPPORTED
    assert _verdict(corpus, right, asked, other) is Verdict.SUPPORTED
