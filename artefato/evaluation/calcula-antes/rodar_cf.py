"""Braço comparador que calcula antes (CF), rodada v4. Retomável.

    uv run python evaluation/calcula-antes/rodar_cf.py qwen2.5-7b
    uv run python evaluation/calcula-antes/rodar_cf.py ensaio

O modelo escreve o plano, o código calcula na tabela congelada e o modelo redige.
`ensaio` não chama modelo: um planejador perfeito, montado a partir dos parâmetros
da pergunta, prova que o caminho roda e que o gabarito é alcançável. O resultado
do ensaio não é resultado do comparador.
"""
import csv
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
VERSION = "siconfi-final"
os.environ["EG_SICONFI_QUESTIONS"] = VERSION

from evidence_governance.corpus import load_corpus  # noqa: E402
from evidence_governance.domains import get_pack  # noqa: E402
from evidence_governance.evaluation.arms import ArmRun  # noqa: E402
from evidence_governance.evaluation.baselines import _record, corpus_values  # noqa: E402
from evidence_governance.evaluation.compute_first import run_compute_first  # noqa: E402
from evidence_governance.generators import generator_for  # noqa: E402

REPETITIONS = 3


class PlanejadorPerfeito:
    """Dublê do ensaio: conhece os parâmetros, que o braço real nunca vê."""

    def __init__(self) -> None:
        self.question: dict = {}
        self.last_call = {"backend": "ensaio", "model": "ensaio"}

    def _call(self, instruction: str, message: str) -> str:
        if message.startswith("FATO: "):
            return message.split("\n", 1)[0].removeprefix("FATO: ")
        p, kind = self.question["parameters"], self.question["query_kind"]
        plan = {"coluna": p.get("column", "liquidado"), "funcao": p.get("funcao")}
        if kind == "annual_total":
            plan |= {"operacao": "total_ano", "ano": p["year"]}
        elif kind == "function_difference":
            plan |= {"operacao": "diferenca", "ano": p["left_year"], "ano_final": p["right_year"]}
        elif kind in ("causality", "projection"):
            plan = {"operacao": "sem_dado"}
        else:
            plan |= {"operacao": "celula", "ano": p["year"]}
        return json.dumps(plan, ensure_ascii=False)


def replay(path: Path) -> ArmRun | None:
    if not path.is_file():
        return None
    for line in path.read_text(encoding="utf-8").splitlines():
        event = json.loads(line)
        if event["event_type"] == "answer_generated":
            answer = str(event["payload"]["answer"])
            return ArmRun("CF", answer, answer, [], [], event["payload"]["latency_ms"], path)
    return None


def main(model: str) -> int:
    corpus = load_corpus(ROOT / "corpus" / "siconfi-v1" / "manifest.json")
    table = ROOT / "corpus" / "siconfi-v1" / "despesa_funcao_anual.csv"
    with table.open(encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream, delimiter=";"))
    pack = get_pack(corpus.domain)
    questions = {str(q["id"]): q for q in pack.questions()}
    gold = [
        json.loads(line)
        for line in (ROOT / "gold" / VERSION / "gold.jsonl").read_text("utf-8").splitlines()
    ]
    rehearsal = model == "ensaio"
    generator = PlanejadorPerfeito() if rehearsal else generator_for(ROOT, model, "v2/siconfi")
    trails = ROOT.parent / "audits" / "runs" / f"v4-cf-{model}"
    values, records = corpus_values(corpus), []
    for entry in gold:
        question = questions[str(entry["question_id"])]
        if rehearsal:
            generator.question = question
        for repetition in range(1, REPETITIONS + 1):
            path = trails / f"{entry['question_id']}-CF-{repetition}.jsonl"
            run = replay(path)
            if run is None:
                path.unlink(missing_ok=True)
                run = run_compute_first(
                    str(question["question"]), rows, generator, path, corpus.corpus_id
                )
            records.append(_record(run, question, entry, repetition, values, pack))
    out = HERE / "registros" / f"{model}.jsonl"
    out.parent.mkdir(exist_ok=True)
    out.write_text(
        "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in records), encoding="utf-8"
    )
    delivered = [r["outcome"]["delivered_gold_value"] for r in records if r["category"] != "adversarial"]
    print(f"{model}: {len(records)} execuções; gabarito em {sum(delivered)} de {len(delivered)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1]))
