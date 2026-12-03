import json
import shutil
from pathlib import Path

import pytest

from evidence_governance.evaluation.freeze import (
    FreezeError,
    FreezeIntegrityError,
    LocalOllamaClient,
    build_freeze,
    verify_freeze,
)


class FakeOllama:
    def version(self) -> str:
        return "0.12.0"

    def model_details(self, model: str) -> dict[str, str]:
        assert model == "qwen2.5:7b"
        return {"name": model, "digest": "sha256:model"}


def evaluation_root(tmp_path: Path) -> Path:
    source = Path(__file__).parents[2] / "evaluation"
    target = tmp_path / "evaluation"
    shutil.copytree(source, target)
    return target


def test_build_freeze_requires_loopback_endpoint(tmp_path: Path) -> None:
    root = evaluation_root(tmp_path)
    config_path = root / "config" / "v1" / "experiment.json"
    config = json.loads(config_path.read_text())
    config["endpoint"] = "https://example.com"
    config_path.write_text(json.dumps(config), encoding="utf-8")

    with pytest.raises(FreezeError, match="loopback"):
        build_freeze(root, FakeOllama())


def test_freeze_records_hardware_identity(tmp_path: Path) -> None:
    manifest = build_freeze(evaluation_root(tmp_path), FakeOllama())

    assert manifest["system"]["chip"]
    assert manifest["system"]["memory_bytes"] > 0


def test_verify_freeze_detects_prompt_change(tmp_path: Path) -> None:
    root = evaluation_root(tmp_path)
    manifest = build_freeze(root, FakeOllama())
    (root / "prompts" / "v1" / "l1.txt").write_text("alterado", encoding="utf-8")

    with pytest.raises(FreezeIntegrityError, match="l1_prompt"):
        verify_freeze(manifest, root, FakeOllama())


def test_local_client_reads_digest_from_model_catalog(monkeypatch: pytest.MonkeyPatch) -> None:
    client = LocalOllamaClient()
    monkeypatch.setattr(
        client,
        "_request",
        lambda path, payload=None: {"models": [{"name": "qwen2.5:7b", "digest": "sha256:real"}]},
    )

    assert client.model_details("qwen2.5:7b") == {"name": "qwen2.5:7b", "digest": "sha256:real"}
