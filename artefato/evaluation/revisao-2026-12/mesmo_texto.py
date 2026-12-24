"""Conferência de L2 aplicada ao texto de L1: mesmo texto, com e sem conferência.

*Post hoc* (23/12/2026, D-166). Nos modelos hospedados, L1 e L2 são gerações
independentes, e a diferença entre os braços mistura a conferência com a
variação entre gerações. Aqui a resposta bruta gravada de L1 passa pela
governança, sem chamar modelo, e é comparada com ela mesma sem governança.

Uso (dentro de `artefato/`):

    uv run python evaluation/revisao-2026-12/mesmo_texto.py principal <saida>
    uv run python evaluation/revisao-2026-12/mesmo_texto.py confirmatoria <saida>

`principal` lê as dez combinações `v2-*-d148`; `confirmatoria`, as cinco `v3-*`.
Para usar a governança congelada antes da rodada confirmatória, rode com
PYTHONPATH apontando para o `src` do commit f69aaa5 (`git archive`). O código
usado é registrado pelo hash dos arquivos em `governanca_sha256`.
As trilhas vão para um diretório temporário; nada gravado é alterado.
"""

import hashlib
import json
import os
import random
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
MODE = sys.argv[1] if len(sys.argv) > 1 else "principal"
if MODE == "confirmatoria":
    os.environ["EG_SICONFI_QUESTIONS"] = "siconfi-conf"

import numeros  # noqa: E402
import sensibilidade  # noqa: E402

import evidence_governance  # noqa: E402
from evidence_governance.evaluation.arms import run_l2  # noqa: E402
from evidence_governance.evaluation.baselines import _record  # noqa: E402

KEYS = {
    "v2": ("unsupported_value_rate", "gold_value_delivery_rate", "undue_refusal_rate"),
    "v2.1": ("unexplained_value_rate", "unsupported_unmarked_rate"),
}


class Recorded:
    """Devolve a resposta já gravada."""

    def __init__(self, answer: str) -> None:
        self.answer = answer

    def generate(self, question: str, evidences: list[object]) -> str:
        return self.answer


def specs() -> list[tuple]:
    if MODE == "principal":
        return sensibilidade.d148_specs()
    return [
        (f"v3-siconfi-{m}", "siconfi-v1", "siconfi-conf", f"audits/runs/v3-siconfi-{m}", m, "SICONFI")
        for m in ("qwen7b", "sonnet", "opus", "granite8b", "qwen14b")
    ]


def one(spec: tuple) -> tuple[str, dict]:
    run = numeros.Run(*spec)
    questions = {str(q["id"]): q for q in run.questions}
    gold = {str(g["question_id"]): g for g in run.gold}
    l1 = [r for r in run.records if r["condition"] == "L1"]
    raw_l2 = {
        (r["question_id"], r["repetition"]): r["raw_answer"]
        for r in run.records
        if r["condition"] == "L2"
    }
    governed = []
    with tempfile.TemporaryDirectory() as tmp:
        for r in l1:
            q = questions[r["question_id"]]
            arm = run_l2(
                str(q["question"]),
                run.corpus,
                Recorded(str(r["raw_answer"])),
                Path(tmp) / f"{r['run_id']}.jsonl",
                top_k=20,
            )
            if arm.retrieved_evidence_ids != r["retrieved_evidence_ids"]:
                raise SystemExit(f"recuperação diferente da gravada: {r['run_id']}")
            governed.append(
                _record(arm, q, gold[r["question_id"]], int(r["repetition"]), run.values, run.pack)
            )
    own = [r for r in run.records if r["condition"] == "L2"]
    # Controle: quando o texto de L1 é igual ao de L2, a governança refeita tem
    # de dar a mesma saída que a gravada em L2.
    shown_l2 = {(r["question_id"], r["repetition"]): r["rendered_answer"] for r in own}
    same = [
        g
        for g in governed
        if raw_l2[(g["question_id"], g["repetition"])] == g["raw_answer"]
    ]
    out: dict = {
        "textos_iguais_L1_L2": len(same),
        "destes_saida_igual_a_gravada": sum(
            g["rendered_answer"] == shown_l2[(g["question_id"], g["repetition"])] for g in same
        ),
        "contagens": {},
    }
    flags = {}
    with numeros.cached_corpus_years():
        for label, records in (("L1", l1), ("L2_sobre_L1", governed), ("L2_proprio", own)):
            run.records = records
            for version, keys in KEYS.items():
                per = numeros.per_record(run, version)
                flags[(label, version)] = {
                    (r["question_id"], str(r["repetition"])): per[r["run_id"]] for r in records
                }
                for key in keys:
                    values = [x.get(key) for x in per.values() if x.get(key) is not None]
                    out["contagens"].setdefault(label, {})[key] = [
                        sum(v == 1.0 for v in values),
                        len(values),
                    ]
    for other in ("L2_sobre_L1", "L2_proprio"):
        table: dict = {}
        for label, arm in (("L1", "L1"), (other, "L2")):
            for (question, _), row in flags[(label, "v2")].items():
                table.setdefault(question, {"L1": [], "L2": []})[arm].append(
                    row["unsupported_value_rate"] == 1.0
                )
        out[f"L1_contra_{other}"] = sensibilidade.analyse(table, random.Random(sensibilidade.SEED))
    return run.name, out


def main() -> int:
    src = Path(evidence_governance.__file__).resolve().parent
    digest = hashlib.sha256()
    for path in sorted(src.rglob("*.py")):
        digest.update(path.relative_to(src).as_posix().encode() + b"\0" + path.read_bytes())
    with ProcessPoolExecutor(4) as pool:
        runs = dict(pool.map(one, specs()))
    data = {"post_hoc": True, "modo": MODE, "governanca_sha256": digest.hexdigest(), "runs": runs}
    text = json.dumps(data, ensure_ascii=False, indent=1, sort_keys=True) + "\n"
    Path(sys.argv[2]).write_text(text, encoding="utf-8")
    print("governança:", src)
    for name, r in runs.items():
        print(name, "iguais", r["textos_iguais_L1_L2"], r["destes_saida_igual_a_gravada"], r["contagens"])
        for k in ("L1_contra_L2_sobre_L1", "L1_contra_L2_proprio"):
            a = r[k]
            print("  ", k, a["paired_2x2"], round(a["mcnemar_exact_p"], 6),
                  round(100 * a["diff_L1_minus_L2"], 1), [round(100 * x, 1) for x in a["bootstrap_ci95"]])
    return 0


if __name__ == "__main__":
    sys.exit(main())
