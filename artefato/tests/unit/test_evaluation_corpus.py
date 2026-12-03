from pathlib import Path

import pytest

from evidence_governance.evaluation.corpus import (
    CorpusIntegrityError,
    build_snapshot,
    load_manifest,
    verify_snapshot,
)


def test_snapshot_copies_only_approved_sources(tmp_path: Path) -> None:
    snapshot = build_snapshot(
        Path("/Users/user/Documents/artigos/internacoes-palmas-to"), tmp_path / "corpus" / "v1"
    )
    manifest = load_manifest(snapshot / "manifest.json")

    assert {item["snapshot_path"] for item in manifest["sources"]} == {
        "internacoes_anual.csv",
        "internacoes_mensal_faixa.csv",
        "metodologia-coleta.md",
        "resumo_extracao.txt",
    }
    verify_snapshot(snapshot / "manifest.json")


def test_snapshot_detects_tampering(tmp_path: Path) -> None:
    snapshot = build_snapshot(
        Path("/Users/user/Documents/artigos/internacoes-palmas-to"), tmp_path / "corpus" / "v1"
    )
    (snapshot / "internacoes_anual.csv").write_text("changed", encoding="utf-8")

    with pytest.raises(CorpusIntegrityError):
        verify_snapshot(snapshot / "manifest.json")
