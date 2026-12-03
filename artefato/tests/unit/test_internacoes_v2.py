from pathlib import Path

from evidence_governance.corpus import load_corpus
from evidence_governance.derivation import check_derivations
from evidence_governance.domains import get_pack

EVALUATION = Path(__file__).parents[2] / "evaluation"


def test_v1_keeps_its_518_derivations() -> None:
    assert load_corpus(EVALUATION / "corpus" / "v1" / "manifest.json").derived_count == 518


def test_v2_adds_the_cumulative_sums_and_they_check() -> None:
    corpus = load_corpus(EVALUATION / "corpus" / "v2" / "manifest.json")
    assert corpus.domain == "internacoes-v2"
    cumulative = [u for u in corpus.units if "mes_inicial=1 " in u.projected_text]
    assert corpus.derived_count == 518 + len(cumulative)
    assert check_derivations(corpus.units, corpus.contexts) == corpus.derived_count


def test_january_and_february_2024_sum_to_693() -> None:
    corpus = load_corpus(EVALUATION / "corpus" / "v2" / "manifest.json")
    assert any(
        u.projected_text == "ano=2024 mes_inicial=1 mes_final=2 internacoes=693"
        for u in corpus.units
    )


def test_v2_pack_is_registered_with_the_new_identifier_columns() -> None:
    pack = get_pack("internacoes-v2")
    assert {"mes_inicial", "mes_final"} <= pack.identifier_columns
