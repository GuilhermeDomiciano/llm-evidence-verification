from datetime import date

import pytest

from evidence_governance.domain import ContextObject, LgpdClassification
from evidence_governance.integrity import ContextIntegrityError, sha256_text, validate_context


def make_context(content: str, content_hash: str) -> ContextObject:
    return ContextObject(
        id="ctx-1",
        source_name="fonte",
        content=content,
        sha256=content_hash,
        version="v1",
        valid_from=date(2026, 1, 1),
        valid_until=date(2026, 12, 31),
        lgpd_classification=LgpdClassification.PUBLIC,
    )


def test_validate_context_accepts_matching_hash() -> None:
    content = "dado público"

    validate_context(make_context(content, sha256_text(content)))


def test_validate_context_rejects_changed_source() -> None:
    context = make_context("fonte alterada", sha256_text("fonte original"))

    with pytest.raises(ContextIntegrityError, match="hash"):
        validate_context(context)
