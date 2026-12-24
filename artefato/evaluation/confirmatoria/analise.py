"""Análise da rodada confirmatória (protocolo v3, D-161).

Escrita e commitada ANTES da primeira execução da rodada. Julga H1 a H4 pelas
regras de `evaluation/protocol/v3-confirmatoria.md`, sem nenhuma escolha feita
depois dos dados. Determinística, só leitura, sem chamada a modelo.

Uso (dentro de `artefato/`):

    uv run python evaluation/confirmatoria/analise.py            # rodadas v3
    uv run python evaluation/confirmatoria/analise.py ensaio-v2   # ensaio nas rodadas v2

O modo `ensaio-v2` aplica o mesmo código às cinco rodadas SICONFI da v2 (já
vistas), só para provar que a análise roda de ponta a ponta e discrimina. O
resultado do ensaio não é resultado confirmatório.
"""

import json
import os
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "revisao-2026-12"))

MODE = sys.argv[1] if len(sys.argv) > 1 else "v3"
if MODE in ("v3", "v3-d160"):
    os.environ["EG_SICONFI_QUESTIONS"] = "siconfi-conf"

import numeros  # noqa: E402
import sensibilidade  # noqa: E402

ALPHA = 0.05
MODELS = ["qwen7b", "sonnet", "opus", "granite8b", "qwen14b"]  # ordem do protocolo
HOSTED = ("sonnet", "opus")
BONFERRONI = ALPHA / len(MODELS)
ERROR_GAP_LIMIT = 0.05
REPEATED = {"FIN-TOT-018", "FIN-CMP-010", "FIN-COM-005"}  # repetem perguntas da v2

if MODE == "v3":
    GOLD, RUN_OF = "siconfi-conf", {m: f"v3-siconfi-{m}" for m in MODELS}
    OUT = "resultado"
elif MODE == "v3-d160":
    # Reaplicação posterior (adendo D-161 de 06/12): as mesmas respostas da v3,
    # com a governança da D-160. Não substitui o resultado confirmatório.
    GOLD, RUN_OF = "siconfi-conf", {m: f"v3-siconfi-{m}-d160" for m in MODELS}
    OUT = "resultado-d160"
elif MODE == "ensaio-v2":
    GOLD = "siconfi-v1"
    RUN_OF = {m: f"v2-siconfi-{m}" for m in MODELS} | {"sonnet": "v2-siconfi-sonnet-d137"}
    OUT = "ensaio-v2"
else:
    raise SystemExit(f"modo desconhecido: {MODE}")


def wilson(k: int, n: int) -> list[float]:
    return list(numeros.wilson(k, n)) if hasattr(numeros, "wilson") else [None, None]


def ruler_b(run: str) -> dict[str, dict] | None:
    path = HERE / "regua-b" / f"{run}.jsonl"
    if not path.exists():
        return None
    return {
        row["run_id"]: row
        for row in (json.loads(line) for line in path.read_text(encoding="utf-8").splitlines())
    }


def count(run, flags, arm, key) -> list[int]:
    ids = [r["run_id"] for r in run.records if r["condition"] == arm]
    return [sum(1 for i in ids if flags[i].get(key) == 1.0), len(ids)]


def h1(run, flags, exclude=frozenset()) -> dict:
    table = sensibilidade.per_question(run, flags)
    table = {q: v for q, v in table.items() if q not in exclude}
    result = sensibilidade.analyse(table, random.Random(sensibilidade.SEED))
    pos = result["questions_positive"]
    result["confirmada"] = pos["L2"] < pos["L1"] and result["mcnemar_exact_p"] < BONFERRONI
    return result


def analyse_model(model: str) -> dict:
    name = RUN_OF[model]
    records = ROOT / "runs" / name / "records.jsonl"
    if not records.exists():
        return {"rodada": name, "estado": "não medida"}
    n = sum(1 for _ in records.open(encoding="utf-8"))
    if n != 540:
        return {"rodada": name, "estado": "incompleta", "execucoes": n}
    run = numeros.Run(name, "siconfi-v1", GOLD, f"audits/runs/{name}", model, "SICONFI")
    with numeros.cached_corpus_years():
        v2 = numeros.per_record(run, "v2")
        v21 = numeros.per_record(run, "v2.1")
    out = {"rodada": name, "estado": "concluída", "execucoes": n}
    out["H1"] = h1(run, v2)
    out["H1_sem_repetidas"] = h1(run, v2, REPEATED)
    k, total = count(run, v2, "L2", "unsupported_value_rate")
    out["H2"] = {"L2_sem_fonte": [k, total], "atingida": k == 0}
    unmarked_l1 = count(run, v21, "L1", "unsupported_unmarked_rate")
    unexplained_l1 = count(run, v21, "L1", "unexplained_value_rate")
    if model in HOSTED:
        a = unmarked_l1[0] >= 1
        b = unexplained_l1[0] / unexplained_l1[1] < ERROR_GAP_LIMIT
        out["H3"] = {
            "a_L1_sem_marca": unmarked_l1,
            "a_vale": a,
            "b_L1_inexplicado": unexplained_l1,
            "b_vale": b,
        }
    unmarked_a = count(run, v21, "L2", "unsupported_unmarked_rate")
    b_rows = ruler_b(name)
    if b_rows is None:
        unmarked_b = None
    else:
        ids = [r["run_id"] for r in run.records if r["condition"] == "L2"]
        unmarked_b = [sum(1 for i in ids if b_rows[i]["sem_fonte_sem_marca"]), len(ids)]
    out["H4"] = {
        "L2_sem_marca_regua_A": unmarked_a,
        "L2_sem_marca_regua_B": unmarked_b,
        "vale": unmarked_a[0] == 0 and (unmarked_b is not None and unmarked_b[0] == 0),
    }
    out["descritivo"] = {
        arm: {
            "sem_fonte_v2": count(run, v2, arm, "unsupported_value_rate"),
            "sem_fonte_v21": count(run, v21, arm, "unsupported_value_rate"),
            "inexplicado_v21": count(run, v21, arm, "unexplained_value_rate"),
            "sem_marca_v21": count(run, v21, arm, "unsupported_unmarked_rate"),
        }
        for arm in ("L1", "L2")
    }
    if b_rows is not None:
        for arm in ("L1", "L2"):
            ids = [r["run_id"] for r in run.records if r["condition"] == arm]
            out["descritivo"][arm]["sem_fonte_regua_B"] = [
                sum(1 for i in ids if b_rows[i]["tem_sem_fonte"]),
                len(ids),
            ]
    return out


def verdicts(per_model: dict) -> dict:
    done = {m: r for m, r in per_model.items() if r["estado"] == "concluída"}
    hosted_done = [m for m in HOSTED if m in done]
    return {
        "bonferroni_alpha": BONFERRONI,
        "H1_confirmada_em": [m for m, r in done.items() if r["H1"]["confirmada"]],
        "H2_atingida_em": [m for m, r in done.items() if r["H2"]["atingida"]],
        "H3": (
            "não julgada: falta rodada hospedada"
            if len(hosted_done) < len(HOSTED)
            else (
                "confirmada"
                if all(done[m]["H3"]["a_vale"] and done[m]["H3"]["b_vale"] for m in HOSTED)
                else "não confirmada"
            )
        ),
        "H4": (
            "refutada"
            if any(
                r["H4"]["L2_sem_marca_regua_A"][0] > 0
                or (r["H4"]["L2_sem_marca_regua_B"] or [0])[0] > 0
                for r in done.values()
            )
            else (
                "vale nas rodadas concluídas"
                if all(r["H4"]["L2_sem_marca_regua_B"] is not None for r in done.values())
                else "pendente: falta a régua B"
            )
        ),
        "rodadas_concluidas": list(done),
    }


def pct(pair) -> str:
    return "n/d" if pair is None else f"{100 * pair[0] / pair[1]:.1f} % ({pair[0]}/{pair[1]})".replace(".", ",")


def markdown(result: dict) -> str:
    lines = [f"# Rodada confirmatória: análise ({MODE})", ""]
    if MODE != "v3":
        lines += ["**Ensaio da análise sobre rodadas já vistas. Não é resultado confirmatório.**", ""]
    v = result["veredito"]
    lines += [
        f"- H1 confirmada em: {', '.join(v['H1_confirmada_em']) or 'nenhum modelo'} (nível {v['bonferroni_alpha']})",
        f"- H2 (meta zero) atingida em: {', '.join(v['H2_atingida_em']) or 'nenhum modelo'}",
        f"- H3: {v['H3']}",
        f"- H4: {v['H4']}",
        "",
        "| Modelo | L1 sem fonte | L2 sem fonte | perguntas L1/L2 | discordantes b/c | McNemar p | dif. (IC 95 %) | H1 |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |",
    ]
    for model, r in result["modelos"].items():
        if r["estado"] != "concluída":
            lines.append(f"| {model} | {r['estado']} | | | | | | |")
            continue
        h = r["H1"]
        e = h["per_execution"]
        t = h["paired_2x2"]
        ci = h["bootstrap_ci95"]
        lines.append(
            f"| {model} | {pct(e['L1'])} | {pct(e['L2'])} | {h['questions_positive']['L1']}/{h['questions_positive']['L2']} "
            f"| {t['L1+L2-']}/{t['L1-L2+']} | {h['mcnemar_exact_p']:.4f} "
            f"| {100 * h['diff_L1_minus_L2']:.1f} ({100 * ci[0]:.1f} a {100 * ci[1]:.1f}) | {'sim' if h['confirmada'] else 'não'} |".replace(".", ",")
        )
    lines += ["", "| Modelo | L1 sem marca | L1 inexplicado | L2 sem marca (A) | L2 sem marca (B) | L2 sem fonte (B) |", "| --- | ---: | ---: | ---: | ---: | ---: |"]
    for model, r in result["modelos"].items():
        if r["estado"] != "concluída":
            continue
        d = r["descritivo"]
        lines.append(
            f"| {model} | {pct(d['L1']['sem_marca_v21'])} | {pct(d['L1']['inexplicado_v21'])} "
            f"| {pct(r['H4']['L2_sem_marca_regua_A'])} | {pct(r['H4']['L2_sem_marca_regua_B'])} "
            f"| {pct(d['L2'].get('sem_fonte_regua_B'))} |"
        )
    return "\n".join(lines) + "\n"


def main() -> None:
    per_model = {model: analyse_model(model) for model in MODELS}
    result = {"modo": MODE, "modelos": per_model, "veredito": verdicts(per_model)}
    (HERE / f"{OUT}.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (HERE / f"{OUT}.md").write_text(markdown(result), encoding="utf-8")
    print(markdown(result))


if __name__ == "__main__":
    main()
