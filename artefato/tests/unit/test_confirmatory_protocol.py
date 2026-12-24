"""Protocol v3 (D-161): a confirmatory round declares its own question set."""

import json

import pytest

from evidence_governance.cli import ProtocolMismatchError, declared_domain, declared_protocol
from evidence_governance.domains import siconfi
from evidence_governance.evaluation.siconfi_benchmark import SEED, generate_questions

ROWS = [
    {
        "exercicio": str(year),
        "funcao": funcao,
        "dotacao_inicial": str(1000 + index),
        "dotacao_atualizada": str(2000 + index),
        "empenhado": str(3000 + index),
        "liquidado": str(4000 + index),
    }
    for index, (year, funcao) in enumerate(
        (year, funcao) for year in range(2017, 2026) for funcao in ("A", "B", "C", "D", "E")
    )
]


def _config(root, version, domains):
    target = root / "config" / version
    target.mkdir(parents=True)
    (target / "experiment.json").write_text(json.dumps({"domains": domains}), encoding="utf-8")


def test_v2_pair_is_still_declared_by_v2(tmp_path):
    _config(tmp_path, "v2", {"siconfi": {"corpus": "c", "gold": "g", "prompts": "p"}})
    assert declared_protocol(tmp_path, "c", "g")[0] == "v2"
    assert declared_domain(tmp_path, "c", "g")["prompts"] == "p"


def test_confirmatory_pair_is_declared_by_v3(tmp_path):
    _config(tmp_path, "v2", {"siconfi": {"corpus": "c", "gold": "g", "prompts": "p"}})
    _config(
        tmp_path,
        "v3",
        {"conf": {"corpus": "c", "gold": "g-conf", "questions": "q-conf", "prompts": "p"}},
    )
    version, entry = declared_protocol(tmp_path, "c", "g-conf")
    assert version == "v3"
    assert entry["questions"] == "q-conf"


def test_undeclared_pair_is_refused(tmp_path):
    _config(tmp_path, "v2", {"siconfi": {"corpus": "c", "gold": "g", "prompts": "p"}})
    with pytest.raises(ProtocolMismatchError):
        declared_domain(tmp_path, "c", "outro")


def test_question_set_follows_the_declared_version(tmp_path, monkeypatch):
    base = tmp_path / "questions"
    for version, qid in (("siconfi-v1", "OLD"), ("siconfi-conf", "NEW")):
        (base / version).mkdir(parents=True)
        (base / version / "questions.json").write_text(json.dumps([{"id": qid}]), encoding="utf-8")
    monkeypatch.setattr(siconfi, "QUESTIONS_ROOT", base)
    monkeypatch.delenv("EG_SICONFI_QUESTIONS", raising=False)
    assert siconfi.questions()[0]["id"] == "OLD"
    monkeypatch.setenv("EG_SICONFI_QUESTIONS", "siconfi-conf")
    assert siconfi.questions()[0]["id"] == "NEW"


def test_another_seed_gives_another_question_set():
    first = generate_questions(ROWS, SEED)
    second = generate_questions(ROWS, SEED + 1)
    assert [q["id"] for q in first] == [q["id"] for q in second]
    assert [q["parameters"] for q in first] != [q["parameters"] for q in second]
