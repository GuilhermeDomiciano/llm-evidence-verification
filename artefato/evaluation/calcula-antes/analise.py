"""Análise da rodada v4, escrita antes de medir. Só leitura, sem modelo.

    uv run python evaluation/calcula-antes/analise.py           # rodada v4
    uv run python evaluation/calcula-antes/analise.py ensaio    # v3 já vista + CF perfeito

O ensaio usa as rodadas v3 reaplicadas (d160) em H1 e H2. Em H3 ele só prova que
o cálculo roda: compara o CF perfeito consigo mesmo e tem de dar p = 1.
"""
import json
import os
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
REHEARSAL = sys.argv[1:] == ["ensaio"]
VERSION = "siconfi-conf" if REHEARSAL else "siconfi-final"
os.environ["EG_SICONFI_QUESTIONS"] = VERSION
sys.path.insert(0, str(ROOT / "revisao-2026-12"))
import numeros  # noqa: E402
import sensibilidade  # noqa: E402

MODELS = {
    "qwen7b": "qwen2.5-7b", "sonnet": "claude-sonnet-5-5", "opus": "claude-opus-5-5",
    "granite8b": "granite3.3-8b", "qwen14b": "qwen2.5-14b",
}
ALPHA = 0.05 / len(MODELS)
REPEATED = {
    "FIN-TOT-004", "FIN-TOT-007", "FIN-TOT-017", "FIN-TOT-019", "FIN-TOT-020",
    "FIN-ADV-004", "FIN-ADV-009",
}


def paired(table: dict) -> dict:
    return sensibilidade.analyse(table, random.Random(sensibilidade.SEED))


def h1(table: dict) -> dict:
    result = paired(table)
    pos = result["questions_positive"]
    result["confirmada"] = pos["L2"] < pos["L1"] and result["mcnemar_exact_p"] < ALPHA
    return result


def delivered(records: list[dict]) -> dict[str, bool]:
    out: dict[str, bool] = {}
    for r in records:
        if r["category"] != "adversarial":
            q = r["question_id"]
            out[q] = out.get(q, True) and bool(r["outcome"]["delivered_gold_value"])
    return out


def h3(cf: list[dict], l2: list[dict], exclude: set[str]) -> dict:
    a, b = delivered(cf), delivered(l2)
    # analyse() espera as chaves L1 e L2: aqui L1 = CF e L2 = L2
    result = paired({q: {"L1": [a[q]], "L2": [b[q]]} for q in a if q not in exclude})
    result["chaves"] = "L1 = CF, L2 = L2"
    result["difere"] = result["mcnemar_exact_p"] < ALPHA
    return result


def analyse_model(short: str, model: str) -> dict:
    name = f"v3-siconfi-{short}-d160" if REHEARSAL else f"v4-siconfi-{short}"
    folder = ROOT / "confirmatoria" / "regua-b" if REHEARSAL else HERE / "regua-b"
    if not (ROOT / "runs" / name / "records.jsonl").exists():
        return {"rodada": name, "estado": "não medida"}
    run = numeros.Run(name, "siconfi-v1", VERSION, f"audits/runs/{name}", short, "SICONFI")
    with numeros.cached_corpus_years():
        v2, v21 = numeros.per_record(run, "v2"), numeros.per_record(run, "v2.1")
    table = sensibilidade.per_question(run, v2)
    l2 = [r for r in run.records if r["condition"] == "L2"]
    ruler_b = folder / f"{name}.jsonl"
    if not ruler_b.exists():
        return {"rodada": name, "estado": "falta a régua independente"}
    rows = {r["run_id"]: r for r in map(json.loads, ruler_b.read_text("utf-8").splitlines())}
    unflagged = {
        "original": sum(v21[r["run_id"]]["unsupported_unmarked_rate"] == 1.0 for r in l2),
        "independente": sum(rows[r["run_id"]]["sem_fonte_sem_marca"] for r in l2),
    }
    out = {
        "rodada": name,
        "estado": "concluída",
        "H1": h1(table),
        "H1_sem_repetidas": h1({q: v for q, v in table.items() if q not in REPEATED}),
        "H2": {"L2_sem_marca": unflagged, "vale": not any(unflagged.values())},
    }
    cf_path = HERE / "registros" / ("ensaio.jsonl" if REHEARSAL else f"{model}.jsonl")
    if cf_path.exists():
        cf = numeros.read_jsonl(cf_path)
        other = cf if REHEARSAL else l2
        out["H3"] = h3(cf, other, set())
        out["H3_sem_repetidas"] = h3(cf, other, REPEATED)
    return out


def main() -> int:
    result = {m: analyse_model(m, name) for m, name in MODELS.items()}
    out = HERE / ("ensaio.json" if REHEARSAL else "resultado.json")
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for m, r in result.items():
        if r["estado"] != "concluída":
            print(m, r["estado"])
            continue
        print(m, "H1", r["H1"]["questions_positive"], round(r["H1"]["mcnemar_exact_p"], 4),
              r["H1"]["confirmada"], "| H2", r["H2"], "| H3",
              r.get("H3", {}).get("mcnemar_exact_p"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
