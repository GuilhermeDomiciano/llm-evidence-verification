import csv
import json
import shutil
import subprocess
import sys
from pathlib import Path


def test_benchmark_build_and_completed_validation(tmp_path: Path) -> None:
    snapshot_root = Path(__file__).parents[2] / "evaluation" / "corpus" / "v1"
    source_root = tmp_path / "source"
    (source_root / "dados").mkdir(parents=True)
    for name in ("internacoes_anual.csv", "internacoes_mensal_faixa.csv"):
        shutil.copy2(snapshot_root / name, source_root / "dados" / name)
    shutil.copy2(snapshot_root / "metodologia-coleta.md", source_root / "metodologia-coleta.md")
    shutil.copy2(
        snapshot_root / "resumo_extracao.txt", source_root / "dados" / "resumo_extracao.txt"
    )
    output_root = tmp_path / "evaluation"
    built = subprocess.run(
        [
            sys.executable,
            "-m",
            "evidence_governance.cli",
            "build-benchmark",
            "--source-root",
            str(source_root),
            "--output-root",
            str(output_root),
        ],
        capture_output=True,
        text=True,
        check=False,
    )

    assert built.returncode == 0, built.stderr
    assert "requer validação humana" in built.stdout
    assert len(json.loads((output_root / "questions" / "v1" / "questions.json").read_text())) == 60
    assert len((output_root / "gold" / "v1" / "gold.jsonl").read_text().splitlines()) == 60

    validation_path = output_root / "review" / "v1" / "author-validation.csv"
    with validation_path.open(encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))
        fields = file.seek(0) or csv.DictReader(file).fieldnames
    assert rows[0]["question"]
    assert rows[0]["reference_answer"]
    assert rows[0]["evidence_summary"]
    for row in rows:
        row.update(reviewer="Domiciano", approved="yes")
    with validation_path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)

    validated = subprocess.run(
        [sys.executable, "-m", "evidence_governance.cli", "check-validation", str(validation_path)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert validated.returncode == 0, validated.stdout
    assert "VALIDAÇÃO CONCLUÍDA" in validated.stdout

    rebuilt = subprocess.run(
        [
            sys.executable,
            "-m",
            "evidence_governance.cli",
            "build-benchmark",
            "--source-root",
            str(source_root),
            "--output-root",
            str(output_root),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert rebuilt.returncode == 0, rebuilt.stderr
    with validation_path.open(encoding="utf-8", newline="") as file:
        rebuilt_rows = list(csv.DictReader(file))
    assert all(row["approved"] == "yes" for row in rebuilt_rows)
