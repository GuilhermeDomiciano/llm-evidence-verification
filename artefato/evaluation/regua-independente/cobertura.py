"""Nenhum algarismo sem destino (D-159, camada 3).

Para toda frase exibida SEM marca no braço L2 das dez rodadas da matriz, cada
sequência de algarismos do texto precisa cair em um destino da régua B:
  - valor medido com fonte no corpus;
  - valor medido sem fonte (seria uma violação da leitura sem marca);
  - excluído por uma regra com nome (ano, citação, data, lei, rótulo...).
O que não cair em nenhum é "sem destino" e é listado para leitura manual.
As exclusões que poderiam esconder um valor medido (todas menos ano, citação,
data e numeração de lista) também são listadas, agrupadas, para leitura.

Só leitura; sem modelo. Uso (dentro de `artefato/`):
    python3 evaluation/regua-independente/cobertura.py
"""

import json
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import regua_b  # noqa: E402

RUNS = [
    ("v2-internacoes-qwen7b", "v2", "v1"),
    ("v2-internacoes-qwen14b", "v2", "v1"),
    ("v2-internacoes-granite8b", "v2", "v1"),
    ("v2-internacoes-sonnet-d137", "v2", "v1"),
    ("v2-internacoes-opus", "v2", "v1"),
    ("v2-siconfi-qwen7b", "siconfi-v1", "siconfi-v1"),
    ("v2-siconfi-qwen14b", "siconfi-v1", "siconfi-v1"),
    ("v2-siconfi-granite8b", "siconfi-v1", "siconfi-v1"),
    ("v2-siconfi-sonnet-d137", "siconfi-v1", "siconfi-v1"),
    ("v2-siconfi-opus", "siconfi-v1", "siconfi-v1"),
]
TRIVIAL = {"regra 2", "regra 3", "regra 4", "regra 11"}  # ano, citação, lista, data
DIGITS = re.compile(r"\d+")


def main() -> None:
    totals = Counter()
    homeless, suspicious, violations = [], Counter(), []
    examples = {}
    for run, corpus, questions in RUNS:
        fontes, anos = regua_b.carregar_corpus(ROOT / "corpus" / corpus)
        fontes = fontes | regua_b.carregar_derivados(HERE / f"derivados-{corpus}.json")
        params_by_q = regua_b.carregar_perguntas(HERE / "perguntas-sem-valor-alegado" / f"{questions}.json")
        for line in (ROOT / "runs" / run / "records.jsonl").read_text("utf-8").splitlines():
            record = json.loads(line)
            if record["condition"] != "L2":
                continue
            params = params_by_q.get(record["question_id"], frozenset())
            for claim in record["claims"]:
                if not claim.get("displayed") or claim.get("marked_unverified"):
                    continue
                text = claim["text"]
                totals["frases"] += 1
                read = regua_b.classificar(text, params, anos)
                spans = [(n.inicio, n.fim) for n, _ in read]
                for match in DIGITS.finditer(text):
                    totals["sequencias"] += 1
                    if not any(a <= match.start() and match.end() <= b for a, b in spans):
                        homeless.append({"rodada": run, "run_id": record["run_id"], "seq": match.group(),
                                         "contexto": text[max(0, match.start() - 50): match.end() + 50]})
                for number, reason in read:
                    if reason is None:
                        if number.valor in fontes:
                            totals["valor com fonte"] += 1
                        else:
                            totals["valor sem fonte"] += 1
                            violations.append({"rodada": run, "run_id": record["run_id"], "valor": number.bruto,
                                               "texto": text[:200]})
                    else:
                        totals[reason] += 1
                        if reason not in TRIVIAL:
                            context = text[max(0, number.inicio - 30): number.fim + 30].replace("\n", " ")
                            key = (reason, re.sub(r"\d", "#", context))
                            suspicious[key] += 1
                            examples.setdefault(key, (run, record["run_id"], context))
    out = {
        "totais": dict(totals),
        "sem_destino": homeless,
        "violacoes_sem_marca": violations,
        "exclusoes_nao_triviais": [
            {"regra": k[0], "ocorrencias": n, "exemplo": examples[k][2], "rodada": examples[k][0], "run_id": examples[k][1]}
            for k, n in suspicious.most_common()
        ],
    }
    (HERE / "cobertura.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", "utf-8")
    print(json.dumps(out["totais"], ensure_ascii=False, indent=1))
    print("sem destino:", len(homeless), "| violações:", len(violations),
          "| padrões de exclusão não trivial:", len(suspicious), "em", sum(suspicious.values()), "ocorrências")


if __name__ == "__main__":
    main()
