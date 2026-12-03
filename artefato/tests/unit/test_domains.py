from pathlib import Path

import pytest

from evidence_governance.corpus import load_corpus
from evidence_governance.domains import DEFAULT_DOMAIN, UnknownDomainError, get_pack
from evidence_governance.domains.internacoes import PACK

V1_MANIFEST = Path(__file__).parents[2] / "evaluation" / "corpus" / "v1" / "manifest.json"


def test_v1_manifest_without_domain_resolves_to_internacoes() -> None:
    assert load_corpus(V1_MANIFEST).domain == "internacoes"


def test_default_domain_is_internacoes() -> None:
    assert get_pack(DEFAULT_DOMAIN) is PACK


def test_unknown_domain_is_an_error() -> None:
    with pytest.raises(UnknownDomainError, match="xyz"):
        get_pack("xyz")


def test_internacoes_pack_derives_the_same_518_units() -> None:
    assert load_corpus(V1_MANIFEST).derived_count == 518


def test_internacoes_pack_carries_the_v1_identifiers() -> None:
    assert PACK.identifier_parameters == ("year", "month", "age", "left_year", "right_year")


def test_internacoes_pack_lists_the_60_v1_questions() -> None:
    assert len(PACK.questions()) == 60
