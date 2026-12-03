import re
from dataclasses import dataclass
from datetime import date
from enum import Enum
from pathlib import Path

from evidence_governance.derivation import DerivedFact, SourceRow
from evidence_governance.domain import ContextObject, Derivation, LgpdClassification
from evidence_governance.domains import DEFAULT_DOMAIN, get_pack
from evidence_governance.evaluation.corpus import load_manifest, verify_snapshot
from evidence_governance.integrity import sha256_text

CORPUS_VALID_FROM = date(2008, 1, 1)
CORPUS_VALID_UNTIL = date(2025, 12, 31)
LINE_PATTERN = re.compile(r"[^\n]+")
DECLARED_FIELDS = ("reporting_gap_rule", "scope", "provenance")


class SourceGroup(str, Enum):
    TABULAR = "tabular"
    PROSE = "prose"


@dataclass(frozen=True)
class EvidenceUnit:
    id: str
    context_id: str
    source_name: str
    span_text: str
    span_start: int
    span_end: int
    projected_text: str
    derivation: Derivation | None = None
    group: SourceGroup = SourceGroup.PROSE


@dataclass(frozen=True)
class Corpus:
    corpus_id: str
    reporting_gap_rule: str
    contexts: dict[str, ContextObject]
    units: list[EvidenceUnit]
    derived_count: int = 0
    domain: str = DEFAULT_DOMAIN


def _context_id(source_name: str) -> str:
    return "ctx-" + re.sub(r"[^a-z0-9]+", "-", source_name.lower()).strip("-")


def _build_context(source_name: str, content: str, version: str) -> ContextObject:
    return ContextObject(
        id=_context_id(source_name),
        source_name=source_name,
        content=content,
        sha256=sha256_text(content),
        version=version,
        valid_from=CORPUS_VALID_FROM,
        valid_until=CORPUS_VALID_UNTIL,
        lgpd_classification=LgpdClassification.PUBLIC,
    )


def _csv_units(context: ContextObject) -> list[EvidenceUnit]:
    units: list[EvidenceUnit] = []
    offset = 0
    header: list[str] = []
    for number, line in enumerate(context.content.split("\n"), start=1):
        start, offset = offset, offset + len(line) + 1
        stripped = line.strip()
        if not stripped:
            continue
        values = stripped.split(";")
        if not header:
            header = values
            continue
        projected = " ".join(f"{name}={value}" for name, value in zip(header, values, strict=False))
        span_start = start + line.index(stripped)
        units.append(
            EvidenceUnit(
                id=f"{context.id}#L{number:04d}",
                context_id=context.id,
                source_name=context.source_name,
                span_text=stripped,
                span_start=span_start,
                span_end=span_start + len(stripped),
                projected_text=projected,
                group=SourceGroup.TABULAR,
            )
        )
    return units


def _text_units(context: ContextObject) -> list[EvidenceUnit]:
    """One unit per non-empty line.

    Lines keep evidence spans precise and comparable in length to CSV rows, so
    a long prose section cannot outrank a data row purely by accumulating term
    occurrences.
    """
    units: list[EvidenceUnit] = []
    for number, match in enumerate(LINE_PATTERN.finditer(context.content), start=1):
        span_text = match.group()
        units.append(
            EvidenceUnit(
                id=f"{context.id}#P{number:04d}",
                context_id=context.id,
                source_name=context.source_name,
                span_text=span_text,
                span_start=match.start(),
                span_end=match.end(),
                projected_text=span_text,
                group=SourceGroup.PROSE,
            )
        )
    return units


def _units_for(context: ContextObject) -> list[EvidenceUnit]:
    if context.source_name.endswith(".csv"):
        return _csv_units(context)
    return _text_units(context)


def _source_rows(context: ContextObject, units: list[EvidenceUnit]) -> list[SourceRow]:
    header = next(
        (line.strip().split(";") for line in context.content.split("\n") if line.strip()), []
    )
    rows = []
    for unit in units:
        values = unit.span_text.split(";")
        if len(values) != len(header):
            continue
        rows.append(
            SourceRow(
                values=dict(zip(header, values, strict=True)),
                context_id=unit.context_id,
                span_text=unit.span_text,
                span_start=unit.span_start,
                span_end=unit.span_end,
                context_sha256=context.sha256,
            )
        )
    return rows


def _derived_units(context: ContextObject, facts: list[DerivedFact]) -> list[EvidenceUnit]:
    """Wrap derived facts as evidence units.

    A derived unit carries no span of its own: its verifiable offsets live in
    the derivation inputs, each of which is a literal span.
    """
    return [
        EvidenceUnit(
            id=f"{context.id}#D{index:04d}",
            context_id=context.id,
            source_name=context.source_name,
            span_text=fact.projected_text,
            span_start=0,
            span_end=0,
            projected_text=fact.projected_text,
            derivation=fact.derivation,
            group=SourceGroup.TABULAR,
        )
        for index, fact in enumerate(facts, start=1)
    ]


def _manifest_units(context: ContextObject, manifest: dict[str, object]) -> list[EvidenceUnit]:
    """One unit per policy the manifest declares.

    The corpus states its own limits in the manifest: the notification gap, the
    temporal and thematic scope, and the provenance. Those statements are
    evidence about the corpus, and a question about what the corpus cannot
    support needs them. Each value appears literally in the manifest text, so
    the offsets are verifiable like any other span.
    """
    units = []
    for index, field in enumerate(DECLARED_FIELDS, start=1):
        value = manifest.get(field)
        if not isinstance(value, str) or value not in context.content:
            continue
        start = context.content.index(value)
        units.append(
            EvidenceUnit(
                id=f"{context.id}#M{index:04d}",
                context_id=context.id,
                source_name=context.source_name,
                span_text=value,
                span_start=start,
                span_end=start + len(value),
                projected_text=f"{field} {value}",
                group=SourceGroup.PROSE,
            )
        )
    return units


def load_corpus(manifest_path: Path) -> Corpus:
    verify_snapshot(manifest_path)
    manifest = load_manifest(manifest_path)
    corpus_id = str(manifest["corpus_id"])
    pack = get_pack(str(manifest.get("domain", DEFAULT_DOMAIN)))
    contexts: dict[str, ContextObject] = {}
    literal: list[EvidenceUnit] = []
    derived: list[EvidenceUnit] = []
    for source in manifest["sources"]:
        source_name = str(source["snapshot_path"])
        content = (manifest_path.parent / source_name).read_text(encoding="utf-8")
        context = _build_context(source_name, content, corpus_id)
        contexts[context.id] = context
        units = _units_for(context)
        literal.extend(units)
        if source_name.endswith(".csv"):
            derived.extend(_derived_units(context, pack.derive(_source_rows(context, units))))
    manifest_context = _build_context(
        "manifest.json", manifest_path.read_text(encoding="utf-8"), corpus_id
    )
    contexts[manifest_context.id] = manifest_context
    literal.extend(_manifest_units(manifest_context, manifest))
    return Corpus(
        corpus_id=corpus_id,
        reporting_gap_rule=str(manifest["reporting_gap_rule"]),
        contexts=contexts,
        units=literal + derived,
        derived_count=len(derived),
        domain=pack.name,
    )


def corpus_from_context(
    context: ContextObject, corpus_id: str = "demo", reporting_gap_rule: str = ""
) -> Corpus:
    return Corpus(
        corpus_id=corpus_id,
        reporting_gap_rule=reporting_gap_rule,
        contexts={context.id: context},
        units=_text_units(context),
    )
