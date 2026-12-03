import json
from pathlib import Path

import pytest

from evidence_governance.corpus import load_corpus
from evidence_governance.evaluation.inference import (
    LabelError,
    UnapprovedFactError,
    approve_domain,
    freeze_labels,
    select_domain,
    write_label_sheet,
)
from evidence_governance.inference import InferenceScores
from evidence_governance.inference_mdeberta import MdebertaClassifier

EVALUATION = Path(__file__).parents[2] / "evaluation"
CORPUS = load_corpus(EVALUATION / "corpus" / "siconfi-v1" / "manifest.json")


class FakePipeline:
    def __init__(self, truncated: bool = False) -> None:
        self.truncated = truncated

    def __call__(self, premise: str, hypothesis: str) -> tuple[dict[str, float], bool]:
        return {"entailment": 0.8, "neutral": 0.15, "contradiction": 0.05}, self.truncated


def test_labels_map_to_scores() -> None:
    classifier = MdebertaClassifier(revision="abc", pipeline_factory=lambda m, r: FakePipeline())
    assert classifier.classify("p", "h") == InferenceScores(0.8, 0.15, 0.05, False)
    assert classifier.revision == "abc"


def test_long_premise_is_marked_truncated() -> None:
    classifier = MdebertaClassifier(
        revision="abc", pipeline_factory=lambda m, r: FakePipeline(True)
    )
    assert classifier.classify("p", "h").truncated


class Entails:
    model_id = "fake"
    revision = "r"

    def classify(self, premise: str, hypothesis: str) -> InferenceScores:
        return InferenceScores(0.97, 0.02, 0.01)


def facts_file(tmp_path: Path, approved: bool) -> Path:
    path = tmp_path / "facts.json"
    path.write_text(
        json.dumps(
            [
                {
                    "id": "F01",
                    "unit_id": "ctx-metodologia-coleta-md#P0007",
                    "supported": "O recorte exclui as despesas intraorçamentárias.",
                    "contradicted": "O recorte inclui as despesas intraorçamentárias.",
                    "unsupported": "As despesas intraorçamentárias são pequenas.",
                    "author_approved": approved,
                }
            ],
            ensure_ascii=False,
        ),
        "utf-8",
    )
    return path


def test_select_refuses_unapproved_facts(tmp_path: Path) -> None:
    with pytest.raises(UnapprovedFactError):
        select_domain(facts_file(tmp_path, approved=False), CORPUS, Entails(), tmp_path / "s.json")
    assert not (tmp_path / "s.json").exists()


def test_select_writes_thresholds_with_provenance(tmp_path: Path) -> None:
    result = select_domain(
        facts_file(tmp_path, approved=True), CORPUS, Entails(), tmp_path / "s.json"
    )
    saved = json.loads((tmp_path / "s.json").read_text("utf-8"))

    assert saved == result
    assert saved["model_id"] == "fake" and saved["revision"] == "r"
    assert len(saved["pairs_sha256"]) == 64


def labelled_domain(tmp_path: Path) -> Path:
    items = [
        {
            "item_id": "r:Q1-L2-1:c1",
            "claim": "O recorte exclui as despesas intraorçamentárias.",
            "premises": [{"unit_id": "u", "text": "Recorte exceto intraorçamentárias."}],
        }
    ]
    domain = tmp_path / "dominio"
    write_label_sheet(items, domain / "real.xlsx")
    (domain / "real-items.json").write_text(json.dumps(items, ensure_ascii=False), "utf-8")
    _fill(domain / "real.xlsx", "sustentada")
    (domain / "selection.json").write_text(
        json.dumps({"selected": {"tau": 0.9, "kappa": 0.1}}), "utf-8"
    )
    return domain


def test_approve_refuses_labels_changed_after_freeze(tmp_path: Path) -> None:
    domain = labelled_domain(tmp_path)
    freeze_labels(domain / "real.xlsx")
    _fill(domain / "real.xlsx", "sem base")

    with pytest.raises(LabelError, match="congelad"):
        approve_domain(domain, Entails())


def test_approve_writes_the_verdict(tmp_path: Path) -> None:
    domain = labelled_domain(tmp_path)
    freeze_labels(domain / "real.xlsx")
    result = approve_domain(domain, Entails())

    assert result["promotions"] == 1
    assert result["approved"] is False  # uma promoção só: Wilson acima de 0,10
    assert json.loads((domain / "approval.json").read_text("utf-8")) == result


def test_the_classifier_refuses_an_unpinned_revision() -> None:
    with pytest.raises(ValueError, match="revisão"):
        MdebertaClassifier(revision="", pipeline_factory=lambda m, r: FakePipeline())


def _fill(path: Path, label: str | None, only: int | None = None) -> None:
    """Type a label into the workbook's label cells (all, or only the first `only`)."""
    from openpyxl import load_workbook

    book = load_workbook(path)
    sheet = book["Rotular"]
    rows = [r for r in range(1, sheet.max_row + 1) if sheet.cell(r, 5).value]
    for row in rows[:only]:
        sheet.cell(row, 3, label)
    book.save(path)
