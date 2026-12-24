"""Análise de sensibilidade por pergunta, L1 x L2 (plano de pontos fracos A1, A2, A8).

Declarada *post hoc* (D-148): não substitui a análise principal por execução,
fica ao lado dela. Determinístico, só leitura, sem chamada a modelo de
linguagem. Reaproveita de `numeros.py` a lista de rodadas e o cálculo por
registro (`per_record`), isto é, a métrica do artefato aplicada a cada
execução isolada, para "número sem fonte exibido" (`unsupported_value_rate`)
nas métricas v2 (principal) e v2.1.

Uso (dentro de `artefato/`):

    uv run python evaluation/revisao-2026-12/sensibilidade.py

Para cada uma das 10 rodadas da matriz v2:

(a) agregação por pergunta: a pergunta é positiva num braço se alguma das 3
    repetições exibiu número sem fonte. Tabela 2x2 pareada L1 x L2 e teste de
    McNemar exato (binomial nos pares discordantes, p = 0,5), p bilateral.
(b) *bootstrap* por pergunta: reamostra perguntas com reposição (10.000
    réplicas, semente 42); todas as repetições da pergunta, nos dois braços,
    vão juntas. Estatística: diferença L1 - L2 na proporção de execuções com
    número sem fonte. IC 95 % percentil.

A8: limite superior de Wilson 95 % para 0 promoções falsas em 8.

Escreve `sensibilidade.json` e `sensibilidade.md` ao lado deste arquivo.

Com o argumento `d148`, faz a mesma análise sobre as rodadas reaplicadas
`<rodada>-d148` (governança e régua corrigidas, D-148) e escreve
`sensibilidade-d148.json` e `sensibilidade-d148.md`, sem tocar nos arquivos
originais (D-155).
"""

import json
import math
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import numeros

KEY = "unsupported_value_rate"
VERSIONS = ("v2", "v2.1")
REPLICATES = 10_000
SEED = 42


def mcnemar_exact(b: int, c: int) -> float:
    """p bilateral do McNemar exato: binomial(b + c, 0,5), dobrando a cauda menor."""
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    tail = sum(math.comb(n, i) for i in range(k + 1)) / 2**n
    return min(1.0, 2 * tail)


def percentile(sorted_values: list[float], q: float) -> float:
    """Percentil com interpolação linear (mesmo critério do `numpy.percentile` padrão)."""
    pos = (len(sorted_values) - 1) * q
    lo = math.floor(pos)
    hi = math.ceil(pos)
    return sorted_values[lo] + (sorted_values[hi] - sorted_values[lo]) * (pos - lo)


def per_question(run, flags: dict) -> dict[str, dict[str, list[bool]]]:
    """pergunta -> braço -> lista de positivos por repetição."""
    out: dict[str, dict[str, list[bool]]] = {}
    for record in run.records:
        arm = record["condition"]
        if arm not in ("L1", "L2"):
            continue
        value = flags[record["run_id"]].get(KEY)
        if value is None:
            continue
        out.setdefault(record["question_id"], {"L1": [], "L2": []})[arm].append(value == 1.0)
    return out


def analyse(table: dict[str, dict[str, list[bool]]], rng: random.Random) -> dict:
    questions = sorted(table)
    a = b = c = d = 0  # a: L1+ L2+; b: L1+ L2-; c: L1- L2+; d: L1- L2-
    for q in questions:
        l1 = any(table[q]["L1"])
        l2 = any(table[q]["L2"])
        if l1 and l2:
            a += 1
        elif l1:
            b += 1
        elif l2:
            c += 1
        else:
            d += 1

    # por pergunta: (positivos L1, execuções L1, positivos L2, execuções L2)
    cells = [
        (sum(table[q]["L1"]), len(table[q]["L1"]), sum(table[q]["L2"]), len(table[q]["L2"]))
        for q in questions
    ]
    k1 = sum(x[0] for x in cells)
    n1 = sum(x[1] for x in cells)
    k2 = sum(x[2] for x in cells)
    n2 = sum(x[3] for x in cells)
    observed = k1 / n1 - k2 / n2

    diffs = []
    m = len(cells)
    for _ in range(REPLICATES):
        s1 = t1 = s2 = t2 = 0
        for _ in range(m):
            x = cells[rng.randrange(m)]
            s1 += x[0]
            t1 += x[1]
            s2 += x[2]
            t2 += x[3]
        diffs.append(s1 / t1 - s2 / t2)
    diffs.sort()
    low, high = percentile(diffs, 0.025), percentile(diffs, 0.975)
    return {
        "questions": m,
        "executions_per_arm": [n1, n2],
        "per_execution": {"L1": [k1, n1], "L2": [k2, n2]},
        "paired_2x2": {"L1+L2+": a, "L1+L2-": b, "L1-L2+": c, "L1-L2-": d},
        "questions_positive": {"L1": a + b, "L2": a + c},
        "mcnemar_exact_p": mcnemar_exact(b, c),
        "diff_L1_minus_L2": observed,
        "bootstrap_ci95": [low, high],
        "ci_excludes_zero": low > 0 or high < 0,
    }


def wilson_a8() -> dict:
    ci = numeros.wilson(0, 8)
    return {
        "k": 0,
        "n": 8,
        "wilson95": list(ci),
        "upper": ci[1],
        "criterion": 0.10,
        "passes": ci[1] <= 0.10,
        "min_n_zero_failures_upper_le_0_10": next(
            n for n in range(1, 1000) if numeros.wilson(0, n)[1] <= 0.10
        ),
    }


def fmt_p(p: float) -> str:
    if p < 0.0001:
        return "< 0,0001"
    return f"{p:.4f}".replace(".", ",")


def signed(x: float) -> str:
    return f"{100 * x:+.1f}".replace(".", ",")


def markdown(data: dict) -> str:
    lines = [
        "# Análise de sensibilidade por pergunta, L1 x L2 (*post hoc*, D-148)",
        "",
        (
            "Gerado por `artefato/evaluation/revisao-2026-12/sensibilidade.py`. Métrica: número sem "
            "fonte exibido (`unsupported_value_rate`). McNemar exato sobre a pergunta "
            "(positiva se alguma das 3 repetições foi positiva); *bootstrap* por pergunta "
            f"({REPLICATES} réplicas, semente {SEED}) da diferença L1 - L2 em pontos percentuais "
            "na proporção de execuções."
        ),
        "",
    ]
    for version in VERSIONS:
        lines += [
            f"## Métrica {version}",
            "",
            (
                "| Rodada | L1 exec. | L2 exec. | Perg. L1+ | Perg. L2+ | b (L1+ L2-) | c (L1- L2+) "
                "| McNemar p | L1 - L2 (p.p.) | IC 95 % bootstrap | Exclui 0? |"
            ),
            "|---|---|---|---|---|---|---|---|---|---|---|",
        ]
        for name, res in data["runs"].items():
            r = res[version]
            t = r["paired_2x2"]
            pe = r["per_execution"]
            lo, hi = r["bootstrap_ci95"]
            lines.append(
                f"| {name} | {pe['L1'][0]}/{pe['L1'][1]} | {pe['L2'][0]}/{pe['L2'][1]} "
                f"| {r['questions_positive']['L1']}/{r['questions']} "
                f"| {r['questions_positive']['L2']}/{r['questions']} "
                f"| {t['L1+L2-']} | {t['L1-L2+']} | {fmt_p(r['mcnemar_exact_p'])} "
                f"| {signed(r['diff_L1_minus_L2'])} | [{signed(lo)}; {signed(hi)}] "
                f"| {'sim' if r['ci_excludes_zero'] else 'não'} |"
            )
        lines.append("")
    a8 = data["a8"]
    lines += [
        "## A8: 0 promoções falsas em 8",
        "",
        (
            f"Wilson 95 % para 0/8: [{numeros.num(a8['wilson95'][0], 3)}; "
            f"{numeros.num(a8['upper'], 3)}]. Critério: limite superior <= 0,10. "
            f"Passa: {'sim' if a8['passes'] else 'não'}. Menor n com 0 falhas que passa: "
            f"{a8['min_n_zero_failures_upper_le_0_10']}."
        ),
    ]
    return "\n".join(lines)


def d148_specs() -> list[tuple]:
    """As dez rodadas da matriz com a governança e a régua corrigidas (D-148)."""
    out = []
    for name, corpus, gold, trails, model, domain in numeros.RUNS:
        if name == "v1":
            continue
        base = name.removesuffix("-d137")
        out.append((f"{base}-d148", corpus, gold, f"audits/runs/{base}-d148", model, domain))
    return out


def main() -> int:
    d148 = len(sys.argv) > 1 and sys.argv[1] == "d148"
    specs = d148_specs() if d148 else [spec for spec in numeros.RUNS if spec[0] != "v1"]
    runs = [numeros.Run(*spec) for spec in specs]
    if len(runs) != 10:
        raise SystemExit(f"esperadas 10 rodadas da matriz v2, vieram {len(runs)}")
    data: dict = {
        "generated_by": "artefato/evaluation/revisao-2026-12/sensibilidade.py",
        "post_hoc": True,
        "decision": "D-148",
        "metric": KEY,
        "bootstrap": {
            "replicates": REPLICATES,
            "seed": SEED,
            "unit": "pergunta",
            "ci": "percentil 95 %",
        },
        "inputs": {run.name: numeros.sha256(run.records_path) for run in runs},
        "runs": {},
    }
    with numeros.cached_corpus_years():
        for run in runs:
            data["runs"][run.name] = {"model": run.model, "domain": run.domain}
            for version in VERSIONS:
                flags = numeros.per_record(run, version)
                data["runs"][run.name][version] = analyse(
                    per_question(run, flags), random.Random(SEED)
                )
    data["a8"] = wilson_a8()

    stem = "sensibilidade-d148" if d148 else "sensibilidade"
    if d148:
        data["decision"] = "D-148 (rodadas reaplicadas), D-155"
    (HERE / f"{stem}.json").write_text(
        json.dumps(data, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8"
    )
    (HERE / f"{stem}.md").write_text(markdown(data) + "\n", encoding="utf-8")
    print(markdown(data))
    return 0


if __name__ == "__main__":
    sys.exit(main())
