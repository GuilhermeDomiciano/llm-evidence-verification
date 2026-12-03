"""Gera as linhas v2 da Tabela 19 (cap. 5) a partir de numeros.json (campo d12).

Uso: python tabela19.py   (rodar numeros.py antes)
"""
import json
from pathlib import Path

from tabela18 import ORDER

HERE = Path(__file__).resolve().parent


def n1(x):
    s = f"{x:,.1f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return s


def main():
    d12 = json.loads((HERE / "numeros.json").read_text())["d12"]
    for run, label in ORDER:
        for i, arm in enumerate(("L0", "L1", "L2")):
            e = d12[run][arm]
            tok = n1(e["output_tokens"]["mean"]) if e["output_tokens"]["n"] else "não registrado"
            lim = "sem limite" if e["truncated_at_256"] is None else f"{e['truncated_at_256']} de {e['chars']['n']}"
            per = e["unsupported_per_100_measured_rendered"]
            per = "-" if per is None else n1(per)
            head = label if i == 0 else ""
            print(f"| {head} | {arm} | {n1(e['chars']['mean'])} | {n1(e['words']['mean'])} | {tok} | {lim} "
                  f"| {n1(e['measured_values_raw_v21']['mean'])} | {per} |")


if __name__ == "__main__":
    main()
