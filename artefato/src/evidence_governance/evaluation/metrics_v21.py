"""Metric v2.1 (D-138): numbers v2 counted as values without being values.

Declared **after** the first Claude runs were read, so it is post hoc and is
always reported beside v2, never in its place. Every rule removes a number
that names or locates something instead of measuring it:

- a number right after a label that names a thing: "função 16", "Anexo 02",
  "evidência 10", "código 412100", "Lei nº 4.320/64", "art. 35";
- an ordinal: "6º bimestre";
- the percentage constant of a formula: "× 100";
- a number glued to letters, as in a file name: "RDTO2408.dbc";
- a classification code before its capitalised name: "16 – Habitação";
- a calendar date: "28/11/2026".

A number the corpus cannot back stays a value even when it is true in the
world ("mínimo constitucional de 25%", "300 mil habitantes"): the corpus is
the only source the architecture accepts.

v2.1 also reads a negation that only repeats the question's own number as a
refusal (v2 counted it as asserting a value), and attributes every
unsupported value to a cause. See `summarize(..., version="v2.1")`.
"""

import re

from evidence_governance.domains import DomainPack
from evidence_governance.evaluation.metrics_v2 import asserted_values

LABELLED = re.compile(
    r"\b(?:funç(?:ão|ões)|subfunç(?:ão|ões)|anexos?|bimestres?|evid[êe]ncias?|c[óo]digos?"
    r"|art(?:igo)?s?\.?|lei(?:\s+complementar)?|itens?|item|p[áa]ginas?|se[çc](?:ão|ões))"
    r"\s+(?:n[º°o]\.?\s*)?\d[\d.]*(?:/\d+)?",
    re.IGNORECASE,
)
ORDINAL = re.compile(r"\b\d+\s*[º°ª]")
PERCENT_CONSTANT = re.compile(r"[×x*]\s*100\b")
# O código é um número inteiro: não pode ser o fim de "10.161.148" nem um valor em reais.
CODE_NAME = re.compile(
    r"(?<![\d.,])(?<!R\$)(?<!R\$\s)\b\d+\s*[–-]\s*(?=[A-ZÁÉÍÓÚÂÊÔÃÕÇ][a-záéíóúâêôãõç])"
)
DATE = re.compile(r"\b\d{1,2}/\d{1,2}/\d{2,4}\b")
IN_WORD = re.compile(r"[A-Za-zÀ-ÿ_]+\d[\w.]*|\d+[A-Za-zÀ-ÿ_][\w.]*")


def _clean_v21(text: str) -> str:
    for pattern in (DATE, LABELLED, ORDINAL, PERCENT_CONSTANT, CODE_NAME, IN_WORD):
        text = pattern.sub(" ", text)
    return text


def asserted_values_v21(
    text: str,
    question: dict[str, object],
    pack: DomainPack,
    years: set[str] | None = None,
) -> list[str]:
    """The v2 values of the text, without labels, ordinals, constants and file names."""
    return asserted_values(_clean_v21(text), question, pack, years)


class MetricInvariantError(ValueError):
    """Raised when v2.1 would count a value v2 did not see."""


def check_only_removes(
    text: str,
    question: dict[str, object],
    pack: DomainPack,
    years: set[str] | None = None,
) -> None:
    """v2.1 may only drop values v2 counted, never create one.

    A first draft of the code rule cut "R$ 10.161.148 – Dotação" into
    "10.161." and raised the L2 rate of domain 2 from 2,8 % to 12,8 %; this
    check makes that class of mistake stop the scoring instead.
    """
    from collections import Counter

    created = Counter(asserted_values_v21(text, question, pack, years)) - Counter(
        asserted_values(text, question, pack, years)
    )
    if created:
        raise MetricInvariantError(f"v2.1 criou valores {sorted(created)} em: {text[:120]}")
