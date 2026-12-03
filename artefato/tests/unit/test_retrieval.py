from evidence_governance.corpus import EvidenceUnit
from evidence_governance.retrieval import LexicalRetriever, normalize


def unit(identifier: str, projected: str) -> EvidenceUnit:
    return EvidenceUnit(
        id=identifier,
        context_id="ctx-teste",
        source_name="teste.csv",
        span_text=projected,
        span_start=0,
        span_end=len(projected),
        projected_text=projected,
    )


def test_normalize_strips_accents_and_keeps_numbers() -> None:
    assert normalize("Internações em 2008?") == ["internacoes", "2008"]


def test_retrieve_ranks_the_matching_unit_first() -> None:
    units = [
        unit("u1", "ano=2008 internacoes=4130"),
        unit("u2", "ano=2009 internacoes=4543"),
        unit("u3", "ano=2010 internacoes=4437"),
    ]

    results = LexicalRetriever(units).retrieve("Quantas internações em 2008?", top_k=2)

    assert results[0].unit.id == "u1"
    assert results[0].score > 0


def test_retrieve_drops_units_without_any_shared_term() -> None:
    units = [unit("u1", "ano=2008 internacoes=4130")]

    assert LexicalRetriever(units).retrieve("vacinação contra sarampo") == []


def test_retrieve_breaks_ties_by_unit_identifier() -> None:
    units = [unit("u2", "ano=2008 internacoes=1"), unit("u1", "ano=2008 internacoes=1")]

    results = LexicalRetriever(units).retrieve("ano 2008", top_k=2)

    assert [item.unit.id for item in results] == ["u1", "u2"]


def test_retrieve_honours_top_k() -> None:
    units = [unit(f"u{index}", f"ano=200{index} internacoes=1") for index in range(1, 6)]

    assert len(LexicalRetriever(units).retrieve("internacoes", top_k=3)) == 3


def test_retrieve_is_reproducible() -> None:
    units = [unit("u1", "ano=2008 internacoes=4130"), unit("u2", "ano=2009 internacoes=4543")]
    retriever = LexicalRetriever(units)

    first = retriever.retrieve("internacoes 2008", top_k=2)
    second = retriever.retrieve("internacoes 2008", top_k=2)

    assert [(item.unit.id, item.score) for item in first] == [
        (item.unit.id, item.score) for item in second
    ]


def test_normalize_drops_portuguese_function_words() -> None:
    assert normalize("Quantas internações ocorreram em Palmas no ano de 2008?") == [
        "internacoes",
        "palmas",
        "2008",
    ]


def test_normalize_canonicalises_a_padded_month() -> None:
    assert normalize("Internações em 06/2009") == ["internacoes", "6", "2009"]


def test_normalize_keeps_a_domain_term_that_looks_short() -> None:
    assert "cid" in normalize("Qual o recorte CID-10?")


def test_retrieve_finds_the_month_unit_written_with_a_padded_month() -> None:
    units = [
        unit("u1", "ano=2009 mes=6 internacoes=372"),
        unit("u2", "ano=2009 mes=1 internacoes=370"),
    ]

    results = LexicalRetriever(units).retrieve("internações em 06/2009", top_k=1)

    assert results[0].unit.id == "u1"


def grouped_unit(identifier: str, projected: str, group) -> EvidenceUnit:
    return EvidenceUnit(
        id=identifier,
        context_id="ctx-teste",
        source_name="teste",
        span_text=projected,
        span_start=0,
        span_end=len(projected),
        projected_text=projected,
        group=group,
    )


def test_quota_reserves_slots_for_each_group() -> None:
    from evidence_governance.corpus import SourceGroup

    retriever = LexicalRetriever([])

    assert retriever.quota(5) == {SourceGroup.TABULAR: 3, SourceGroup.PROSE: 2}
    assert retriever.quota(10) == {SourceGroup.TABULAR: 6, SourceGroup.PROSE: 4}
    assert retriever.quota(1) == {SourceGroup.TABULAR: 1, SourceGroup.PROSE: 0}


def test_prose_cannot_take_every_slot_from_tabular() -> None:
    """The cap binds only while both groups have units to offer.

    With supply on both sides, prose is held to its quota. A group that cannot
    fill its own quota cedes the remainder, which the ceding test covers.
    """
    from evidence_governance.corpus import SourceGroup

    units = [
        grouped_unit(
            f"p{index}",
            f"internacoes obstetricas residentes palmas 2008 texto {index}",
            SourceGroup.PROSE,
        )
        for index in range(5)
    ] + [
        grouped_unit(f"t{index}", f"ano=200{index} internacoes=413{index}", SourceGroup.TABULAR)
        for index in range(1, 5)
    ]

    results = LexicalRetriever(units).retrieve(
        "internacoes obstetricas palmas 2001 2002 2003", top_k=5
    )

    assert any(item.unit.group is SourceGroup.TABULAR for item in results)
    assert sum(1 for item in results if item.unit.group is SourceGroup.PROSE) <= 2


def test_a_group_with_nothing_to_offer_cedes_its_slots() -> None:
    from evidence_governance.corpus import SourceGroup

    units = [
        grouped_unit("t1", "ano=2008 internacoes=4130", SourceGroup.TABULAR),
        grouped_unit("t2", "ano=2009 internacoes=4543", SourceGroup.TABULAR),
        grouped_unit("t3", "ano=2010 internacoes=4437", SourceGroup.TABULAR),
        grouped_unit("t4", "ano=2011 internacoes=4600", SourceGroup.TABULAR),
        grouped_unit("p1", "documento metodologia", SourceGroup.PROSE),
    ]

    results = LexicalRetriever(units).retrieve("internacoes 2008 2009 2010 2011", top_k=4)

    assert len(results) == 4
    assert all(item.unit.group is SourceGroup.TABULAR for item in results)


def test_results_stay_sorted_by_score_then_identifier() -> None:
    from evidence_governance.corpus import SourceGroup

    units = [
        grouped_unit("t2", "ano=2008 internacoes=1", SourceGroup.TABULAR),
        grouped_unit("t1", "ano=2008 internacoes=1", SourceGroup.TABULAR),
    ]

    results = LexicalRetriever(units).retrieve("2008", top_k=2)

    assert [item.unit.id for item in results] == ["t1", "t2"]
