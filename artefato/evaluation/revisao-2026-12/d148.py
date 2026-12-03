"""Antes e depois da D-148 (A4: separadores; A5: conta errada na frase).

Determinístico, só leitura, sem chamada a modelo de linguagem. Compara, para
cada uma das dez rodadas da matriz v2:

- antes: as métricas v2 e v2.1 gravadas da rodada de origem
  (`evaluation/metrics-v21/<origem>.json`, código anterior à D-148);
- só a aferição nova: as mesmas respostas exibidas da rodada de origem, lidas
  com a regra de números corrigida (efeito de A4 na métrica, sem governança
  nova);
- depois: a rodada reaplicada `<rodada>-d148` (governança corrigida) com a
  métrica corrigida.

E conta, frase a frase no braço L2, quantas frases mudaram de decisão
(verificada, marcada, retida) e por quê: A5 quando a trilha nova registra
"conta errada na própria frase", A4 quando a frase tem um valor com
separadores fora do padrão brasileiro, "outra" no resto.

Uso (dentro de `artefato/`):

    uv run python evaluation/revisao-2026-12/d148.py

Escreve `d148.json` ao lado deste arquivo.
"""

import json
import re
from collections import Counter
from pathlib import Path

from evidence_governance.cli import metrics_side_by_side
from evidence_governance.numbers import GROUPED_AMOUNT

HERE = Path(__file__).resolve().parent
ARTEFATO = HERE.parents[1]
ROOT = ARTEFATO / "evaluation"

# origem, reaplicada, corpus, gabarito
RUNS = [
    ("v2-internacoes-qwen7b", "v2-internacoes-qwen7b-d148", "v2", "v1"),
    ("v2-siconfi-qwen7b", "v2-siconfi-qwen7b-d148", "siconfi-v1", "siconfi-v1"),
    ("v2-internacoes-sonnet-d137", "v2-internacoes-sonnet-d148", "v2", "v1"),
    ("v2-siconfi-sonnet-d137", "v2-siconfi-sonnet-d148", "siconfi-v1", "siconfi-v1"),
    ("v2-internacoes-qwen14b", "v2-internacoes-qwen14b-d148", "v2", "v1"),
    ("v2-siconfi-qwen14b", "v2-siconfi-qwen14b-d148", "siconfi-v1", "siconfi-v1"),
    ("v2-internacoes-opus", "v2-internacoes-opus-d148", "v2", "v1"),
    ("v2-siconfi-opus", "v2-siconfi-opus-d148", "siconfi-v1", "siconfi-v1"),
    ("v2-internacoes-granite8b", "v2-internacoes-granite8b-d148", "v2", "v1"),
    ("v2-siconfi-granite8b", "v2-siconfi-granite8b-d148", "siconfi-v1", "siconfi-v1"),
]
FOREIGN = re.compile(rf"(?<![\d.,]){GROUPED_AMOUNT}(?!\d)(?![.,]\d)")
BRAZILIAN = re.compile(r"\d{1,3}(?:\.\d{3})+,\d{2}")
ARITHMETIC = "conta errada na própria frase"
RATES = (
    "unsupported_value_rate",
    "unsupported_incorrect_rate",
    "gold_value_delivery_rate",
    "undue_refusal_rate",
)


def foreign_values(text: str) -> list[str]:
    """Valores agrupados que não estão na notação brasileira."""
    return [m.group() for m in FOREIGN.finditer(text) if not BRAZILIAN.fullmatch(m.group())]


def records(run: str) -> dict[str, dict[str, object]]:
    path = ROOT / "runs" / run / "records.jsonl"
    rows = [json.loads(line) for line in path.read_text("utf-8").splitlines() if line]
    return {str(row["run_id"]): row for row in rows}


def decision(claim: dict[str, object]) -> str:
    if claim["blocked"]:
        return "retida"
    return "marcada" if claim["marked_unverified"] else "verificada"


def rationales(audit_path: str) -> dict[str, str]:
    out = {}
    for line in (ARTEFATO / audit_path).read_text("utf-8").splitlines():
        event = json.loads(line)
        if event["event_type"] == "claim_decided":
            out[str(event["payload"]["claim_id"])] = str(event["payload"]["rationale"])
    return out


def arm_rates(metrics: dict[str, object], arm: str) -> dict[str, object]:
    per_arm = metrics["per_arm"][arm]  # type: ignore[index]
    return {key: per_arm.get(key) for key in (*RATES, "retained_claims", "retained_correct_claims")}


def summary(metrics: dict[str, object]) -> dict[str, object]:
    return {
        version: {arm: arm_rates(metrics[key], arm) for arm in ("L1", "L2")}  # type: ignore[arg-type]
        for version, key in (("v2", "metrics_v2"), ("v2.1", "metrics_v21"))
    }


def sentence_changes(source: str, target: str) -> dict[str, object]:
    before, after = records(source), records(target)
    assert before.keys() == after.keys()
    causes: Counter[str] = Counter()
    transitions: Counter[str] = Counter()
    arithmetic_fired = 0
    examples: list[dict[str, str]] = []
    raw_differs = sum(before[r]["raw_answer"] != after[r]["raw_answer"] for r in before)
    split_differs = 0
    retrieval_differs = sum(
        before[r]["retrieved_evidence_ids"] != after[r]["retrieved_evidence_ids"] for r in before
    )
    l1_foreign = sum(
        bool(foreign_values(str(row["raw_answer"])))
        for row in before.values()
        if row["condition"] == "L1"
    )
    l2_foreign = sum(
        bool(foreign_values(str(row["raw_answer"])))
        for row in before.values()
        if row["condition"] == "L2"
    )
    for run_id, old in before.items():
        if old["condition"] != "L2":
            continue
        new = after[run_id]
        old_claims, new_claims = old["claims"], new["claims"]
        if [c["text"] for c in old_claims] != [c["text"] for c in new_claims]:
            split_differs += 1
            continue
        why = rationales(str(new["audit_path"]))
        for old_claim, new_claim in zip(old_claims, new_claims, strict=True):
            fired = why.get(str(new_claim["claim_id"]), "").startswith(ARITHMETIC)
            arithmetic_fired += fired
            was, now = decision(old_claim), decision(new_claim)
            if was == now:
                continue
            text = str(new_claim["text"])
            cause = "A5" if fired else ("A4" if foreign_values(text) else "outra")
            causes[cause] += 1
            transitions[f"{was} -> {now} ({cause})"] += 1
            examples.append(
                {"run_id": run_id, "cause": cause, "from": was, "to": now, "text": text}
            )
    return {
        "raw_answers_differ": raw_differs,
        "retrieval_differs": retrieval_differs,
        "l2_split_differs": split_differs,
        "l1_answers_with_foreign_values": l1_foreign,
        "l2_answers_with_foreign_values": l2_foreign,
        "l2_sentences_with_wrong_arithmetic": arithmetic_fired,
        "l2_sentences_changed": dict(causes),
        "transitions": dict(transitions),
        "examples": examples,
    }


def main() -> None:
    result = {}
    for source, target, corpus, gold in RUNS:
        stored = json.loads((ROOT / "metrics-v21" / f"{source}.json").read_text("utf-8"))
        metric_only = metrics_side_by_side(ROOT, source, corpus, gold)
        after = json.loads((ROOT / "metrics-v21" / f"{target}.json").read_text("utf-8"))
        result[target] = {
            "source": source,
            "before": summary(stored),
            "metric_only": summary(metric_only),
            "after": summary(after),
            "sentences": sentence_changes(source, target),
        }
    out = HERE / "d148.json"
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", "utf-8")
    print(f"ESCRITO: {out}")


if __name__ == "__main__":
    main()
