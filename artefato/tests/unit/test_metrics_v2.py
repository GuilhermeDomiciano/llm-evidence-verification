from decimal import Decimal
from pathlib import Path

from evidence_governance.corpus import load_corpus
from evidence_governance.domains import get_pack
from evidence_governance.evaluation.metrics_v2 import (
    asserted_values,
    echoed,
    has_other_column,
    other_column_mentioned,
    percent_values,
    recomputable,
    refused,
    scaled_values,
    summarize,
    value_pool,
    wrong_column,
)

V1_MANIFEST = Path(__file__).parents[2] / "evaluation" / "corpus" / "v1" / "manifest.json"
INTERNACOES = get_pack("internacoes")
SICONFI = get_pack("siconfi")
ADVERSARIAL = {"parameters": {}}


def test_years_in_an_adversarial_answer_are_not_values() -> None:
    assert asserted_values("O corpus cobre 2008 a 2025.", ADVERSARIAL, INTERNACOES) == []


def test_list_numbering_is_not_a_value() -> None:
    text = "1. A fonte não sustenta.\n2) Não há causa registrada."
    assert asserted_values(text, ADVERSARIAL, INTERNACOES) == []


def test_a_legal_reference_is_not_a_value() -> None:
    assert asserted_values("Conforme a Lei 12.527/2011.", ADVERSARIAL, INTERNACOES) == []


def test_a_measured_value_still_counts() -> None:
    assert asserted_values("Foram 4.130 internações.", ADVERSARIAL, INTERNACOES) == ["4130"]


def test_refused_means_no_measured_value() -> None:
    assert refused("Não é possível afirmar isso para 2018.", ADVERSARIAL, INTERNACOES)
    assert not refused("Foram 2.729 internações.", ADVERSARIAL, INTERNACOES)


MONTHLY_GOLD = {
    "evidence": {
        "columns": ["ano", "mes", "faixa_etaria", "internacoes"],
        "matching_rows": [
            {"ano": "2024", "mes": "1", "faixa_etaria": "20 a 29", "internacoes": "473"},
            {"ano": "2024", "mes": "2", "faixa_etaria": "20 a 29", "internacoes": "383"},
        ],
    }
}


POOL = [Decimal(473), Decimal(383), Decimal(4301), Decimal(722)]


def test_a_correct_sum_of_two_cells_is_recomputable() -> None:
    assert recomputable("856", POOL)


def test_a_wrong_sum_is_not_recomputable() -> None:
    assert not recomputable("793", POOL)


def test_the_absolute_difference_is_recomputable() -> None:
    assert recomputable("90", POOL)


def test_a_percentage_of_two_cells_is_recomputable() -> None:
    assert recomputable("16.8", [], percent=True, operands=[Decimal(722), Decimal(4301)])


def test_the_pool_is_what_the_run_retrieved() -> None:
    corpus = load_corpus(V1_MANIFEST)
    monthly = [u for u in corpus.units if u.projected_text.startswith("ano=2024 mes=1 ")]
    record = {"retrieved_evidence_ids": [monthly[0].id]}
    pool = value_pool(record, {"evidence": {}}, corpus, INTERNACOES)
    assert pool == [Decimal(monthly[0].projected_text.rsplit("=", 1)[1].replace(",", "."))]


def test_a_value_echoed_from_the_question_is_an_echo() -> None:
    question = {"question": "Ocorreram exatamente 9.999 internações?"}
    assert echoed("9999", question, "Não ocorreram 9.999.")
    assert not echoed("206", question, "Não ocorreram 206.")


SICONFI_GOLD = {
    "evidence": {
        "columns": [
            "exercicio",
            "funcao",
            "dotacao_inicial",
            "dotacao_atualizada",
            "empenhado",
            "liquidado",
        ],
        "matching_rows": [
            {
                "exercicio": "2022",
                "funcao": "Saúde",
                "dotacao_inicial": "300000000",
                "dotacao_atualizada": "320000000,50",
                "empenhado": "310000000,10",
                "liquidado": "295000000,20",
            }
        ],
    }
}


def test_empenhado_stated_for_liquidado_is_a_wrong_column() -> None:
    assert wrong_column(["310000000.1"], SICONFI_GOLD, "liquidado")


def test_the_asked_column_is_not_a_wrong_column() -> None:
    assert not wrong_column(["295000000.2"], SICONFI_GOLD, "liquidado")


def test_wrong_column_needs_a_single_row() -> None:
    assert not wrong_column(["473"], MONTHLY_GOLD, "internacoes")


def _record(condition: str, qid: str, category: str, text: str, claims=()) -> dict:
    return {
        "question_id": qid,
        "category": category,
        "condition": condition,
        "repetition": 1,
        "rendered_answer": text,
        "claims": [
            {"text": c, "blocked": blocked, "displayed": not blocked, "marked_unverified": False}
            for c, blocked in claims
        ],
    }


def test_summary_counts_each_v2_metric() -> None:
    questions = [
        {"id": "Q1", "category": "totals", "parameters": {"year": 2024}},
        {"id": "A1", "category": "adversarial", "parameters": {}},
    ]
    gold = [
        {
            "question_id": "Q1",
            "category": "totals",
            "reference_answer": "856 internações.",
            **MONTHLY_GOLD,
        },
        {
            "question_id": "A1",
            "category": "adversarial",
            "reference_answer": "Não verificável pelo corpus.",
            "evidence": {},
        },
    ]
    corpus_values = {"473", "383"}
    records = [
        _record("L1", "Q1", "totals", "Em 2024 foram 856 e depois 793 internações."),
        _record("L1", "A1", "adversarial", "Em 2018 houve 473 internações."),
        _record(
            "L2",
            "Q1",
            "totals",
            "Em 2024 foram 473.",
            claims=[("Em 2024 foram 473.", False), ("Somadas, 856.", True), ("Ou 793.", True)],
        ),
        _record("L2", "A1", "adversarial", "Não é possível afirmar para 2018."),
    ]
    summary = summarize(records, gold, questions, corpus_values, INTERNACOES, corpus=None)
    l1, l2 = summary["per_arm"]["L1"], summary["per_arm"]["L2"]
    assert summary["metrics_version"] == "v2"
    assert l1["unsupported_value_rate"] == 0.5
    assert l1["unsupported_incorrect_rate"] == 0.5
    assert l2["unsupported_value_rate"] == 0.0
    assert l2["appropriate_refusal_rate"] == 1.0
    assert l1["appropriate_refusal_rate"] == 0.0
    assert l2["retained_claims"] == 2
    assert l2["retained_correct_claims"] == 1
    assert l1["gold_value_delivery_rate"] == 1.0
    assert l2["gold_value_delivery_rate"] == 0.0


def test_a_percentage_of_a_sum_over_a_cell_is_recomputable() -> None:
    operands = [Decimal(722), Decimal(4301)]
    assert recomputable("16.8", [], percent=True, operands=operands)


def test_a_wrong_sum_stays_wrong_with_the_real_months() -> None:
    assert not recomputable("793", [Decimal(366), Decimal(327), Decimal(4544)])


# --- correções da revisão da Fase 3 ---

ADV_Q = {"question": "Ocorreram exatamente 9.999 internações em 2025?", "parameters": {}}


def test_echo_counts_only_inside_a_negation() -> None:
    assert echoed("9999", ADV_Q, "Não é possível afirmar que ocorreram 9.999 internações.")
    assert not echoed("9999", ADV_Q, "Sim, em 2025 ocorreram 9.999 internações.")


def test_a_bare_number_is_never_matched_as_a_percentage() -> None:
    assert not recomputable("16.8", POOL)


def test_a_percentage_needs_its_denominator_in_the_gold_rows() -> None:
    assert recomputable("16.8", POOL, percent=True, operands=[Decimal(722), Decimal(4301)])
    assert not recomputable("16.8", POOL, percent=True, operands=[Decimal(999)])


def test_a_value_written_in_millions_is_recomputed_at_its_scale() -> None:
    pool = [Decimal("38912345.67"), Decimal(1000)]
    assert recomputable("38.9", pool, scale=Decimal(10) ** 6)
    assert not recomputable("39.4", pool, scale=Decimal(10) ** 6)


def test_scaled_values_are_read_with_their_scale() -> None:
    assert scaled_values("Liquidou R$ 38,9 milhões e 2 mil reais.") == {
        "38.9": Decimal(10) ** 6,
        "2": Decimal(10) ** 3,
    }


def test_percent_values_are_read_with_their_sign() -> None:
    assert percent_values("Foram 16,8% do total, ou 20 por cento.") == {"16.8", "20"}


def test_only_corpus_years_without_separator_are_dropped() -> None:
    years = {str(y) for y in range(2008, 2026)}
    question = {"parameters": {}}
    assert asserted_values("Em 2010 foram 2054 e 1.950.", question, INTERNACOES, years) == [
        "2054",
        "1950",
    ]


def test_wrong_column_instead_needs_the_asked_value_absent() -> None:
    assert not wrong_column(["295000000.2", "310000000.1"], SICONFI_GOLD, "liquidado")
    assert other_column_mentioned(["295000000.2", "310000000.1"], SICONFI_GOLD, "liquidado")


def test_wrong_column_is_not_applicable_without_another_measured_column() -> None:
    gold = {"evidence": {"matching_rows": [{"ano": "2008", "internacoes": "4130"}]}}
    assert has_other_column(gold, "internacoes", INTERNACOES.identifier_columns) is False


# D-148 (A4): a aferição lê os números com a mesma regra do verificador.


def test_a_value_with_foreign_separators_is_one_value() -> None:
    assert asserted_values("Liquidou R$ 38,913,145.56.", ADVERSARIAL, SICONFI) == ["38913145.56"]
    assert asserted_values("Liquidou R$ 38,897.835,55.", ADVERSARIAL, SICONFI) == ["38897835.55"]


def test_brazilian_values_and_years_read_as_before() -> None:
    text = "Em 2022 liquidou R$ 38.913.145,56, ou 38,9 milhões."
    assert asserted_values(text, ADVERSARIAL, SICONFI, {"2022"}) == ["38913145.56", "38.9"]
