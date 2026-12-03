from pathlib import Path

from evidence_governance.corpus import load_corpus
from evidence_governance.evaluation.questions import question_inventory
from evidence_governance.evaluation.retrieval import (
    declared_values,
    needed_unit,
    score_retrieval,
)

MANIFEST = Path(__file__).parents[2] / "evaluation" / "corpus" / "v1" / "manifest.json"


def test_needed_unit_describes_what_each_question_type_requires() -> None:
    assert (
        needed_unit({"query_kind": "annual_total", "parameters": {"year": 2008}})
        == "ano=2008 internacoes="
    )
    assert (
        needed_unit({"query_kind": "monthly_total", "parameters": {"year": 2008, "month": 1}})
        == "ano=2008 mes=1 internacoes="
    )
    assert (
        needed_unit(
            {
                "query_kind": "annual_difference",
                "parameters": {"left_year": 2009, "right_year": 2008},
            }
        )
        == "ano_inicial=2008 ano_final=2009 diferenca_internacoes="
    )
    assert needed_unit({"query_kind": "reporting_gap", "parameters": {}}) is None


def test_score_retrieval_reports_recall_per_type_and_the_missing_unit() -> None:
    corpus = load_corpus(MANIFEST)

    report = score_retrieval(corpus, question_inventory(), top_k=5)

    assert report["top_k"] == 5
    assert report["quota"] == {"tabular": 3, "prose": 2}
    assert report["recall"]["annual_total"] == {"hits": 16, "total": 16}
    assert report["recall"]["annual_difference"] == {"hits": 15, "total": 15}
    assert report["recall"]["monthly_total"] == {"hits": 4, "total": 4}
    assert report["total"] == {"hits": 53, "total": 59}
    assert report["questions_without_unit"] == ["AGE-009"]


def test_prose_questions_now_have_a_measurable_target() -> None:
    corpus = load_corpus(MANIFEST)
    declared = declared_values(corpus)

    target = needed_unit(
        {"id": "ADV-001", "query_kind": "reporting_gap", "parameters": {}}, declared
    )

    assert target is not None
    assert "Setembro de 2018 a setembro de 2019" in target


def test_score_retrieval_reports_a_prose_row() -> None:
    corpus = load_corpus(MANIFEST)

    report = score_retrieval(corpus, question_inventory(), top_k=5)

    assert "reporting_gap" in report["recall"]
    assert report["recall"]["reporting_gap"]["total"] == 4
    assert "unsupported_causality" in report["recall"]
    assert report["total"]["total"] == 59
    assert report["recall"]["unsupported_causality"]["total"] == 5
    assert "não é medido" not in report.get("note", "")
