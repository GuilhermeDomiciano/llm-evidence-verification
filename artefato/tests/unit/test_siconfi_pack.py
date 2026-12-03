from pathlib import Path

from evidence_governance.corpus import load_corpus
from evidence_governance.domains import get_pack, siconfi

MANIFEST = Path(__file__).parents[2] / "evaluation" / "corpus" / "siconfi-v1" / "manifest.json"


def test_siconfi_pack_is_registered() -> None:
    assert get_pack("siconfi") is siconfi.PACK


def test_corpus_declares_the_siconfi_domain() -> None:
    assert load_corpus(MANIFEST).domain == "siconfi"


def test_pack_derives_only_within_the_same_function() -> None:
    corpus = load_corpus(MANIFEST)
    differences = [u for u in corpus.units if "diferenca_liquidado=" in u.projected_text]
    assert differences
    for unit in differences:
        left, right = unit.derivation.inputs
        assert left.span_text.split(";")[1] == right.span_text.split(";")[1]


def test_pack_derives_the_total_of_each_exercise() -> None:
    corpus = load_corpus(MANIFEST)
    totals = [u for u in corpus.units if u.projected_text.startswith("exercicio=") and u.derivation]
    assert len(totals) == 9


def test_nothing_is_derived_outside_the_collected_years() -> None:
    corpus = load_corpus(MANIFEST)
    years = {
        value
        for unit in corpus.units
        for key, value in (
            pair.split("=", 1) for pair in unit.projected_text.split() if "=" in pair
        )
        if key.startswith("exercicio")
    }
    assert years == {str(year) for year in range(2017, 2026)}
