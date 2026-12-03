import csv
import json
from pathlib import Path

import pytest

from evidence_governance.corpus import load_corpus
from evidence_governance.evaluation.inference import (
    LabelError,
    cohen_kappa,
    load_labels,
    sample_real_claims,
    write_label_sheet,
)

EVALUATION = Path(__file__).parents[2] / "evaluation"
CORPUS = load_corpus(EVALUATION / "corpus" / "siconfi-v1" / "manifest.json")
UNITS = [unit.id for unit in CORPUS.units[:3]]


def claim(text: str, *, marked: bool = True, displayed: bool = True) -> dict:
    return {
        "claim_id": f"c-{abs(hash(text)) % 1000}",
        "text": text,
        "displayed": displayed,
        "marked_unverified": marked,
        "blocked": not displayed,
    }


def records(tmp_path: Path, name: str, claims: list[dict]) -> Path:
    path = tmp_path / name / "records.jsonl"
    path.parent.mkdir(parents=True)
    rows = [
        {
            "run_id": f"Q{index}-L2-1",
            "condition": "L2",
            "retrieved_evidence_ids": UNITS,
            "claims": [item],
        }
        for index, item in enumerate(claims)
    ] + [
        {
            "run_id": "Q9-L1-1",
            "condition": "L1",
            "retrieved_evidence_ids": UNITS,
            "claims": [claim("Sem número no L1.")],
        }
    ]
    path.write_text("\n".join(json.dumps(row, ensure_ascii=False) for row in rows), "utf-8")
    return path


def test_only_numberless_unverified_displayed_sentences_are_sampled(tmp_path: Path) -> None:
    path = records(
        tmp_path,
        "r1",
        [
            claim("O recorte exclui intraorçamentárias [2]."),
            claim("Foram 473 internações."),
            claim("Frase verificada.", marked=False),
            claim("Frase bloqueada.", displayed=False),
            claim("O recorte exclui intraorçamentárias [2]."),
        ],
    )
    items = sample_real_claims([("r1", path)], CORPUS, per_run=10, seed=42)

    assert [item["claim"] for item in items] == ["O recorte exclui intraorçamentárias [2]."]
    assert [p["unit_id"] for p in items[0]["premises"]] == [UNITS[1]]


def test_the_sample_is_reproducible_by_seed(tmp_path: Path) -> None:
    path = records(tmp_path, "r1", [claim(f"Ressalva distinta {chr(97 + i)}.") for i in range(20)])
    first = sample_real_claims([("r1", path)], CORPUS, per_run=5, seed=7)
    again = sample_real_claims([("r1", path)], CORPUS, per_run=5, seed=7)

    assert first == again and len(first) == 5


def test_an_invalid_or_empty_label_is_refused(tmp_path: Path) -> None:
    path = records(tmp_path, "r1", [claim("O recorte exclui intraorçamentárias.")])
    sheet = tmp_path / "real.csv"
    items = sample_real_claims([("r1", path)], CORPUS, 5, 1)
    write_label_sheet(items, sheet)
    (tmp_path / "real-items.json").write_text(json.dumps(items, ensure_ascii=False), "utf-8")
    rows = list(csv.DictReader(sheet.open(encoding="utf-8")))

    with pytest.raises(LabelError):
        load_labels(sheet)
    rows[0]["label"] = "talvez"
    _rewrite(sheet, rows)
    with pytest.raises(LabelError):
        load_labels(sheet)
    rows[0]["label"] = "sem base"
    _rewrite(sheet, rows)
    assert load_labels(sheet)[0]["label"] == "sem base"  # .csv antigo ainda é lido


def _rewrite(path: Path, rows: list[dict]) -> None:
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def test_cohen_kappa_matches_a_known_value() -> None:
    first = ["a"] * 5 + ["b"] * 5
    second = ["a", "a", "a", "a", "b", "b", "b", "b", "b", "a"]
    # concordância observada 0,8; esperada 0,5 → κ = 0,6
    assert cohen_kappa(first, second) == pytest.approx(0.6)


def test_each_sampled_sentence_carries_its_question_and_the_sentences_before_it(
    tmp_path: Path,
) -> None:
    path = tmp_path / "r1" / "records.jsonl"
    path.parent.mkdir(parents=True)
    row = {
        "run_id": "Q1-L2-1",
        "question_id": "Q1",
        "condition": "L2",
        "retrieved_evidence_ids": UNITS,
        "claims": [
            claim("Em 2019 e 2020 a função cresceu.", marked=False),
            claim("Foram 473 internações.", marked=False),
            claim("Mesmo para esses anos, o nível não aparece."),
        ],
    }
    path.write_text(json.dumps(row, ensure_ascii=False), "utf-8")

    (item,) = sample_real_claims(
        [("r1", path)], CORPUS, per_run=5, seed=1, questions={"Q1": "Quanto cresceu?"}
    )

    assert item["question"] == "Quanto cresceu?"
    assert item["before"] == ["Em 2019 e 2020 a função cresceu.", "Foram 473 internações."]
