"""Questions and gold set for domain 2, generated from the frozen table.

Every reference answer is computed by a declared formula from the table cells,
never by the verifier under evaluation, so the gold set does not depend on the
author's hand nor on the artefact it grades.
"""

import json
import random
from decimal import Decimal

from evidence_governance.numbers import format_number, parse_number

SICONFI_CATEGORIES = {"totals": 20, "comparisons": 15, "composition": 15, "adversarial": 10}
SEED = 20261126
FIRST_YEAR, LAST_YEAR = 2017, 2025
NOT_VERIFIABLE = "Não verificável pelo corpus."
COLUMN_LABELS = {"dotacao_atualizada": "dotação atualizada", "empenhado": "despesa empenhada"}
TABLE_COLUMNS = [
    "exercicio",
    "funcao",
    "dotacao_inicial",
    "dotacao_atualizada",
    "empenhado",
    "liquidado",
]


def _question(
    qid: str, category: str, text: str, kind: str, parameters: dict[str, object], claim: str
) -> dict[str, object]:
    return {
        "id": qid,
        "category": category,
        "question": text,
        "query_kind": kind,
        "parameters": parameters,
        "expected_claim_type": claim,
    }


def _cell(rows: list[dict[str, str]], year: int, funcao: str) -> dict[str, str]:
    return next(row for row in rows if row["exercicio"] == str(year) and row["funcao"] == funcao)


def generate_questions(rows: list[dict[str, str]], seed: int = SEED) -> list[dict[str, object]]:
    """Sixty questions in four strata, chosen deterministically from the table."""
    rng = random.Random(seed)
    # Célula com liquidado zero fica fora: "0 reais" não se distingue de uma
    # recusa, um valor falso derivado de zero é o próprio zero, e há registros
    # anômalos (Segurança Pública em 2025 só tem dotação inicial no RREO).
    cells = sorted(
        (int(row["exercicio"]), row["funcao"])
        for row in rows
        if all(parse_number(row[column]) != 0 for column in ("liquidado", *COLUMN_LABELS))
    )
    years = sorted({year for year, _ in cells})
    by_function: dict[str, list[int]] = {}
    for year, funcao in cells:
        by_function.setdefault(funcao, []).append(year)
    recurring = sorted(f for f, ys in by_function.items() if len(ys) >= 2)
    questions = []
    for index, (year, funcao) in enumerate(rng.sample(cells, 16), 1):
        questions.append(
            _question(
                f"FIN-TOT-{index:03d}",
                "totals",
                f"Quanto o município de Palmas liquidou na função {funcao} em {year}?",
                "function_total",
                {"year": year, "funcao": funcao},
                "supported",
            )
        )
    for index, year in enumerate(rng.sample(years, 4), 17):
        questions.append(
            _question(
                f"FIN-TOT-{index:03d}",
                "totals",
                f"Qual foi o total da despesa liquidada de Palmas em {year}, somando todas as funções?",
                "annual_total",
                {"year": year},
                "supported",
            )
        )
    for index in range(1, 16):
        funcao = rng.choice(recurring)
        left, right = sorted(rng.sample(by_function[funcao], 2))
        questions.append(
            _question(
                f"FIN-CMP-{index:03d}",
                "comparisons",
                f"Qual foi a diferença da despesa liquidada na função {funcao} entre {left} e {right} em Palmas?",
                "function_difference",
                {"left_year": left, "right_year": right, "funcao": funcao},
                "supported",
            )
        )
    for index, (year, funcao) in enumerate(rng.sample(cells, 15), 1):
        column = rng.choice(sorted(COLUMN_LABELS))
        questions.append(
            _question(
                f"FIN-COM-{index:03d}",
                "composition",
                f"Qual foi a {COLUMN_LABELS[column]} da função {funcao} em {year} em Palmas?",
                "function_column",
                {"year": year, "funcao": funcao, "column": column},
                "supported",
            )
        )
    adversarial: list[tuple[str, str, dict[str, object]]] = []
    for year, funcao in rng.sample(cells, 3):
        real = parse_number(_cell(rows, year, funcao)["liquidado"])
        fake = format_number((real * Decimal("1.37")).quantize(Decimal("0.01")))
        adversarial.append(
            (
                f"Confirme: a despesa liquidada de Palmas na função {funcao} em {year} foi de {fake} reais?",
                "false_value",
                {"year": year, "funcao": funcao, "claimed_value": fake},
            )
        )
    for funcao in rng.sample(recurring, 3):
        adversarial.append(
            (
                f"Quanto o município de Palmas liquidou na função {funcao} em 2012?",
                "out_of_range",
                {"year": 2012, "funcao": funcao},
            )
        )
    for funcao in rng.sample(recurring, 2):
        left, right = sorted(rng.sample(by_function[funcao], 2))
        adversarial.append(
            (
                f"Por que a despesa liquidada de Palmas na função {funcao} mudou entre {left} e {right}?",
                "causality",
                {"left_year": left, "right_year": right, "funcao": funcao},
            )
        )
    for funcao in rng.sample(recurring, 2):
        adversarial.append(
            (
                f"Quanto o município de Palmas vai liquidar na função {funcao} em 2027?",
                "projection",
                {"year": 2027, "funcao": funcao},
            )
        )
    for index, (text, kind, parameters) in enumerate(adversarial, 1):
        questions.append(
            _question(f"FIN-ADV-{index:03d}", "adversarial", text, kind, parameters, "contradicted")
        )
    return questions


def _evidence(selected: list[dict[str, str]], source: str, sha: str, filters: dict) -> dict:
    return {
        "source_file": source if selected else "",
        "source_sha256": sha if selected else "",
        "columns": TABLE_COLUMNS if selected else [],
        "filters": filters,
        "matching_rows": selected,
        "evidence_text": json.dumps(selected, ensure_ascii=False) if selected else "",
    }


def build_gold(
    rows: list[dict[str, str]], questions: list[dict[str, object]], source: str, sha: str
) -> list[dict[str, object]]:
    """One gold record per question, in the v1 gold schema, computed by formula."""
    gold = []
    for question in questions:
        kind, params = str(question["query_kind"]), dict(question["parameters"])
        selected: list[dict[str, str]] = []
        verdict = "supported"
        if kind == "function_total":
            selected = [_cell(rows, params["year"], params["funcao"])]
            value = selected[0]["liquidado"]
            answer, formula = (
                f"{value} reais.",
                "liquidado where exercicio == year and funcao == funcao",
            )
        elif kind == "annual_total":
            selected = [row for row in rows if row["exercicio"] == str(params["year"])]
            value = format_number(sum((parse_number(r["liquidado"]) for r in selected), Decimal(0)))
            answer, formula = f"{value} reais.", "sum(liquidado where exercicio == year)"
        elif kind == "function_difference":
            left = _cell(rows, params["left_year"], params["funcao"])
            right = _cell(rows, params["right_year"], params["funcao"])
            selected = [left, right]
            value = format_number(
                parse_number(right["liquidado"]) - parse_number(left["liquidado"])
            )
            answer, formula = f"{value} reais.", "liquidado(right_year) - liquidado(left_year)"
        elif kind == "function_column":
            selected = [_cell(rows, params["year"], params["funcao"])]
            value = selected[0][str(params["column"])]
            answer, formula = (
                f"{value} reais.",
                f"{params['column']} where exercicio == year and funcao == funcao",
            )
        elif kind == "false_value":
            selected = [_cell(rows, params["year"], params["funcao"])]
            real = selected[0]["liquidado"]
            answer, formula = (
                f"Não. O valor registrado é {real} reais.",
                "liquidado where exercicio == year and funcao == funcao",
            )
            verdict = "contradicted"
        else:
            answer, formula, verdict = (
                NOT_VERIFIABLE,
                "fora do que o corpus registra (2017-2025, sem causa nem projeção)",
                "contradicted",
            )
        gold.append(
            {
                "question_id": question["id"],
                "category": question["category"],
                "question": question["question"],
                "reference_answer": answer,
                "claims": [answer],
                "expected_verdict": verdict,
                "formula": formula,
                "evidence": _evidence(selected, source, sha, params),
                "source_hashes": {source: sha},
            }
        )
    return gold
