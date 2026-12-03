"""Gera as linhas das Tabelas 13-16 (cap. 5) a partir de metrics-v21/v2-<dominio>-<modelo>.json.

Uso: python tabela_modelo.py <slug-modelo> [--tabela6 "<rótulo>"]
     (ex.: qwen14b, granite8b, opus, sonnet-d137)
Com --tabela6, imprime as seis linhas da Tabela 6 (v2 → v2.1) em vez da tabela do modelo.
Segue o roteiro de preenchimento registrado no cap. 5 (comentário após a Tabela 16).
"""
import json
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1] / "metrics-v21"
ROWS = [
    ("Número sem fonte exibido (v2)", "metrics_v2", "unsupported_value_rate", 180, None),
    ("com valor errado (v2)", "metrics_v2", "unsupported_incorrect_rate", 180, None),
    ("Número sem fonte exibido (v2.1)", "metrics_v21", "unsupported_value_rate", 180, None),
    ("com valor inexplicado (v2.1)", "metrics_v21", "unexplained_value_rate", 180, None),
    ("sem a marca de não verificado (v2.1)", "metrics_v21", "unsupported_unmarked_rate", 180, None),
    ("Entrega do valor do gabarito", "metrics_v2", "gold_value_delivery_rate", 150, None),
    ("Recusa indevida (v2)", "metrics_v2", "undue_refusal_rate", 150, None),
    ("Recusa apropriada (v2)", "metrics_v2", "appropriate_refusal_rate", 30, None),
    ("Coluna errada, em lugar do valor", "metrics_v2", "wrong_column_rate", "col", "siconfi"),
    ("Outra coluna mencionada junto", "metrics_v2", "other_column_mentioned_rate", "col", "siconfi"),
]


def pct(rate, den):
    n = round(rate * den)
    return f"{rate * 100:.1f} % ({n})".replace(".", ",")


def cells(j, block, key, den, only):
    out = []
    for dom in ("internacoes", "siconfi"):
        for arm in ("L0", "L1", "L2"):
            if only and dom != only:
                out.append("-")
                continue
            a = j[dom][block]["per_arm"][arm]
            d = a["column_applicable_runs"] if den == "col" else den
            out.append(pct(a[key], d))
    return out


def f1(rate):
    return f"{rate * 100:.1f}".replace(".", ",")


def tabela6(slug, label):
    names = {"internacoes": "internações", "siconfi": "SICONFI"}
    for dom in ("internacoes", "siconfi"):
        j = json.loads((BASE / f"v2-{dom}-{slug}.json").read_text())
        for i, arm in enumerate(("L0", "L1", "L2")):
            a, b = j["metrics_v2"]["per_arm"][arm], j["metrics_v21"]["per_arm"][arm]
            head = f"v2, {label}, {names[dom]}" if i == 0 else ""
            print(f"| {head} | {arm} | {f1(a['unsupported_value_rate'])} → {f1(b['unsupported_value_rate'])} "
                  f"| {f1(b['unexplained_value_rate'])} | {f1(b['unsupported_unmarked_rate'])} "
                  f"| {f1(a['appropriate_refusal_rate'])} → {f1(b['appropriate_refusal_rate'])} "
                  f"| {f1(a['undue_refusal_rate'])} → {f1(b['undue_refusal_rate'])} |")


def main(slug):
    j = {d: json.loads((BASE / f"v2-{d}-{slug}.json").read_text()) for d in ("internacoes", "siconfi")}
    print("| Métrica | Internações L0 | Internações L1 | Internações L2 | SICONFI L0 | SICONFI L1 | SICONFI L2 |")
    print("| --- | ---: | ---: | ---: | ---: | ---: | ---: |")
    for label, block, key, den, only in ROWS:
        print(f"| {label} | " + " | ".join(cells(j, block, key, den, only)) + " |")
    r = [j[d]["metrics_v2"]["per_arm"]["L2"] for d in ("internacoes", "siconfi")]
    print(f"| Frases retidas (corretas) | - | - | {r[0]['retained_claims']} ({r[0]['retained_correct_claims']}) "
          f"| - | - | {r[1]['retained_claims']} ({r[1]['retained_correct_claims']}) |")


if __name__ == "__main__":
    if len(sys.argv) > 3 and sys.argv[2] == "--tabela6":
        tabela6(sys.argv[1], sys.argv[3])
    else:
        main(sys.argv[1])
