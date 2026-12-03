import json
from pathlib import Path

import pytest

from evidence_governance.evaluation.inference import (
    LabelError,
    freeze_labels,
    inter_rater_agreement,
    intra_rater_agreement,
    labels_digest,
    load_labels,
    second_pass_ids,
    write_label_sheet,
    write_rater_sheet,
    write_second_pass,
)
from evidence_governance.evaluation.label_workbook import read_workbook

ITEMS = [
    {
        "item_id": f"r:Q{i}-L2-1:c1",
        "claim": f"Ressalva {chr(97 + i)} sobre o recorte.",
        "premises": [{"unit_id": "u", "text": "Recorte exceto intraorçamentárias."}],
    }
    for i in range(20)
]


def _fill(path: Path, label: str | None, only: int | None = None) -> None:
    """Type a label into the workbook's label cells (all, or only the first `only`)."""
    from openpyxl import load_workbook

    book = load_workbook(path)
    sheet = book["Rotular"]
    rows = [r for r in range(1, sheet.max_row + 1) if sheet.cell(r, 5).value]
    for row in rows[:only]:
        sheet.cell(row, 3, label)
    book.save(path)


def domain(tmp_path: Path) -> Path:
    folder = tmp_path / "dominio"
    write_label_sheet(ITEMS, folder / "real.xlsx")
    (folder / "real-items.json").write_text(json.dumps(ITEMS, ensure_ascii=False), "utf-8")
    _fill(folder / "real.xlsx", "sustentada")
    return folder


def test_the_first_pass_reads_only_item_and_label(tmp_path: Path) -> None:
    rows = load_labels(domain(tmp_path) / "real.xlsx")
    assert {tuple(sorted(row)) for row in rows} == {("item_id", "label")}


def test_labels_cannot_be_frozen_twice(tmp_path: Path) -> None:
    folder = domain(tmp_path)
    freeze_labels(folder / "real.xlsx")
    with pytest.raises(LabelError, match="já congelad"):
        freeze_labels(folder / "real.xlsx")


def test_editing_the_premises_after_the_freeze_changes_the_digest(tmp_path: Path) -> None:
    folder = domain(tmp_path)
    frozen = freeze_labels(folder / "real.xlsx")
    items = json.loads((folder / "real-items.json").read_text("utf-8"))
    items[0]["premises"][0]["text"] = "Outra premissa."
    (folder / "real-items.json").write_text(json.dumps(items, ensure_ascii=False), "utf-8")
    assert labels_digest(folder) != frozen


def test_the_second_pass_is_blind_seeded_and_does_not_touch_the_freeze(tmp_path: Path) -> None:
    folder = domain(tmp_path)
    frozen = freeze_labels(folder / "real.xlsx")
    second = write_second_pass(folder, fraction=0.3, seed=7)
    rows = read_workbook(second)

    assert len(rows) == 6
    assert all(row["label"] == "" for row in rows)
    assert {row["item_id"] for row in rows} <= {item["item_id"] for item in ITEMS}
    assert [r["item_id"] for r in rows] == second_pass_ids([i["item_id"] for i in ITEMS], 0.3, 7)
    with pytest.raises(LabelError, match="já existe"):
        write_second_pass(folder, fraction=0.3, seed=7)
    _fill(second, "sem base")
    assert labels_digest(folder) == frozen
    kappa, count = intra_rater_agreement(folder)
    assert count == 6 and kappa == 0.0  # discordância total, sem acaso a descontar


def test_a_second_rater_gets_the_same_blind_items_and_never_moves_the_freeze(
    tmp_path: Path,
) -> None:
    folder = domain(tmp_path)
    frozen = freeze_labels(folder / "real.xlsx")
    sheet = write_rater_sheet(folder, "avaliador-2", fraction=0.3, seed=7)
    rows = read_workbook(sheet)

    assert sheet.name == "real-avaliador-2.xlsx"
    assert all(row["label"] == "" for row in rows)
    assert [r["item_id"] for r in rows] == second_pass_ids([i["item_id"] for i in ITEMS], 0.3, 7)
    with pytest.raises(LabelError, match="já existe"):
        write_rater_sheet(folder, "avaliador-2", fraction=0.3, seed=7)
    _fill(sheet, "sustentada")
    assert labels_digest(folder) == frozen
    kappa, count = inter_rater_agreement(folder, "avaliador-2")
    assert count == 6 and kappa == 1.0


def test_a_rater_name_is_a_plain_slug(tmp_path: Path) -> None:
    folder = domain(tmp_path)
    for bad in ("", "../real", "Maria Silva", "real", "second"):
        with pytest.raises(LabelError, match="avaliador"):
            write_rater_sheet(folder, bad)


def test_the_cli_writes_and_scores_a_second_raters_sheet(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    import sys

    from evidence_governance import cli

    folder = tmp_path / "inference" / "v1" / "dominio"
    folder.parent.mkdir(parents=True)
    domain(tmp_path).rename(folder)
    base = ["evidence-governance", "--evaluation-root", str(tmp_path), "--domain", "dominio"]

    monkeypatch.setattr(
        sys, "argv", [base[0], "sample-second-pass", *base[1:], "--rater", "avaliador-2"]
    )
    assert cli.main() == 0
    assert (folder / "real-avaliador-2.xlsx").exists() and not (
        folder / "real-second.xlsx"
    ).exists()
    _fill(folder / "real-avaliador-2.xlsx", "sustentada")

    monkeypatch.setattr(
        sys, "argv", [base[0], "inference-agreement", *base[1:], "--rater", "avaliador-2"]
    )
    assert cli.main() == 0
    assert "INTERAVALIADOR" in capsys.readouterr().out
