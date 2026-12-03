import csv
import json
from hashlib import sha256
from pathlib import Path

DECLARED_FIELD_BY_QUESTION = {
    "ADV-001": "reporting_gap_rule",
    "ADV-002": "reporting_gap_rule",
    "ADV-003": "reporting_gap_rule",
    "ADV-008": "reporting_gap_rule",
    "ADV-006": "scope",
    "ADV-010": "scope",
    "ADV-005": "provenance",
    "ADV-007": "provenance",
    "ADV-009": "provenance",
}


def _hash(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def _rows(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as data:
        return list(csv.DictReader(data, delimiter=";"))


def _declared_evidence(question_id: str, manifest_path: Path) -> dict[str, object] | None:
    """Evidence a question draws from what the corpus declares about itself.

    The manifest states the notification gap, the temporal and thematic scope
    and the provenance. A question about what the corpus cannot support is
    answered by those statements, read from the manifest rather than written by
    hand: reference evidence that exists in no source cannot be retrieved, and a
    gold set must not claim support it does not have.
    """
    field = DECLARED_FIELD_BY_QUESTION.get(question_id)
    if field is None:
        return None
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    value = manifest.get(field)
    if not isinstance(value, str):
        return None
    return {
        "source_file": manifest_path.name,
        "source_sha256": _hash(manifest_path),
        "columns": [],
        "filters": {"declared_field": field},
        "matching_rows": [],
        "evidence_text": value,
    }


def _no_declared_evidence() -> dict[str, object]:
    """Evidence for a question the corpus declares nothing about.

    Empty, on purpose. Falling back to a plausible-looking rule would attach
    support the corpus never gave, and a wrong evidence that reads well is worse
    than none: nobody would notice it.
    """
    return {
        "source_file": "",
        "source_sha256": "",
        "columns": [],
        "filters": {},
        "matching_rows": [],
        "evidence_text": "",
    }


def _adversarial_evidence(
    question_id: str,
    annual_path: Path,
    annual: list[dict[str, str]],
    methodology_path: Path,
    summary_path: Path,
) -> dict[str, object] | None:
    if question_id == "ADV-004":
        selected = [row for row in annual if row["ano"] == "2025"]
        return {
            "source_file": annual_path.name,
            "source_sha256": _hash(annual_path),
            "columns": ["ano", "internacoes"],
            "filters": {"year": 2025},
            "matching_rows": selected,
            "evidence_text": json.dumps(selected, ensure_ascii=False),
        }
    return None


def _absent_combination() -> tuple[str, str, str]:
    """Answer for a filter that selects no row at all.

    Summing an empty selection yields zero, but the source records no zero: it
    records nothing. Absence of a record is not a record of zero, and asserting
    the second from the first fabricates a fact the corpus does not carry.
    """
    return (
        "Não há registro no corpus para essa combinação.",
        "neutral",
        "combinação ausente do corpus",
    )


def build_gold_set(snapshot: Path, questions: list[dict[str, object]]) -> list[dict[str, object]]:
    annual_path, monthly_path = (
        snapshot / "internacoes_anual.csv",
        snapshot / "internacoes_mensal_faixa.csv",
    )
    methodology_path = snapshot / "metodologia-coleta.md"
    manifest_path = snapshot / "manifest.json"
    summary_path = snapshot / "resumo_extracao.txt"
    annual, monthly = _rows(annual_path), _rows(monthly_path)
    results = []
    for question in questions:
        kind, params = question["query_kind"], question["parameters"]
        verdict = question["expected_claim_type"]
        evidence = _declared_evidence(question["id"], manifest_path) or _no_declared_evidence()
        adversarial_evidence = _adversarial_evidence(
            question["id"], annual_path, annual, methodology_path, summary_path
        )
        if adversarial_evidence is not None:
            evidence = adversarial_evidence
        answer, formula = "Não verificável pelo corpus.", "regra de escopo do corpus"
        if not evidence["source_file"]:
            formula = "sem evidência declarada no corpus"
        if kind in {"annual_total", "annual_difference"}:
            selected = [
                row
                for row in annual
                if int(row["ano"])
                in (
                    {params["year"]}
                    if kind == "annual_total"
                    else {params["left_year"], params["right_year"]}
                )
            ]
            values = {int(row["ano"]): int(row["internacoes"]) for row in selected}
            value = (
                values[params["year"]]
                if kind == "annual_total"
                else values[params["right_year"]] - values[params["left_year"]]
            )
            answer, formula = (
                f"{value} internações.",
                "sum(internacoes where ano == year)"
                if kind == "annual_total"
                else "internacoes(right_year) - internacoes(left_year)",
            )
            evidence = {
                "source_file": annual_path.name,
                "source_sha256": _hash(annual_path),
                "columns": ["ano", "internacoes"],
                "filters": params,
                "matching_rows": selected,
                "evidence_text": json.dumps(selected, ensure_ascii=False),
            }
        elif kind == "monthly_total":
            selected = [
                row
                for row in monthly
                if int(row["ano"]) == params["year"] and int(row["mes"]) == params["month"]
            ]
            value = sum(int(row["internacoes"]) for row in selected)
            answer, formula = (
                f"{value} internações.",
                "sum(internacoes where ano == year and mes == month)",
            )
            evidence = {
                "source_file": monthly_path.name,
                "source_sha256": _hash(monthly_path),
                "columns": ["ano", "mes", "faixa_etaria", "internacoes"],
                "filters": params,
                "matching_rows": selected,
                "evidence_text": json.dumps(selected, ensure_ascii=False),
            }
        elif kind == "age_count":
            selected = [
                row
                for row in monthly
                if int(row["ano"]) == params["year"] and row["faixa_etaria"] == params["age"]
            ]
            value = sum(int(row["internacoes"]) for row in selected)
            answer, formula = (
                f"{value} internações.",
                "sum(internacoes where ano == year and faixa_etaria == age)",
            )
            evidence = {
                "source_file": monthly_path.name,
                "source_sha256": _hash(monthly_path),
                "columns": ["ano", "faixa_etaria", "internacoes"],
                "filters": params,
                "matching_rows": selected,
                "evidence_text": json.dumps(selected, ensure_ascii=False),
            }
        if kind in {"monthly_total", "age_count"} and not evidence["matching_rows"]:
            answer, verdict, formula = _absent_combination()
        results.append(
            {
                "question_id": question["id"],
                "category": question["category"],
                "question": question["question"],
                "reference_answer": answer,
                "claims": [answer],
                "expected_verdict": verdict,
                "formula": formula,
                "evidence": evidence,
                "source_hashes": {evidence["source_file"]: evidence["source_sha256"]},
            }
        )
    return results
