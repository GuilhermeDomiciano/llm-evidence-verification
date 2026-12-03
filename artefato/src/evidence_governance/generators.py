import json
import os
import subprocess
import tempfile
from collections.abc import Callable
from pathlib import Path
from urllib.error import URLError
from urllib.request import Request, urlopen

from evidence_governance.retrieval import RetrievedEvidence

NO_EVIDENCE_ANSWER = "Não há evidência recuperada no corpus para responder a esta pergunta."


def _terminated(text: str) -> str:
    """End a sentence without doubling punctuation the span already carries."""
    return text if text.endswith((".", "!", "?")) else f"{text}."


def call_record(generator: object) -> dict[str, object]:
    """What the model said about the call that produced the answer, for the trail.

    Empty when the generator does not report its calls or no call happened
    (no evidence retrieved), so a trail never carries a stale model name.
    """
    last_call = getattr(generator, "last_call", None)
    return {"call": dict(last_call)} if last_call else {}


class DeterministicGenerator:
    """Offline adapter that restates the retrieved evidence.

    It is not a language model and must never be reported as one. It exists so
    that the whole flow runs without network access, in tests and demos.
    """

    def generate(self, question: str, evidences: list[RetrievedEvidence]) -> str:
        if not evidences:
            return NO_EVIDENCE_ANSWER
        sentences = [
            f"Conforme {item.unit.source_name}, {_terminated(item.unit.projected_text)}"
            for item in evidences
        ]
        return " ".join(sentences)


class OllamaGenerationError(RuntimeError):
    """Raised when the local Ollama backend cannot produce an answer."""


def _http_transport(endpoint: str, payload: dict[str, object]) -> dict[str, object]:
    request = Request(
        f"{endpoint}/api/generate",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urlopen(request, timeout=120) as response:
            return json.loads(response.read())
    except (URLError, OSError, json.JSONDecodeError) as error:
        raise OllamaGenerationError(f"Ollama local não respondeu: {error}") from error


def _http_get(endpoint: str, path: str) -> dict[str, object]:
    try:
        with urlopen(Request(f"{endpoint}{path}", method="GET"), timeout=10) as response:
            return json.loads(response.read())
    except (URLError, OSError, json.JSONDecodeError) as error:
        raise OllamaGenerationError(f"Ollama local não respondeu em {path}: {error}") from error


def _http_metadata(
    endpoint: str,
    model: str,
    get: Callable[[str, str], dict[str, object]] = _http_get,
) -> dict[str, object]:
    """The server version and the digest of the model that answered (D-148, A11).

    `/api/generate` names the model but not its digest, so the digest comes from
    the server's own catalog (`/api/tags`), as the v1 freeze already read it.
    """
    version = get(endpoint, "/api/version").get("version")
    models = get(endpoint, "/api/tags").get("models", [])
    digest = next(
        (
            item.get("digest")
            for item in (models if isinstance(models, list) else [])
            if isinstance(item, dict) and model in (item.get("name"), item.get("model"))
        ),
        None,
    )
    return {"ollama_version": version, "model_digest": digest}


class OllamaGenerator:
    """Local Qwen2.5 adapter, restricted to the frozen experiment settings.

    Nothing leaves the machine: the endpoint is the local loopback declared in
    evaluation/config/v1/experiment.json.
    """

    def __init__(
        self,
        model: str,
        endpoint: str,
        options: dict[str, object],
        system_prompt: str,
        transport: Callable[[str, dict[str, object]], dict[str, object]] | None = None,
        unconditioned_prompt: str = "",
        metadata: Callable[[str, str], dict[str, object]] | None = None,
    ) -> None:
        self.model = model
        self.endpoint = endpoint
        self.options = options
        self.system_prompt = system_prompt
        self.transport = transport or _http_transport
        self.metadata = metadata
        self.unconditioned_prompt = unconditioned_prompt
        self.last_call: dict[str, object] = {}

    @classmethod
    def from_evaluation_root(
        cls, evaluation_root: Path, prompts: str = "v1", config_version: str = "v1"
    ) -> OllamaGenerator:
        """The local model with the instructions of one prompt directory.

        `prompts` is a directory under `prompts/` (v1, or v2/<domain>); the
        generation settings still come from the v1 config until the v2 models
        are declared.
        """
        config = json.loads(
            (evaluation_root / "config" / config_version / "experiment.json").read_text(
                encoding="utf-8"
            )
        )
        prompt = (evaluation_root / "prompts" / prompts / "l2.txt").read_text(encoding="utf-8")
        unconditioned = (evaluation_root / "prompts" / prompts / "l0.txt").read_text(
            encoding="utf-8"
        )
        return cls(
            model=str(config["requested_model"]),
            endpoint=str(config["endpoint"]),
            options=dict(config["generation"]),
            system_prompt=prompt.strip(),
            unconditioned_prompt=unconditioned.strip(),
        )

    @classmethod
    def from_declaration(
        cls, declaration: dict[str, object], system_prompt: str, unconditioned_prompt: str
    ) -> OllamaGenerator:
        """A local model as `config/v2/experiment.json` declares it."""
        return cls(
            model=str(declaration["model"]),
            endpoint=str(declaration["endpoint"]),
            options=dict(declaration["options"]),  # type: ignore[arg-type]
            system_prompt=system_prompt,
            unconditioned_prompt=unconditioned_prompt,
        )

    def _answer(self, payload: dict[str, object]) -> str:
        response = self.transport(self.endpoint, payload)
        answer = str(response.get("response", "")).strip()
        if not answer:
            raise OllamaGenerationError("Ollama retornou resposta vazia")
        self.last_call = {
            "backend": "ollama",
            "model": str(response.get("model", self.model)),
            "eval_count": response.get("eval_count"),
            "prompt_eval_count": response.get("prompt_eval_count"),
        }
        lookup = self.metadata_source()
        if lookup is not None:
            self.last_call |= lookup(self.endpoint, self.model)
        return answer

    def metadata_source(self) -> Callable[[str, str], dict[str, object]] | None:
        """Who answers for the server version and the model digest.

        A transport other than the real one is a test double: only the real
        server is asked, so a test never reaches the actual Ollama.
        """
        if self.metadata is not None:
            return self.metadata
        return _http_metadata if self.transport is _http_transport else None

    def build_prompt(self, question: str, evidences: list[RetrievedEvidence]) -> str:
        lines = [
            f"[{index}] {item.unit.source_name}: {item.unit.projected_text}"
            for index, item in enumerate(evidences, start=1)
        ]
        evidence_block = "\n".join(lines)
        return (
            f"{self.system_prompt}\n\n"
            f"EVIDÊNCIAS:\n{evidence_block}\n\n"
            f"PERGUNTA: {question}\n\nRESPOSTA:"
        )

    def generate(self, question: str, evidences: list[RetrievedEvidence]) -> str:
        self.last_call = {}
        if not evidences:
            return NO_EVIDENCE_ANSWER
        payload: dict[str, object] = {
            "model": self.model,
            "prompt": self.build_prompt(question, evidences),
            "stream": False,
            "options": self.options,
        }
        return self._answer(payload)

    def generate_unconditioned(self, question: str) -> str:
        """Answer with no retrieved evidence at all, for the L0 arm.

        The empty-evidence short circuit of `generate` describes the adapter,
        not the model. Measuring the arm without retrieval requires actually
        asking the model.
        """
        self.last_call = {}
        payload: dict[str, object] = {
            "model": self.model,
            "prompt": f"{self.unconditioned_prompt}\n\nPERGUNTA: {question}\n\nRESPOSTA:",
            "stream": False,
            "options": self.options,
        }
        return self._answer(payload)


class UnknownModelError(KeyError):
    """Raised when a v2 run names a model the v2 config does not declare."""

    def __str__(self) -> str:
        return f"modelo {self.args[0]} não está declarado em config/v2"


class ClaudeCodeError(RuntimeError):
    """Raised when `claude -p` fails, so a failure is never recorded as an answer."""


# Com uma destas no ambiente, o Claude Code pode cobrar a chave paga em vez de
# usar a assinatura, o contrário do que a D-136 decidiu.
PAID_CREDENTIALS = ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN")


def _subprocess_runner(argv: list[str], stdin: str, cwd: Path) -> str:
    env = {key: value for key, value in os.environ.items() if key not in PAID_CREDENTIALS}
    try:
        completed = subprocess.run(
            argv,
            input=stdin,
            capture_output=True,
            text=True,
            cwd=cwd,
            env=env,
            timeout=300,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        raise ClaudeCodeError(f"claude -p não respondeu: {error}") from error
    if completed.returncode != 0 and not completed.stdout.strip():
        raise ClaudeCodeError(
            f"claude -p saiu com código {completed.returncode}: {completed.stderr.strip()[:300]}"
        )
    return completed.stdout


class ClaudeCodeGenerator:
    """A Claude model called through Claude Code in print mode, on the author's plan.

    `--safe-mode` keeps the subscription login while turning off CLAUDE.md,
    skills, plugins, hooks and MCP; `--bare` would demand a paid API key. No
    tool is offered, no session is kept, and the process runs in a temporary
    directory outside the repository, so nothing but the instruction and the
    message reaches the model. The models take no temperature or seed: the
    repetitions measure the variation.
    """

    def __init__(
        self,
        model: str,
        effort: str,
        system_prompt: str,
        unconditioned_prompt: str,
        runner: Callable[[list[str], str, Path], str] | None = None,
        workdir: Path | None = None,
    ) -> None:
        self.model = model
        self.effort = effort
        self.system_prompt = system_prompt
        self.unconditioned_prompt = unconditioned_prompt
        self.runner = runner or _subprocess_runner
        self.workdir = workdir or Path(tempfile.mkdtemp(prefix="eg-claude-"))
        self.last_call: dict[str, object] = {}

    def argv(self, instruction: str) -> list[str]:
        return [
            "claude",
            "-p",
            "--safe-mode",
            "--model",
            self.model,
            "--effort",
            self.effort,
            "--tools",
            "",
            "--strict-mcp-config",
            "--no-session-persistence",
            "--output-format",
            "json",
            "--system-prompt",
            instruction,
        ]

    def _call(self, instruction: str, message: str) -> str:
        self.last_call = {}
        output = self.runner(self.argv(instruction), message, self.workdir)
        try:
            result = json.loads(output)
        except json.JSONDecodeError as error:
            raise ClaudeCodeError(f"claude -p não devolveu JSON: {output[:200]!r}") from error
        answer = str(result.get("result") or "").strip()
        if result.get("is_error") or result.get("subtype") != "success" or not answer:
            raise ClaudeCodeError(
                f"claude -p falhou ({result.get('subtype')}): {answer[:200] or 'resposta vazia'}"
            )
        usage = result.get("usage") or {}
        models = list(result.get("modelUsage") or {})
        self.last_call = {
            "backend": "claude-code",
            "model": models[0] if models else None,
            "session_id": result.get("session_id"),
            "stop_reason": result.get("stop_reason"),
            "input_tokens": usage.get("input_tokens"),
            "cache_read_input_tokens": usage.get("cache_read_input_tokens"),
            "cache_creation_input_tokens": usage.get("cache_creation_input_tokens"),
            "output_tokens": usage.get("output_tokens"),
            "cost_usd_equivalent": result.get("total_cost_usd"),
            "duration_ms": result.get("duration_ms"),
        }
        return answer

    def generate(self, question: str, evidences: list[RetrievedEvidence]) -> str:
        self.last_call = {}
        if not evidences:
            return NO_EVIDENCE_ANSWER
        lines = [
            f"[{index}] {item.unit.source_name}: {item.unit.projected_text}"
            for index, item in enumerate(evidences, start=1)
        ]
        message = "EVIDÊNCIAS:\n" + "\n".join(lines) + f"\n\nPERGUNTA: {question}\n"
        return self._call(self.system_prompt, message)

    def generate_unconditioned(self, question: str) -> str:
        self.last_call = {}
        return self._call(self.unconditioned_prompt, f"PERGUNTA: {question}\n")


def declared_model(evaluation_root: Path, model_id: str) -> dict[str, object]:
    """The declaration of one v2 model; an undeclared id is refused."""
    config = json.loads(
        (evaluation_root / "config" / "v2" / "experiment.json").read_text(encoding="utf-8")
    )
    models = config.get("models")
    if not isinstance(models, dict) or model_id not in models:
        raise UnknownModelError(model_id)
    return dict(models[model_id])


def generator_for(
    evaluation_root: Path, model_id: str, prompts: str
) -> OllamaGenerator | ClaudeCodeGenerator:
    """The declared v2 model, with the instructions of one prompt directory."""
    declaration = declared_model(evaluation_root, model_id)
    directory = evaluation_root / "prompts" / prompts
    system_prompt = (directory / "l2.txt").read_text(encoding="utf-8").strip()
    unconditioned = (directory / "l0.txt").read_text(encoding="utf-8").strip()
    if declaration["backend"] == "ollama":
        return OllamaGenerator.from_declaration(declaration, system_prompt, unconditioned)
    if declaration["backend"] == "claude-code":
        return ClaudeCodeGenerator(
            model=str(declaration["model"]),
            effort=str(declaration["effort"]),
            system_prompt=system_prompt,
            unconditioned_prompt=unconditioned,
        )
    raise UnknownModelError(model_id)
