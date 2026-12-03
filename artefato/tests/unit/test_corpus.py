from pathlib import Path

import pytest

from evidence_governance.corpus import corpus_from_context, load_corpus
from evidence_governance.evaluation.corpus import CorpusIntegrityError

MANIFEST = Path(__file__).parents[2] / "evaluation" / "corpus" / "v1" / "manifest.json"


def test_load_corpus_builds_one_context_per_source() -> None:
    corpus = load_corpus(MANIFEST)

    assert corpus.corpus_id == "internacoes-palmas-to-v1"
    assert "Setembro de 2018 a setembro de 2019" in corpus.reporting_gap_rule
    assert {context.source_name for context in corpus.contexts.values()} == {
        "internacoes_anual.csv",
        "internacoes_mensal_faixa.csv",
        "metodologia-coleta.md",
        "resumo_extracao.txt",
        "manifest.json",
    }


def test_every_literal_unit_offset_points_at_its_span() -> None:
    corpus = load_corpus(MANIFEST)

    literal = [unit for unit in corpus.units if unit.derivation is None]

    assert literal
    for unit in literal:
        content = corpus.contexts[unit.context_id].content
        assert content[unit.span_start : unit.span_end] == unit.span_text


def test_csv_unit_projects_header_names_onto_values() -> None:
    corpus = load_corpus(MANIFEST)

    annual = [
        unit
        for unit in corpus.units
        if unit.source_name == "internacoes_anual.csv" and unit.derivation is None
    ]

    assert annual[0].span_text == "2008;4130"
    assert annual[0].projected_text == "ano=2008 internacoes=4130"
    assert len(annual) == 18


def test_text_unit_keeps_paragraph_span() -> None:
    corpus = load_corpus(MANIFEST)

    summary = [
        unit
        for unit in corpus.units
        if unit.source_name == "resumo_extracao.txt" and unit.derivation is None
    ]

    assert summary
    assert all(unit.projected_text == unit.span_text for unit in summary)


def test_unit_identifiers_are_unique_and_stable() -> None:
    first, second = load_corpus(MANIFEST), load_corpus(MANIFEST)

    identifiers = [unit.id for unit in first.units]

    assert len(identifiers) == len(set(identifiers))
    assert identifiers == [unit.id for unit in second.units]


def test_load_corpus_rejects_a_tampered_source(tmp_path) -> None:
    import shutil

    snapshot = tmp_path / "v1"
    shutil.copytree(MANIFEST.parent, snapshot)
    target = snapshot / "internacoes_anual.csv"
    target.write_text(target.read_text(encoding="utf-8") + "2026;1\n", encoding="utf-8")

    with pytest.raises(CorpusIntegrityError):
        load_corpus(snapshot / "manifest.json")


def test_corpus_from_context_wraps_a_single_context(context) -> None:
    corpus = corpus_from_context(context)

    assert list(corpus.contexts) == [context.id]
    assert corpus.units
    for unit in corpus.units:
        assert context.content[unit.span_start : unit.span_end] == unit.span_text


def test_corpus_carries_the_derived_units() -> None:
    corpus = load_corpus(MANIFEST)

    derived = [unit for unit in corpus.units if unit.derivation is not None]

    assert len(derived) == 518
    assert corpus.derived_count == 518
    assert any(unit.projected_text == "ano=2008 mes=1 internacoes=285" for unit in derived)
    assert any(
        unit.projected_text == "ano_inicial=2008 ano_final=2009 diferenca_internacoes=413"
        for unit in derived
    )


def test_derived_unit_inputs_point_at_their_literal_source() -> None:
    corpus = load_corpus(MANIFEST)

    derived = next(unit for unit in corpus.units if unit.derivation is not None)

    for item in derived.derivation.inputs:
        content = corpus.contexts[item.context_id].content
        assert content[item.span_start : item.span_end] == item.span_text
        assert item.context_sha256 == corpus.contexts[item.context_id].sha256


def test_literal_units_are_unchanged_and_come_first() -> None:
    corpus = load_corpus(MANIFEST)

    literal = [unit for unit in corpus.units if unit.derivation is None]

    assert corpus.units[: len(literal)] == literal
    for unit in literal:
        content = corpus.contexts[unit.context_id].content
        assert content[unit.span_start : unit.span_end] == unit.span_text


def test_derived_unit_identifiers_are_unique_and_stable() -> None:
    first, second = load_corpus(MANIFEST), load_corpus(MANIFEST)

    identifiers = [unit.id for unit in first.units]

    assert len(identifiers) == len(set(identifiers))
    assert identifiers == [unit.id for unit in second.units]


def test_single_context_corpus_has_no_derived_units(context) -> None:
    corpus = corpus_from_context(context)

    assert corpus.derived_count == 0
    assert all(unit.derivation is None for unit in corpus.units)


def test_units_declare_the_group_of_their_source() -> None:
    from evidence_governance.corpus import SourceGroup

    corpus = load_corpus(MANIFEST)

    for unit in corpus.units:
        expected = SourceGroup.TABULAR if unit.source_name.endswith(".csv") else SourceGroup.PROSE
        assert unit.group is expected
    assert any(unit.group is SourceGroup.TABULAR for unit in corpus.units)
    assert any(unit.group is SourceGroup.PROSE for unit in corpus.units)


def test_manifest_is_a_retrievable_prose_source() -> None:
    from evidence_governance.corpus import SourceGroup

    corpus = load_corpus(MANIFEST)

    manifest_units = [unit for unit in corpus.units if unit.source_name == "manifest.json"]

    assert len(manifest_units) == 3
    assert all(unit.group is SourceGroup.PROSE for unit in manifest_units)
    assert any("Setembro de 2018 a setembro de 2019" in unit.span_text for unit in manifest_units)
    assert any("2008-2025" in unit.span_text for unit in manifest_units)
    assert any("corpus agregado" in unit.span_text for unit in manifest_units)


def test_manifest_unit_offsets_point_at_the_manifest_text() -> None:
    corpus = load_corpus(MANIFEST)

    context = corpus.contexts["ctx-manifest-json"]

    for unit in corpus.units:
        if unit.source_name != "manifest.json":
            continue
        assert context.content[unit.span_start : unit.span_end] == unit.span_text
    assert context.sha256
