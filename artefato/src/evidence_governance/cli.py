import argparse
import csv
import hashlib
import json
import os
import re
from collections.abc import Callable
from datetime import UTC, date, datetime
from pathlib import Path

from evidence_governance.audit import AuditIntegrityError, JsonlHashChainAudit, verify_audit
from evidence_governance.corpus import corpus_from_context, load_corpus
from evidence_governance.derivation import DerivationIntegrityError, check_derivations
from evidence_governance.domain import ContextObject, Decision, LgpdClassification, Verdict
from evidence_governance.domains import get_pack
from evidence_governance.evaluation.baselines import (
    MeasurementInProgress,
    corpus_values,
    run_all_arms,
    summarize,
)
from evidence_governance.evaluation.corpus import (
    CorpusIntegrityError,
    build_snapshot,
    build_snapshot_from,
    load_manifest,
    verify_snapshot,
)
from evidence_governance.evaluation.freeze import (
    LocalOllamaClient,
    OllamaUnavailable,
    build_freeze,
    check_generator_health,
    load_freeze,
    verify_freeze,
    write_freeze,
)
from evidence_governance.evaluation.gold import build_gold_set
from evidence_governance.evaluation.metrics_v2 import corpus_years
from evidence_governance.evaluation.metrics_v2 import summarize as summarize_v2
from evidence_governance.evaluation.metrics_v21 import check_only_removes
from evidence_governance.evaluation.questions import question_inventory, validate_question_inventory
from evidence_governance.evaluation.regovern import RecordedGenerator, RegovernError
from evidence_governance.evaluation.retrieval import score_retrieval
from evidence_governance.evaluation.review import check_validation, write_benchmark
from evidence_governance.evaluation.selection import (
    derive_pairs,
    load_pairs,
    pairs_digest,
    rows_from_result,
    summarize_scores,
    write_pairs,
)
from evidence_governance.evaluation.siconfi import (
    SiconfiStructureError,
    collect,
    corpus_fields,
    read_collection_date,
    refuse_overwrite,
)
from evidence_governance.evaluation.siconfi_benchmark import (
    SICONFI_CATEGORIES,
    build_gold,
    generate_questions,
)
from evidence_governance.evaluation.usage import count_calls, extrapolate, pilot
from evidence_governance.evaluation.verifiers import score_controlled, score_hhem, score_minicheck
from evidence_governance.export_run import (
    RunExportError,
    export_metrics,
    export_run,
    write_run,
)
from evidence_governance.fakes import FakeGenerator, FakeVerifier
from evidence_governance.generators import (
    ClaudeCodeError,
    ClaudeCodeGenerator,
    DeterministicGenerator,
    OllamaGenerationError,
    OllamaGenerator,
    UnknownModelError,
    generator_for,
)
from evidence_governance.integrity import sha256_text
from evidence_governance.pipeline import GovernancePipeline
from evidence_governance.retrieval import LexicalRetriever
from evidence_governance.server import ServerBindError, build_server
from evidence_governance.verification import governed_verifier

ANSWER = (
    "A cobertura vacinal contra sarampo em Palmas no 2º quadrimestre de 2026 foi 87,2%. "
    "A meta nacional de cobertura contra sarampo é 95%. "
    "A cobertura reflete uma tendência nacional de queda. "
    "A cobertura vacinal contra sarampo em Palmas no 2º quadrimestre de 2026 foi 99%."
)


def demo_context() -> ContextObject:
    content = (Path(__file__).parents[2] / "data" / "fonte_demo.txt").read_text(encoding="utf-8")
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


def run_demo(audit_dir: Path) -> int:
    context = demo_context()
    verdicts = {
        "A cobertura vacinal contra sarampo em Palmas no 2º quadrimestre de 2026 foi 87,2%.": Verdict.SUPPORTED,
        "A meta nacional de cobertura contra sarampo é 95%.": Verdict.SUPPORTED,
        "A cobertura reflete uma tendência nacional de queda.": Verdict.NEUTRAL,
        "A cobertura vacinal contra sarampo em Palmas no 2º quadrimestre de 2026 foi 99%.": Verdict.CONTRADICTED,
    }
    audit_path = audit_dir / "demo-audit.jsonl"
    corpus = corpus_from_context(context)
    result = GovernancePipeline(
        retriever=LexicalRetriever(corpus.units),
        generator=FakeGenerator(ANSWER),
        verifier=FakeVerifier(verdicts, context.content),
        audit=JsonlHashChainAudit(audit_path),
    ).run("Qual a cobertura vacinal contra sarampo?", corpus)
    labels = {
        Decision.VERIFIED: "VERIFICADO",
        Decision.UNVERIFIED: "NÃO VERIFICADO",
        Decision.BLOCKED: "BLOQUEADO",
    }
    for item in result.governed_claims:
        print(f"{labels[item.decision]}: {item.claim.text}")
    print(f"\nResposta governada:\n{result.rendered_answer}\n\nAuditoria: {result.audit_path}")
    return 0


def run_ask(question: str, manifest: Path, generator_name: str, top_k: int, audit_dir: Path) -> int:
    corpus = load_corpus(manifest)
    generator = (
        OllamaGenerator.from_evaluation_root(manifest.parents[2])
        if generator_name == "ollama"
        else DeterministicGenerator()
    )
    result = GovernancePipeline(
        retriever=LexicalRetriever(corpus.units),
        generator=generator,
        verifier=governed_verifier(corpus),
        audit=JsonlHashChainAudit(audit_dir / "ask-audit.jsonl"),
    ).run(question, corpus, top_k=top_k)
    labels = {
        Decision.VERIFIED: "VERIFICADO",
        Decision.UNVERIFIED: "NÃO VERIFICADO",
        Decision.BLOCKED: "BLOQUEADO",
    }
    print("EVIDÊNCIA RECUPERADA")
    for item in result.retrieved:
        if item.unit.derivation is None:
            origem = f"({item.unit.span_start}-{item.unit.span_end})"
        else:
            origem = f"(derivado: {item.unit.derivation.formula})"
        print(f"  [{item.unit.id}] {item.unit.source_name} {origem} score={item.score:.3f}")
        print(f"      {item.unit.span_text}")
    print(f"\nRESPOSTA ORIGINAL\n  {result.raw_answer}")
    print("\nCLAIMS")
    for governed in result.governed_claims:
        print(f"  {labels[governed.decision]} ({governed.verdict.value}): {governed.claim.text}")
    print(f"\nRESPOSTA GOVERNADA\n  {result.rendered_answer or '(vazia)'}")
    print(f"\nAUDITORIA\n  {result.audit_path}")
    return 0


def _verify_anchors(records_path: Path) -> int:
    """Check each trail against the fingerprint its record kept when it was measured."""
    records = [
        json.loads(line)
        for line in records_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    failures = []
    for record in records:
        try:
            verify_audit(Path(record["audit_path"]), expected_fingerprint=record["audit_hash"])
        except (AuditIntegrityError, OSError) as error:
            failures.append(f"  {record['run_id']}: {error}")
    for failure in failures:
        print(failure)
    print(f"TRILHAS ANCORADAS: {len(records) - len(failures)} de {len(records)}")
    return 1 if failures else 0


class FrozenRunError(ValueError):
    """Raised when a measurement would overwrite a run that is already frozen."""


FROZEN_RUNS = frozenset({"v1"})


RUN_NAME = re.compile(r"[a-z0-9][a-z0-9._-]*")


def run_dir_for(root: Path, run: str) -> Path:
    """Where a measurement run writes, refusing a frozen run that already exists.

    `run_all_arms` empties `records.jsonl` before measuring, so pointing it at
    the frozen v1 would rewrite the published records. The name is checked as
    a plain lowercase name, and the resolved directory is compared with every
    frozen run, so `v1/`, `./v1` or `V1` on a case-insensitive disk cannot
    reach the frozen directory.
    """
    if not RUN_NAME.fullmatch(run) or ".." in run:
        raise FrozenRunError(
            f"nome de rodada inválido: {run!r}; use letras minúsculas, dígitos, . _ -"
        )
    run_dir = root / "runs" / run
    for frozen in FROZEN_RUNS:
        frozen_dir = root / "runs" / frozen
        if not (frozen_dir / "records.jsonl").exists():
            continue
        if run == frozen or (run_dir.exists() and run_dir.samefile(frozen_dir)):
            raise FrozenRunError(f"a rodada {frozen} está congelada; use --run com outra versão")
    return run_dir


def run_provenance(
    run: str, corpus_id: str, domain: str, corpus_version: str, gold_version: str
) -> dict[str, str]:
    """What a measurement run measured, written into its report."""
    return {
        "run": run,
        "corpus_id": corpus_id,
        "domain": domain,
        "corpus_version": corpus_version,
        "gold_version": gold_version,
    }


# domínio -> (versão das perguntas, versão do relatório de recuperação)
BENCHMARK_VERSION = {
    "internacoes": ("v1", "v1"),
    "internacoes-v2": ("v1", "v2"),
    "siconfi": ("siconfi-v1", "siconfi-v1"),
}


def retrieval_paths(domain: str, questions: Path | None, output: Path | None) -> tuple[Path, Path]:
    """Questions and report of the corpus domain, so another domain never writes into v1."""
    question_version, report_version = BENCHMARK_VERSION[domain]
    return (
        questions or Path("evaluation/questions") / question_version / "questions.json",
        output or Path("evaluation/retrieval") / report_version / "report.json",
    )


def audit_root_for(run: str, explicit: Path | None) -> Path:
    """The trail directory of a run; a new run never replays the v1 trails.

    `run_all_arms` replays any complete trail it finds, so sharing the v1
    directory would silently relabel v1 answers as a new measurement.
    """
    if explicit is not None:
        return explicit
    if run == "v1":
        return Path("audits/baselines")
    return Path("audits/runs") / run


class ProtocolMismatchError(ValueError):
    """Raised when a v2 run names a corpus or gold set the v2 protocol does not declare."""


PROTOCOL_VERSIONS = ("v2", "v3", "v4")
PROTOCOL_TEXT = {"v2": "v2.md", "v3": "v3-confirmatoria.md", "v4": "v4-configuracao-final.md"}


def declared_protocol(
    root: Path, corpus_version: str, gold_version: str
) -> tuple[str, dict[str, str]]:
    """The protocol version and entry that declare this corpus and gold set, or a refusal.

    v3 (D-161) is the confirmatory round: same corpus, models and prompts as v2,
    another gold and question set. Its config only adds domains.
    """
    for version in PROTOCOL_VERSIONS:
        path = root / "config" / version / "experiment.json"
        if not path.exists():
            continue
        config = json.loads(path.read_text(encoding="utf-8"))
        for entry in config["domains"].values():
            if entry["corpus"] == corpus_version and entry["gold"] == gold_version:
                return version, entry
    raise ProtocolMismatchError(
        f"corpus {corpus_version} com gabarito {gold_version} não está declarado em config/v2 nem v3"
    )


def declared_domain(root: Path, corpus_version: str, gold_version: str) -> dict[str, str]:
    """The protocol entry for this corpus and gold set, or a refusal."""
    return declared_protocol(root, corpus_version, gold_version)[1]


def use_declared_questions(root: Path, corpus_version: str, gold_version: str) -> None:
    """Point the domain pack at the question set the declared protocol names, if it names one."""
    try:
        entry = declared_domain(root, corpus_version, gold_version)
    except ProtocolMismatchError, FileNotFoundError:
        return
    if "questions" in entry:
        from evidence_governance.domains import siconfi

        os.environ[siconfi.QUESTIONS_ENV] = str(entry["questions"])


def protocol_digest(root: Path, prompts: str, version: str = "v2") -> str:
    """One hash over the protocol text, the v2 config and the prompts the run used.

    A v3 run also hashes its own protocol text and config.
    """
    files = [root / "protocol" / "v2.md", root / "config" / "v2" / "experiment.json"]
    if version != "v2":
        files += [
            root / "protocol" / PROTOCOL_TEXT[version],
            root / "config" / version / "experiment.json",
        ]
    files += sorted((root / "prompts" / prompts).glob("*.txt"))
    digest = hashlib.sha256()
    for path in files:
        digest.update(str(path.relative_to(root)).encode())
        digest.update(path.read_bytes())
    return digest.hexdigest()


class ModelRequiredError(ValueError):
    """Raised when a v2 run does not say which declared model answers."""


def build_generator(
    root: Path, run: str, generator_name: str, model_id: str | None, prompts: str
) -> DeterministicGenerator | OllamaGenerator | ClaudeCodeGenerator:
    """The generator a measurement uses.

    v1 keeps its frozen local model. A v2 run names a model declared in
    config/v2; the offline generator stays available for demonstrations.
    """
    if generator_name == "deterministic":
        return DeterministicGenerator()
    if run in FROZEN_RUNS:
        return OllamaGenerator.from_evaluation_root(root, prompts=prompts)
    if model_id is None:
        raise ModelRequiredError("uma rodada v2 precisa de --model, declarado em config/v2")
    return generator_for(root, model_id, prompts)


def estimate_usage(
    root: Path,
    model_id: str,
    pilot_size: int,
    factory: Callable[[Path, str, str], object] = generator_for,
) -> Path:
    """Calls of the whole v2 matrix for one model, and their weight from a pilot.

    Every declared domain is counted with the protocol's own top-k and
    repetitions; `pilot_size` real calls per domain give the weight. The
    estimate is written before any measurement, for the author to approve.
    """
    config = json.loads((root / "config" / "v2" / "experiment.json").read_text(encoding="utf-8"))
    top_k = int(config["top_k"])
    repetitions = int(config["repetitions_per_condition"])
    domains: dict[str, object] = {}
    pilots: list[dict[str, object]] = []
    for name, declared in config["domains"].items():
        corpus = load_corpus(root / "corpus" / declared["corpus"] / "manifest.json")
        gold_ids = {
            json.loads(line)["question_id"]
            for line in (root / "gold" / declared["gold"] / "gold.jsonl")
            .read_text(encoding="utf-8")
            .splitlines()
            if line
        }
        questions = [q for q in get_pack(corpus.domain).questions() if q["id"] in gold_ids]
        calls = count_calls(corpus, questions, top_k, repetitions)
        sample = pilot(
            factory(root, model_id, declared["prompts"]), corpus, questions, top_k, pilot_size
        )
        pilots.extend(sample)
        domains[name] = {
            "calls": calls,
            "pilot": sample,
            "estimate": extrapolate(sample, int(calls["total"])),
        }
    total_calls = sum(int(domain["calls"]["total"]) for domain in domains.values())  # type: ignore[index]
    report = {
        "model_id": model_id,
        "created_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "top_k": top_k,
        "repetitions": repetitions,
        "domains": domains,
        "total_calls": total_calls,
        "total": extrapolate(pilots, total_calls)["total"],
    }
    output = root / "generators" / "v2" / "estimate" / f"{model_id}.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return output


def bind_model(runs_dir: Path, model_id: str) -> None:
    """A run belongs to one model: its trails are replayed on resume.

    Measuring the same run with another model would replay the first model's
    trails and label them with the second.
    """
    marker = runs_dir / "model_id"
    if marker.is_file() and marker.read_text(encoding="utf-8").strip() != model_id:
        raise ProtocolMismatchError(
            f"a rodada {runs_dir.name} é do modelo {marker.read_text(encoding='utf-8').strip()};"
            f" use outro --run para {model_id}"
        )
    marker.write_text(model_id + "\n", encoding="utf-8")


class InferenceGateError(ValueError):
    """Raised when an L2+I run lacks an approved inference stage for its domain."""


def inference_gate(root: Path, requested: str, corpus_domain: str) -> dict[str, object]:
    """The approval of the inference stage for this corpus's domain (D-139)."""
    if requested != corpus_domain:
        raise InferenceGateError(
            f"aprovação do domínio {requested} não vale para o domínio {corpus_domain}"
        )
    path = root / "inference" / "v1" / corpus_domain / "approval.json"
    if not path.is_file():
        raise InferenceGateError(f"sem aprovação gravada do estágio de inferência: {path}")
    result = json.loads(path.read_text(encoding="utf-8"))
    if result.get("approved") is not True:
        raise InferenceGateError(f"o estágio de inferência foi reprovado em {corpus_domain}")
    return result


def metrics_side_by_side(
    root: Path, run: str, corpus_version: str, gold_version: str
) -> dict[str, object]:
    """v2 and v2.1 (D-138) of a measured run, recomputed from its records.

    Read only: the run's records and report are never written, so the frozen
    v1 and every measured v2 run keep exactly what they published.
    """
    corpus = load_corpus(root / "corpus" / corpus_version / "manifest.json")
    gold = [
        json.loads(line)
        for line in (root / "gold" / gold_version / "gold.jsonl")
        .read_text(encoding="utf-8")
        .splitlines()
    ]
    records = [
        json.loads(line)
        for line in (root / "runs" / run / "records.jsonl").read_text(encoding="utf-8").splitlines()
        if line
    ]
    pack = get_pack(corpus.domain)
    values = corpus_values(corpus)
    years = corpus_years(corpus, pack)
    by_id = {str(question["id"]): question for question in pack.questions()}
    for record in records:
        question = by_id[str(record["question_id"])]
        for text in [record["rendered_answer"], *(c["text"] for c in record["claims"])]:
            check_only_removes(str(text), question, pack, years)
    readings = {
        version: summarize_v2(
            records, gold, pack.questions(), values, pack, corpus, version=version
        )
        for version in ("v2", "v2.1")
    }
    return {
        "run": run,
        "corpus_version": corpus_version,
        "gold_version": gold_version,
        "metrics_v2": readings["v2"],
        "metrics_v21": readings["v2.1"],
    }


def regovern_generator(
    root: Path, source: str, run: str, questions: list[dict[str, object]]
) -> tuple[RecordedGenerator, str]:
    """The recorded answers of `source` and the model that gave them (D-137)."""
    if source == run:
        raise RegovernError("a reaplicação grava numa rodada nova; use outra --run")
    source_dir = root / "runs" / source
    records = source_dir / "records.jsonl"
    if not records.is_file():
        raise RegovernError(f"rodada de origem sem registros: {source}")
    marker = source_dir / "model_id"
    if not marker.is_file():
        raise RegovernError(f"rodada de origem sem modelo declarado: {source}")
    return RecordedGenerator.from_records(records, questions), marker.read_text("utf-8").strip()


def measure_run(
    root: Path,
    run: str,
    corpus_version: str,
    gold_version: str,
    generator: object,
    audit_root: Path,
    repetitions: int,
    top_k: int | None,
    model_id: str | None = None,
    regoverned_from: str | None = None,
    inference: object | None = None,
    inference_provenance: dict[str, object] | None = None,
) -> Path:
    """Measure every arm for one run and write its records and report.

    Raises FrozenRunError for a frozen run and MeasurementInProgress when
    another measurement holds the records.
    """
    runs_dir = run_dir_for(root, run)
    declared = None if run in FROZEN_RUNS else declared_domain(root, corpus_version, gold_version)
    corpus = load_corpus(root / "corpus" / corpus_version / "manifest.json")
    gold = [
        json.loads(line)
        for line in (root / "gold" / gold_version / "gold.jsonl")
        .read_text(encoding="utf-8")
        .splitlines()
    ]
    if top_k is None:
        # A rodada congelada já foi recusada por run_dir_for; aqui só chega a v2.
        config = root / "config" / "v2" / "experiment.json"
        top_k = int(json.loads(config.read_text(encoding="utf-8"))["top_k"])
    pack = get_pack(corpus.domain)
    runs_dir.mkdir(parents=True, exist_ok=True)
    if declared is not None and model_id is not None:
        bind_model(runs_dir, model_id)
    records = run_all_arms(
        corpus,
        gold,
        pack.questions(),
        generator,
        audit_root,
        repetitions=repetitions,
        top_k=top_k,
        records_path=runs_dir / "records.jsonl",
        inference=inference,
    )
    left_over = getattr(generator, "left_over", None)
    if left_over is not None and left_over():
        raise RegovernError(f"{left_over()} respostas gravadas não foram usadas")
    report = summarize(records, gold)
    report["provenance"] = run_provenance(
        run, corpus.corpus_id, corpus.domain, corpus_version, gold_version
    )
    if regoverned_from is not None:
        report["provenance"]["regoverned_from"] = regoverned_from
    if inference_provenance is not None:
        report["provenance"]["inference"] = inference_provenance
    if declared is not None:
        report["metrics_v2"] = summarize_v2(
            records, gold, pack.questions(), corpus_values(corpus), pack, corpus
        )
        report["provenance"]["top_k"] = top_k
        report["provenance"]["prompts"] = declared["prompts"]
        version = declared_protocol(root, corpus_version, gold_version)[0]
        report["provenance"]["protocol_version"] = version
        report["provenance"]["protocol_sha256"] = protocol_digest(
            root, declared["prompts"], version
        )
        report["provenance"]["model_id"] = model_id
        report["provenance"]["models_seen"] = sorted(
            {str(record["model"]) for record in records if record.get("model")}
        )
    path = runs_dir / "report.json"
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return path


def main() -> int:
    parser = argparse.ArgumentParser(prog="evidence-governance")
    subcommands = parser.add_subparsers(dest="command", required=True)
    demo = subcommands.add_parser("demo")
    demo.add_argument("--audit-dir", type=Path, default=Path("audits"))
    ask = subcommands.add_parser("ask")
    ask.add_argument("question")
    ask.add_argument("--corpus", type=Path, default=Path("evaluation/corpus/v1/manifest.json"))
    ask.add_argument("--generator", choices=("deterministic", "ollama"), default="deterministic")
    ask.add_argument("--top-k", type=int, default=5)
    ask.add_argument("--audit-dir", type=Path, default=Path("audits"))
    serve = subcommands.add_parser("serve")
    serve.add_argument("--host", default="127.0.0.1")
    serve.add_argument("--port", type=int, default=8000)
    serve.add_argument("--corpus", type=Path, default=Path("evaluation/corpus/v1/manifest.json"))
    serve.add_argument("--audit-dir", type=Path, default=Path("audits/live"))
    export = subcommands.add_parser("export-run")
    export.add_argument("trail", type=Path)
    export.add_argument("--run-id", default="001")
    export.add_argument("--output", type=Path, default=Path("../interface/public/runs/run.json"))
    metrics = subcommands.add_parser("export-metrics")
    metrics.add_argument(
        "--retrieval", type=Path, default=Path("evaluation/retrieval/v1/report.json")
    )
    metrics.add_argument(
        "--selection", type=Path, default=Path("evaluation/selection/v1/report.json")
    )
    metrics.add_argument(
        "--output", type=Path, default=Path("../interface/public/metrics/metrics.json")
    )
    derivations = subcommands.add_parser("verify-derivations")
    derivations.add_argument(
        "--corpus", type=Path, default=Path("evaluation/corpus/v1/manifest.json")
    )
    retrieval = subcommands.add_parser("score-retrieval")
    retrieval.add_argument(
        "--corpus", type=Path, default=Path("evaluation/corpus/v1/manifest.json")
    )
    retrieval.add_argument("--questions", type=Path, default=None)
    retrieval.add_argument("--top-k", type=int, default=5)
    retrieval.add_argument("--output", type=Path, default=None)
    verify = subcommands.add_parser("verify-audit")
    verify.add_argument("path", type=Path)
    anchors = subcommands.add_parser("verify-anchors")
    anchors.add_argument("--records", type=Path, default=Path("evaluation/runs/v1/records.jsonl"))
    build = subcommands.add_parser("build-benchmark")
    build.add_argument("--source-root", type=Path, required=True)
    build.add_argument("--output-root", type=Path, default=Path("evaluation"))
    internacoes_v2 = subcommands.add_parser("build-internacoes-v2-corpus")
    internacoes_v2.add_argument("--evaluation-root", type=Path, default=Path("evaluation"))
    internacoes_v2.add_argument("--force", action="store_true")
    siconfi_bench = subcommands.add_parser("build-siconfi-benchmark")
    siconfi_bench.add_argument("--evaluation-root", type=Path, default=Path("evaluation"))
    siconfi_bench.add_argument("--force", action="store_true")
    siconfi_bench.add_argument("--version", default="siconfi-v1", help="nome do conjunto gerado")
    siconfi_bench.add_argument("--seed", type=int, default=None, help="semente do sorteio")
    siconfi_corpus = subcommands.add_parser("build-siconfi-corpus")
    siconfi_corpus.add_argument("--source-root", type=Path, required=True)
    siconfi_corpus.add_argument("--output-root", type=Path, default=Path("evaluation"))
    siconfi_corpus.add_argument("--force", action="store_true")
    siconfi = subcommands.add_parser("collect-siconfi")
    siconfi.add_argument("--years", default="2017-2025")
    siconfi.add_argument("--output", type=Path, required=True)
    corpus = subcommands.add_parser("verify-corpus")
    corpus.add_argument("manifest", type=Path)
    review = subcommands.add_parser("check-validation")
    review.add_argument("path", type=Path)
    freeze = subcommands.add_parser("freeze-experiment")
    freeze.add_argument("--evaluation-root", type=Path, default=Path("evaluation"))
    freeze.add_argument("--output", type=Path, default=Path("evaluation/freeze/v1/manifest.json"))
    verify_freeze_command = subcommands.add_parser("verify-freeze")
    verify_freeze_command.add_argument("manifest", type=Path)
    verify_freeze_command.add_argument("--evaluation-root", type=Path, default=Path("evaluation"))
    health = subcommands.add_parser("check-generator-health")
    health.add_argument("manifest", type=Path)
    health.add_argument("--output", type=Path, default=Path("evaluation/freeze/v1/health.json"))
    selection_pairs = subcommands.add_parser("build-selection-pairs")
    selection_pairs.add_argument("--evaluation-root", type=Path, default=Path("evaluation"))
    selection = subcommands.add_parser("select-verifier")
    selection.add_argument("--evaluation-root", type=Path, default=Path("evaluation"))
    controlled = subcommands.add_parser("score-controlled-verifier")
    controlled.add_argument("--evaluation-root", type=Path, default=Path("evaluation"))
    controlled.add_argument("--with-safety", action="store_true")
    baselines = subcommands.add_parser("score-baselines")
    baselines.add_argument("--evaluation-root", type=Path, default=Path("evaluation"))
    baselines.add_argument("--generator", choices=("deterministic", "ollama"), default="ollama")
    baselines.add_argument("--repetitions", type=int, default=3)
    baselines.add_argument("--top-k", type=int, default=None)
    baselines.add_argument("--audit-root", type=Path, default=None)
    baselines.add_argument("--run", default="v1")
    baselines.add_argument("--corpus-version", default="v1")
    baselines.add_argument("--gold-version", default="v1")
    baselines.add_argument("--model", default=None, help="modelo declarado em config/v2")
    baselines.add_argument(
        "--regovern-from",
        default=None,
        help="reaplica a governança às respostas gravadas desta rodada, sem chamar modelo",
    )
    baselines.add_argument(
        "--inference",
        default=None,
        help="domínio cujo estágio de inferência aprovado forma o braço L2+I (só com --regovern-from)",
    )
    side = subcommands.add_parser("score-metrics-v21")
    side.add_argument("--evaluation-root", type=Path, default=Path("evaluation"))
    side.add_argument("--run", required=True)
    side.add_argument("--corpus-version", required=True)
    side.add_argument("--gold-version", required=True)
    sample = subcommands.add_parser("sample-inference-claims")
    sample.add_argument("--evaluation-root", type=Path, default=Path("evaluation"))
    sample.add_argument("--domain", required=True)
    sample.add_argument("--runs", required=True, help="rodadas separadas por vírgula")
    sample.add_argument("--corpus-version", required=True)
    sample.add_argument("--per-run", type=int, default=60)
    sample.add_argument("--seed", type=int, default=42)
    sample.add_argument("--questions-version", help="perguntas mostradas como contexto")
    second = subcommands.add_parser("sample-second-pass")
    second.add_argument("--evaluation-root", type=Path, default=Path("evaluation"))
    second.add_argument("--domain", required=True)
    second.add_argument("--fraction", type=float, default=0.3)
    second.add_argument("--seed", type=int, default=42)
    second.add_argument("--rater", help="avaliador independente (slug); sem ele, a do autor")
    freeze_sheet = subcommands.add_parser("freeze-inference-labels")
    freeze_sheet.add_argument("--evaluation-root", type=Path, default=Path("evaluation"))
    freeze_sheet.add_argument("--domain", required=True)
    select_inf = subcommands.add_parser("select-inference")
    select_inf.add_argument("--evaluation-root", type=Path, default=Path("evaluation"))
    select_inf.add_argument("--domain", required=True)
    select_inf.add_argument("--corpus-version", required=True)
    approve_inf = subcommands.add_parser("approve-inference")
    approve_inf.add_argument("--evaluation-root", type=Path, default=Path("evaluation"))
    approve_inf.add_argument("--domain", required=True)
    agreement = subcommands.add_parser("inference-agreement")
    agreement.add_argument("--evaluation-root", type=Path, default=Path("evaluation"))
    agreement.add_argument("--domain", required=True)
    agreement.add_argument("--rater", help="κ do autor contra este avaliador (slug)")
    usage = subcommands.add_parser("estimate-usage")
    usage.add_argument("--evaluation-root", type=Path, default=Path("evaluation"))
    usage.add_argument("--model", required=True, help="modelo declarado em config/v2")
    usage.add_argument("--pilot", type=int, default=3, help="chamadas reais por domínio")
    args = parser.parse_args()
    if getattr(args, "corpus_version", None) and getattr(args, "gold_version", None):
        use_declared_questions(
            getattr(args, "evaluation_root", Path("evaluation")),
            args.corpus_version,
            args.gold_version,
        )
    if args.command == "demo":
        return run_demo(args.audit_dir)
    if args.command == "ask":
        return run_ask(args.question, args.corpus, args.generator, args.top_k, args.audit_dir)
    if args.command == "score-retrieval":
        corpus = load_corpus(args.corpus)
        questions_path, output = retrieval_paths(corpus.domain, args.questions, args.output)
        questions = json.loads(questions_path.read_text(encoding="utf-8"))
        report = score_retrieval(corpus, questions, top_k=args.top_k)
        report["questions_sha256"] = pairs_digest(questions_path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"RECUPERAÇÃO MEDIDA: {output}")
        return 0
    if args.command == "serve":
        try:
            server = build_server(args.host, args.port, args.corpus, args.audit_dir)
        except ServerBindError as error:
            print(f"BIND RECUSADO: {error}")
            return 1
        print(f"SERVINDO EM http://{args.host}:{args.port}/ask — Ctrl+C para encerrar")
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print("\nENCERRADO")
        finally:
            server.server_close()
        return 0
    if args.command == "export-run":
        try:
            exported = export_run(args.trail, run_id=args.run_id)
        except RunExportError as error:
            print(f"EXPORTAÇÃO INVÁLIDA: {error}")
            return 1
        write_run(args.output, exported)
        print(f"EXECUÇÃO EXPORTADA: {args.output}")
        return 0
    if args.command == "export-metrics":
        try:
            bundle = export_metrics(args.retrieval, args.selection)
        except RunExportError as error:
            print(f"EXPORTAÇÃO INVÁLIDA: {error}")
            return 1
        write_run(args.output, bundle)
        print(f"MÉTRICAS EXPORTADAS: {args.output}")
        return 0
    if args.command == "verify-derivations":
        try:
            corpus = load_corpus(args.corpus)
            checked = check_derivations(corpus.units, corpus.contexts)
        except (DerivationIntegrityError, CorpusIntegrityError) as error:
            print(f"DERIVAÇÃO INVÁLIDA: {error}")
            return 1
        print(f"DERIVAÇÕES ÍNTEGRAS: {checked}")
        return 0
    if args.command == "build-benchmark":
        snapshot = build_snapshot(args.source_root, args.output_root / "corpus" / "v1")
        questions = question_inventory()
        write_benchmark(args.output_root, build_gold_set(snapshot, questions), questions)
        print("BENCHMARK CRIADO — requer validação humana antes de resultados")
        return 0
    if args.command == "build-internacoes-v2-corpus":
        root = args.evaluation_root
        v1 = load_manifest(root / "corpus" / "v1" / "manifest.json")
        target = root / "corpus" / "v2"
        try:
            refuse_overwrite(target / "manifest.json", args.force)
        except FileExistsError as error:
            print(f"CORPUS RECUSADO: {error}")
            return 1
        fields = {key: value for key, value in v1.items() if key != "sources"}
        fields |= {"corpus_id": "internacoes-palmas-to-v2", "domain": "internacoes-v2"}
        build_snapshot_from(
            {
                item["snapshot_path"]: root / "corpus" / "v1" / item["snapshot_path"]
                for item in v1["sources"]
            },
            target,
            fields,
        )
        print(f"CORPUS INTERNACOES V2: {target / 'manifest.json'}")
        return 0
    if args.command == "build-siconfi-benchmark":
        root = args.evaluation_root
        table = root / "corpus" / "siconfi-v1" / "despesa_funcao_anual.csv"
        with table.open(encoding="utf-8") as data:
            rows = list(csv.DictReader(data, delimiter=";"))
        try:
            refuse_overwrite(root / "gold" / args.version / "gold.jsonl", args.force)
        except FileExistsError as error:
            print(f"BENCHMARK RECUSADO: {error}")
            return 1
        if (args.version == "siconfi-v1") != (args.seed is None):
            print("BENCHMARK RECUSADO: outro conjunto pede --seed, e o siconfi-v1 não aceita")
            return 1
        questions = (
            generate_questions(rows) if args.seed is None else generate_questions(rows, args.seed)
        )
        validate_question_inventory(questions, SICONFI_CATEGORIES)
        sha = hashlib.sha256(table.read_bytes()).hexdigest()
        gold = build_gold(rows, questions, table.name, sha)
        (root / "questions" / args.version).mkdir(parents=True, exist_ok=True)
        (root / "gold" / args.version).mkdir(parents=True, exist_ok=True)
        (root / "questions" / args.version / "questions.json").write_text(
            json.dumps(questions, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        (root / "gold" / args.version / "gold.jsonl").write_text(
            "".join(json.dumps(g, ensure_ascii=False, sort_keys=True) + "\n" for g in gold),
            encoding="utf-8",
        )
        print(f"BENCHMARK SICONFI: {len(questions)} perguntas e {len(gold)} gabaritos")
        return 0
    if args.command == "build-siconfi-corpus":
        target = args.output_root / "corpus" / "siconfi-v1"
        try:
            refuse_overwrite(target / "manifest.json", args.force)
            collected_on = read_collection_date(args.source_root / "metodologia-coleta.md")
        except (FileExistsError, SiconfiStructureError) as error:
            print(f"CORPUS RECUSADO: {error}")
            return 1
        snapshot = build_snapshot_from(
            {
                name: args.source_root / name
                for name in ("despesa_funcao_anual.csv", "metodologia-coleta.md")
            },
            target,
            corpus_fields(collected_on),
        )
        print(f"CORPUS SICONFI CONGELADO: {snapshot / 'manifest.json'}")
        return 0
    if args.command == "collect-siconfi":
        first, _, last = args.years.partition("-")
        years = list(range(int(first), int(last or first) + 1))
        try:
            rows = collect(years, args.output, collected_on=datetime.now(UTC).date().isoformat())
        except SiconfiStructureError as error:
            print(f"COLETA RECUSADA: {error}")
            return 1
        print(f"SICONFI COLETADO: {len(rows)} linhas de função em {len(years)} exercícios")
        return 0
    if args.command == "verify-corpus":
        verify_snapshot(args.manifest)
        print("CORPUS ÍNTEGRO")
        return 0
    if args.command == "check-validation":
        try:
            check_validation(args.path, {q["id"] for q in question_inventory()})
        except ValueError as error:
            print(f"VALIDAÇÃO INCOMPLETA: {error}")
            return 1
        print("VALIDAÇÃO CONCLUÍDA")
        return 0
    if args.command == "freeze-experiment":
        try:
            manifest = build_freeze(args.evaluation_root, LocalOllamaClient())
        except OllamaUnavailable as error:
            print(f"OLLAMA INDISPONÍVEL: {error}")
            return 1
        write_freeze(args.output, manifest)
        print(f"FREEZE CRIADO: {args.output}")
        return 0
    if args.command == "verify-freeze":
        try:
            verify_freeze(load_freeze(args.manifest), args.evaluation_root, LocalOllamaClient())
        except (OllamaUnavailable, ValueError) as error:
            print(f"FREEZE INVÁLIDO: {error}")
            return 1
        print("FREEZE ÍNTEGRO")
        return 0
    if args.command == "check-generator-health":
        try:
            manifest = load_freeze(args.manifest)
            report = check_generator_health(manifest, LocalOllamaClient())
        except (OllamaUnavailable, ValueError) as error:
            print(f"GERADOR INDISPONÍVEL: {error}")
            return 1
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(
            json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        print(f"GERADOR DISPONÍVEL: {args.output}")
        return 0
    if args.command == "build-selection-pairs":
        root = args.evaluation_root
        records = [
            json.loads(line)
            for line in (root / "gold/v1/gold.jsonl").read_text(encoding="utf-8").splitlines()
        ]
        write_pairs(root / "selection/v1/pairs.jsonl", derive_pairs(records))
        print("PARES DE SELEÇÃO CRIADOS")
        return 0
    if args.command == "score-controlled-verifier":
        root = args.evaluation_root
        pairs = load_pairs(root / "selection/v1/pairs.jsonl")
        questions = {str(item["id"]): str(item["question"]) for item in question_inventory()}
        result = score_controlled(pairs, questions, with_safety=args.with_safety)
        output = root / "selection/v1/report.json"
        report = json.loads(output.read_text(encoding="utf-8")) if output.is_file() else {}
        summary = summarize_scores(rows_from_result(pairs, result))
        summary["pairs_sha256"] = pairs_digest(root / "selection/v1/pairs.jsonl")
        report[result.candidate] = summary
        output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"VERIFICADOR CONTROLADO MEDIDO: {output}")
        return 0
    if args.command == "estimate-usage":
        try:
            path = estimate_usage(args.evaluation_root, args.model, args.pilot)
        except (UnknownModelError, ClaudeCodeError, OllamaGenerationError, ValueError) as error:
            print(f"ESTIMATIVA RECUSADA: {error}")
            return 1
        report = json.loads(path.read_text(encoding="utf-8"))
        print(f"CHAMADAS DA MATRIZ: {report['total_calls']}")
        for key, value in report["total"].items():
            print(f"  {key}: {value:,.2f}")
        print(f"ESTIMATIVA: {path}")
        return 0
    if args.command == "sample-inference-claims":
        from evidence_governance.evaluation.inference import (
            FIRST_PASS_SHEET,
            sample_real_claims,
            write_label_sheet,
        )

        root = args.evaluation_root
        sheet = root / "inference" / "v1" / args.domain / FIRST_PASS_SHEET
        if sheet.exists():
            print(f"AMOSTRA RECUSADA: {sheet} já existe; a planilha rotulada nunca é sobrescrita")
            return 1
        corpus = load_corpus(root / "corpus" / args.corpus_version / "manifest.json")
        runs = [(run, root / "runs" / run / "records.jsonl") for run in args.runs.split(",")]
        questions = None
        if args.questions_version:
            listed = json.loads(
                (root / "questions" / args.questions_version / "questions.json").read_text("utf-8")
            )
            questions = {str(q["id"]): str(q["question"]) for q in listed}
        items = sample_real_claims(runs, corpus, args.per_run, args.seed, questions)
        write_label_sheet(items, sheet)
        sheet.with_name("real-items.json").write_text(
            json.dumps(items, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        print(f"PLANILHA PARA ROTULAR: {sheet} ({len(items)} frases)")
        return 0
    if args.command in ("freeze-inference-labels", "select-inference", "approve-inference"):
        from evidence_governance.evaluation import inference as sets

        domain_dir = args.evaluation_root / "inference" / "v1" / args.domain
        try:
            if args.command == "freeze-inference-labels":
                print(
                    f"RÓTULOS CONGELADOS: {sets.freeze_labels(domain_dir / sets.FIRST_PASS_SHEET)}"
                )
                return 0
            from evidence_governance.inference_mdeberta import MdebertaClassifier

            if args.command == "select-inference":
                corpus = load_corpus(
                    args.evaluation_root / "corpus" / args.corpus_version / "manifest.json"
                )
                facts = sets.load_facts(domain_dir / "facts.json", corpus)
                sets.require_author_approval(facts)
                result = sets.select_domain(
                    domain_dir / "facts.json",
                    corpus,
                    MdebertaClassifier(),
                    domain_dir / "selection.json",
                )
                print(f"LIMIARES: {result['selected']} ({result['pairs']} pares sintéticos)")
                return 0
            result = sets.approve_domain(domain_dir, MdebertaClassifier())
            verdict = "APROVADO" if result["approved"] else "REPROVADO"
            print(
                f"{verdict}: macro-F1 {result['macro_f1']:.3f}, promoções {result['promotions']},"
                f" falsas {result['false_promotions']}, Wilson {result['false_promotion_upper']:.3f}"
            )
            return 0
        except (sets.FactError, sets.UnapprovedFactError, sets.LabelError, ValueError) as error:
            print(f"INFERÊNCIA RECUSADA: {error}")
            return 1
    if args.command in ("inference-agreement", "sample-second-pass"):
        from evidence_governance.evaluation import inference as sets

        domain_dir = args.evaluation_root / "inference" / "v1" / args.domain
        try:
            if args.command == "sample-second-pass":
                if args.rater:
                    sheet = sets.write_rater_sheet(domain_dir, args.rater, args.fraction, args.seed)
                    print(f"PLANILHA CEGA DO AVALIADOR {args.rater}: {sheet}")
                else:
                    sheet = sets.write_second_pass(domain_dir, args.fraction, args.seed)
                    print(f"SEGUNDA PASSADA (cega) PARA ROTULAR: {sheet}")
                return 0
            if args.rater:
                kappa, count = sets.inter_rater_agreement(domain_dir, args.rater)
            else:
                kappa, count = sets.intra_rater_agreement(domain_dir)
        except sets.LabelError as error:
            print(f"INFERÊNCIA RECUSADA: {error}")
            return 1
        kind = f"INTERAVALIADOR (autor × {args.rater})" if args.rater else "INTRA-AVALIADOR"
        print(f"CONCORDÂNCIA {kind}: κ = {kappa:.3f} em {count} itens")
        return 0
    if args.command == "score-metrics-v21":
        result = metrics_side_by_side(
            args.evaluation_root, args.run, args.corpus_version, args.gold_version
        )
        output = args.evaluation_root / "metrics-v21" / f"{args.run}.json"
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", "utf-8")
        print(f"MÉTRICAS v2 E v2.1: {output}")
        return 0
    if args.command == "score-baselines":
        root = args.evaluation_root
        try:
            run_dir_for(root, args.run)
            prompts = (
                "v1"
                if args.run in FROZEN_RUNS
                else declared_domain(root, args.corpus_version, args.gold_version)["prompts"]
            )
        except (FrozenRunError, ProtocolMismatchError) as error:
            print(f"MEDIÇÃO RECUSADA: {error}")
            return 1
        audit_root = audit_root_for(args.run, args.audit_root)
        try:
            if args.regovern_from:
                if audit_root.exists() and any(audit_root.iterdir()):
                    raise RegovernError(
                        f"{audit_root} não está vazio; a reaplicação usa trilhas novas"
                    )
                pack = get_pack(
                    load_corpus(root / "corpus" / args.corpus_version / "manifest.json").domain
                )
                generator, args.model = regovern_generator(
                    root, args.regovern_from, args.run, pack.questions()
                )
            else:
                generator = build_generator(root, args.run, args.generator, args.model, prompts)
            inference = None
            inference_provenance = None
            if args.inference:
                if not args.regovern_from:
                    raise InferenceGateError(
                        "o L2+I só roda sobre respostas gravadas: use --regovern-from"
                    )
                domain = load_corpus(root / "corpus" / args.corpus_version / "manifest.json").domain
                approved = inference_gate(root, args.inference, domain)
                from evidence_governance.inference import InferenceVerifier
                from evidence_governance.inference_mdeberta import MdebertaClassifier

                classifier = MdebertaClassifier(revision=str(approved["revision"]))
                inference = InferenceVerifier(
                    classifier, float(approved["tau"]), float(approved["kappa"])
                )
                inference_provenance = {
                    "domain": domain,
                    "model_id": classifier.model_id,
                    "revision": classifier.revision,
                    "tau": approved["tau"],
                    "kappa": approved["kappa"],
                    "labels_sha256": approved.get("labels_sha256"),
                }
        except (
            ModelRequiredError,
            UnknownModelError,
            RegovernError,
            InferenceGateError,
        ) as error:
            print(f"MEDIÇÃO RECUSADA: {error}")
            return 1
        try:
            path = measure_run(
                root,
                args.run,
                args.corpus_version,
                args.gold_version,
                generator,
                audit_root,
                args.repetitions,
                args.top_k,
                model_id=args.model,
                regoverned_from=args.regovern_from,
                inference=inference,
                inference_provenance=inference_provenance,
            )
        except (
            FrozenRunError,
            MeasurementInProgress,
            ProtocolMismatchError,
            RegovernError,
        ) as error:
            print(f"MEDIÇÃO RECUSADA: {error}")
            return 1
        except (ClaudeCodeError, OllamaGenerationError) as error:
            print(f"MEDIÇÃO INTERROMPIDA: {error}")
            print("As trilhas completas ficaram gravadas; rode o mesmo comando para retomar.")
            return 1
        print(f"BRAÇOS MEDIDOS: {path}")
        return 0
    if args.command == "verify-anchors":
        return _verify_anchors(args.records)
    if args.command == "select-verifier":
        root = args.evaluation_root
        pairs = load_pairs(root / "selection/v1/pairs.jsonl")
        reports = {}
        for scorer in (score_hhem, score_minicheck):
            result = scorer(pairs)
            reports[result.candidate] = summarize_scores(rows_from_result(pairs, result))
        output = root / "selection/v1/report.json"
        output.write_text(
            json.dumps(reports, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        print(f"SELEÇÃO CONCLUÍDA: {output}")
        return 0
    try:
        verify_audit(args.path)
    except AuditIntegrityError as error:
        print(f"ERRO DE INTEGRIDADE: {error}")
        return 1
    print("AUDITORIA ÍNTEGRA")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
