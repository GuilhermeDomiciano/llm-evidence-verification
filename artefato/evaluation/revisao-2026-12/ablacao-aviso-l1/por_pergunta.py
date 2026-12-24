"""Efeito do aviso por pergunta (post hoc, 23/12/2026), sem chamar modelo.

Compara o L1 gravado (com aviso) com o L1 da ablação (sem aviso), pela métrica
principal com a régua corrigida: McNemar exato e bootstrap sobre as perguntas.

    uv run python evaluation/revisao-2026-12/ablacao-aviso-l1/por_pergunta.py
"""
import json
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import numeros  # noqa: E402
import sensibilidade  # noqa: E402

DOMINIOS = {"v2-siconfi-qwen7b-d148": "siconfi", "v2-internacoes-qwen7b-d148": "internacoes-v2"}
saida = {}
for spec in sensibilidade.d148_specs():
    if spec[0] not in DOMINIOS:
        continue
    run = numeros.Run(*spec)
    com = [r for r in run.records if r["condition"] == "L1"]
    sem = numeros.read_jsonl(HERE / f"records-{DOMINIOS[spec[0]]}.jsonl")
    tabela: dict = {}
    # analyse() espera as chaves L1 e L2: aqui L1 = com aviso, L2 = sem aviso
    for chave, registros in (("L1", com), ("L2", sem)):
        run.records = registros
        flags = numeros.per_record(run, "v2")
        for r in registros:
            tabela.setdefault(r["question_id"], {"L1": [], "L2": []})[chave].append(
                flags[r["run_id"]]["unsupported_value_rate"] == 1.0
            )
    a = sensibilidade.analyse(tabela, random.Random(sensibilidade.SEED))
    saida[DOMINIOS[spec[0]]] = {
        "perguntas_com_aviso_x_sem_aviso": a["paired_2x2"],
        "mcnemar_p": a["mcnemar_exact_p"],
        "diferenca_com_menos_sem": a["diff_L1_minus_L2"],
        "ic95_bootstrap": a["bootstrap_ci95"],
    }
(HERE / "por-pergunta.json").write_text(json.dumps(saida, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps(saida, ensure_ascii=False, indent=1))
