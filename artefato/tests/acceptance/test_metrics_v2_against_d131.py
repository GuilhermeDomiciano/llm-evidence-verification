"""The v2 metrics, applied read-only to the frozen v1 records, reproduce D-131.

D-131 audited the v1 runs by hand: L1 showed a number without source in 12 of
180 runs, 3 of them with a wrong value and 9 with a correct computation or the
echo of the question's false premise; L2 retained 18 sentences, 15 correct.
The program must arrive at the same counts, or the v2 rules are not the rules
the thesis describes. Nothing is written: v1 stays as published.
"""

import json
from pathlib import Path

from evidence_governance.corpus import load_corpus
from evidence_governance.domains import get_pack
from evidence_governance.evaluation.baselines import corpus_values
from evidence_governance.evaluation.metrics_v2 import summarize
from evidence_governance.evaluation.questions import question_inventory

EVALUATION = Path(__file__).parents[2] / "evaluation"


def test_v2_metrics_reproduce_the_manual_audit_of_d131() -> None:
    corpus = load_corpus(EVALUATION / "corpus" / "v1" / "manifest.json")
    gold = [
        json.loads(line)
        for line in (EVALUATION / "gold" / "v1" / "gold.jsonl")
        .read_text(encoding="utf-8")
        .splitlines()
    ]
    records = [
        json.loads(line)
        for line in (EVALUATION / "runs" / "v1" / "records.jsonl")
        .read_text(encoding="utf-8")
        .splitlines()
    ]
    arms = summarize(
        records, gold, question_inventory(), corpus_values(corpus), get_pack("internacoes"), corpus
    )["per_arm"]

    def runs(arm: str, metric: str) -> int:
        return round(arms[arm][metric] * arms[arm]["runs"])

    assert runs("L1", "unsupported_value_rate") == 12
    assert runs("L1", "unsupported_incorrect_rate") == 3
    assert runs("L1", "unsupported_correct_rate") == 9
    assert runs("L2", "unsupported_value_rate") == 0
    assert arms["L2"]["retained_claims"] == 18
    assert arms["L2"]["retained_correct_claims"] == 15
