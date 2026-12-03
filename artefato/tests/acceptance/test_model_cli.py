import subprocess
from pathlib import Path

import pytest

from evidence_governance.cli import ModelRequiredError, build_generator
from evidence_governance.generators import (
    ClaudeCodeGenerator,
    DeterministicGenerator,
    OllamaGenerator,
    UnknownModelError,
)

EVALUATION = Path(__file__).parents[2] / "evaluation"
ARTEFATO = Path(__file__).parents[2]


def test_a_v2_run_builds_the_declared_claude_model_with_the_domain_prompts() -> None:
    generator = build_generator(EVALUATION, "v2-x", "ollama", "claude-sonnet-5-5", "v2/siconfi")

    assert isinstance(generator, ClaudeCodeGenerator)
    assert generator.model == "claude-sonnet-5-5"
    assert "recomendação de gestão" in generator.system_prompt


def test_a_v2_run_builds_a_declared_local_model() -> None:
    generator = build_generator(EVALUATION, "v2-x", "ollama", "granite3.3-8b", "v2/internacoes")

    assert isinstance(generator, OllamaGenerator)
    assert generator.model == "granite3.3:8b"


def test_a_v2_run_without_a_model_is_refused() -> None:
    with pytest.raises(ModelRequiredError):
        build_generator(EVALUATION, "v2-x", "ollama", None, "v2/siconfi")


def test_an_undeclared_model_is_refused() -> None:
    with pytest.raises(UnknownModelError):
        build_generator(EVALUATION, "v2-x", "ollama", "gpt-qualquer", "v2/siconfi")


def test_the_offline_generator_still_runs_without_a_model() -> None:
    generator = build_generator(EVALUATION, "v2-x", "deterministic", None, "v2/siconfi")
    assert isinstance(generator, DeterministicGenerator)


def test_v1_keeps_its_frozen_generator() -> None:
    generator = build_generator(EVALUATION, "v1", "ollama", None, "v1")
    assert isinstance(generator, OllamaGenerator)
    assert generator.model == "qwen2.5:7b"


def test_the_cli_refuses_an_undeclared_model_before_measuring() -> None:
    result = subprocess.run(
        [
            "uv",
            "run",
            "evidence-governance",
            "score-baselines",
            "--run",
            "v2-teste-recusa",
            "--corpus-version",
            "siconfi-v1",
            "--gold-version",
            "siconfi-v1",
            "--model",
            "gpt-qualquer",
        ],
        cwd=ARTEFATO,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 1
    assert "MEDIÇÃO RECUSADA" in result.stdout
    assert "gpt-qualquer" in result.stdout
    assert not (EVALUATION / "runs" / "v2-teste-recusa").exists()


def test_a_generator_failure_stops_the_run_with_a_resume_message(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    import sys

    from evidence_governance import cli
    from evidence_governance.generators import ClaudeCodeError

    def failing(*args: object, **kwargs: object) -> Path:
        raise ClaudeCodeError("claude -p falhou (success): Limite de uso atingido")

    monkeypatch.setattr(cli, "measure_run", failing)
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "evidence-governance",
            "score-baselines",
            "--evaluation-root",
            str(EVALUATION),
            "--run",
            "v2-teste-falha",
            "--corpus-version",
            "siconfi-v1",
            "--gold-version",
            "siconfi-v1",
            "--model",
            "claude-sonnet-5-5",
        ],
    )
    assert cli.main() == 1
    out = capsys.readouterr().out
    assert "MEDIÇÃO INTERROMPIDA" in out
    assert "Limite de uso atingido" in out
    assert "retomar" in out
