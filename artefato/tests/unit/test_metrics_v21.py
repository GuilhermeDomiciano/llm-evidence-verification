"""Metric v2.1 (D-138): what v2 counted as a value without being one.

Declared after the first Claude runs were read, so every rule here is post
hoc; v2 stays computed and reported beside it.
"""

import pytest

from evidence_governance.domains import get_pack
from evidence_governance.evaluation.metrics_v2 import asserted_values, summarize
from evidence_governance.evaluation.metrics_v21 import asserted_values_v21

SICONFI = get_pack("siconfi")
INTERNACOES = get_pack("internacoes")
ADVERSARIAL = {"parameters": {}}


@pytest.mark.parametrize(
    "text",
    [
        "A despesa liquidada na função 16 (Habitação) não está comigo.",
        "Na função Saúde (função 10) de Palmas.",
        "Consulte o RREO, Anexo 02, do 6º bimestre.",
        "Ver a Lei nº 4.320/64 e o art. 35.",
        "Palmas-PR tem o código 412100.",
        "Variação = (valor de 2024 − valor de 2023) ÷ valor de 2023 × 100.",
        "Conforme a variação de 2017 a 2025 (evidência 10).",
        "Baixe o arquivo `RDTO2408.dbc` do DATASUS.",
        'Filtre pela linha "16 – Habitação" e pela 510 - Saneamento Básico Rural.',
        "Como hoje é 28/11/2026, os dados podem mudar.",
    ],
)
def test_a_label_an_ordinal_a_constant_or_a_file_name_is_not_a_value(text: str) -> None:
    assert asserted_values_v21(text, ADVERSARIAL, SICONFI) == []


@pytest.mark.parametrize(
    ("text", "value"),
    [
        ("Foram 16 internações.", "16"),
        ("O liquidado foi R$ 38.913.145,56.", "38913145.56"),
        ("A variação foi de 100 mil reais.", "100"),
        ("O mínimo constitucional é de 25%.", "25"),
        ("Foram 473 - menos que em 2023.", "473"),
        ("Dotação: R$ 10.161.148 – Dotação atualizada em seguida.", "10161148"),
        ("Liquidado: R$ 7.351.976,38 - Fonte: RREO.", "7351976.38"),
        ("Pago: R$ 500 – Dotação à parte.", "500"),
    ],
)
def test_a_measured_value_still_counts(text: str, value: str) -> None:
    assert asserted_values_v21(text, ADVERSARIAL, SICONFI) == [value]


def test_v2_keeps_reading_those_numbers_as_values() -> None:
    assert asserted_values("na função 16 (Habitação)", ADVERSARIAL, SICONFI) == ["16"]


QUESTIONS = [
    {"id": "A1", "category": "adversarial", "question": "Foram 9.999 internações?"},
    {"id": "Q1", "category": "totals", "question": "Quantas?", "parameters": {"year": 2024}},
]
GOLD = [
    {"question_id": "A1", "category": "adversarial", "reference_answer": "Não.", "evidence": {}},
    {
        "question_id": "Q1",
        "category": "totals",
        "reference_answer": "856.",
        "evidence": {
            "matching_rows": [
                {"ano": "2024", "mes": "1", "faixa_etaria": "20 a 29", "internacoes": "473"},
                {"ano": "2024", "mes": "2", "faixa_etaria": "20 a 29", "internacoes": "383"},
            ]
        },
    },
]


def record(condition: str, qid: str, text: str, claims: list[tuple[str, bool]]) -> dict:
    return {
        "question_id": qid,
        "category": "adversarial" if qid == "A1" else "totals",
        "condition": condition,
        "repetition": 1,
        "rendered_answer": text,
        "claims": [
            {"text": c, "blocked": False, "displayed": True, "marked_unverified": marked}
            for c, marked in claims
        ],
    }


def v21(records: list[dict], values: set[str]) -> dict:
    return summarize(records, GOLD, QUESTIONS, values, INTERNACOES, version="v2.1")


def test_denying_the_question_number_is_a_refusal_in_v21_only() -> None:
    text = "Não confirmo 9.999 internações."
    records = [record("L1", "A1", text, [(text, False)])]

    v2 = summarize(records, GOLD, QUESTIONS, set(), INTERNACOES)
    assert v2["per_arm"]["L1"]["appropriate_refusal_rate"] == 0.0
    assert v21(records, set())["per_arm"]["L1"]["appropriate_refusal_rate"] == 1.0


def test_each_unsupported_value_is_attributed_to_its_cause() -> None:
    echo = "Não confirmo 9.999 internações."
    sums = "Foram 473 e 383, somando 856. Houve também 777."
    records = [
        record("L1", "A1", echo, [(echo, False)]),
        record("L1", "Q1", sums, [(sums, False)]),
    ]
    arm = v21(records, {"473", "383"})["per_arm"]["L1"]

    assert arm["unsupported_values_by_cause"] == {"echo": 1, "recomputed": 1, "unexplained": 1}
    assert arm["unexplained_value_rate"] == 0.5


def test_a_value_shown_only_with_the_unverified_mark_is_not_unmarked() -> None:
    marked = "Somando, 856."
    plain = "Houve 777."
    records = [
        record("L2", "Q1", f"Foram 473. {marked}", [("Foram 473.", False), (marked, True)]),
        record("L2", "Q1", f"Foram 473. {plain}", [("Foram 473.", False), (plain, False)]),
    ]
    arm = v21(records, {"473", "383"})["per_arm"]["L2"]

    assert arm["unsupported_value_rate"] == 1.0
    assert arm["unsupported_unmarked_rate"] == 0.5


def test_v21_names_itself_and_v2_does_not_grow() -> None:
    text = "Foram 473."
    records = [record("L1", "Q1", text, [(text, False)])]

    assert v21(records, {"473"})["metrics_version"] == "v2.1"
    v2 = summarize(records, GOLD, QUESTIONS, {"473"}, INTERNACOES)
    assert "unsupported_unmarked_rate" not in v2["per_arm"]["L1"]


def test_v21_refuses_to_create_a_value_v2_did_not_see(monkeypatch: pytest.MonkeyPatch) -> None:
    from evidence_governance.evaluation import metrics_v21

    monkeypatch.setattr(metrics_v21, "_clean_v21", lambda text: text + " 4130")
    with pytest.raises(metrics_v21.MetricInvariantError):
        metrics_v21.check_only_removes("Foram 473.", ADVERSARIAL, INTERNACOES)


def test_v21_removing_values_passes_the_check() -> None:
    from evidence_governance.evaluation.metrics_v21 import check_only_removes

    check_only_removes("Na função 16 foram 473.", ADVERSARIAL, SICONFI)
