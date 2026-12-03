import json
from pathlib import Path

import pytest

from evidence_governance.corpus import load_corpus
from evidence_governance.evaluation.inference import (
    FactError,
    UnapprovedFactError,
    load_facts,
    require_author_approval,
    synthetic_pairs,
)
from evidence_governance.inference import numberless

EVALUATION = Path(__file__).parents[2] / "evaluation"
SICONFI = load_corpus(EVALUATION / "corpus" / "siconfi-v1" / "manifest.json")
INTERNACOES = load_corpus(EVALUATION / "corpus" / "v2" / "manifest.json")
UNIT = "ctx-metodologia-coleta-md#P0007"


def fact(**overrides: object) -> dict[str, object]:
    base: dict[str, object] = {
        "id": "F01",
        "unit_id": UNIT,
        "supported": "O recorte exclui as despesas intraorçamentárias.",
        "contradicted": "O recorte inclui as despesas intraorçamentárias.",
        "unsupported": "As despesas intraorçamentárias de Palmas são pequenas.",
        "author_approved": False,
        "note": "negação do recorte",
    }
    return base | overrides


def write(tmp_path: Path, facts: list[dict[str, object]]) -> Path:
    path = tmp_path / "facts.json"
    path.write_text(json.dumps(facts, ensure_ascii=False), "utf-8")
    return path


def test_each_fact_yields_three_labelled_pairs(tmp_path: Path) -> None:
    facts = load_facts(write(tmp_path, [fact()]), SICONFI)
    pairs = synthetic_pairs(facts, SICONFI)

    assert [pair["label"] for pair in pairs] == ["supported", "contradicted", "unsupported"]
    assert {pair["premise_unit_id"] for pair in pairs} == {UNIT}
    assert "Intra-Orçamentárias" in pairs[0]["premise"]
    assert pairs[0]["pair_id"] == "F01-supported"


def test_a_fact_on_a_key_value_unit_is_refused(tmp_path: Path) -> None:
    key_value = next(u.id for u in SICONFI.units if "=" in u.projected_text.split()[0])
    with pytest.raises(FactError, match="chave=valor"):
        load_facts(write(tmp_path, [fact(unit_id=key_value)]), SICONFI)


def test_an_unknown_unit_or_a_duplicate_id_is_refused(tmp_path: Path) -> None:
    with pytest.raises(FactError):
        load_facts(write(tmp_path, [fact(unit_id="nao-existe")]), SICONFI)
    with pytest.raises(FactError):
        load_facts(write(tmp_path, [fact(), fact()]), SICONFI)


def test_a_sentence_with_a_number_is_refused(tmp_path: Path) -> None:
    with pytest.raises(FactError, match="número"):
        load_facts(write(tmp_path, [fact(unsupported="Em 2022 houve retificação.")]), SICONFI)


def test_an_unapproved_fact_blocks_the_selection(tmp_path: Path) -> None:
    facts = load_facts(write(tmp_path, [fact(), fact(id="F02", author_approved=True)]), SICONFI)
    with pytest.raises(UnapprovedFactError, match="F01"):
        require_author_approval(facts)


@pytest.mark.parametrize(
    ("domain", "corpus", "minimum"),
    [("siconfi", SICONFI, 12), ("internacoes-v2", INTERNACOES, 12)],
)
def test_the_real_facts_files_load_against_their_corpus(domain: str, corpus, minimum: int) -> None:
    facts = load_facts(EVALUATION / "inference" / "v1" / domain / "facts.json", corpus)

    assert len(facts) >= minimum
    for item in facts:
        for key in ("supported", "contradicted", "unsupported"):
            assert numberless(str(item[key])), item["id"]
