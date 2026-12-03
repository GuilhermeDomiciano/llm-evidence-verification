import json
import os
import platform
import subprocess
from datetime import UTC, datetime
from hashlib import sha256
from pathlib import Path
from urllib.error import URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen

from evidence_governance.evaluation.corpus import verify_snapshot
from evidence_governance.evaluation.questions import question_inventory
from evidence_governance.evaluation.review import check_validation


class FreezeError(ValueError):
    pass


class FreezeIntegrityError(FreezeError):
    pass


class OllamaUnavailable(FreezeError):
    pass


INPUT_PATHS = {
    "corpus_manifest": Path("corpus/v1/manifest.json"),
    "gold": Path("gold/v1/gold.jsonl"),
    "human_validation": Path("review/v1/author-validation.csv"),
    "questions": Path("questions/v1/questions.json"),
    "config": Path("config/v1/experiment.json"),
    "l0_prompt": Path("prompts/v1/l0.txt"),
    "l1_prompt": Path("prompts/v1/l1.txt"),
    "l2_prompt": Path("prompts/v1/l2.txt"),
}


def _hash(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def canonical_json(value: object) -> str:
    return json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def _system_metadata() -> dict[str, object]:
    try:
        chip = subprocess.check_output(
            ["sysctl", "-n", "machdep.cpu.brand_string"], text=True
        ).strip()
    except OSError, subprocess.CalledProcessError:
        chip = platform.processor() or platform.machine()
    return {
        "chip": chip,
        "machine": platform.machine(),
        "memory_bytes": os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES"),
        "platform": platform.platform(),
    }


class LocalOllamaClient:
    def __init__(self, endpoint: str = "http://localhost:11434") -> None:
        _validate_endpoint(endpoint)
        self.endpoint = endpoint

    def _request(self, path: str, payload: dict[str, object] | None = None) -> dict[str, object]:
        request = Request(
            f"{self.endpoint}{path}",
            data=json.dumps(payload).encode() if payload is not None else None,
            headers={"Content-Type": "application/json"},
            method="POST" if payload is not None else "GET",
        )
        try:
            with urlopen(request, timeout=10) as response:
                return json.loads(response.read())
        except (URLError, OSError, json.JSONDecodeError) as error:
            raise OllamaUnavailable(f"Ollama local não respondeu: {error}") from error

    def version(self) -> str:
        return str(self._request("/api/version").get("version", "unknown"))

    def model_details(self, model: str) -> dict[str, str]:
        catalog = self._request("/api/tags")
        models = catalog.get("models", [])
        if not isinstance(models, list):
            return {"name": model, "digest": ""}
        for item in models:
            if isinstance(item, dict) and item.get("name") == model:
                return {"name": model, "digest": str(item.get("digest", ""))}
        return {"name": model, "digest": ""}

    def health(self, model: str, options: dict[str, object]) -> dict[str, object]:
        return self._request(
            "/api/generate",
            {
                "model": model,
                "prompt": "Responda somente: pronto.",
                "stream": False,
                "options": options,
            },
        )


def _load_config(root: Path) -> dict[str, object]:
    path = root / INPUT_PATHS["config"]
    try:
        config = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise FreezeError(f"invalid configuration: {error}") from error
    required = {
        "format_version",
        "backend",
        "endpoint",
        "requested_model",
        "generation",
        "protocol",
    }
    if set(config) != required or config["backend"] != "ollama":
        raise FreezeError("configuration does not match the Ollama freeze schema")
    return config


def _validate_endpoint(endpoint: object) -> None:
    if not isinstance(endpoint, str):
        raise FreezeError("endpoint must be a string")
    parsed = urlparse(endpoint)
    if parsed.scheme != "http" or parsed.hostname != "localhost" or parsed.port != 11434:
        raise FreezeError("endpoint must be the local Ollama loopback at http://localhost:11434")


def _validate_inputs(root: Path) -> dict[str, object]:
    for name, relative in INPUT_PATHS.items():
        if not (root / relative).is_file():
            raise FreezeError(f"required input missing: {name}")
    verify_snapshot(root / INPUT_PATHS["corpus_manifest"])
    check_validation(
        root / INPUT_PATHS["human_validation"],
        {question["id"] for question in question_inventory()},
    )
    config = _load_config(root)
    _validate_endpoint(config["endpoint"])
    return config


def build_freeze(root: Path, ollama_client: object) -> dict[str, object]:
    config = _validate_inputs(root)
    requested_model = config["requested_model"]
    if not isinstance(requested_model, str):
        raise FreezeError("requested_model must be a string")
    details = ollama_client.model_details(requested_model)
    if not details.get("digest") or not details.get("name"):
        raise FreezeError("Ollama did not return model name and digest")
    return {
        "format_version": 1,
        "created_at_utc": datetime.now(UTC).isoformat(),
        "backend": {
            "name": "ollama",
            "endpoint": config["endpoint"],
            "version": ollama_client.version(),
            "model": details,
        },
        "configuration": config,
        "input_hashes": {name: _hash(root / relative) for name, relative in INPUT_PATHS.items()},
        "system": _system_metadata(),
    }


def verify_freeze(manifest: dict[str, object], root: Path, ollama_client: object) -> None:
    _validate_inputs(root)
    hashes = manifest.get("input_hashes")
    if not isinstance(hashes, dict):
        raise FreezeIntegrityError("manifest input_hashes is missing")
    for name, relative in INPUT_PATHS.items():
        if hashes.get(name) != _hash(root / relative):
            raise FreezeIntegrityError(f"freeze mismatch: {name}")
    backend = manifest.get("backend")
    if not isinstance(backend, dict) or not isinstance(backend.get("model"), dict):
        raise FreezeIntegrityError("manifest backend metadata is missing")
    model = backend["model"]
    current = ollama_client.model_details(model["name"])
    if current.get("digest") != model.get("digest"):
        raise FreezeIntegrityError("freeze mismatch: model_digest")


def write_freeze(path: Path, manifest: dict[str, object]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(canonical_json(manifest), encoding="utf-8")


def load_freeze(path: Path) -> dict[str, object]:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise FreezeIntegrityError(f"invalid freeze manifest: {error}") from error


def check_generator_health(
    manifest: dict[str, object], ollama_client: LocalOllamaClient
) -> dict[str, object]:
    backend = manifest["backend"]
    config = manifest["configuration"]
    model = backend["model"]["name"]
    return {
        "manifest_sha256": sha256(canonical_json(manifest).encode()).hexdigest(),
        "status": "ok",
        "response": ollama_client.health(model, config["generation"]).get("response", ""),
    }
