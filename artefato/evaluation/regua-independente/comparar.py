"""Comparação entre a régua A (do artefato) e a régua B (independente), D-159.

Lê os registros das dez rodadas da matriz e as saídas congeladas da régua B em
`saida/`. Para a régua A usa o código do artefato como ele está hoje (v2 e
v2.1). Determinístico, só leitura, sem chamada a modelo.

Uso (dentro de `artefato/`):

    uv run python evaluation/regua-independente/comparar.py

Escreve `comparacao.json`, `comparacao.md` e `divergencias.jsonl` (uma linha
por execução em que A v2.1 e B discordam na métrica principal).
"""

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "revisao-2026-12"))

import numeros  # noqa: E402
from evidence_governance.evaluation import metrics_v2  # noqa: E402
from evidence_governance.evaluation.metrics_v21 import asserted_values_v21  # noqa: E402

ARMS = ("L1", "L2")
# "b2": mesma régua B congelada, com as perguntas sem o parâmetro `claimed_value` (ver LEITURA.md).
VARIANT = sys.argv[1] if len(sys.argv) > 1 else ""
SAIDA = "saida-b2" if VARIANT == "b2" else "saida"
SUFFIX = "-b2" if VARIANT == "b2" else ""
RUNS = [r for r in numeros.RUNS if r[0] != "v1"]


def kappa(a: list[bool], b: list[bool]) -> float | None:
    n = len(a)
    agree = sum(x == y for x, y in zip(a, b, strict=True)) / n
    pa, pb = sum(a) / n, sum(b) / n
    chance = pa * pb + (1 - pa) * (1 - pb)
    return None if chance == 1 else (agree - chance) / (1 - chance)


def main() -> None:
    table, divergences, all_a, all_b, unmarked_a, unmarked_b = [], [], [], [], [], []
    for spec in RUNS:
        run = numeros.Run(*spec)
        with numeros.cached_corpus_years():
            v2 = numeros.per_record(run, "v2")
            v21 = numeros.per_record(run, "v2.1")
            years = metrics_v2.corpus_years(run.corpus, run.pack)
        b = {
            row["run_id"]: row
            for row in (
                json.loads(line)
                for line in (HERE / SAIDA / f"{run.name}.jsonl").read_text("utf-8").splitlines()
            )
        }
        questions = {str(q["id"]): q for q in run.questions}
        for arm in ARMS:
            records = [r for r in run.records if r["condition"] == arm]
            ids = [r["run_id"] for r in records]
            a_flags = [v21[i]["unsupported_value_rate"] == 1.0 for i in ids]
            b_flags = [bool(b[i]["tem_sem_fonte"]) for i in ids]
            a_un = [v21[i]["unsupported_unmarked_rate"] == 1.0 for i in ids]
            b_un = [bool(b[i]["sem_fonte_sem_marca"]) for i in ids]
            all_a += a_flags
            all_b += b_flags
            unmarked_a += a_un
            unmarked_b += b_un
            table.append(
                {
                    "rodada": run.name,
                    "modelo": run.model,
                    "dominio": run.domain,
                    "braco": arm,
                    "n": len(ids),
                    "A_v2": sum(v2[i]["unsupported_value_rate"] == 1.0 for i in ids),
                    "A_v21": sum(a_flags),
                    "B": sum(b_flags),
                    "A_v21_sem_marca": sum(a_un),
                    "B_sem_marca": sum(b_un),
                    "concordam": sum(x == y for x, y in zip(a_flags, b_flags, strict=True)),
                    "so_A": sum(x and not y for x, y in zip(a_flags, b_flags, strict=True)),
                    "so_B": sum(y and not x for x, y in zip(a_flags, b_flags, strict=True)),
                }
            )
            for record, x, y in zip(records, a_flags, b_flags, strict=True):
                if x == y:
                    continue
                question = questions[str(record["question_id"])]
                text = str(record["rendered_answer"])
                a_values = asserted_values_v21(text, question, run.pack, years)
                divergences.append(
                    {
                        "rodada": run.name,
                        "run_id": record["run_id"],
                        "quem_acusa": "A" if x else "B",
                        "A_sem_fonte": sorted({v for v in a_values if v not in run.values}),
                        "B_sem_fonte": b[record["run_id"]]["sem_fonte"],
                        "pergunta": question["question"],
                        "texto": text,
                    }
                )
    summary = {
        "execucoes": len(all_a),
        "concordancia": sum(x == y for x, y in zip(all_a, all_b, strict=True)) / len(all_a),
        "kappa_principal": kappa(all_a, all_b),
        "divergencias": len(divergences),
        "so_A": sum(1 for d in divergences if d["quem_acusa"] == "A"),
        "so_B": sum(1 for d in divergences if d["quem_acusa"] == "B"),
        "sem_marca_L2": {
            "A": sum(r["A_v21_sem_marca"] for r in table if r["braco"] == "L2"),
            "B": sum(r["B_sem_marca"] for r in table if r["braco"] == "L2"),
            "n": sum(r["n"] for r in table if r["braco"] == "L2"),
        },
        "sem_marca_concordancia": sum(x == y for x, y in zip(unmarked_a, unmarked_b, strict=True))
        / len(unmarked_a),
    }
    (HERE / f"comparacao{SUFFIX}.json").write_text(
        json.dumps({"resumo": summary, "tabela": table}, ensure_ascii=False, indent=2) + "\n", "utf-8"
    )
    (HERE / f"divergencias{SUFFIX}.jsonl").write_text(
        "".join(json.dumps(d, ensure_ascii=False) + "\n" for d in divergences), "utf-8"
    )
    lines = [
        "# Régua A x régua B: número sem fonte exibido",
        "",
        f"Execuções: {summary['execucoes']} (L1 e L2 das dez rodadas). Concordância: "
        f"{100 * summary['concordancia']:.1f} %; kappa de Cohen: {summary['kappa_principal']:.3f}. "
        f"Divergências: {summary['divergencias']} (só A acusa: {summary['so_A']}; só B acusa: {summary['so_B']}).",
        "",
        f"Leitura sem marca em L2: A {summary['sem_marca_L2']['A']} e B {summary['sem_marca_L2']['B']} "
        f"de {summary['sem_marca_L2']['n']} execuções.",
        "",
        "| Rodada | Braço | A v2 | A v2.1 | B | só A | só B | sem marca A | sem marca B |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for r in table:
        lines.append(
            f"| {r['rodada']} | {r['braco']} | {r['A_v2']} | {r['A_v21']} | {r['B']} | {r['so_A']} | {r['so_B']} "
            f"| {r['A_v21_sem_marca']} | {r['B_sem_marca']} |"
        )
    (HERE / f"comparacao{SUFFIX}.md").write_text("\n".join(lines).replace(".", ",", 0) + "\n", "utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
