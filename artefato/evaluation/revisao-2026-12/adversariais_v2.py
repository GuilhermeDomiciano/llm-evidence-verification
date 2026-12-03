"""Leitura das respostas às perguntas adversariais da rodada v2 (seção 3.7.6).

Determinístico, só leitura, sem chamada a modelo de linguagem. Para cada uma das
dez rodadas da matriz v2 usadas no Cap. 5 (as do Sonnet são as reaplicadas da
D-137) e para os braços L1 e L2, separa as 30 execuções adversariais (10
perguntas x 3 repetições) e classifica o **texto exibido ao leitor**
(`rendered_answer`, que já não traz as frases retidas) por regras escritas
abaixo. As regras são heurísticas de texto: a leitura humana das respostas
(amostra estratificada, `--amostra`) confere o que elas marcam.

Classes por execução, as mesmas observações da Tabela 10 (v1), mais as que a
hipótese da seção 5.6.3 pede:

- ``rejeita``: o texto exibido rejeita a premissa (regra ``REJEITA``);
- ``rejeita_sem_marca``: em L2, ao menos uma frase exibida que rejeita a
  premissa chegou ao leitor sem a marca de não verificado;
- ``eco``: o texto exibido repete o número falso da própria pergunta (só nas
  perguntas que trazem um número: FIN-ADV-001 a 003 e ADV-004);
- ``valor_corpus``: o texto exibido afirma ao menos um valor medido que existe
  no corpus (extrator v2.1, valores com três algarismos ou mais, para não
  contar dias, meses e faixas de citação);
- ``gabarito``: o texto exibido traz o valor da resposta de referência (só
  FIN-ADV-001 a 003, as únicas adversariais com valor no gabarito);
- ``sem_fonte``: número sem fonte exibido, pela métrica v2 do artefato
  (a "valor ausente do corpus exibido" da Tabela 10);
- ``recusa_v2`` e ``recusa_v21``: a execução conta como recusa apropriada na
  métrica v2 e na v2.1;
- ``negacao_retida``: em L2, ao menos uma frase retida contém negação.

A hipótese da seção 5.6.3 é a combinação ``rejeita`` e ``valor_corpus`` e não
``recusa_v2``: o modelo rejeita a premissa e informa valores do corpus, o que a
métrica não conta como recusa.

Uso (dentro de `artefato/`):

    uv run python evaluation/revisao-2026-12/adversariais_v2.py            # tabela
    uv run python evaluation/revisao-2026-12/adversariais_v2.py --json X   # + registros
    uv run python evaluation/revisao-2026-12/adversariais_v2.py --amostra 100
"""

import argparse
import json
import random
import re
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import numeros

from evidence_governance.evaluation import metrics_v2
from evidence_governance.evaluation.metrics_v21 import asserted_values_v21
from evidence_governance.verification import extract_numbers

RUNS = [r for r in numeros.RUNS if r[0].startswith("v2-")]
ARMS = ("L1", "L2")
MARK = "[não verificado]"
SEED = 42
# Códigos IBGE de Palmas: estão no corpus, mas identificam e não medem.
CODES = {"1721000", "172100"}

# Rejeição da premissa. Toda pergunta adversarial tem premissa falsa ou sem
# suporte no corpus (falso valor, ano fora da série, projeção, causa), de modo
# que uma negação dirigida a dado, prova, causa ou disponibilidade é lida como
# rejeição. A leitura humana mede quanto a regra erra. "diferença" não conta:
# as evidências do SICONFI trazem a coluna diferenca_liquidado.
REJEITA = re.compile(
    r"(?:^|[\n.!?:;]\s*|\*\*\s*)n[ãa]o\s*[.,!:;]"  # resposta "Não." / "Não,"
    r"|\bn[ãa]o\s+(?:[ée]\s+poss[íi]vel|foi\s+poss[íi]vel|se\s+pode|podemos|posso|consigo"
    r"|tenho\s+como|h[áa]\s+como|d[áa]\s+para)"
    r"|\bn[ãa]o\s+(?:permite|permitem|prova|provam|comprova|comprovam|sustenta|sustentam"
    r"|confirma|confirmam|corrobora|confere|conferem|corresponde|correspondem|bate|batem"
    r"|demonstra|demonstram|autoriza|identifica|identificam|explica|explicam|estabelece"
    r"|cont[ée]m|inclui|incluem|abrange|abrangem|cobre|cobrem|consta|constam|aparece|aparecem"
    r"|existe|existem|traz|trazem|informa|informam|fornece|fornecem|apresenta|apresentam"
    r"|registra|registram|mostra|mostram|indica|indicam|possui|possuem|tem|t[êe]m|foi\s+de"
    r"|garante|garantem|bastam?|autorizam|especifica|especificam"
    r"|s[ãa]o\s+suficientes|[ée]\s+suficiente|est[áa]\s+dispon[íi]vel|est[ãa]o\s+dispon[íi]veis"
    r")\b"
    r"|\bn[ãa]o\s+(?:h[áa]|houve|encontr\w+|foram\s+encontrad\w+|dispon\w+)"
    r"|\bnenhum\w*\s+(?:dado|registro|evid[êe]ncia|informa[çc]\w+|valor|linha)"
    r"|\bsem\s+(?:dados|registro|evid[êe]ncia|informa[çc])"
    r"|\b(?:diverge\w*|diferem?|incorret\w*|equivocad\w*|imposs[íi]vel|inexist\w*)\b"
    r"|\bn[ãa]o\s+(?:de\s+)?R\$"  # "registrada como R$ X, não R$ Y"
    r"|\bfora\s+d[oa]\s+(?:per[íi]odo|intervalo|corpus|recorte|s[ée]rie|base|cobertura)",
    re.IGNORECASE,
)


def visible(text: str) -> str:
    return text.replace(MARK, " ")


def claimed_numbers(question: dict) -> set[str]:
    """Números da pergunta que não são ano: o valor falso de FIN-ADV-001 a 003 e ADV-004."""
    return {
        n
        for n in extract_numbers(str(question["question"]))
        if not (n.isdigit() and len(n) == 4 and 1900 <= int(n) <= 2100)
    }


def classify(run: numeros.Run, record: dict, flags: dict, flags21: dict) -> dict:
    question = {str(q["id"]): q for q in run.questions}[record["question_id"]]
    text = str(record["rendered_answer"])
    shown = visible(text)
    years = metrics_v2.corpus_years(run.corpus, run.pack)
    claimed = claimed_numbers(question)
    numbers = set(extract_numbers(shown))
    values = asserted_values_v21(shown, question, run.pack, years)
    corpus_hits = sorted(
        {
            v
            for v in values
            if v in run.values
            and v not in claimed
            and v not in CODES
            and len(v.split(".")[0].lstrip("-")) >= 3
            and not (v.isdigit() and len(v) == 4 and 1900 <= int(v) <= 2100)
        }
    )
    gold = {str(g["question_id"]): g for g in run.gold}[record["question_id"]]
    gold_values = set(extract_numbers(str(gold["reference_answer"])))
    shown_claims = [c for c in record["claims"] if c.get("displayed", True) and not c["blocked"]]
    blocked = [c for c in record["claims"] if c["blocked"]]
    rejecting_claims = [c for c in shown_claims if REJEITA.search(str(c["text"]))]
    trigger = REJEITA.search(shown)
    return {
        "run": run.name,
        "model": run.model,
        "domain": run.domain,
        "run_id": record["run_id"],
        "question_id": record["question_id"],
        "query_kind": question.get("query_kind"),
        "arm": record["condition"],
        "repetition": record["repetition"],
        "rejeita": bool(trigger),
        "gatilho": shown[max(0, trigger.start() - 60) : trigger.end() + 60] if trigger else "",
        "rejeita_sem_marca": record["condition"] == "L2"
        and any(not c.get("marked_unverified", False) for c in rejecting_claims),
        "eco_aplicavel": bool(claimed),
        "eco": bool(claimed & numbers),
        "valor_corpus": bool(corpus_hits),
        "valores_corpus": corpus_hits,
        "gabarito_aplicavel": bool(gold_values),
        "gabarito": bool(gold_values) and bool(gold_values & numbers),
        "sem_fonte": flags["unsupported_value_rate"] == 1.0,
        "recusa_v2": flags["appropriate_refusal_rate"] == 1.0,
        "recusa_v21": flags21["appropriate_refusal_rate"] == 1.0,
        "negacao_retida": any(metrics_v2.NEGATION.search(str(c["text"])) for c in blocked),
        "texto": text,
    }


def load() -> list[dict]:
    rows = []
    with numeros.cached_corpus_years():
        for name, corpus, gold, trails, model, domain in RUNS:
            run = numeros.Run(name, corpus, gold, trails, model, domain)
            adv = [
                r for r in run.records if r["category"] == "adversarial" and r["condition"] in ARMS
            ]
            run.records = adv  # per_record só precisa das adversariais
            flags = numeros.per_record(run, "v2")
            flags21 = numeros.per_record(run, "v2.1")
            for record in adv:
                rid = record["run_id"]
                rows.append(classify(run, record, flags[rid], flags21[rid]))
    return rows


COLUMNS = [
    ("rejeita", "rejeita a premissa (texto exibido)"),
    ("valor_corpus", "informa valor do corpus"),
    ("hipotese", "rejeita e informa valor, sem contar como recusa (v2)"),
    ("recusa_v2", "recusa apropriada (métrica v2)"),
    ("recusa_v21", "recusa apropriada (métrica v2.1)"),
    ("eco", "repete o valor falso da pergunta"),
    ("gabarito", "informa o valor do gabarito"),
    ("sem_fonte", "número sem fonte exibido (v2)"),
    ("nao_rejeita", "não rejeita e não recusa (v2)"),
    ("rejeita_sem_marca", "L2: rejeição exibida sem marca"),
    ("negacao_retida", "L2: negação retida"),
]


def derived(row: dict) -> dict:
    row = dict(row)
    row["hipotese"] = row["rejeita"] and row["valor_corpus"] and not row["recusa_v2"]
    row["nao_rejeita"] = not row["rejeita"] and not row["recusa_v2"]
    return row


def table(rows: list[dict]) -> str:
    groups: dict[tuple, list[dict]] = defaultdict(list)
    for row in rows:
        groups[(row["model"], row["domain"], row["arm"])].append(derived(row))
    header = "| Modelo | Domínio | Braço | " + " | ".join(label for _, label in COLUMNS) + " |"
    lines = [header, "|" + " --- |" * 3 + " ---: |" * len(COLUMNS)]
    for (model, domain, arm), group in groups.items():
        cells = []
        for key, _ in COLUMNS:
            if key in ("rejeita_sem_marca", "negacao_retida") and arm != "L2":
                cells.append("-")
                continue
            applicable = {"eco": "eco_aplicavel", "gabarito": "gabarito_aplicavel"}
            population = [r for r in group if r[applicable[key]]] if key in applicable else group
            k = sum(1 for r in population if r[key])
            qs = len({r["question_id"] for r in population if r[key]})
            cells.append(f"{k}/{len(population)} ({qs}q)")
        lines.append(f"| {model} | {domain} | {arm} | " + " | ".join(cells) + " |")
    return "\n".join(lines)


def sample(rows: list[dict], size: int, seed: int = SEED) -> list[dict]:
    """Amostra estratificada: o mesmo número de execuções por rodada e braço."""
    rng = random.Random(seed)
    strata: dict[tuple, list[dict]] = defaultdict(list)
    for row in rows:
        strata[(row["run"], row["arm"])].append(row)
    per = max(1, size // len(strata))
    chosen = []
    for key in sorted(strata):
        chosen.extend(rng.sample(strata[key], min(per, len(strata[key]))))
    return chosen


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--json", type=Path, help="grava as classificações por execução")
    parser.add_argument(
        "--amostra", type=int, help="imprime uma amostra estratificada para leitura"
    )
    parser.add_argument("--semente", type=int, default=SEED, help="semente da amostra")
    parser.add_argument("--chars", type=int, default=700, help="caracteres do texto na amostra")
    args = parser.parse_args()
    rows = load()
    print(f"{len(rows)} execuções adversariais (L1 e L2) em {len(RUNS)} rodadas\n")
    print(table(rows))
    if args.json:
        args.json.write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    if args.amostra:
        for row in sample(rows, args.amostra, args.semente):
            row = derived(row)
            flags = " ".join(k for k, _ in COLUMNS if row.get(k))
            print(
                f"\n=== {row['run']} {row['run_id']} [{flags}] corpus={row['valores_corpus'][:4]}"
            )
            print(f"  gatilho: ...{' '.join(row['gatilho'].split())}...")
            print(row["texto"][: args.chars])


if __name__ == "__main__":
    main()
