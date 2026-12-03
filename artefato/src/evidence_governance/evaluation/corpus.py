import json
import shutil
from hashlib import sha256
from pathlib import Path

SOURCES = {
    "internacoes_anual.csv": "dados/internacoes_anual.csv",
    "internacoes_mensal_faixa.csv": "dados/internacoes_mensal_faixa.csv",
    "metodologia-coleta.md": "metodologia-coleta.md",
    "resumo_extracao.txt": "dados/resumo_extracao.txt",
}


class CorpusIntegrityError(ValueError):
    pass


def _hash(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def _canonical(value: object) -> str:
    return json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


V1_FIELDS = {
    "corpus_id": "internacoes-palmas-to-v1",
    "provenance": "Artigo anterior do autor; o TCC reutiliza somente corpus agregado, não resultados analíticos.",
    "scope": "SIH/SUS, Capítulo XV CID-10, residentes de Palmas/TO, competência de processamento, 2008-2025, 78.403 internações.",
    "reporting_gap_rule": "Setembro de 2018 a setembro de 2019 não sustenta afirmações epidemiológicas de tendência, aumento, queda, mínimo, máximo ou causalidade.",
}


def build_snapshot_from(
    sources: dict[str, Path], snapshot_root: Path, fields: dict[str, str]
) -> Path:
    """Copy each source into the snapshot and freeze it under a hashed manifest."""
    snapshot_root.mkdir(parents=True, exist_ok=True)
    recorded = []
    for name, source in sources.items():
        target = snapshot_root / name
        shutil.copy2(source, target)
        recorded.append(
            {
                "source_path": str(source),
                "snapshot_path": name,
                "sha256": _hash(target),
                "bytes": target.stat().st_size,
            }
        )
    manifest = {**fields, "sources": recorded}
    (snapshot_root / "manifest.json").write_text(_canonical(manifest), encoding="utf-8")
    return snapshot_root


def build_snapshot(source_root: Path, snapshot_root: Path) -> Path:
    """The frozen v1 corpus of hospital admissions."""
    return build_snapshot_from(
        {name: source_root / relative for name, relative in SOURCES.items()},
        snapshot_root,
        V1_FIELDS,
    )


def load_manifest(path: Path) -> dict[str, object]:
    return json.loads(path.read_text(encoding="utf-8"))


def verify_snapshot(manifest_path: Path) -> None:
    manifest = load_manifest(manifest_path)
    for item in manifest["sources"]:
        path = manifest_path.parent / item["snapshot_path"]
        if not path.exists() or _hash(path) != item["sha256"]:
            raise CorpusIntegrityError(f"invalid corpus source: {item['snapshot_path']}")
