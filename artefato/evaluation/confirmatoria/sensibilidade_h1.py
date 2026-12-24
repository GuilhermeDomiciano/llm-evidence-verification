"""H1 e taxas da rodada confirmatória lidas de outros dois modos (post hoc, D-167).

1. H1 pela régua independente, na versão congelada (`regua-b/`) e com a mesma régua
   sem o parâmetro `claimed_value` na entrada (`regua-b2/`).
2. Taxas por execução sem as três perguntas que repetem a rodada principal, como o
   protocolo v3 pede. Não chama modelo e não muda nenhum veredito registrado.
"""

from __future__ import annotations

import json
from pathlib import Path

import analise
import sensibilidade

HERE = Path(__file__).resolve().parent


def ruler_b_h1(folder: str, name: str) -> dict:
    questions: dict[str, dict[str, bool]] = {}
    runs = {"L1": 0, "L2": 0}
    for line in (HERE / folder / f"{name}.jsonl").read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        arm = row["condition"]
        if arm not in runs:
            continue
        runs[arm] += row["tem_sem_fonte"]
        seen = questions.setdefault(row["question_id"], {"L1": False, "L2": False})
        seen[arm] = seen[arm] or row["tem_sem_fonte"]
    only_l1 = sum(q["L1"] and not q["L2"] for q in questions.values())
    only_l2 = sum(q["L2"] and not q["L1"] for q in questions.values())
    return {
        "execucoes_sem_fonte": runs,
        "so_L1": only_l1,
        "so_L2": only_l2,
        "p": sensibilidade.mcnemar_exact(only_l1, only_l2),
    }


def main() -> None:
    # as taxas vêm do resultado congelado: a régua atual lê números de outro modo (D-160)
    frozen = json.loads((HERE / "resultado.json").read_text(encoding="utf-8"))["modelos"]
    result = {}
    for model in analise.MODELS:
        name = f"v3-siconfi-{model}"
        result[model] = {
            "H1_regua_b_congelada": ruler_b_h1("regua-b", name),
            "H1_regua_b_sem_valor_alegado": ruler_b_h1("regua-b2", name),
            "sem_fonte_57_perguntas": frozen[model]["H1_sem_repetidas"]["per_execution"],
        }
    text = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    (HERE / "sensibilidade-h1.json").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
