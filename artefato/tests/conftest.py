from datetime import date
from pathlib import Path

import pytest

from evidence_governance.corpus import Corpus, corpus_from_context
from evidence_governance.domain import ContextObject, LgpdClassification
from evidence_governance.integrity import sha256_text


@pytest.fixture
def context() -> ContextObject:
    content = (Path(__file__).parents[1] / "data" / "fonte_demo.txt").read_text(encoding="utf-8")
    return ContextObject(
        id="ctx-demo-001",
        source_name="SI-PNI demonstrativo",
        content=content,
        sha256=sha256_text(content),
        version="2026-08",
        valid_from=date(2026, 1, 1),
        valid_until=date(2026, 12, 31),
        lgpd_classification=LgpdClassification.PUBLIC,
    )


@pytest.fixture
def evaluation_corpus() -> Corpus:
    """A two-line stand-in for the real corpus, with values a claim can cite."""
    content = (
        "Em 2008 foram registradas 4130 internações obstétricas em Palmas.\n"
        "Em 2009 foram registradas 4222 internações obstétricas em Palmas.\n"
    )
    return corpus_from_context(
        ContextObject(
            id="ctx-internacoes-sintetico",
            source_name="internações sintéticas",
            content=content,
            sha256=sha256_text(content),
            version="2026-09",
            valid_from=date(2008, 1, 1),
            valid_until=date(2025, 12, 31),
            lgpd_classification=LgpdClassification.PUBLIC,
        ),
        corpus_id="sintetico",
    )
