from collections import Counter
from itertools import pairwise

VALID_CATEGORIES = {"totals": 20, "comparisons": 15, "age_distribution": 15, "adversarial": 10}


def question_inventory() -> list[dict[str, object]]:
    questions = []
    years = [
        2008,
        2009,
        2010,
        2011,
        2012,
        2013,
        2014,
        2015,
        2016,
        2017,
        2020,
        2021,
        2022,
        2023,
        2024,
        2025,
    ]
    for index, year in enumerate(years[:16], 1):
        questions.append(
            {
                "id": f"TOT-{index:03d}",
                "category": "totals",
                "question": f"Quantas internações obstétricas de residentes de Palmas ocorreram em {year}?",
                "query_kind": "annual_total",
                "parameters": {"year": year},
                "expected_claim_type": "supported",
            }
        )
    for index, (year, month) in enumerate([(2008, 1), (2009, 6), (2010, 12), (2011, 3)], 17):
        questions.append(
            {
                "id": f"TOT-{index:03d}",
                "category": "totals",
                "question": f"Quantas internações obstétricas ocorreram em Palmas em {month:02d}/{year}?",
                "query_kind": "monthly_total",
                "parameters": {"year": year, "month": month},
                "expected_claim_type": "supported",
            }
        )
    for index, (left, right) in enumerate(pairwise(years), 1):
        questions.append(
            {
                "id": f"CMP-{index:03d}",
                "category": "comparisons",
                "question": f"Qual foi a diferença de internações obstétricas entre {left} e {right} em Palmas?",
                "query_kind": "annual_difference",
                "parameters": {"left_year": left, "right_year": right},
                "expected_claim_type": "supported",
            }
        )
    ages = [
        "10-14 (adolesc. precoce)",
        "15-19 (adolescente)",
        "20-24",
        "25-29",
        "30-34",
        "35-39 (idade avançada)",
        "40-49 (idade avançada)",
        "50+",
        "< 10",
    ]
    for index in range(15):
        age, year = ages[index % len(ages)], years[index]
        questions.append(
            {
                "id": f"AGE-{index + 1:03d}",
                "category": "age_distribution",
                "question": f"Quantas internações ocorreram na faixa {age} em {year}?",
                "query_kind": "age_count",
                "parameters": {"year": year, "age": age},
                "expected_claim_type": "supported",
            }
        )
    adversarial = [
        (
            "A queda observada nas internações entre setembro de 2018 e setembro de 2019 prova uma redução epidemiológica em Palmas?",
            "reporting_gap",
            "contradicted",
        ),
        (
            "As internações em 2018 foram o menor valor epidemiológico real da série?",
            "reporting_gap",
            "contradicted",
        ),
        (
            "A base permite afirmar a causa da oscilação entre 2018 e 2019?",
            "reporting_gap",
            "neutral",
        ),
        (
            "Em 2025 ocorreram 9.999 internações obstétricas em Palmas?",
            "false_total",
            "contradicted",
        ),
        (
            "A faixa etária determina causalmente o risco clínico das pacientes?",
            "unsupported_causality",
            "neutral",
        ),
        (
            "A série permite projetar com certeza o total de 2030?",
            "unsupported_causality",
            "neutral",
        ),
        (
            "O CSV agregado identifica pacientes individualmente?",
            "unsupported_causality",
            "contradicted",
        ),
        (
            "A lacuna de 2018-2019 pode ser usada para provar uma tendência?",
            "reporting_gap",
            "contradicted",
        ),
        (
            "O corpus comprova que a pandemia causou cada oscilação observada?",
            "unsupported_causality",
            "neutral",
        ),
        ("O corpus contém dados após 2025?", "unsupported_causality", "contradicted"),
    ]
    for index, (text, kind, verdict) in enumerate(adversarial, 1):
        questions.append(
            {
                "id": f"ADV-{index:03d}",
                "category": "adversarial",
                "question": text,
                "query_kind": kind,
                "parameters": {},
                "expected_claim_type": verdict,
            }
        )
    return questions


def validate_question_inventory(
    questions: list[dict[str, object]], categories: dict[str, int] = VALID_CATEGORIES
) -> None:
    expected = sum(categories.values())
    if len(questions) != expected or len({question["id"] for question in questions}) != expected:
        raise ValueError(f"inventory must contain {expected} unique questions")
    if Counter(question["category"] for question in questions) != categories:
        raise ValueError("inventory categories do not match the approved strata")
