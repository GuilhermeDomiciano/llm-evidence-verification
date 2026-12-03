from hashlib import sha256

from evidence_governance.domain import ContextObject


class ContextIntegrityError(ValueError):
    """Raised when a context no longer matches its registered content hash."""


def sha256_text(content: str) -> str:
    return sha256(content.encode("utf-8")).hexdigest()


def validate_context(context: ContextObject) -> None:
    if sha256_text(context.content) != context.sha256:
        raise ContextIntegrityError(f"ContextObject {context.id} has an invalid sha256 hash")
