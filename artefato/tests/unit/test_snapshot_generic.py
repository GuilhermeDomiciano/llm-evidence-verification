import json
from pathlib import Path

import pytest

from evidence_governance.evaluation.corpus import build_snapshot, build_snapshot_from

ARTEFATO = Path(__file__).parents[2]
V1_SOURCE = Path("/Users/user/Documents/artigos/internacoes-palmas-to")


@pytest.mark.skipif(not V1_SOURCE.exists(), reason="fonte original do v1 fora desta máquina")
def test_v1_snapshot_is_byte_identical_through_the_generic_builder(tmp_path: Path) -> None:
    build_snapshot(V1_SOURCE, tmp_path)
    frozen = ARTEFATO / "evaluation" / "corpus" / "v1" / "manifest.json"
    assert (tmp_path / "manifest.json").read_text(encoding="utf-8") == frozen.read_text(
        encoding="utf-8"
    )


def test_generic_snapshot_records_domain_and_hashes(tmp_path: Path) -> None:
    source = tmp_path / "fonte.csv"
    source.write_text("exercicio;liquidado\n2024;1,50\n", encoding="utf-8")
    build_snapshot_from(
        {"tabela.csv": source},
        tmp_path / "snap",
        {"corpus_id": "teste-v1", "domain": "siconfi", "reporting_gap_rule": "regra"},
    )
    manifest = json.loads((tmp_path / "snap" / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["domain"] == "siconfi"
    assert manifest["sources"][0]["snapshot_path"] == "tabela.csv"
    assert len(manifest["sources"][0]["sha256"]) == 64
    assert (tmp_path / "snap" / "tabela.csv").read_text(encoding="utf-8").startswith("exercicio")
