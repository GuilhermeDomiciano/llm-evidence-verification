import json
from decimal import Decimal
from pathlib import Path

import pytest

from evidence_governance.evaluation.siconfi import (
    SICONFI_URL,
    SiconfiStructureError,
    collect,
    corpus_fields,
    fetch_rreo,
    function_rows,
    read_collection_date,
    refuse_overwrite,
    write_table,
)
from evidence_governance.numbers import parse_number

FIXTURE = Path(__file__).parents[1] / "fixtures" / "siconfi" / "rreo-anexo02-palmas-2024.json"
TOTAL_LABEL = "DESPESAS (EXCETO INTRA-ORÇAMENTÁRIAS) (I)"
LIQUIDADO = "DESPESAS LIQUIDADAS ATÉ O BIMESTRE (d)"


def _items() -> list[dict]:
    return json.loads(FIXTURE.read_text(encoding="utf-8"))["items"]


def _total(items: list[dict]) -> Decimal:
    row = next(i for i in items if i["conta"] == TOTAL_LABEL and i["coluna"] == LIQUIDADO)
    return Decimal(str(row["valor"])).quantize(Decimal("0.01"))


def test_2024_functions_sum_to_the_total() -> None:
    rows = function_rows(_items(), 2024)
    assert sum(parse_number(row["liquidado"]) for row in rows) == _total(_items())
    assert 15 <= len(rows) <= 28


def test_subfunction_rows_never_become_functions() -> None:
    assert not any(row["funcao"].startswith("FU") for row in function_rows(_items(), 2024))


def test_every_row_has_the_table_columns_and_the_year() -> None:
    row = function_rows(_items(), 2024)[0]
    assert list(row) == [
        "exercicio",
        "funcao",
        "dotacao_inicial",
        "dotacao_atualizada",
        "empenhado",
        "liquidado",
    ]
    assert row["exercicio"] == "2024"


def test_a_year_that_does_not_add_up_fails_naming_year_and_function() -> None:
    items = _items()
    target = next(
        i
        for i in items
        if i["conta"].startswith("FU10")
        and i["coluna"] == LIQUIDADO
        and i["rotulo"]
        and i["rotulo"].startswith("Total das Despesas Exceto")
    )
    target["valor"] = target["valor"] + 0.01
    with pytest.raises(SiconfiStructureError, match="2024"):
        function_rows(items, 2024)


def test_function_names_are_whitespace_normalised() -> None:
    items = _items()
    for item in items:
        if item["conta"] == "Saúde":
            item["conta"] = "Saúde  "
    assert "Saúde" in {row["funcao"] for row in function_rows(items, 2024)}


def test_values_are_written_in_brazilian_format(tmp_path: Path) -> None:
    rows = function_rows(_items(), 2024)
    path = tmp_path / "t.csv"
    write_table(rows, path)
    lines = path.read_text(encoding="utf-8").splitlines()
    assert lines[0] == "exercicio;funcao;dotacao_inicial;dotacao_atualizada;empenhado;liquidado"
    assert "." not in lines[1].split(";")[-1]
    assert len(lines) == len(rows) + 1


def test_fetch_uses_the_injected_transport() -> None:
    seen = []

    def transport(url: str) -> dict:
        seen.append(url)
        return {"items": [{"valor": 1}], "hasMore": False}

    assert fetch_rreo(2021, transport) == [{"valor": 1}]
    assert seen == [SICONFI_URL.format(year=2021)]
    assert "id_ente=1721000" in seen[0]


def test_collect_writes_raw_table_and_methodology(tmp_path: Path) -> None:
    payload = json.loads(FIXTURE.read_text(encoding="utf-8"))

    def transport(url: str) -> dict:
        assert "an_exercicio=2024" in url
        return payload

    collect([2024], tmp_path, transport, collected_on="2026-11-26")

    assert (tmp_path / "raw" / "2024.json").exists()
    table = (tmp_path / "despesa_funcao_anual.csv").read_text(encoding="utf-8").splitlines()
    assert len(table) == len(function_rows(_items(), 2024)) + 1
    methodology = (tmp_path / "metodologia-coleta.md").read_text(encoding="utf-8")
    assert "2026-11-26" in methodology
    assert SICONFI_URL.format(year=2024) in methodology


def test_collection_date_is_read_from_the_methodology(tmp_path: Path) -> None:
    path = tmp_path / "metodologia-coleta.md"
    path.write_text("- **Data da coleta:** 2027-03-01. A prefeitura...\n", encoding="utf-8")
    assert read_collection_date(path) == "2027-03-01"
    assert "2027-03-01" in corpus_fields("2027-03-01")["provenance"]


def test_frozen_output_is_refused_without_force(tmp_path: Path) -> None:
    (tmp_path / "manifest.json").write_text("{}", encoding="utf-8")
    with pytest.raises(FileExistsError):
        refuse_overwrite(tmp_path / "manifest.json", force=False)
    refuse_overwrite(tmp_path / "manifest.json", force=True)
    refuse_overwrite(tmp_path / "novo.json", force=False)
