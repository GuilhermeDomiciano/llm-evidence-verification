import json
from pathlib import Path

import pytest

from evidence_governance.corpus import EvidenceUnit
from evidence_governance.generators import (
    NO_EVIDENCE_ANSWER,
    ClaudeCodeError,
    ClaudeCodeGenerator,
    OllamaGenerator,
    UnknownModelError,
    declared_model,
    generator_for,
)
from evidence_governance.retrieval import RetrievedEvidence

EVALUATION_ROOT = Path(__file__).parents[2] / "evaluation"
REPOSITORY = Path(__file__).resolve().parents[3]


def evidence(projected: str) -> RetrievedEvidence:
    unit = EvidenceUnit(
        id="u1",
        context_id="ctx-teste",
        source_name="despesa_funcao_anual.csv",
        span_text=projected,
        span_start=0,
        span_end=len(projected),
        projected_text=projected,
    )
    return RetrievedEvidence(unit=unit, score=1.0)


def claude_output(**overrides: object) -> str:
    payload: dict[str, object] = {
        "type": "result",
        "subtype": "success",
        "is_error": False,
        "result": "Em 2024 o liquidado foi de 10,00 [1].",
        "session_id": "s-1",
        "stop_reason": "end_turn",
        "total_cost_usd": 0.01,
        "duration_ms": 1200,
        "usage": {
            "input_tokens": 5,
            "cache_read_input_tokens": 800,
            "cache_creation_input_tokens": 0,
            "output_tokens": 20,
        },
        "modelUsage": {"claude-sonnet-5-5": {"inputTokens": 5}},
    }
    payload.update(overrides)
    return json.dumps(payload)


class FakeRunner:
    def __init__(self, output: str) -> None:
        self.output = output
        self.calls: list[tuple[list[str], str, Path]] = []

    def __call__(self, argv: list[str], stdin: str, cwd: Path) -> str:
        self.calls.append((argv, stdin, cwd))
        return self.output


def claude(runner: FakeRunner) -> ClaudeCodeGenerator:
    return ClaudeCodeGenerator(
        model="claude-sonnet-5-5",
        effort="low",
        system_prompt="INSTRUÇÃO L2",
        unconditioned_prompt="INSTRUÇÃO L0",
        runner=runner,
    )


def test_an_undeclared_model_is_refused() -> None:
    with pytest.raises(UnknownModelError, match="gpt-qualquer"):
        declared_model(EVALUATION_ROOT, "gpt-qualquer")


def test_the_five_v2_models_are_declared() -> None:
    config = json.loads((EVALUATION_ROOT / "config/v2/experiment.json").read_text("utf-8"))
    assert sorted(config["models"]) == [
        "claude-opus-5-5",
        "claude-sonnet-5-5",
        "granite3.3-8b",
        "qwen2.5-14b",
        "qwen2.5-7b",
    ]


def test_the_14b_uses_the_v1_generation_settings() -> None:
    sent: list[dict[str, object]] = []

    def transport(endpoint: str, payload: dict[str, object]) -> dict[str, object]:
        sent.append(payload)
        return {"response": "ok", "model": "qwen2.5:14b", "eval_count": 3, "prompt_eval_count": 9}

    generator = generator_for(EVALUATION_ROOT, "qwen2.5-14b", "v2/siconfi")
    assert isinstance(generator, OllamaGenerator)
    generator.transport = transport
    generator.generate("Quanto?", [evidence("exercicio=2024 liquidado=10")])

    assert sent[0]["model"] == "qwen2.5:14b"
    assert sent[0]["options"] == {"temperature": 0, "seed": 42, "num_predict": 256}
    assert generator.last_call == {
        "backend": "ollama",
        "model": "qwen2.5:14b",
        "eval_count": 3,
        "prompt_eval_count": 9,
    }


def test_a_claude_model_gets_the_domain_instructions() -> None:
    generator = generator_for(EVALUATION_ROOT, "claude-opus-5-5", "v2/siconfi")
    assert isinstance(generator, ClaudeCodeGenerator)
    assert generator.model == "claude-opus-5-5"
    expected = (EVALUATION_ROOT / "prompts/v2/siconfi/l2.txt").read_text("utf-8").strip()
    assert generator.system_prompt == expected


def test_claude_is_called_headless_with_the_instruction_and_the_evidence_on_stdin() -> None:
    runner = FakeRunner(claude_output())
    answer = claude(runner).generate("Quanto foi?", [evidence("exercicio=2024 liquidado=10")])

    argv, stdin, _ = runner.calls[0]
    assert answer == "Em 2024 o liquidado foi de 10,00 [1]."
    assert argv == [
        "claude",
        "-p",
        "--safe-mode",
        "--model",
        "claude-sonnet-5-5",
        "--effort",
        "low",
        "--tools",
        "",
        "--strict-mcp-config",
        "--no-session-persistence",
        "--output-format",
        "json",
        "--system-prompt",
        "INSTRUÇÃO L2",
    ]
    assert "[1] despesa_funcao_anual.csv: exercicio=2024 liquidado=10" in stdin
    assert stdin.rstrip().endswith("PERGUNTA: Quanto foi?")


def test_claude_runs_outside_the_repository() -> None:
    runner = FakeRunner(claude_output())
    claude(runner).generate("Quanto foi?", [evidence("exercicio=2024 liquidado=10")])

    cwd = runner.calls[0][2].resolve()
    assert cwd != REPOSITORY and REPOSITORY not in cwd.parents


def test_claude_records_the_model_it_answered_with() -> None:
    runner = FakeRunner(claude_output(modelUsage={"claude-sonnet-5-1": {}}))
    generator = claude(runner)
    generator.generate("Quanto foi?", [evidence("exercicio=2024 liquidado=10")])

    assert generator.last_call == {
        "backend": "claude-code",
        "model": "claude-sonnet-5-1",
        "session_id": "s-1",
        "stop_reason": "end_turn",
        "input_tokens": 5,
        "cache_read_input_tokens": 800,
        "cache_creation_input_tokens": 0,
        "output_tokens": 20,
        "cost_usd_equivalent": 0.01,
        "duration_ms": 1200,
    }


@pytest.mark.parametrize(
    "output",
    [
        claude_output(is_error=True, result="Limite de uso atingido"),
        claude_output(subtype="error_max_turns"),
        claude_output(result="   "),
        "não é json",
    ],
)
def test_a_failed_claude_call_is_an_error_never_an_answer(output: str) -> None:
    with pytest.raises(ClaudeCodeError):
        claude(FakeRunner(output)).generate("Quanto foi?", [evidence("exercicio=2024")])


def test_claude_is_not_called_without_evidence() -> None:
    runner = FakeRunner(claude_output())
    assert claude(runner).generate("Quanto foi?", []) == NO_EVIDENCE_ANSWER
    assert runner.calls == []


def test_the_unconditioned_arm_uses_the_l0_instruction_and_only_the_question() -> None:
    runner = FakeRunner(claude_output())
    claude(runner).generate_unconditioned("Quanto foi?")

    argv, stdin, _ = runner.calls[0]
    assert argv[-1] == "INSTRUÇÃO L0"
    assert "EVIDÊNCIAS" not in stdin
    assert stdin.rstrip().endswith("PERGUNTA: Quanto foi?")


def test_the_subprocess_never_sees_a_paid_api_key(monkeypatch: pytest.MonkeyPatch) -> None:
    import subprocess

    from evidence_governance import generators

    seen: dict[str, object] = {}

    def fake_run(argv: list[str], **kwargs: object) -> subprocess.CompletedProcess[str]:
        seen.update(kwargs)
        return subprocess.CompletedProcess(argv, 0, stdout=claude_output(), stderr="")

    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-teste")
    monkeypatch.setattr(generators.subprocess, "run", fake_run)
    generators._subprocess_runner(["claude"], "x", Path("/tmp"))

    env = seen["env"]
    assert isinstance(env, dict)
    assert "ANTHROPIC_API_KEY" not in env
    assert "PATH" in env


def test_a_failed_process_reports_its_exit_code_and_stderr(monkeypatch: pytest.MonkeyPatch) -> None:
    import subprocess

    from evidence_governance import generators

    def fake_run(argv: list[str], **kwargs: object) -> subprocess.CompletedProcess[str]:
        return subprocess.CompletedProcess(argv, 1, stdout="", stderr="Not logged in")

    monkeypatch.setattr(generators.subprocess, "run", fake_run)
    with pytest.raises(ClaudeCodeError, match="Not logged in"):
        generators._subprocess_runner(["claude"], "x", Path("/tmp"))
