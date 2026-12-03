import json
import shutil
from pathlib import Path

from evidence_governance.cli import measure_run

EVALUATION = Path(__file__).parents[2] / "evaluation"


def test_siconfi_prompts_never_mention_clinical_advice() -> None:
    for path in (EVALUATION / "prompts" / "v2" / "siconfi").glob("*.txt"):
        assert "clínica" not in path.read_text(encoding="utf-8")


def test_domain_1_v2_prompts_are_the_v1_prompts() -> None:
    for name in ("l0.txt", "l1.txt", "l2.txt"):
        assert (EVALUATION / "prompts" / "v2" / "internacoes" / name).read_bytes() == (
            EVALUATION / "prompts" / "v1" / name
        ).read_bytes()


class StubGenerator:
    def generate(self, question: str, evidences: list[object]) -> str:
        return "Não há valor a afirmar."

    def generate_unconditioned(self, question: str) -> str:
        return "Não há valor a afirmar."


def test_a_v2_run_reports_the_v2_metrics_and_the_protocol_digest(tmp_path: Path) -> None:
    root = tmp_path / "evaluation"
    for part in ("corpus/siconfi-v1", "gold/siconfi-v1", "protocol", "config/v2", "prompts"):
        shutil.copytree(EVALUATION / part, root / part)
    path = measure_run(
        root, "v2-teste", "siconfi-v1", "siconfi-v1", StubGenerator(), tmp_path / "trails", 1, None
    )
    report = json.loads(path.read_text(encoding="utf-8"))
    assert report["metrics_v2"]["metrics_version"] == "v2"
    assert len(report["provenance"]["protocol_sha256"]) == 64
    assert report["provenance"]["top_k"] == 20


def test_the_generator_sends_the_domain_prompt() -> None:
    from evidence_governance.generators import OllamaGenerator

    generator = OllamaGenerator.from_evaluation_root(EVALUATION, prompts="v2/siconfi")
    assert "gestão ou de política pública" in generator.build_prompt("Q?", [])
    assert "clínica" not in generator.build_prompt("Q?", [])
    assert "clínica" not in generator.unconditioned_prompt


def test_declared_domain_reads_the_protocol_config() -> None:
    from evidence_governance.cli import declared_domain

    assert declared_domain(EVALUATION, "siconfi-v1", "siconfi-v1")["prompts"] == "v2/siconfi"
    assert declared_domain(EVALUATION, "v2", "v1")["prompts"] == "v2/internacoes"


def test_an_undeclared_corpus_is_refused_for_a_v2_run(tmp_path: Path) -> None:
    import pytest

    from evidence_governance.cli import ProtocolMismatchError

    root = tmp_path / "evaluation"
    for part in ("corpus/v1", "gold/v1", "protocol", "config/v2", "prompts"):
        shutil.copytree(EVALUATION / part, root / part)
    with pytest.raises(ProtocolMismatchError):
        measure_run(root, "v2-teste", "v1", "v1", StubGenerator(), tmp_path / "t", 1, None)


def test_the_digest_covers_protocol_config_and_prompts(tmp_path: Path) -> None:
    from evidence_governance.cli import protocol_digest

    root = tmp_path / "evaluation"
    for part in ("protocol", "config/v2", "prompts/v2"):
        shutil.copytree(EVALUATION / part, root / part)
    before = protocol_digest(root, "v2/siconfi")
    (root / "prompts" / "v2" / "siconfi" / "l2.txt").write_text("outro", encoding="utf-8")
    assert protocol_digest(root, "v2/siconfi") != before


def test_retrieval_of_domain_1_v2_uses_v1_questions_and_its_own_report() -> None:
    from evidence_governance.cli import retrieval_paths

    questions, output = retrieval_paths("internacoes-v2", None, None)
    assert questions == Path("evaluation/questions/v1/questions.json")
    assert output == Path("evaluation/retrieval/v2/report.json")
