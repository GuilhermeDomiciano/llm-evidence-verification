"""The frozen v1 measurement must rebuild, byte for byte, from its own trails.

This is the safety net for every refactor of the scope-A work: if the report
rebuilt from the frozen audit trails differs from the committed report, a
change altered a v1 number. The generator raises on any call, so the test can
never pass by quietly generating new answers.
"""

import json
import shutil
from pathlib import Path

from evidence_governance.corpus import load_corpus
from evidence_governance.evaluation.baselines import run_all_arms, summarize
from evidence_governance.evaluation.questions import question_inventory

ARTEFATO = Path(__file__).parents[2]
EVALUATION = ARTEFATO / "evaluation"


class ForbiddenGenerator:
    def generate(self, question: str, evidences: list[object]) -> str:
        raise AssertionError("a regressão não pode chamar o modelo")

    def generate_unconditioned(self, question: str) -> str:
        raise AssertionError("a regressão não pode chamar o modelo")


def test_v1_report_rebuilds_from_frozen_trails(tmp_path: Path) -> None:
    shutil.copytree(ARTEFATO / "audits" / "baselines", tmp_path / "trails")
    corpus = load_corpus(EVALUATION / "corpus" / "v1" / "manifest.json")
    gold = [
        json.loads(line)
        for line in (EVALUATION / "gold" / "v1" / "gold.jsonl")
        .read_text(encoding="utf-8")
        .splitlines()
    ]

    records = run_all_arms(
        corpus,
        gold,
        question_inventory(),
        ForbiddenGenerator(),
        tmp_path / "trails",
        repetitions=3,
        top_k=5,
        records_path=tmp_path / "records.jsonl",
    )

    rebuilt = json.dumps(summarize(records, gold), ensure_ascii=False, indent=2) + "\n"
    assert rebuilt == (EVALUATION / "runs" / "v1" / "report.json").read_text(encoding="utf-8")
    assert len(records) == 540
