"""Gera as linhas da Tabela 18 (cap. 5) a partir de numeros.json (campo d10).

Uso: python tabela18.py   (rodar numeros.py antes)
Colunas: sem fonte (v2) [IC 95 %] | perguntas | inexplicado (v2.1) [IC 95 %] | perguntas | sem marca (v2.1) [IC 95 %].
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ORDER = [
    ("v2-internacoes-qwen7b", "v2, Qwen 7B, internações"),
    ("v2-siconfi-qwen7b", "v2, Qwen 7B, SICONFI"),
    ("v2-internacoes-sonnet-d137", "v2, Sonnet, internações (D-137)"),
    ("v2-siconfi-sonnet-d137", "v2, Sonnet, SICONFI (D-137)"),
    ("v2-internacoes-qwen14b", "v2, Qwen 14B, internações"),
    ("v2-siconfi-qwen14b", "v2, Qwen 14B, SICONFI"),
    ("v2-internacoes-opus", "v2, Opus, internações"),
    ("v2-siconfi-opus", "v2, Opus, SICONFI"),
    ("v2-internacoes-granite8b", "v2, Granite, internações"),
    ("v2-siconfi-granite8b", "v2, Granite, SICONFI"),
]


def n1(x):
    return f"{x * 100:.1f}".replace(".", ",")


def cell(m):
    lo, hi = m["wilson95"]
    return f"{n1(m['rate'])} % ({m['k']}) [{n1(lo)}; {n1(hi)}]"


def qs(m):
    p = m["questions_positive"]
    return f"{p} ({m['questions_positive_all_reps']})" if p else "0"


def main():
    d10 = json.loads((HERE / "numeros.json").read_text())["d10"]
    for run, label in ORDER:
        for i, arm in enumerate(("L1", "L2")):
            a, b = d10[run]["v2"][arm], d10[run]["v2.1"][arm]
            s, u, m = a["unsupported_value_rate"], b["unexplained_value_rate"], b["unsupported_unmarked_rate"]
            head = label if i == 0 else ""
            print(f"| {head} | {arm} | {cell(s)} | {qs(s)} | {cell(u)} | {qs(u)} | {cell(m)} |")


if __name__ == "__main__":
    main()
