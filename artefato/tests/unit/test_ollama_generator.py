from pathlib import Path

from evidence_governance.corpus import EvidenceUnit
from evidence_governance.generators import OllamaGenerator
from evidence_governance.retrieval import RetrievedEvidence

EVALUATION_ROOT = Path(__file__).parents[2] / "evaluation"


def evidence(projected: str) -> RetrievedEvidence:
    unit = EvidenceUnit(
        id="u1",
        context_id="ctx-teste",
        source_name="internacoes_anual.csv",
        span_text=projected,
        span_start=0,
        span_end=len(projected),
        projected_text=projected,
    )
    return RetrievedEvidence(unit=unit, score=1.0)


def test_from_evaluation_root_reads_the_frozen_configuration() -> None:
    generator = OllamaGenerator.from_evaluation_root(EVALUATION_ROOT)

    assert generator.model == "qwen2.5:7b"
    assert generator.endpoint == "http://localhost:11434"
    assert generator.options["temperature"] == 0
    assert generator.options["seed"] == 42
    assert "evidências fornecidas" in generator.system_prompt


def test_prompt_carries_only_the_retrieved_evidence() -> None:
    generator = OllamaGenerator.from_evaluation_root(EVALUATION_ROOT)

    prompt = generator.build_prompt(
        "Quantas internações em 2008?", [evidence("ano=2008 internacoes=4130")]
    )

    assert "ano=2008 internacoes=4130" in prompt
    assert "Quantas internações em 2008?" in prompt
    assert "internacoes=4543" not in prompt


def test_generate_sends_the_frozen_options_and_returns_the_response() -> None:
    captured: dict[str, object] = {}

    def transport(endpoint: str, payload: dict[str, object]) -> dict[str, object]:
        captured["endpoint"] = endpoint
        captured["payload"] = payload
        return {"response": "Em 2008 houve 4130 internações."}

    frozen = OllamaGenerator.from_evaluation_root(EVALUATION_ROOT)
    generator = OllamaGenerator(
        model=frozen.model,
        endpoint=frozen.endpoint,
        options=frozen.options,
        system_prompt=frozen.system_prompt,
        transport=transport,
    )

    answer = generator.generate("Quantas em 2008?", [evidence("ano=2008 internacoes=4130")])

    assert answer == "Em 2008 houve 4130 internações."
    payload = captured["payload"]
    assert payload["model"] == "qwen2.5:7b"
    assert payload["stream"] is False
    assert payload["options"]["seed"] == 42


def test_generate_without_evidence_does_not_call_the_model() -> None:
    def transport(endpoint: str, payload: dict[str, object]) -> dict[str, object]:
        raise AssertionError("o modelo não deve ser chamado sem evidência")

    generator = OllamaGenerator(
        model="qwen2.5:7b",
        endpoint="http://localhost:11434",
        options={},
        system_prompt="prompt",
        transport=transport,
    )

    assert "Não há evidência" in generator.generate("pergunta", [])


def test_generate_unconditioned_sends_the_question_without_evidence() -> None:
    captured: dict[str, object] = {}

    def transport(endpoint: str, payload: dict[str, object]) -> dict[str, object]:
        captured.update(payload)
        return {"response": "4130 internações."}

    generator = OllamaGenerator(
        model="qwen2.5:7b",
        endpoint="http://localhost:11434",
        options={"temperature": 0},
        system_prompt="prompt de l2",
        transport=transport,
        unconditioned_prompt="prompt de l0",
    )

    answer = generator.generate_unconditioned("Quantas internações em 2008?")

    assert answer == "4130 internações."
    assert "EVIDÊNCIAS" not in str(captured["prompt"])
    assert "prompt de l0" in str(captured["prompt"])
    assert "Quantas internações em 2008?" in str(captured["prompt"])


# D-148 (A11): versão do servidor e digest do modelo em cada chamada.


def test_each_call_records_the_server_version_and_the_model_digest() -> None:
    asked: list[tuple[str, str]] = []

    def transport(endpoint: str, payload: dict[str, object]) -> dict[str, object]:
        return {"response": "4130.", "model": "qwen2.5:7b", "eval_count": 3}

    def metadata(endpoint: str, model: str) -> dict[str, object]:
        asked.append((endpoint, model))
        return {"ollama_version": "0.12.3", "model_digest": "sha-do-modelo"}

    generator = OllamaGenerator(
        model="qwen2.5:7b",
        endpoint="http://localhost:11434",
        options={},
        system_prompt="prompt",
        transport=transport,
        metadata=metadata,
    )

    generator.generate("pergunta", [evidence("ano=2008 internacoes=4130")])
    first = dict(generator.last_call)
    generator.generate_unconditioned("pergunta")

    assert first["ollama_version"] == "0.12.3"
    assert first["model_digest"] == "sha-do-modelo"
    assert generator.last_call["model_digest"] == "sha-do-modelo"
    assert asked == [("http://localhost:11434", "qwen2.5:7b")] * 2


def test_http_metadata_reads_version_and_digest_of_the_named_model() -> None:
    from evidence_governance.generators import _http_metadata

    pages = {
        "/api/version": {"version": "0.12.3"},
        "/api/tags": {
            "models": [
                {"name": "granite3.3:8b", "digest": "outro"},
                {"name": "qwen2.5:7b", "model": "qwen2.5:7b", "digest": "abc123"},
            ]
        },
    }

    def get(endpoint: str, path: str) -> dict[str, object]:
        assert endpoint == "http://localhost:11434"
        return pages[path]

    assert _http_metadata("http://localhost:11434", "qwen2.5:7b", get=get) == {
        "ollama_version": "0.12.3",
        "model_digest": "abc123",
    }


def test_a_test_transport_never_reaches_the_real_server_for_metadata() -> None:
    generator = OllamaGenerator(
        model="qwen2.5:7b",
        endpoint="http://localhost:11434",
        options={},
        system_prompt="prompt",
        transport=lambda endpoint, payload: {"response": "ok"},
    )

    generator.generate_unconditioned("pergunta")

    assert "ollama_version" not in generator.last_call


def test_the_real_transport_brings_the_real_metadata() -> None:
    from evidence_governance.generators import _http_metadata

    generator = OllamaGenerator(
        model="qwen2.5:7b", endpoint="http://localhost:11434", options={}, system_prompt="p"
    )

    assert generator.metadata_source() is _http_metadata
    generator.transport = lambda endpoint, payload: {"response": "ok"}
    assert generator.metadata_source() is None
