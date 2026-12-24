"""Teste de mutação da ligação valor-célula (D-160).

Moldes de frase escritos às cegas por uma instância sem acesso ao código
(`moldes-reserva.json`). Cada molde é preenchido com valores reais do corpus
SICONFI de duas formas: certa (o valor da célula que a frase nomeia) e trocada
(o valor de outra coluna da mesma linha, ou de outra função do mesmo ano).
Mede, com e sem a ligação, quantas frases certas saem verificadas e quantas
trocadas deixam de sair. Determinístico; semente 20261206.

Uso (dentro de `artefato/`): uv run python evaluation/ligacao-celula/mutacao.py
"""

import json
import random
import sys
from pathlib import Path

from evidence_governance.corpus import load_corpus
from evidence_governance.domain import Claim, Verdict
from evidence_governance.numbers import format_number, parse_number
from evidence_governance.retrieval import RetrievedEvidence
from evidence_governance.verification import ControlledVerifier, governed_verifier

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
# "validacao": o segundo conjunto, escrito por outra instância isolada e usado uma
# vez só, depois de a ligação ser congelada (bc08e4a). Lá os valores vêm sem "R$".
SET = sys.argv[1] if len(sys.argv) > 1 else "ajuste"
TEMPLATES = (
    ROOT / "ligacao-celula-validacao" / "moldes.json" if SET == "validacao" else HERE / "moldes-reserva.json"
)
OUT = ROOT / "ligacao-celula-validacao" / "mutacao" if SET == "validacao" else HERE / "mutacao"
PREFIX = "R$ " if SET == "validacao" else ""
COLUMNS = ("dotacao_inicial", "dotacao_atualizada", "empenhado", "liquidado")
SEED = 20261206
ROWS_PER_TEMPLATE = 5


def brl(raw: str, grouped: bool) -> str:
    value = parse_number(raw)
    if not grouped:
        return PREFIX + raw
    whole, _, cents = f"{value:.2f}".partition(".")
    groups = []
    while whole:
        groups.insert(0, whole[-3:])
        whole = whole[:-3]
    text = ".".join(groups)
    return PREFIX + (text if cents == "00" else f"{text},{cents}")


def main() -> None:
    corpus = load_corpus(ROOT / "corpus" / "siconfi-v1" / "manifest.json")
    rows = []
    for unit in corpus.units:
        if unit.derivation is not None or not unit.projected_text.startswith("exercicio="):
            continue
        cells = dict(pair.split("=", 1) for pair in unit.projected_text.split(" ") if "=" in pair)
        # o nome da função pode ter espaço: refeito pela posição das colunas
        text = unit.projected_text
        funcao = text[text.index("funcao=") + 7 : text.index(" dotacao_inicial=")]
        cells["funcao"] = funcao
        values = [cells[c] for c in COLUMNS]
        if len({parse_number(v) for v in values}) == 4 and all(parse_number(v) != 0 for v in values):
            rows.append((unit, cells))
    by_year = {}
    for unit, cells in rows:
        by_year.setdefault(cells["exercicio"], []).append((unit, cells))
    templates = json.loads(TEMPLATES.read_text(encoding="utf-8"))
    rng = random.Random(SEED)
    verifiers = {"sem ligação": None, "com ligação": governed_verifier(corpus)}
    plain = ControlledVerifier(
        corpus.contexts,
        governed_verifier(corpus)._corpus_values,
        governed_verifier(corpus).identifier_columns,
    )
    verifiers["sem ligação"] = plain
    cases = []
    for item in templates["uma_coluna"]:
        for _ in range(ROWS_PER_TEMPLATE):
            unit, cells = rng.choice(rows)
            other = rng.choice([c for c in COLUMNS if c != item["coluna"]])
            grouped = rng.random() < 0.5
            fill = lambda col: item["molde"].format(  # noqa: E731
                funcao=cells["funcao"], ano=cells["exercicio"], valor=brl(cells[col], grouped)
            )
            cases.append(("uma_coluna", "certa", fill(item["coluna"]), [unit]))
            cases.append(("uma_coluna", "trocada", fill(other), [unit]))
    for item in templates["duas_colunas"]:
        for _ in range(ROWS_PER_TEMPLATE):
            unit, cells = rng.choice(rows)
            grouped = rng.random() < 0.5
            a, b = brl(cells[item["coluna_a"]], grouped), brl(cells[item["coluna_b"]], grouped)
            base = {"funcao": cells["funcao"], "ano": cells["exercicio"]}
            cases.append(("duas_colunas", "certa", item["molde"].format(**base, valor_a=a, valor_b=b), [unit]))
            cases.append(("duas_colunas", "trocada", item["molde"].format(**base, valor_a=b, valor_b=a), [unit]))
    for item in templates["duas_funcoes"]:
        for _ in range(ROWS_PER_TEMPLATE):
            year = rng.choice(sorted(y for y, r in by_year.items() if len(r) >= 2))
            (ua, ca), (ub, cb) = rng.sample(by_year[year], 2)
            grouped = rng.random() < 0.5
            va, vb = brl(ca[item["coluna"]], grouped), brl(cb[item["coluna"]], grouped)
            base = {"ano": year, "funcao_a": ca["funcao"], "funcao_b": cb["funcao"]}
            cases.append(("duas_funcoes", "certa", item["molde"].format(**base, valor_a=va, valor_b=vb), [ua, ub]))
            cases.append(("duas_funcoes", "trocada", item["molde"].format(**base, valor_a=vb, valor_b=va), [ua, ub]))
    result = {}
    misses = []
    for name, verifier in verifiers.items():
        table = {}
        for kind, label, text, units in cases:
            evidence = [RetrievedEvidence(unit=u, score=1.0) for u in units]
            verdict = verifier.verify(Claim("c", text, "ctx"), evidence).verdict
            cell = table.setdefault(kind, {}).setdefault(label, [0, 0])
            cell[1] += 1
            cell[0] += verdict is Verdict.SUPPORTED
            if name == "com ligação" and (
                (label == "certa" and verdict is not Verdict.SUPPORTED)
                or (label == "trocada" and verdict is Verdict.SUPPORTED)
            ):
                misses.append({"tipo": kind, "caso": label, "veredito": verdict.value, "texto": text})
        result[name] = table
    out = {"conjunto": SET, "semente": SEED, "casos": len(cases), "verificadas": result, "erros_com_ligacao": misses}
    OUT.with_suffix(".json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", "utf-8")
    lines = ["| verificador | tipo | certas verificadas | trocadas verificadas |", "| --- | --- | ---: | ---: |"]
    for name, table in result.items():
        for kind, cells in table.items():
            c, t = cells["certa"], cells["trocada"]
            lines.append(f"| {name} | {kind} | {c[0]}/{c[1]} | {t[0]}/{t[1]} |")
    lines.append(f"\nErros com a ligação: {len(misses)} (detalhe em mutacao.json)")
    OUT.with_suffix(".md").write_text("\n".join(lines) + "\n", "utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
