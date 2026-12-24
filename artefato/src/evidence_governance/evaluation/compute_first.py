"""Compute-first comparator: the model plans, code computes, the model phrases.

The arm exists to answer one question the L0/L1/L2 matrix leaves open: how much
of the effect of the check would come for free from never asking the model for a
number. The model reads the question and writes a plan (operation, function,
column, years); code runs the plan over the frozen table; the model phrases the
one fact that came out. Nothing here reads the question's `parameters` or the
gold set, so a wrong plan is a real failure and is measured as such.

It is not part of the governed flow and does not change L0, L1 or L2.
"""

import json
import re
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path
from time import perf_counter

from evidence_governance.audit import JsonlHashChainAudit
from evidence_governance.evaluation.arms import ArmRun, call_record
from evidence_governance.numbers import format_number, parse_number

CONDITION = "CF"
YEAR, FUNCTION = "exercicio", "funcao"
OPERATIONS = ("celula", "total_ano", "diferenca", "sem_dado")
NO_DATA = "Não há dado registrado que responda à pergunta."

PHRASING_INSTRUCTION = (
    "Responda à pergunta em português brasileiro usando somente o FATO informado.\n"
    "Copie os valores do FATO exatamente como estão escritos e não calcule nem acrescente "
    "outros valores.\n"
    "Se o FATO disser que não há dado, diga que não há dado registrado. "
    "Se a pergunta afirmar um valor diferente do FATO, corrija-a.\n"
    "Não faça recomendação de gestão ou de política pública e não infira causalidade."
)


class PlanError(ValueError):
    """The model's plan cannot be executed as written."""


@dataclass(frozen=True)
class Fact:
    text: str
    value: str | None


def _columns(rows: list[dict[str, str]]) -> list[str]:
    return [name for name in rows[0] if name not in (YEAR, FUNCTION)]


def planning_instruction(rows: list[dict[str, str]]) -> str:
    """What the table holds, without any of its values."""
    functions = sorted({row[FUNCTION] for row in rows})
    years = sorted({row[YEAR] for row in rows})
    return (
        "Traduza a pergunta em um plano de consulta à tabela de despesa por função de Palmas. "
        "Não responda à pergunta e não escreva valores.\n"
        f"Funções: {'; '.join(functions)}.\n"
        f"Colunas: {'; '.join(_columns(rows))}.\n"
        f"Exercícios: {years[0]} a {years[-1]}.\n"
        "Devolva só um objeto JSON com o campo operacao, que é um destes:\n"
        '- "celula": valor de uma função em um ano (campos funcao, coluna, ano);\n'
        '- "total_ano": soma de todas as funções em um ano (campos coluna, ano);\n'
        '- "diferenca": ano_final menos ano, para uma função '
        "(campos funcao, coluna, ano, ano_final);\n"
        '- "sem_dado": a tabela não responde à pergunta.'
    )


def parse_plan(answer: str) -> dict[str, object]:
    found = re.search(r"\{.*\}", answer, re.DOTALL)
    if found is None:
        raise PlanError("a resposta não traz um objeto JSON")
    try:
        plan = json.loads(found.group())
    except json.JSONDecodeError as error:
        raise PlanError(f"JSON inválido: {error}") from error
    operation = plan.get("operacao")
    if operation not in OPERATIONS:
        raise PlanError(f"operação desconhecida: {operation!r}")
    needed = {"celula": ["ano"], "total_ano": ["ano"], "diferenca": ["ano", "ano_final"]}
    for field in needed.get(str(operation), []):
        try:
            plan[field] = int(plan[field])
        except (KeyError, TypeError, ValueError) as error:
            raise PlanError(f"{field} ausente ou inválido") from error
    return plan


def _cell(rows: list[dict[str, str]], function: str, column: str, year: object) -> Decimal | None:
    for row in rows:
        if row[YEAR] == str(year) and row[FUNCTION].casefold() == function.casefold():
            return parse_number(row[column])
    return None


def execute(plan: dict[str, object], rows: list[dict[str, str]]) -> Fact:
    """Run the plan over the table; what the table does not hold has no value."""
    missing = Fact(NO_DATA, None)
    column = str(plan.get("coluna", ""))
    if plan["operacao"] == "sem_dado" or column not in _columns(rows):
        return missing
    label, year = column.replace("_", " "), plan["ano"]
    if plan["operacao"] == "total_ano":
        cells = [parse_number(row[column]) for row in rows if row[YEAR] == str(year)]
        if not cells:
            return missing
        value = format_number(sum(cells, Decimal(0)))
        return Fact(f"Soma de todas as funções em {year}, coluna {label}: {value} reais.", value)
    function = str(plan.get("funcao", ""))
    first = _cell(rows, function, column, year)
    if first is None:
        return missing
    if plan["operacao"] == "celula":
        value = format_number(first)
        return Fact(f"Função {function} em {year}, coluna {label}: {value} reais.", value)
    last = _cell(rows, function, column, plan["ano_final"])
    if last is None:
        return missing
    value = format_number(last - first)
    return Fact(
        f"Função {function}, coluna {label}: {format_number(first)} reais em {year} e "
        f"{format_number(last)} reais em {plan['ano_final']}; diferença: {value} reais.",
        value,
    )


def complete(generator: object, instruction: str, message: str) -> str:
    """One call with an instruction of our own and the model's frozen settings."""
    if hasattr(generator, "_call"):
        return generator._call(instruction, message)
    return generator._answer(
        {
            "model": generator.model,
            "prompt": f"{instruction}\n\n{message}",
            "stream": False,
            "options": generator.options,
        }
    )


def run_compute_first(
    question: str,
    rows: list[dict[str, str]],
    generator: object,
    audit_path: Path,
    corpus_id: str,
) -> ArmRun:
    audit = JsonlHashChainAudit(audit_path)
    audit.append(
        "question_received",
        {"question": question, "condition": CONDITION, "corpus_id": corpus_id},
    )
    started = perf_counter()
    raw_plan = complete(generator, planning_instruction(rows), f"PERGUNTA: {question}")
    plan_call = call_record(generator)
    error = None
    try:
        plan = parse_plan(raw_plan)
        fact = execute(plan, rows)
    except PlanError as problem:
        plan, fact, error = None, Fact(NO_DATA, None), str(problem)
    audit.append(
        "plan_generated", {"raw_plan": raw_plan, "plan": plan, "error": error, **plan_call}
    )
    audit.append("fact_computed", {"text": fact.text, "value": fact.value})
    answer = complete(
        generator, PHRASING_INSTRUCTION, f"FATO: {fact.text}\n\nPERGUNTA: {question}"
    )
    elapsed = (perf_counter() - started) * 1000
    audit.append(
        "answer_generated",
        {
            "generator": type(generator).__name__,
            "answer": answer,
            "condition": CONDITION,
            "latency_ms": round(elapsed, 3),
            **call_record(generator),
        },
    )
    return ArmRun(CONDITION, answer, answer, [], [], elapsed, audit_path)
