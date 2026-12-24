"""Efeito da ligação valor-célula (D-160) nas respostas gravadas das dez rodadas.

Compara, braço L2, a governança D-148 (`<rodada>-d148`) com a D-148 + D-160
(`<rodada>-d160`), sobre as mesmas respostas. Só leitura; sem modelo.
Uso (dentro de `artefato/`): uv run python evaluation/ligacao-celula/efeito_rodadas.py
"""

import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODELS = ("qwen7b", "qwen14b", "granite8b", "sonnet", "opus")


def records(run: str) -> dict[str, dict]:
    path = ROOT / "runs" / run / "records.jsonl"
    rows = [json.loads(line) for line in path.read_text("utf-8").splitlines()]
    return {r["run_id"]: r for r in rows if r["condition"] == "L2"}


def decision(claim: dict) -> str:
    if claim["blocked"]:
        return "retida"
    return "marcada" if claim["marked_unverified"] else "verificada"


def main() -> None:
    lines = [
        "| rodada | frases L2 | verificadas antes | verificadas depois | verificada → marcada | outras mudanças | sem fonte v2 antes/depois | sem marca v2.1 antes/depois | entrega antes/depois |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    out = {}
    for domain in ("internacoes", "siconfi"):
        for model in MODELS:
            before_run, after_run = f"v2-{domain}-{model}-d148", f"v2-{domain}-{model}-d160"
            before, after = records(before_run), records(after_run)
            changes = Counter()
            total = verified_before = verified_after = 0
            examples = []
            for run_id, record in before.items():
                pairs = zip(record["claims"], after[run_id]["claims"], strict=True)
                for old, new in pairs:
                    assert old["text"] == new["text"]
                    total += 1
                    verified_before += decision(old) == "verificada"
                    verified_after += decision(new) == "verificada"
                    if decision(old) != decision(new):
                        changes[(decision(old), decision(new))] += 1
                        if len(examples) < 6:
                            examples.append({"run_id": run_id, "texto": new["text"][:220], "de": decision(old), "para": decision(new)})
            metrics = {}
            for run in (before_run, after_run):
                arm = json.loads((ROOT / "metrics-v21" / f"{run}.json").read_text("utf-8"))
                metrics[run] = (
                    arm["metrics_v2"]["per_arm"]["L2"],
                    arm["metrics_v21"]["per_arm"]["L2"],
                )
            (b2, b21), (a2, a21) = metrics[before_run], metrics[after_run]
            to_marked = changes[("verificada", "marcada")]
            other = sum(changes.values()) - to_marked
            out[f"{domain}-{model}"] = {
                "frases": total,
                "verificadas": [verified_before, verified_after],
                "mudancas": {f"{a}->{b}": n for (a, b), n in changes.items()},
                "exemplos": examples,
            }
            pct = lambda x: f"{100 * x:.1f}".replace(".", ",")  # noqa: E731
            lines.append(
                f"| {domain} {model} | {total} | {verified_before} | {verified_after} | {to_marked} | {other} "
                f"| {pct(b2['unsupported_value_rate'])} / {pct(a2['unsupported_value_rate'])} "
                f"| {pct(b21['unsupported_unmarked_rate'])} / {pct(a21['unsupported_unmarked_rate'])} "
                f"| {pct(b2['gold_value_delivery_rate'])} / {pct(a2['gold_value_delivery_rate'])} |"
            )
    here = Path(__file__).resolve().parent
    (here / "efeito-rodadas.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", "utf-8")
    (here / "efeito-rodadas.md").write_text("\n".join(lines) + "\n", "utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
