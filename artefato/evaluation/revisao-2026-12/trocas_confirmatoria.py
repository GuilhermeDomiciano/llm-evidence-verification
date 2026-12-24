"""Classifica as frases verificadas da rodada confirmatória que a versão final marcou ou reteve.

Lê conferencias-finais/frases-rebaixadas.json e procura, na tabela-fonte, a que
célula ou diferença entre anos pertence cada valor em reais. Só leitura.
Uso (em `artefato/evaluation/`): python3 revisao-2026-12/trocas_confirmatoria.py
"""

import csv
import json
import re
from collections import Counter
from decimal import Decimal
from pathlib import Path

HERE = Path(__file__).resolve().parent
TABLE = HERE.parent / "corpus" / "siconfi-v1" / "despesa_funcao_anual.csv"
COLUMNS = ("dotacao_inicial", "dotacao_atualizada", "empenhado", "liquidado")


def number(text: str) -> Decimal:
    return Decimal(text.replace(".", "").replace(",", "."))


def main() -> None:
    rows = list(csv.DictReader(TABLE.open(encoding="utf-8"), delimiter=";"))
    where: dict[Decimal, list[str]] = {}
    for row in rows:
        for column in COLUMNS:
            where.setdefault(number(row[column]), []).append(f"{row['funcao']} {row['exercicio']} {column}")
    for a in rows:
        for b in rows:
            if a["funcao"] == b["funcao"] and a["exercicio"] < b["exercicio"]:
                delta = abs(number(b["liquidado"]) - number(a["liquidado"]))
                where.setdefault(delta, []).append(f"{a['funcao']} {a['exercicio']}-{b['exercicio']} diferença")
    changed = json.loads((HERE / "conferencias-finais" / "frases-rebaixadas.json").read_text("utf-8"))
    counted = Counter((r["rodada"], r["pergunta"], r["para"], r["texto"]) for r in changed if r["rodada"].startswith("v3"))
    out = []
    for (run, question, status, text), n in sorted(counted.items()):
        values = re.findall(r"\d[\d.]*,\d\d", text)
        out.append({"rodada": run, "pergunta": question, "para": status, "vezes": n, "texto": text,
                    "valores": {v: where.get(number(v), []) for v in values}})
    (HERE / "conferencias-finais" / "trocas-confirmatoria.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=1) + "\n", "utf-8")
    for item in out:
        if item["valores"]:
            print(item["vezes"], item["rodada"][11:], item["pergunta"], item["para"], item["valores"])
    print("sem valor em reais:", sum(i["vezes"] for i in out if not i["valores"]))


if __name__ == "__main__":
    main()
