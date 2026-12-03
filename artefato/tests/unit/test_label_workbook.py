from pathlib import Path

import pytest
from openpyxl import load_workbook

from evidence_governance.evaluation.inference import LabelError, load_labels, write_label_sheet

ITEMS = [
    {
        "item_id": "r:Q1-L2-1:c1",
        "claim": "O recorte exclui as despesas intraorçamentárias.",
        "premises": [
            {"unit_id": "u1", "text": "Recorte: despesas exceto intraorçamentárias."},
            {"unit_id": "u2", "text": "Fonte: API do SICONFI."},
        ],
    },
    {
        "item_id": "r:Q2-L2-1:c3",
        "claim": "Os trechos não mostram o valor de 2016.",
        "premises": [{"unit_id": "u1", "text": "Recorte: despesas exceto intraorçamentárias."}],
    },
]


def fill(path: Path, labels: list[str | None]) -> None:
    book = load_workbook(path)
    sheet = book["Rotular"]
    rows = [r for r in range(1, sheet.max_row + 1) if sheet.cell(r, 5).value]
    for row, label in zip(rows, labels, strict=True):
        sheet.cell(row, 3, label)
    book.save(path)


def test_the_workbook_has_a_guide_and_one_block_per_sentence(tmp_path: Path) -> None:
    path = tmp_path / "real.xlsx"
    write_label_sheet(ITEMS, path)
    book = load_workbook(path)

    assert book.sheetnames == ["Comece aqui", "Exemplo", "Rotular"]
    guide = " ".join(
        str(c.value) for row in book["Comece aqui"].iter_rows() for c in row if c.value
    )
    assert "sem base" in guide and "próprios trechos" in guide
    sheet = book["Rotular"]
    texts = [str(c.value) for row in sheet.iter_rows() for c in row if c.value]
    assert ITEMS[0]["claim"] in texts and "Fonte: API do SICONFI." in texts
    assert sheet.column_dimensions["E"].hidden


def test_labels_are_read_back_by_item(tmp_path: Path) -> None:
    path = tmp_path / "real.xlsx"
    write_label_sheet(ITEMS, path)
    fill(path, ["sustentada", " sem base "])

    rows = load_labels(path)
    assert [(r["item_id"], r["label"]) for r in rows] == [
        ("r:Q1-L2-1:c1", "sustentada"),
        ("r:Q2-L2-1:c3", "sem base"),
    ]


def test_an_empty_or_invalid_label_in_the_workbook_is_refused(tmp_path: Path) -> None:
    path = tmp_path / "real.xlsx"
    write_label_sheet(ITEMS, path)
    fill(path, ["sustentada", None])
    with pytest.raises(LabelError, match="r:Q2-L2-1:c3"):
        load_labels(path)
    fill(path, ["sustentada", "talvez"])
    with pytest.raises(LabelError):
        load_labels(path)


def test_text_that_looks_like_a_formula_is_written_as_literal_text(tmp_path: Path) -> None:
    hostile = '=HYPERLINK("http://exemplo.invalido","clique")'
    items = [
        {
            "item_id": "=1+1",
            "claim": hostile,
            "premises": [{"unit_id": "u", "text": "=SUM(A1:A9)"}],
        }
    ]
    path = tmp_path / "real.xlsx"
    write_label_sheet(items, path)
    sheet = load_workbook(path)["Rotular"]
    cells = [
        c for row in sheet.iter_rows() for c in row if c.value in (hostile, "=SUM(A1:A9)", "=1+1")
    ]

    assert len(cells) == 3
    assert all(cell.data_type == "s" for cell in cells)


def test_the_example_sheet_shows_every_label_filled_with_a_reason(tmp_path: Path) -> None:
    path = tmp_path / "real.xlsx"
    write_label_sheet(ITEMS, path)
    example = load_workbook(path)["Exemplo"]
    filled = {
        example.cell(r, 3).value: example.cell(r, 4).value
        for r in range(1, example.max_row + 1)
        if example.cell(r, 3).value in ("sustentada", "contradita", "sem base", "ininteligível")
    }

    assert set(filled) == {"sustentada", "contradita", "sem base", "ininteligível"}
    assert all(reason for reason in filled.values())
    assert not any(example.cell(r, 5).value for r in range(1, example.max_row + 1))
    # o exemplo nunca entra na leitura dos rótulos
    from evidence_governance.evaluation.label_workbook import read_workbook

    assert [r["item_id"] for r in read_workbook(path)] == [i["item_id"] for i in ITEMS]


def test_a_block_shows_the_question_and_the_sentences_before_it(tmp_path: Path) -> None:
    item = ITEMS[0] | {"question": "Quanto cresceu?", "before": ["Em 2019 cresceu.", "E em 2020."]}
    path = tmp_path / "real.xlsx"
    write_label_sheet([item], path)
    sheet = load_workbook(path)["Rotular"]
    text = " ".join(str(c.value) for row in sheet.iter_rows() for c in row if c.value)

    assert "Quanto cresceu?" in text
    assert "Em 2019 cresceu. E em 2020." in text
    from evidence_governance.evaluation.label_workbook import read_workbook

    assert [r["item_id"] for r in read_workbook(path)] == [item["item_id"]]


def test_the_guide_says_a_two_part_sentence_needs_both_parts_supported(tmp_path: Path) -> None:
    path = tmp_path / "real.xlsx"
    write_label_sheet(ITEMS, path)
    guide = " ".join(
        str(c.value)
        for row in load_workbook(path)["Comece aqui"].iter_rows()
        for c in row
        if c.value
    )

    assert "duas partes" in guide and "TODA a frase" in guide
