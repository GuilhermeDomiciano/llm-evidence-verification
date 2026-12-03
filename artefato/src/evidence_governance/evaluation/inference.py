"""Sets that approve or reject the inference stage (D-139).

Synthetic pairs come from methodology facts the builder writes and the author
approves one by one; each fact yields a sustained, a contradicted and an
unsupported sentence about the same prose unit, so the label comes from the
construction. Thresholds are chosen on these pairs only. The real set, labelled
by the author, is where the stage is approved or rejected.
"""

import json
from pathlib import Path

from evidence_governance.corpus import Corpus
from evidence_governance.inference import numberless

LABELS = ("supported", "contradicted", "unsupported")


class FactError(ValueError):
    """Raised when a methodology fact cannot become a labelled pair."""


class UnapprovedFactError(ValueError):
    """Raised when thresholds would be chosen on facts the author has not approved."""


def _is_key_value(text: str) -> bool:
    first = text.split()[0] if text.split() else ""
    return "=" in first


def load_facts(path: Path, corpus: Corpus) -> list[dict[str, object]]:
    """The facts of one domain, checked against the corpus they cite."""
    facts = json.loads(path.read_text(encoding="utf-8"))
    units = {unit.id: unit for unit in corpus.units}
    seen: set[str] = set()
    for fact in facts:
        fact_id = str(fact["id"])
        if fact_id in seen:
            raise FactError(f"fato repetido: {fact_id}")
        seen.add(fact_id)
        unit = units.get(str(fact["unit_id"]))
        if unit is None:
            raise FactError(f"{fact_id}: unidade inexistente no corpus: {fact['unit_id']}")
        if unit.derivation is not None or _is_key_value(unit.projected_text):
            raise FactError(f"{fact_id}: a premissa é uma unidade chave=valor, não prosa")
        for label in LABELS:
            if not numberless(str(fact[label])):
                raise FactError(
                    f"{fact_id}: a frase '{label}' tem número e nunca chegaria ao modelo"
                )
    return facts


def synthetic_pairs(facts: list[dict[str, object]], corpus: Corpus) -> list[dict[str, object]]:
    """Three labelled pairs per fact: premise = the cited prose unit."""
    units = {unit.id: unit for unit in corpus.units}
    pairs = []
    for fact in facts:
        unit = units[str(fact["unit_id"])]
        for label in LABELS:
            pairs.append(
                {
                    "pair_id": f"{fact['id']}-{label}",
                    "fact_id": str(fact["id"]),
                    "premise_unit_id": unit.id,
                    "premise": unit.projected_text,
                    "hypothesis": str(fact[label]),
                    "label": label,
                }
            )
    return pairs


def require_author_approval(facts: list[dict[str, object]]) -> None:
    pending = [str(fact["id"]) for fact in facts if fact.get("author_approved") is not True]
    if pending:
        raise UnapprovedFactError("fatos sem aprovação do autor: " + ", ".join(pending))


# --- Conjunto real, rotulado pelo autor ------------------------------------

AUTHOR_LABELS = ("sustentada", "contradita", "sem base", "ininteligível")
SHEET_COLUMNS = ("item_id", "claim", "premises", "label")
# The author fills workbooks (.xlsx, D-139); .csv is still read, for old sheets and tests.
FIRST_PASS_SHEET = "real.xlsx"
SECOND_PASS_SHEET = "real-second.xlsx"


class LabelError(ValueError):
    """Raised when the author's label sheet cannot be read as labels."""


CONTEXT_SENTENCES = 2


def claim_context(
    record: dict[str, object], index: int, questions: dict[str, str] | None = None
) -> dict[str, object]:
    """What a human needs to read one sentence: the question and the sentences before it.

    Only the labeller sees this; the verifier still judges the sentence alone.
    """
    claims = list(record["claims"])  # type: ignore[call-overload]
    before = [str(c["text"]) for c in claims[max(0, index - CONTEXT_SENTENCES) : index]]
    question = (questions or {}).get(str(record.get("question_id", "")), "")
    return {"question": question, "before": before}


def sample_real_claims(
    runs: list[tuple[str, Path]],
    corpus: Corpus,
    per_run: int,
    seed: int,
    questions: dict[str, str] | None = None,
) -> list[dict[str, object]]:
    """Number-less sentences the L2 displayed with the unverified mark, per run.

    Repeated sentences are kept once, in the first run that shows them. The
    premises are the ones the stage would use: the units the sentence cites,
    or every retrieved unit when it cites none.
    """
    import random

    from evidence_governance.inference import cited_premises
    from evidence_governance.retrieval import RetrievedEvidence

    units = {unit.id: unit for unit in corpus.units}
    seen: set[str] = set()
    items: list[dict[str, object]] = []
    for run, path in runs:
        candidates = []
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line:
                continue
            record = json.loads(line)
            if record["condition"] != "L2":
                continue
            retrieved = [
                RetrievedEvidence(unit=units[uid], score=0.0)
                for uid in record["retrieved_evidence_ids"]
                if uid in units
            ]
            for index, claim in enumerate(record["claims"]):
                text = str(claim["text"])
                key = " ".join(text.split())
                if (
                    not claim.get("displayed", True)
                    or not claim.get("marked_unverified", False)
                    or not numberless(text, shown=len(record["retrieved_evidence_ids"]))
                    or key in seen
                ):
                    continue
                seen.add(key)
                candidates.append(
                    {
                        "item_id": f"{run}:{record['run_id']}:{claim['claim_id']}",
                        "run": run,
                        "run_id": record["run_id"],
                        "claim_id": claim["claim_id"],
                        "claim": text,
                        **claim_context(record, index, questions),
                        "premises": [
                            {"unit_id": item.unit.id, "text": item.unit.projected_text}
                            for item in cited_premises(text, retrieved)
                        ],
                    }
                )
        chosen = random.Random(seed).sample(candidates, min(per_run, len(candidates)))
        items.extend(sorted(chosen, key=lambda item: str(item["item_id"])))
    return items


def write_label_sheet(items: list[dict[str, object]], path: Path) -> None:
    """The sheet the author fills: one sentence, its premises, an empty label column."""
    import csv

    if path.suffix == ".xlsx":
        from evidence_governance.evaluation.label_workbook import write_workbook

        write_workbook(items, path)
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=SHEET_COLUMNS)
        writer.writeheader()
        for item in items:
            premises = "\n".join(
                f"[{p['unit_id']}] {p['text']}"
                for p in item["premises"]  # type: ignore[union-attr]
            )
            writer.writerow(
                {
                    "item_id": item["item_id"],
                    "claim": item["claim"],
                    "premises": premises,
                    "label": "",
                }
            )


def load_labels(path: Path) -> list[dict[str, str]]:
    import csv

    if path.suffix == ".xlsx":
        from evidence_governance.evaluation.label_workbook import read_workbook

        rows = read_workbook(path)
    else:
        rows = list(csv.DictReader(path.open(encoding="utf-8")))
    for row in rows:
        if row["label"].strip() not in AUTHOR_LABELS:
            raise LabelError(f"{row['item_id']}: rótulo inválido ou vazio: {row['label']!r}")
    return [{**row, "label": row["label"].strip()} for row in rows]


def cohen_kappa(first: list[str], second: list[str]) -> float:
    """Agreement between two passes beyond chance."""
    total = len(first)
    if total == 0 or total != len(second):
        raise ValueError("as duas passadas precisam ter o mesmo número de itens")
    observed = sum(a == b for a, b in zip(first, second, strict=True)) / total
    categories = set(first) | set(second)
    expected = sum((first.count(c) / total) * (second.count(c) / total) for c in categories)
    return 1.0 if expected == 1 else (observed - expected) / (1 - expected)


def labels_digest(domain_dir: Path) -> str:
    """sha256 of what approval depends on: each (item, first label) and the items' premises.

    The second pass lives in its own sheet, so filling it never moves this digest.
    """
    import hashlib

    labels = sorted(
        (row["item_id"], row["label"]) for row in load_labels(domain_dir / FIRST_PASS_SHEET)
    )
    items = hashlib.sha256((domain_dir / "real-items.json").read_bytes()).hexdigest()
    canonical = json.dumps({"labels": labels, "items_sha256": items}, ensure_ascii=False)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def freeze_labels(path: Path) -> str:
    """Write labels.lock once, after validating every label; a second freeze is refused.

    Re-freezing after seeing the model's scores would tune the real set to the model.
    """
    lock = path.with_name("labels.lock")
    if lock.exists():
        raise LabelError(f"rótulos já congelados em {lock}; recongelar não é permitido")
    digest = labels_digest(path.parent)
    lock.write_text(digest + "\n", encoding="utf-8")
    return digest


def second_pass_ids(item_ids: list[str], fraction: float, seed: int) -> list[str]:
    """The seeded subset for the second pass, in sheet order."""
    import random

    size = max(1, round(len(item_ids) * fraction))
    chosen = set(random.Random(seed).sample(sorted(item_ids), size))
    return [item_id for item_id in item_ids if item_id in chosen]


def write_second_pass(domain_dir: Path, fraction: float = 0.3, seed: int = 42) -> Path:
    """A blind sheet for the second pass: same sentences and premises, no first label."""
    sheet = domain_dir / SECOND_PASS_SHEET
    if sheet.exists():
        raise LabelError(f"{sheet} já existe; a segunda passada nunca é sobrescrita")
    items = json.loads((domain_dir / "real-items.json").read_text(encoding="utf-8"))
    chosen = set(second_pass_ids([str(item["item_id"]) for item in items], fraction, seed))
    write_label_sheet([item for item in items if item["item_id"] in chosen], sheet)
    return sheet


RESERVED_RATERS = ("real", "second", "items")


def rater_sheet_path(domain_dir: Path, rater: str) -> Path:
    """`real-<rater>.xlsx`; the rater is a plain slug, never a person's name or a path."""
    import re

    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", rater) or rater in RESERVED_RATERS:
        raise LabelError(f"nome de avaliador inválido: {rater!r} (use algo como 'avaliador-2')")
    return domain_dir / f"real-{rater}.xlsx"


def write_rater_sheet(domain_dir: Path, rater: str, fraction: float = 0.3, seed: int = 42) -> Path:
    """A blind sheet for an independent rater: the second pass's items, built from
    real-items.json only, so the author's labels never reach it."""
    sheet = rater_sheet_path(domain_dir, rater)
    if sheet.exists():
        raise LabelError(f"{sheet} já existe; a planilha de um avaliador nunca é sobrescrita")
    items = json.loads((domain_dir / "real-items.json").read_text(encoding="utf-8"))
    chosen = set(second_pass_ids([str(item["item_id"]) for item in items], fraction, seed))
    write_label_sheet([item for item in items if item["item_id"] in chosen], sheet)
    return sheet


def _agreement_with_first(domain_dir: Path, other: Path) -> tuple[float, int]:
    first = {row["item_id"]: row["label"] for row in load_labels(domain_dir / FIRST_PASS_SHEET)}
    second = load_labels(other)
    missing = [row["item_id"] for row in second if row["item_id"] not in first]
    if missing:
        raise LabelError(f"itens de {other.name} fora da amostra: {missing[:3]}")
    kappa = cohen_kappa([first[r["item_id"]] for r in second], [r["label"] for r in second])
    return kappa, len(second)


def inter_rater_agreement(domain_dir: Path, rater: str) -> tuple[float, int]:
    """Cohen's κ between the author's first labels and an independent rater's."""
    return _agreement_with_first(domain_dir, rater_sheet_path(domain_dir, rater))


def intra_rater_agreement(domain_dir: Path) -> tuple[float, int]:
    """Cohen's κ between the first labels and the blind second pass, on the items of both."""
    return _agreement_with_first(domain_dir, domain_dir / SECOND_PASS_SHEET)


# --- Seleção (sintético) e aprovação (real) --------------------------------

GRID_TAU = (0.5, 0.6, 0.7, 0.8, 0.9, 0.95)
GRID_KAPPA = (0.05, 0.1, 0.2, 0.3, 0.5)
MIN_SYNTHETIC_PRECISION = 0.95
MIN_MACRO_F1 = 0.70
MIN_CONTRADICTED_RECALL = 0.80
MAX_FALSE_PROMOTION_UPPER = 0.10


def wilson_upper(failures: int, n: int, z: float = 1.96) -> float:
    """Upper bound of the Wilson interval for a failure rate; 1.0 without observations."""
    if n == 0:
        return 1.0
    from math import sqrt

    p = failures / n
    centre = p + z * z / (2 * n)
    margin = z * sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (centre + margin) / (1 + z * z / n)


def score_pairs(classifier: object, pairs: list[dict[str, object]]) -> list[dict[str, object]]:
    """Maximum entailment and contradiction over each pair's premises."""
    from evidence_governance.verification import CITATION_PATTERN

    scored = []
    for pair in pairs:
        hypothesis = CITATION_PATTERN.sub(" ", str(pair["hypothesis"])).strip()
        premises = pair.get("premises") or [pair["premise"]]
        scores = [classifier.classify(str(p), hypothesis) for p in premises]  # type: ignore[attr-defined]
        scored.append(
            {
                **{k: v for k, v in pair.items() if k not in ("premises", "premise")},
                "entailment": max(s.entailment for s in scores),
                "contradiction": max(s.contradiction for s in scores),
                "truncated": any(s.truncated for s in scores),
            }
        )
    return scored


def _promoted(item: dict[str, object], tau: float, kappa: float) -> bool:
    return float(item["entailment"]) >= tau and float(item["contradiction"]) < kappa  # type: ignore[arg-type]


def select_thresholds(scored: list[dict[str, object]]) -> dict[str, object]:
    """On synthetic pairs only: most correct promotions with precision ≥ 0,95.

    Ties go to the higher τ, then the lower κ. No qualifying point selects
    nothing, and the stage stays out of that domain.
    """
    grid = []
    for tau in GRID_TAU:
        for kappa in GRID_KAPPA:
            promoted = [item for item in scored if _promoted(item, tau, kappa)]
            correct = sum(1 for item in promoted if item["label"] == "supported")
            precision = correct / len(promoted) if promoted else None
            grid.append(
                {
                    "tau": tau,
                    "kappa": kappa,
                    "promoted": len(promoted),
                    "correct": correct,
                    "precision": precision,
                    "qualifies": precision is not None and precision >= MIN_SYNTHETIC_PRECISION,
                }
            )
    qualifying = [point for point in grid if point["qualifies"]]
    best = (
        max(qualifying, key=lambda p: (p["correct"], p["tau"], -p["kappa"]))  # type: ignore[operator]
        if qualifying
        else None
    )
    return {
        "selected": {"tau": best["tau"], "kappa": best["kappa"]} if best else None,
        "grid": grid,
    }


def approve(scored: list[dict[str, object]], tau: float, kappa: float) -> dict[str, object]:
    """On the author's labels, with τ and κ frozen: approve or reject the stage.

    "ininteligível" items stay out of every rate and are counted apart. When
    the real set has no contradicted sentence, the contradicted recall cannot
    be measured; it is reported as not applicable instead of a guess.
    """
    from statistics import mean

    usable = [item for item in scored if item["label"] != "ininteligível"]
    confusion = {"supported": {"supported": 0, "not": 0}, "not": {"supported": 0, "not": 0}}
    for item in usable:
        actual = "supported" if item["label"] == "sustentada" else "not"
        predicted = "supported" if _promoted(item, tau, kappa) else "not"
        confusion[actual][predicted] += 1
    f1 = {}
    for label, other in (("supported", "not"), ("not", "supported")):
        tp = confusion[label][label]
        fp = confusion[other][label]
        fn = confusion[label][other]
        f1[label] = 0.0 if 2 * tp + fp + fn == 0 else 2 * tp / (2 * tp + fp + fn)
    contradicted = [item for item in usable if item["label"] == "contradita"]
    recall = (
        sum(not _promoted(item, tau, kappa) for item in contradicted) / len(contradicted)
        if contradicted
        else None
    )
    promotions = sum(1 for item in usable if _promoted(item, tau, kappa))
    false = sum(
        1 for item in usable if _promoted(item, tau, kappa) and item["label"] != "sustentada"
    )
    upper = wilson_upper(false, promotions)
    macro_f1 = mean(f1.values())
    approved = (
        promotions > 0
        and macro_f1 >= MIN_MACRO_F1
        and (recall is None or recall >= MIN_CONTRADICTED_RECALL)
        and upper <= MAX_FALSE_PROMOTION_UPPER
    )
    return {
        "tau": tau,
        "kappa": kappa,
        "items": len(scored),
        "unintelligible": len(scored) - len(usable),
        "confusion_matrix": confusion,
        "macro_f1": macro_f1,
        "contradicted_recall": recall,
        "contradicted_items": len(contradicted),
        "promotions": promotions,
        "false_promotions": false,
        "precision": (promotions - false) / promotions if promotions else None,
        "false_promotion_upper": upper,
        "approved": approved,
    }


# --- Execução por domínio (comandos select-inference e approve-inference) ---


def _digest(data: object) -> str:
    import hashlib

    return hashlib.sha256(
        json.dumps(data, ensure_ascii=False, sort_keys=True).encode("utf-8")
    ).hexdigest()


def select_domain(
    facts_path: Path, corpus: Corpus, classifier: object, output: Path
) -> dict[str, object]:
    """Approved facts → synthetic pairs → scores → thresholds, written to `output`."""
    facts = load_facts(facts_path, corpus)
    require_author_approval(facts)
    pairs = synthetic_pairs(facts, corpus)
    scored = score_pairs(classifier, pairs)
    result = {
        **select_thresholds(scored),
        "pairs": len(pairs),
        "facts": len(facts),
        "pairs_sha256": _digest(pairs),
        "model_id": classifier.model_id,  # type: ignore[attr-defined]
        "revision": classifier.revision,  # type: ignore[attr-defined]
        "scored": scored,
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return result


def approve_domain(domain_dir: Path, classifier: object) -> dict[str, object]:
    """Frozen labels + frozen thresholds → approval, written to approval.json."""

    sheet = domain_dir / FIRST_PASS_SHEET
    lock = domain_dir / "labels.lock"
    if not lock.is_file():
        raise LabelError("rótulos não congelados: rode o congelamento antes de aprovar")
    digest = labels_digest(domain_dir)
    if lock.read_text(encoding="utf-8").strip() != digest:
        raise LabelError("a planilha mudou depois de congelada")
    selection = json.loads((domain_dir / "selection.json").read_text(encoding="utf-8"))
    if not selection.get("selected"):
        raise LabelError(
            "a seleção não qualificou nenhum limiar: o estágio fica fora deste domínio"
        )
    labels = {row["item_id"]: row["label"] for row in load_labels(sheet)}
    items = json.loads((domain_dir / "real-items.json").read_text(encoding="utf-8"))
    pairs = [
        {
            "item_id": item["item_id"],
            "label": labels[item["item_id"]],
            "hypothesis": item["claim"],
            "premises": [p["text"] for p in item["premises"]],
        }
        for item in items
    ]
    tau = float(selection["selected"]["tau"])
    kappa = float(selection["selected"]["kappa"])
    scored = score_pairs(classifier, pairs)
    result = {
        **approve(scored, tau, kappa),
        "labels_sha256": digest,
        "model_id": classifier.model_id,  # type: ignore[attr-defined]
        "revision": classifier.revision,  # type: ignore[attr-defined]
        "scored": scored,
    }
    (domain_dir / "approval.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return result
