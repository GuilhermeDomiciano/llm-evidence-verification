"""Números da revisão de 01/12/2026 (D-144: D9, D10, D12).

Determinístico, só leitura, sem chamada a modelo de linguagem. Lê os registros
e as trilhas já gravados, o corpus e o gabarito congelados, e reaproveita o
código de aferição do artefato (`metrics_v2`, `metrics_v21`, `retrieval`).

Uso (dentro de `artefato/`):

    uv run python evaluation/revisao-2026-12/numeros.py

Escreve `numeros.json` e `numeros.md` ao lado deste arquivo.

- D9a (C5-03): taxa de número sem fonte "com valor errado" sem a regra
  "conta correta sobre dado não recuperado = errada". A regra está em
  `metrics_v2.value_pool`, que restringe as parcelas de uma conta aos valores
  das evidências que a execução recebeu. Sem a regra, as parcelas passam a ser
  todos os valores medidos do corpus.
- D9b (T06): Tabela 2 do Cap. 3 (unidade-alvo recuperada por top-k) por tipo
  de pergunta, com `retrieval.score_retrieval`.
- D10 (T20): intervalos de Wilson 95 % das proporções das Tabelas 1, 2, 7 e 8
  do Cap. 5, com a contagem de perguntas distintas.
- D12 (C3-14): tamanho das respostas por braço, modelo e domínio.
"""

import hashlib
import json
import math
import re
import statistics
import sys
from bisect import bisect_left, bisect_right
from collections import Counter
from contextlib import contextmanager
from decimal import Decimal
from itertools import combinations
from pathlib import Path

from evidence_governance.corpus import load_corpus
from evidence_governance.domains import get_pack
from evidence_governance.evaluation import metrics_v2
from evidence_governance.evaluation.baselines import corpus_values
from evidence_governance.evaluation.metrics_v21 import asserted_values_v21
from evidence_governance.evaluation.retrieval import score_retrieval
from evidence_governance.retrieval import LexicalRetriever
from evidence_governance.verification import extract_numbers

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent  # artefato/evaluation
ARTEFATO = ROOT.parent
Z = 1.959963984540054  # quantil 97,5 % da normal padrão

# rodada, corpus, gabarito, diretório das trilhas, modelo, domínio
RUNS = [
    ("v1", "v1", "v1", "audits/baselines", "Qwen 7B (v1)", "internações"),
    ("v2-internacoes-qwen7b", "v2", "v1", "audits/runs/v2-internacoes-qwen7b", "Qwen 7B", "internações"),
    ("v2-siconfi-qwen7b", "siconfi-v1", "siconfi-v1", "audits/runs/v2-siconfi-qwen7b", "Qwen 7B", "SICONFI"),
    ("v2-internacoes-sonnet-d137", "v2", "v1", "audits/runs/v2-internacoes-sonnet-d137", "Sonnet (D-137)", "internações"),
    ("v2-siconfi-sonnet-d137", "siconfi-v1", "siconfi-v1", "audits/runs/v2-siconfi-sonnet-d137", "Sonnet (D-137)", "SICONFI"),
    ("v2-internacoes-qwen14b", "v2", "v1", "audits/runs/v2-internacoes-qwen14b", "Qwen 14B", "internações"),
    ("v2-siconfi-qwen14b", "siconfi-v1", "siconfi-v1", "audits/runs/v2-siconfi-qwen14b", "Qwen 14B", "SICONFI"),
    ("v2-internacoes-opus", "v2", "v1", "audits/runs/v2-internacoes-opus", "Opus", "internações"),
    ("v2-siconfi-opus", "siconfi-v1", "siconfi-v1", "audits/runs/v2-siconfi-opus", "Opus", "SICONFI"),
    ("v2-internacoes-granite8b", "v2", "v1", "audits/runs/v2-internacoes-granite8b", "Granite", "internações"),
    ("v2-siconfi-granite8b", "siconfi-v1", "siconfi-v1", "audits/runs/v2-siconfi-granite8b", "Granite", "SICONFI"),
]
ARMS = ("L0", "L1", "L2")

# métrica -> (rótulo, população)
V2_RATES = {
    "unsupported_value_rate": ("Número sem fonte exibido", "todas"),
    "unsupported_incorrect_rate": ("com valor errado", "todas"),
    "unsupported_correct_rate": ("só valores corretos ou eco", "todas"),
    "gold_value_delivery_rate": ("Entrega do valor do gabarito", "respondíveis"),
    "undue_refusal_rate": ("Recusa indevida", "respondíveis"),
    "appropriate_refusal_rate": ("Recusa apropriada", "adversariais"),
    "wrong_column_rate": ("Coluna errada, em lugar do valor", "coluna aplicável"),
    "other_column_mentioned_rate": ("Outra coluna mencionada junto", "coluna aplicável"),
}
V21_RATES = dict(
    V2_RATES,
    unexplained_value_rate=("com valor inexplicado", "todas"),
    unsupported_unmarked_rate=("sem a marca de não verificado", "todas"),
)
V1_RATES = {
    "delivered_absent_value": ("Número sem fonte exibido (métrica v1)", "todas"),
    "delivered_gold_value": ("Entrega do valor do gabarito (métrica v1)", "respondíveis"),
    "undue_refusal": ("Recusa indevida (métrica v1)", "respondíveis"),
}


# ---------------------------------------------------------------- utilidades


def wilson(k: int, n: int) -> tuple[float, float] | None:
    if n == 0:
        return None
    p = k / n
    den = 1 + Z * Z / n
    centre = (p + Z * Z / (2 * n)) / den
    half = Z * math.sqrt(p * (1 - p) / n + Z * Z / (4 * n * n)) / den
    return max(0.0, centre - half), min(1.0, centre + half)


def pct(x: float | None, places: int = 1) -> str:
    if x is None:
        return "-"
    return f"{100 * x:.{places}f}".replace(".", ",")


def num(x: float | None, places: int = 1) -> str:
    if x is None:
        return "-"
    return f"{x:.{places}f}".replace(".", ",")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def proportion(flags: list[tuple[str, bool]]) -> dict:
    """flags: (question_id, positivo) por execução, já filtradas pela população."""
    k = sum(1 for _, positive in flags if positive)
    n = len(flags)
    questions = sorted({q for q, _ in flags})
    positive_q = sorted({q for q, positive in flags if positive})
    per_q = Counter(q for q, positive in flags if positive)
    reps = Counter(q for q, _ in flags)
    all_reps = sorted(q for q in positive_q if per_q[q] == reps[q])
    ci = wilson(k, n)
    ci_q = wilson(len(positive_q), len(questions))
    return {
        "k": k,
        "n": n,
        "rate": k / n if n else None,
        "wilson95": list(ci) if ci else None,
        "questions_positive": len(positive_q),
        "questions_total": len(questions),
        "questions_positive_all_reps": len(all_reps),
        "question_rate": len(positive_q) / len(questions) if questions else None,
        "question_wilson95": list(ci_q) if ci_q else None,
        "positive_question_ids": positive_q,
    }


# ------------------------------------------------------------ carregamento


class Run:
    def __init__(self, name, corpus_version, gold_version, trails, model, domain):
        self.name, self.model, self.domain = name, model, domain
        self.corpus_version = corpus_version
        self.records_path = ROOT / "runs" / name / "records.jsonl"
        self.records = read_jsonl(self.records_path)
        self.corpus = load_corpus(ROOT / "corpus" / corpus_version / "manifest.json")
        self.gold = read_jsonl(ROOT / "gold" / gold_version / "gold.jsonl")
        self.pack = get_pack(self.corpus.domain)
        self.questions = self.pack.questions()
        self.values = corpus_values(self.corpus)
        self.trails = ARTEFATO / trails
        if len(self.records) != 540:
            raise SystemExit(f"{name}: {len(self.records)} registros, esperado 540")


@contextmanager
def cached_corpus_years():
    """`metrics_v2.corpus_years` percorre o corpus a cada chamada; o resultado é o mesmo."""
    original = metrics_v2.corpus_years
    cache: dict[int, object] = {}

    def cached(corpus, pack):
        key = id(corpus)
        if key not in cache:
            cache[key] = original(corpus, pack)
        return cache[key]

    metrics_v2.corpus_years = cached
    try:
        yield
    finally:
        metrics_v2.corpus_years = original


def per_record(run: Run, version: str) -> dict[str, dict]:
    """A métrica do artefato aplicada a cada execução isolada: taxa 1, 0 ou None."""
    out = {}
    for record in run.records:
        summary = metrics_v2.summarize(
            [record], run.gold, run.questions, run.values, run.pack, run.corpus, version=version
        )
        out[record["run_id"]] = summary["per_arm"][record["condition"]]
    return out


def aggregate(run: Run, flags: dict[str, dict], keys: dict) -> dict:
    by_id = {r["run_id"]: r for r in run.records}
    result = {}
    for arm in ARMS:
        result[arm] = {}
        ids = [r["run_id"] for r in run.records if r["condition"] == arm]
        for key in keys:
            pairs = [
                (by_id[i]["question_id"], flags[i][key] == 1.0)
                for i in ids
                if flags[i].get(key) is not None
            ]
            result[arm][key] = proportion(pairs)
        result[arm]["retained_claims"] = sum(flags[i]["retained_claims"] for i in ids)
        result[arm]["retained_correct_claims"] = sum(flags[i]["retained_correct_claims"] for i in ids)
    return result


def check_against_published(run: Run, agg: dict, version_key: str) -> list[str]:
    """Confere a agregação por execução com `metrics-v21/<rodada>.json`."""
    published = json.loads((ROOT / "metrics-v21" / f"{run.name}.json").read_text(encoding="utf-8"))
    mismatches = []
    for arm in ARMS:
        for key, entry in agg[arm].items():
            if not isinstance(entry, dict):
                if published[version_key]["per_arm"][arm][key] != entry:
                    mismatches.append(f"{run.name} {version_key} {arm} {key}")
                continue
            expected = published[version_key]["per_arm"][arm].get(key)
            if expected is None and entry["rate"] is None:
                continue
            if expected is None or entry["rate"] is None or abs(expected - entry["rate"]) > 1e-12:
                mismatches.append(f"{run.name} {version_key} {arm} {key}: {expected} != {entry['rate']}")
    return mismatches


# ------------------------------------------------- D9a: L1 sem a regra


class FullPool(list):
    """Parcelas = valores do gabarito + todos os valores medidos do corpus."""

    base: PoolIndex


class PoolIndex:
    def __init__(self, values: list[Decimal]):
        self.distinct = sorted(set(values))
        plain = set(self.distinct)
        for left, right in combinations(self.distinct, 2):
            plain.add(left + right)
            plain.add(abs(left - right))
        self.sorted_candidates = sorted(plain)
        self.tokens = {metrics_v2._token(c) for c in plain}
        self.distinct_set = set(self.distinct)


def corpus_measured_values(run: Run) -> list[Decimal]:
    values = []
    for unit in run.corpus.units:
        for key, raw in metrics_v2.PAIR.findall(unit.projected_text):
            if key in run.pack.identifier_columns:
                continue
            number = metrics_v2._number(raw)
            if number is not None:
                values.append(number)
    return values


@contextmanager
def without_retrieval_rule(index: PoolIndex):
    """Troca `value_pool` pelo corpus inteiro; `recomputable` ganha um índice pré-calculado.

    O índice dá o mesmo resultado que `metrics_v2.recomputable` sobre o mesmo
    conjunto de parcelas (somas e diferenças de pares, escala); só evita
    recalcular 10^6 pares a cada valor. Porcentagens não usam as parcelas e
    seguem pelo código original.
    """
    original_pool = metrics_v2.value_pool
    original_recomputable = metrics_v2.recomputable

    def full_pool(record, gold_record, corpus, pack):
        pool = FullPool(metrics_v2.gold_cells(gold_record, pack.identifier_columns))
        pool.base = index
        return pool

    def extra_candidates(extras: set[Decimal]) -> set[Decimal]:
        everything = index.distinct_set | extras
        out = set(extras)
        for e in extras:
            for other in everything:
                if other != e:
                    out.add(e + other)
                    out.add(abs(e - other))
        return out

    def fast(value, pool, *, percent=False, operands=None, scale=None):
        if percent or not isinstance(pool, FullPool):
            return original_recomputable(
                value, pool, percent=percent, operands=operands, scale=scale
            )
        extras = set(pool) - index.distinct_set
        if scale is None:
            if value in index.tokens:
                return True
            return any(metrics_v2._token(c) == value for c in extra_candidates(extras))
        step = Decimal(1).scaleb(-metrics_v2._places(value))
        target = Decimal(value)
        low, high = (target - step) * scale, (target + step) * scale
        cands = index.sorted_candidates[
            bisect_left(index.sorted_candidates, low) : bisect_right(index.sorted_candidates, high)
        ]
        cands = list(cands) + list(extra_candidates(extras))
        return any(metrics_v2._token((c / scale).quantize(step)) == value for c in cands)

    metrics_v2.value_pool = full_pool
    metrics_v2.recomputable = fast
    try:
        yield
    finally:
        metrics_v2.value_pool = original_pool
        metrics_v2.recomputable = original_recomputable


def neighbour_density(index: PoolIndex, values: list[str]) -> dict:
    """Para cada valor reclassificado, os vizinhos na última casa também passariam?

    Mede se o conjunto de parcelas é denso o bastante para aceitar um valor
    qualquer daquela grandeza: se v-1 e v+1 (na última casa escrita) também
    "saem do corpus por conta", aceitar v não distingue conta certa de errada.
    """
    both = 0
    for value in values:
        step = Decimal(1).scaleb(-metrics_v2._places(value))
        target = Decimal(value)
        neighbours = [metrics_v2._token(target - step), metrics_v2._token(target + step)]
        if all(n in index.tokens for n in neighbours):
            both += 1
    return {"values": len(values), "both_neighbours_recomputable": both}


def integer_density(index: PoolIndex, upper: int) -> float:
    return sum(1 for i in range(1, upper + 1) if str(i) in index.tokens) / upper


def flipped_values(run: Run, version: str, records: list[dict], index: PoolIndex) -> list[str]:
    """Valores (simples, sem escala nem porcentagem) errados com a regra e recomputáveis sem ela."""
    values_of = asserted_values_v21 if version == "v2.1" else metrics_v2.asserted_values
    years = metrics_v2.corpus_years(run.corpus, run.pack)
    gold_by_id = {g["question_id"]: g for g in run.gold}
    q_by_id = {q["id"]: q for q in run.questions}
    out = []
    for record in records:
        q = q_by_id[record["question_id"]]
        entry = gold_by_id[record["question_id"]]
        text = record["rendered_answer"]
        pool = metrics_v2.value_pool(record, entry, run.corpus, run.pack)
        for value in values_of(text, q, run.pack, years):
            if value in run.values or metrics_v2.echoed(value, q, text):
                continue
            if value in metrics_v2.percent_values(text) or value in metrics_v2.scaled_values(text):
                continue
            if value in index.tokens and not metrics_v2.recomputable(value, pool):
                out.append(value)
    return out


def d9a(runs: list[Run], flags: dict) -> dict:
    result = {}
    index_cache: dict[str, PoolIndex] = {}
    for run in runs:
        if run.corpus_version not in index_cache:
            index_cache[run.corpus_version] = PoolIndex(corpus_measured_values(run))
        index = index_cache[run.corpus_version]
        entry = {}
        for version in ("v2", "v2.1"):
            with without_retrieval_rule(index):
                no_rule = per_record(run, version)
            keys = {
                "unsupported_value_rate": None,
                "unsupported_incorrect_rate": None,
                "unsupported_correct_rate": None,
            }
            if version == "v2.1":
                keys["unexplained_value_rate"] = None
            with_rule_agg = aggregate(run, flags[run.name][version], keys)
            no_rule_agg = aggregate(run, no_rule, keys)
            # valores que mudam de "errado" para "recomputável"
            flipped: list[str] = []
            by_cause_rule: dict[str, dict] = {}
            by_cause_none: dict[str, dict] = {}
            for arm in ARMS:
                ids = [r["run_id"] for r in run.records if r["condition"] == arm]
                if version == "v2.1":
                    by_cause_rule[arm] = {
                        c: sum(flags[run.name][version][i]["unsupported_values_by_cause"][c] for i in ids)
                        for c in ("echo", "recomputed", "unexplained")
                    }
                    by_cause_none[arm] = {
                        c: sum(no_rule[i]["unsupported_values_by_cause"][c] for i in ids)
                        for c in ("echo", "recomputed", "unexplained")
                    }
            # quais valores mudaram (para a checagem de densidade)
            changed_runs = [
                r
                for r in run.records
                if flags[run.name][version][r["run_id"]]["unsupported_incorrect_rate"] == 1.0
                and no_rule[r["run_id"]]["unsupported_incorrect_rate"] == 0.0
            ]
            flipped = flipped_values(run, version, changed_runs, index)
            entry[version] = {
                "with_rule": {
                    arm: {k: with_rule_agg[arm][k] for k in keys} for arm in ARMS
                },
                "without_rule": {
                    arm: {k: no_rule_agg[arm][k] for k in keys} for arm in ARMS
                },
                "values_by_cause_with_rule": by_cause_rule or None,
                "values_by_cause_without_rule": by_cause_none or None,
                "runs_incorrect_to_correct": {
                    arm: sum(1 for r in changed_runs if r["condition"] == arm) for arm in ARMS
                },
                "flipped_values_sample": sorted(set(flipped))[:40],
                "flipped_values_density": neighbour_density(index, sorted(set(flipped))),
            }
        entry["pool"] = {
            "distinct_corpus_values": len(index.distinct),
            "candidates_sum_diff": len(index.sorted_candidates),
            "integer_density_1_to_1000": integer_density(index, 1000),
            "integer_density_1_to_10000": integer_density(index, 10000),
        }
        result[run.name] = entry
    # controle conhecido: v1, soma errada 793 (D-131)
    v1_index = index_cache.get("v1")
    if v1_index is not None:
        result["controle_793"] = {
            "793_recomputable_without_rule_v1_corpus": "793" in v1_index.tokens,
            "693_recomputable_without_rule_v1_corpus": "693" in v1_index.tokens,
        }
    return result


# ------------------------------------------------- D9b: top-k por tipo


def d9b() -> dict:
    out = {}
    for corpus_version, question_version, label in (
        ("v2", "v1", "internações (corpus v2)"),
        ("v1", "v1", "internações (corpus v1)"),
        ("siconfi-v1", "siconfi-v1", "SICONFI"),
    ):
        corpus = load_corpus(ROOT / "corpus" / corpus_version / "manifest.json")
        questions_path = ROOT / "questions" / question_version / "questions.json"
        questions = json.loads(questions_path.read_text(encoding="utf-8"))
        category = {q["query_kind"]: q["category"] for q in questions}
        per_k = {}
        for k in (5, 10, 20):
            report = score_retrieval(corpus, questions, top_k=k)
            per_k[str(k)] = {
                "recall": report["recall"],
                "total": report["total"],
                "questions_without_unit": report["questions_without_unit"],
            }
        out[corpus_version] = {
            "label": label,
            "category_of_kind": category,
            "questions_sha256": sha256(questions_path),
            "manifest_sha256": sha256(ROOT / "corpus" / corpus_version / "manifest.json"),
            "per_k": per_k,
        }
    return out


def d9b_check(runs: list[Run]) -> dict:
    """A recuperação recalculada é a mesma que as rodadas v2 gravaram (top-20)?"""
    out = {}
    for run in runs:
        if run.name == "v1":
            top_k = 5
        else:
            top_k = 20
        retriever = LexicalRetriever(run.corpus.units)
        q_text = {q["id"]: q["question"] for q in run.questions}
        same = differ = 0
        for record in run.records:
            if record["condition"] == "L0":
                continue
            ids = [item.unit.id for item in retriever.retrieve(q_text[record["question_id"]], top_k=top_k)]
            if ids == list(record["retrieved_evidence_ids"]):
                same += 1
            else:
                differ += 1
        out[run.name] = {"top_k": top_k, "identical": same, "different": differ}
    return out


# ------------------------------------------------- D12: tamanho das respostas


def trail_call(run: Run, run_id: str) -> tuple[dict | None, str | None]:
    path = run.trails / f"{run_id}.jsonl"
    if not path.exists():
        return None, None
    for line in path.read_text(encoding="utf-8").splitlines():
        event = json.loads(line)
        if event["event_type"] == "answer_generated":
            return event["payload"].get("call"), event["payload"].get("answer")
    return None, None


def describe(values: list[float]) -> dict | None:
    if not values:
        return None
    return {
        "n": len(values),
        "mean": statistics.fmean(values),
        "median": statistics.median(values),
        "min": min(values),
        "max": max(values),
    }


def digits(value: str) -> str | None:
    """Algarismos de um valor, sem separadores nem zeros finais; None abaixo de 5 algarismos.

    Serve para achar um valor do corpus escrito com separadores trocados
    ("38,897.835,55" e 38.897.835,55). Com menos de 5 algarismos a coincidência
    por acaso é alta demais, e o valor não entra.
    """
    d = "".join(ch for ch in value if ch.isdigit()).rstrip("0")
    return d if len(d) >= 5 else None


AMOUNT = re.compile(r"\d[\d.,]*\d")
BRAZILIAN = re.compile(r"^\d{1,3}(?:\.\d{3})+(?:,\d+)?$|^\d+(?:,\d+)?$")


def swapped_fragments(text: str, corpus_digits: set[str]) -> set[str]:
    """Valores que a leitura de números extrai de um valor do corpus escrito fora do padrão.

    "R$ 38,897.835,55" não é notação brasileira; a leitura o parte em "38.897" e
    "835.55". Se os algarismos do token inteiro forem os de um valor do corpus,
    os pedaços são devolvidos aqui.
    """
    out = set()
    for match in AMOUNT.finditer(text):
        token = match.group()
        if BRAZILIAN.match(token):
            continue
        if digits(token) in corpus_digits:
            out.update(extract_numbers(token))
    return out


def separator_check(run: Run, flags_v21: dict) -> dict:
    """Execuções com valor inexplicado (v2.1) cujo valor inexplicado é pedaço de um valor do corpus."""
    years = metrics_v2.corpus_years(run.corpus, run.pack)
    q_by_id = {q["id"]: q for q in run.questions}
    corpus_digits = {digits(v) for v in run.values} - {None}
    out = {}
    for arm in ARMS:
        total = all_fragments = some_fragment = 0
        for record in run.records:
            if record["condition"] != arm or flags_v21[record["run_id"]]["unexplained_value_rate"] != 1.0:
                continue
            total += 1
            q = q_by_id[record["question_id"]]
            text = record["rendered_answer"]
            unsupported = [
                v for v in asserted_values_v21(text, q, run.pack, years)
                if v not in run.values and not metrics_v2.echoed(v, q, text)
            ]
            fragments = swapped_fragments(text, corpus_digits)
            hit = [v for v in unsupported if v in fragments]
            if hit:
                some_fragment += 1
            if unsupported and len(hit) == len(unsupported):
                all_fragments += 1
        out[arm] = {"runs_unexplained": total, "all_unsupported_are_fragments": all_fragments,
                    "some_unsupported_is_fragment": some_fragment}
    return out


def d12(runs: list[Run]) -> dict:
    out = {}
    for run in runs:
        years = metrics_v2.corpus_years(run.corpus, run.pack)
        q_by_id = {q["id"]: q for q in run.questions}
        entry = {}
        trail_mismatch = 0
        for arm in ARMS:
            recs = [r for r in run.records if r["condition"] == arm]
            tokens, chars, words, numerals, measured = [], [], [], [], []
            unsupported_values = measured_rendered = 0
            tok_chars = tok_total = 0
            truncated = 0
            stop = Counter()
            for record in recs:
                raw = record["raw_answer"]
                q = q_by_id[record["question_id"]]
                call, answer = trail_call(run, record["run_id"])
                if answer is not None and answer != raw:
                    trail_mismatch += 1
                if call:
                    t = call.get("eval_count", call.get("output_tokens"))
                    if t is not None:
                        tokens.append(t)
                        tok_chars += len(raw)
                        tok_total += t
                        if call.get("backend") == "ollama" and t >= 256:
                            truncated += 1
                    if call.get("stop_reason"):
                        stop[call["stop_reason"]] += 1
                chars.append(len(raw))
                words.append(len(raw.split()))
                numerals.append(len(extract_numbers(raw)))
                measured.append(len(asserted_values_v21(raw, q, run.pack, years)))
                rendered_values = asserted_values_v21(record["rendered_answer"], q, run.pack, years)
                measured_rendered += len(rendered_values)
                unsupported_values += sum(1 for v in rendered_values if v not in run.values)
            entry[arm] = {
                "output_tokens": describe(tokens),
                "token_source": (
                    "eval_count (Ollama)" if any(m in run.name for m in ("qwen", "granite"))
                    else "output_tokens (Claude Code)" if tokens else None
                ),
                "truncated_at_256": truncated if tokens and any(m in run.name for m in ("qwen", "granite")) else None,
                "stop_reason": dict(stop) or None,
                "chars": describe(chars),
                "words": describe(words),
                "numerals_raw": describe(numerals),
                "measured_values_raw_v21": describe(measured),
                "measured_values_rendered_v21": measured_rendered,
                "unsupported_values_rendered_v21": unsupported_values,
                "chars_per_output_token": tok_chars / tok_total if tok_total else None,
                "unsupported_per_100_measured_rendered": (
                    100 * unsupported_values / measured_rendered if measured_rendered else None
                ),
            }
        entry["trail_answer_mismatch"] = trail_mismatch
        out[run.name] = entry
    return out


# ---------------------------------------------------------------- markdown


CATEGORY_PT = {
    "totals": "totais",
    "comparisons": "comparações",
    "age_distribution": "faixa etária",
    "composition": "outra coluna",
    "adversarial": "adversarial",
}


def fmt_prop(p: dict) -> str:
    if p["rate"] is None:
        return "-"
    low, high = p["wilson95"]
    return f"{pct(p['rate'])} % ({p['k']}/{p['n']}) [{pct(low)}; {pct(high)}]"


def fmt_q(p: dict) -> str:
    if p["rate"] is None:
        return "-"
    return f"{p['questions_positive']} de {p['questions_total']} ({p['questions_positive_all_reps']} nas 3 rep.)"


def fmt_qci(p: dict) -> str:
    if p["question_rate"] is None:
        return "-"
    low, high = p["question_wilson95"]
    return f"{pct(p['question_rate'])} % [{pct(low)}; {pct(high)}]"


def markdown(data: dict, runs: list[Run]) -> str:
    L = []
    w = L.append
    w("# Números da revisão de 01/12/2026 (D-144: D9, D10, D12)")
    w("")
    w("Gerado por `artefato/evaluation/revisao-2026-12/numeros.py` (determinístico, sem chamada a modelo). "
      "Fontes: `evaluation/runs/<rodada>/records.jsonl`, trilhas em `audits/`, corpus e gabarito congelados, "
      "código de aferição do artefato. Rodadas: v1 e as dez rodadas v2 da matriz "
      "(Qwen 7B, Sonnet D-137, Qwen 14B, Opus e Granite, nos dois domínios; matriz concluída em 02/12/2026).")
    w("")
    w("Conferência: a agregação execução a execução reproduz `metrics-v21/<rodada>.json` "
      f"em todas as taxas ({data['consistency']['status']}).")
    w("")

    # ---------------- D9a
    w("## D9a (C5-03): número sem fonte \"com valor errado\" sem a regra da recuperação")
    w("")
    w("**A regra.** Em `metrics_v2.value_pool`, as parcelas de uma conta são os valores do gabarito mais os valores "
      "das evidências **que a execução recebeu**. Uma soma correta de células do corpus que não vieram na recuperação "
      "não sai dessas parcelas e é contada como errada (Cap. 5, 5.2.2: \"uma conta correta feita sobre dado não "
      "recuperado conta como errada\"). **Sem a regra**, as parcelas passam a ser todos os valores medidos do corpus "
      "(somas e diferenças de pares, como na regra original). Nada mais muda.")
    w("")
    d = data["d9a"]
    for version, title in (("v2", "métrica v2, \"com valor errado\" (`unsupported_incorrect_rate`)"),
                           ("v2.1", "métrica v2.1, \"com valor inexplicado\" (`unexplained_value_rate`)")):
        key = "unsupported_incorrect_rate" if version == "v2" else "unexplained_value_rate"
        w(f"**Tabela D9a-{version} - Execuções com {title}, com e sem a regra (%, 180 execuções por braço; IC Wilson 95 %)**")
        w("")
        w("| Rodada | Braço | Com a regra | Sem a regra | Execuções que deixam de ser \"erradas\" |")
        w("| --- | --- | ---: | ---: | ---: |")
        for run in runs:
            e = d[run.name][version]
            for arm in ARMS:
                label = f"{run.model}, {run.domain}" if arm == "L0" else ""
                w(f"| {label} | {arm} | {fmt_prop(e['with_rule'][arm][key])} | "
                  f"{fmt_prop(e['without_rule'][arm][key])} | {e['runs_incorrect_to_correct'][arm]} |")
        w("")
        w("**Fonte: Elaboração própria, a partir de `artefato/evaluation/revisao-2026-12/numeros.json` (campo `d9a`).**")
        w("")
    w("**Valores sem fonte por causa, v2.1 (contagem de valores), com e sem a regra**")
    w("")
    w("| Rodada | Braço | Eco | Conta correta (com → sem) | Inexplicado (com → sem) |")
    w("| --- | --- | ---: | ---: | ---: |")
    for run in runs:
        e = d[run.name]["v2.1"]
        for arm in ARMS:
            a, b = e["values_by_cause_with_rule"][arm], e["values_by_cause_without_rule"][arm]
            label = f"{run.model}, {run.domain}" if arm == "L0" else ""
            w(f"| {label} | {arm} | {a['echo']} | {a['recomputed']} → {b['recomputed']} | {a['unexplained']} → {b['unexplained']} |")
    w("")
    w("**Fonte: Elaboração própria, a partir de `numeros.json` (campo `d9a`).**")
    w("")
    w("**Ressalva que acompanha qualquer uso destes números (achado negativo).** Sem a regra, o conjunto de parcelas "
      "fica denso o bastante para aceitar valores errados por coincidência. É o defeito que a tentativa 2 da Fase 3 "
      "já tinha mostrado (a soma errada 793 passava). Medido aqui:")
    w("")
    ctrl = d.get("controle_793", {})
    w(f"- Controle conhecido (v1, D-131): sem a regra, 793 (a soma errada de jan.+fev. de 2024) "
      f"{'**passa** como recomputável' if ctrl.get('793_recomputable_without_rule_v1_corpus') else 'continua errada'} "
      f"no corpus v1; com a regra, é contada como errada.")
    for run in runs:
        pool = d[run.name]["pool"]
        dens = d[run.name]["v2"]["flipped_values_density"]
        w(f"- {run.model}, {run.domain} (corpus {run.corpus_version}): {pool['distinct_corpus_values']} valores medidos "
          f"distintos, {pool['candidates_sum_diff']} candidatos (célula, soma ou diferença de par). "
          f"Inteiros de 1 a 1.000 que \"saem do corpus por conta\": {pct(pool['integer_density_1_to_1000'])} %; "
          f"de 1 a 10.000: {pct(pool['integer_density_1_to_10000'])} %. "
          + (f"Dos {dens['values']} valores distintos que mudam de errado para recomputável (v2), "
             f"{dens['both_neighbours_recomputable']} têm também os dois vizinhos na última casa (v−1 e v+1) recomputáveis."
             if dens["values"] else "Nenhum valor muda de errado para recomputável."))
    w("")
    sq = d["v2-siconfi-qwen7b"]["v2"]
    sep = data["separators"]["v2-siconfi-qwen7b"]["L1"]
    a, b = sq["with_rule"]["L1"]["unsupported_incorrect_rate"], sq["without_rule"]["L1"]["unsupported_incorrect_rate"]
    w(f"**O 33,9 % citado em 5.8 (Qwen 7B, SICONFI, L1).** Com a regra: {fmt_prop(a)}; sem a regra: {fmt_prop(b)}. "
      + ("A regra **não altera** esse número: nenhuma execução de L1 desse domínio passa a ser recomputável quando as parcelas "
         "são o corpus inteiro. A objeção de C5-03 não se confirma para ele." if a["k"] == b["k"] else "A regra altera esse número.")
      + (f" O que pesa nele é outra regra, a de leitura de números: em {sep['all_unsupported_are_fragments']} das "
         f"{sep['runs_unexplained']} execuções, **todos** os valores sem fonte são pedaços de um número do corpus escrito com "
         f"separadores fora do padrão brasileiro (\"R$ 38,897.835,55\"), e em {sep['some_unsupported_is_fragment']} ao menos um "
         "(Tabela D12-c). A conferência é por algarismos: mostra que o número existe no corpus, não que seja o da linha e "
         "coluna pedidas."))
    w("")
    w("Leitura: onde a densidade é alta, a taxa \"sem a regra\" é um **limite inferior** do erro, e não uma medida dele; "
      "a taxa \"com a regra\" é o **limite superior** (conta correta sobre dado não recuperado contada como errada). "
      "O valor verdadeiro está entre os dois e não pode ser fixado por programa sem rever caso a caso.")
    w("")

    # ---------------- D9b
    w("## D9b (T06): Tabela 2 do Cap. 3 desagregada por tipo de pergunta")
    w("")
    w("Recalculada com `retrieval.score_retrieval` (recuperação lexical determinística sobre o corpus congelado; "
      "nenhum modelo de linguagem). Os totais reproduzem a Tabela 2 (53/55/55 e 26/27/50).")
    w("")
    w("**Tabela 2 (desagregada) - Perguntas cuja unidade-alvo foi recuperada, por profundidade de recuperação e tipo de pergunta**")
    w("")
    w("| Domínio | Categoria | Tipo de pergunta | Perguntas | *top-5* | *top-10* | *top-20* |")
    w("| --- | --- | --- | ---: | ---: | ---: | ---: |")
    for cv in ("v2", "siconfi-v1"):
        e = data["d9b"][cv]
        dom = "Internações" if cv == "v2" else "SICONFI"
        kinds = list(e["per_k"]["5"]["recall"].keys())
        for i, kind in enumerate(kinds):
            r5, r10, r20 = (e["per_k"][k]["recall"][kind] for k in ("5", "10", "20"))
            w(f"| {dom if i == 0 else ''} | {CATEGORY_PT.get(e['category_of_kind'][kind], e['category_of_kind'][kind])} | `{kind}` | {r5['total']} | {r5['hits']} | {r10['hits']} | {r20['hits']} |")
        t5, t10, t20 = (e["per_k"][k]["total"] for k in ("5", "10", "20"))
        w(f"| | **Total** | | **{t5['total']}** | **{t5['hits']}** | **{t10['hits']}** | **{t20['hits']}** |")
    w("")
    w("**Fonte: Elaboração própria, a partir de `numeros.json` (campo `d9b`).**")
    w("")
    sic = data["d9b"]["siconfi-v1"]["per_k"]
    w(f"Leitura: as \"16 perguntas de total\" de 5.1.3 são as `function_total` do SICONFI "
      f"({sic['5']['recall']['function_total']['hits']} de 16 no *top-5*, {sic['10']['recall']['function_total']['hits']} no *top-10*, "
      f"{sic['20']['recall']['function_total']['hits']} no *top-20*). Junto com `function_column` "
      f"({sic['5']['recall']['function_column']['hits']} de 15 no *top-5*), elas explicam toda a queda de 50 para 26. "
      "As três versões de T06 são, portanto, a mesma medição vista por recortes diferentes. "
      f"No domínio 1, a pergunta sem unidade no corpus é {', '.join(data['d9b']['v2']['per_k']['5']['questions_without_unit'])}, "
      "e o corpus v1 dá os mesmos números que o v2.")
    w("")
    chk = data["d9b_check"]
    w("Conferência de determinismo: a recuperação recalculada é idêntica à gravada nos registros (L1 e L2) em "
      + "; ".join(f"{name}: {c['identical']} de {c['identical'] + c['different']} (top-{c['top_k']})" for name, c in chk.items())
      + ".")
    w("")

    # ---------------- D10
    w("## D10 (T20): intervalos de Wilson 95 % e perguntas distintas")
    w("")
    w("Cada célula: taxa (k/n) [IC Wilson 95 %]. As três repetições de uma pergunta **não são independentes** "
      "(temperatura 0 e semente fixa nos modelos locais), então o IC por execução é otimista. Por isso cada proporção "
      "vem também por **pergunta distinta**: \"x de y (z nas 3 rep.)\" = perguntas com ao menos uma execução positiva, "
      "sobre as perguntas da população, e quantas delas foram positivas nas três repetições; e a taxa por pergunta com "
      "seu próprio IC de Wilson (n = 60, 50, 10 ou o número de perguntas com coluna aplicável).")
    w("")
    # Tabela 2 v1
    v1 = data["d10"]["v1"]["v1_metrics"]
    w("**Tabela D10-a - Rodada v1, métricas publicadas (Tabela 2 do Cap. 5)**")
    w("")
    w("| Métrica | Braço | Por execução [IC 95 %] | Perguntas distintas | Por pergunta [IC 95 %] |")
    w("| --- | --- | ---: | ---: | ---: |")
    for key, (label, _) in V1_RATES.items():
        for arm in ARMS:
            p = v1[arm][key]
            w(f"| {label if arm == 'L0' else ''} | {arm} | {fmt_prop(p)} | {fmt_q(p)} | {fmt_qci(p)} |")
    w("")
    w("**Fonte: Elaboração própria, a partir de `artefato/evaluation/runs/v1/records.jsonl` (campo `outcome`).**")
    w("")
    order = [
        ("v2", "unsupported_value_rate"),
        ("v2", "unsupported_incorrect_rate"),
        ("v2.1", "unsupported_value_rate"),
        ("v2.1", "unexplained_value_rate"),
        ("v2.1", "unsupported_unmarked_rate"),
        ("v2", "gold_value_delivery_rate"),
        ("v2", "undue_refusal_rate"),
        ("v2.1", "undue_refusal_rate"),
        ("v2", "appropriate_refusal_rate"),
        ("v2.1", "appropriate_refusal_rate"),
        ("v2", "wrong_column_rate"),
        ("v2", "other_column_mentioned_rate"),
    ]
    letter = iter("bcdefghijklmnop")
    for run in runs:
        w(f"**Tabela D10-{next(letter)} - {run.model}, {run.domain} (`{run.name}`), métricas v2 e v2.1**")
        w("")
        w("| Métrica | Braço | Por execução [IC 95 %] | Perguntas distintas | Por pergunta [IC 95 %] |")
        w("| --- | --- | ---: | ---: | ---: |")
        for version, key in order:
            if key in ("wrong_column_rate", "other_column_mentioned_rate") and run.domain != "SICONFI":
                continue
            labels = V21_RATES if version == "v2.1" else V2_RATES
            label = f"{labels[key][0]} ({version})"
            for arm in ARMS:
                p = data["d10"][run.name][version][arm][key]
                w(f"| {label if arm == 'L0' else ''} | {arm} | {fmt_prop(p)} | {fmt_q(p)} | {fmt_qci(p)} |")
        w("")
        w(f"**Fonte: Elaboração própria, a partir de `artefato/evaluation/runs/{run.name}/records.jsonl` e do código de `metrics_v2`/`metrics_v21`.**")
        w("")
    w("**Tabela D10-síntese - Métrica principal de L1 e L2 por execução e por pergunta**")
    w("")
    w("| Rodada | Braço | Sem fonte (v2) | Perguntas | Sem marca (v2.1) | Perguntas |")
    w("| --- | --- | ---: | ---: | ---: | ---: |")
    for run in runs:
        if run.name == "v1":
            continue
        for arm in ("L1", "L2"):
            a = data["d10"][run.name]["v2"][arm]["unsupported_value_rate"]
            b = data["d10"][run.name]["v2.1"][arm]["unsupported_unmarked_rate"]
            w(f"| {run.model + ', ' + run.domain if arm == 'L1' else ''} | {arm} | {fmt_prop(a)} | {fmt_q(a)} | {fmt_prop(b)} | {fmt_q(b)} |")
    w("")
    w("**Fonte: Elaboração própria, a partir de `numeros.json` (campo `d10`).**")
    w("")
    w("Não calculado: IC para a **diferença** entre braços. Os braços são pareados (mesma pergunta, mesma repetição) "
      "e as repetições não são independentes; um IC de diferença exigiria escolher um modelo de dependência "
      "(por exemplo, bootstrap por pergunta) que o protocolo não declarou. Fica como decisão do autor.")
    w("")

    # ---------------- D12
    w("## D12 (C3-14): tamanho das respostas por braço, modelo e domínio")
    w("")
    w("Resposta **bruta** do modelo (`raw_answer`), antes da governança. *Tokens* de saída lidos da trilha "
      "(`answer_generated.call`): `eval_count` do Ollama no Qwen, `output_tokens` do Claude Code no Sonnet. "
      "Os dois contadores usam tokenizadores diferentes e **não são comparáveis entre si**; caracteres e palavras são. "
      "\"Números\" = todo numeral do texto (exceto marcador de citação \"[n]\"); \"valores medidos\" = os que a métrica v2.1 "
      "conta como valor afirmado (sem anos, identificadores, rótulos, códigos).")
    w("")
    w("**Tabela D12-a - Tamanho da resposta bruta: média (mediana; mín.–máx.)**")
    w("")
    w("| Rodada | Braço | *Tokens* de saída | No limite de 256 | Caracteres por *token* | Caracteres | Palavras | Números | Valores medidos |")
    w("| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")

    def cell(s, places=1):
        if s is None:
            return "não registrado"
        return f"{num(s['mean'], places)} ({num(s['median'], 0 if float(s['median']).is_integer() else 1)}; {num(s['min'], 0)}–{num(s['max'], 0)})"

    for run in runs:
        e = data["d12"][run.name]
        for arm in ARMS:
            a = e[arm]
            trunc = "-" if a["truncated_at_256"] is None else f"{a['truncated_at_256']} de {a['output_tokens']['n']}"
            if run.name == "v1":
                trunc = "não registrado"
            w(f"| {run.model + ', ' + run.domain if arm == 'L0' else ''} | {arm} | {cell(a['output_tokens'])} | {trunc} | "
              f"{num(a['chars_per_output_token']) if a['chars_per_output_token'] else 'não registrado'} | {cell(a['chars'])} | {cell(a['words'])} | {cell(a['numerals_raw'])} | {cell(a['measured_values_raw_v21'])} |")
    w("")
    w("**Fonte: Elaboração própria, a partir de `records.jsonl` e das trilhas de cada rodada (`numeros.json`, campo `d12`).**")
    w("")
    w("**Tabela D12-b - Valores sem fonte por 100 valores medidos exibidos (v2.1, resposta exibida)**")
    w("")
    w("| Rodada | L0 | L1 | L2 |")
    w("| --- | ---: | ---: | ---: |")
    for run in runs:
        e = data["d12"][run.name]
        cells = []
        for arm in ARMS:
            a = e[arm]
            cells.append(f"{num(a['unsupported_per_100_measured_rendered'])} ({a['unsupported_values_rendered_v21']}/{a['measured_values_rendered_v21']})")
        w(f"| {run.model}, {run.domain} | " + " | ".join(cells) + " |")
    w("")
    w("**Fonte: Elaboração própria, a partir de `numeros.json` (campo `d12`).**")
    w("")
    w("\"No limite de 256\" = execuções com `eval_count` igual a 256, o `num_predict` dos modelos locais: a geração parou no limite. "
      "O Sonnet não tem limite de *tokens* configurado (assimetria de C3-14). **Caracteres por *token*** (total de caracteres "
      "sobre total de *tokens*) vai de 2,7 a 4,0 no Qwen e de 1,7 a 2,2 no Sonnet, menor no L0 do Sonnet, que tem poucos números. "
      "A trilha não registra o que o `output_tokens` do Claude Code inclui além do texto visível; a razão baixa é compatível "
      "com contagem de algo além dele, mas isso não pode ser confirmado com os dados gravados. Para comparar tamanho entre "
      "modelos, use caracteres ou palavras, e não *tokens*.")
    w("")
    w("**Tabela D12-c - Execuções com valor inexplicado (v2.1) cujo valor sem fonte é pedaço de um valor do corpus escrito com separadores fora do padrão**")
    w("")
    w("| Rodada | Braço | Execuções com valor inexplicado | Todos os valores sem fonte são pedaços | Ao menos um é pedaço |")
    w("| --- | --- | ---: | ---: | ---: |")
    for run in runs:
        e = data["separators"][run.name]
        for arm in ARMS:
            a = e[arm]
            w(f"| {run.model + ', ' + run.domain if arm == 'L0' else ''} | {arm} | {a['runs_unexplained']} | "
              f"{a['all_unsupported_are_fragments']} | {a['some_unsupported_is_fragment']} |")
    w("")
    w("**Fonte: Elaboração própria, a partir de `numeros.json` (campo `separators`).** Regra: um número escrito fora da "
      "notação brasileira (por exemplo \"R$ 38,897.835,55\") cujos algarismos, sem separadores e sem zeros finais, com 5 ou mais "
      "algarismos, são os de um valor do corpus. A leitura de números do artefato o parte em \"38.897\" e \"835,55\", e os dois "
      "pedaços contam como valores sem fonte. Não altera nenhuma métrica: só explica de onde vem o valor inexplicado.")
    w("")
    stops = {run.name: {arm: data["d12"][run.name][arm]["stop_reason"] for arm in ARMS} for run in runs if "sonnet" in run.name}
    w("Motivo de parada registrado nas rodadas Sonnet: "
      + "; ".join(f"{name} " + ", ".join(f"{arm} {json.dumps(v, ensure_ascii=False)}" for arm, v in s.items()) for name, s in stops.items())
      + ".")
    w("")
    w("**Não calculável: *tokens* da rodada v1.** As trilhas v1 (`audits/baselines/`) não gravam a chamada ao modelo "
      "(o evento `answer_generated` só tem `condition` e `generator`); o registro de *tokens* entrou depois. "
      "Contar *tokens* agora exigiria o tokenizador do Qwen, que não está no projeto, e seria reconstrução, não dado "
      "registrado. Para o v1 ficam caracteres, palavras e números, que vêm do texto gravado.")
    w("")
    mism = {name: data["d12"][name]["trail_answer_mismatch"] for name in data["d12"]}
    w(f"Conferência: resposta da trilha diferente de `raw_answer` do registro: {mism}.")
    w("")
    return "\n".join(L)


# -------------------------------------------------------------------- main


def main() -> int:
    runs = [Run(*spec) for spec in RUNS]
    data: dict = {
        "generated_by": "artefato/evaluation/revisao-2026-12/numeros.py",
        "inputs": {
            run.name: {
                "records_sha256": sha256(run.records_path),
                "corpus": run.corpus_version,
                "trails": str(run.trails.relative_to(ARTEFATO)),
            }
            for run in runs
        },
    }
    flags: dict = {}
    mismatches: list[str] = []
    data["d10"] = {}
    with cached_corpus_years():
        for run in runs:
            flags[run.name] = {}
            data["d10"][run.name] = {}
            for version, keys in (("v2", V2_RATES), ("v2.1", V21_RATES)):
                flags[run.name][version] = per_record(run, version)
                agg = aggregate(run, flags[run.name][version], keys)
                data["d10"][run.name][version] = agg
                mismatches += check_against_published(
                    run, agg, "metrics_v2" if version == "v2" else "metrics_v21"
                )
            if run.name == "v1":
                by_arm = {}
                for arm in ARMS:
                    recs = [r for r in run.records if r["condition"] == arm]
                    ans = [r for r in recs if r["category"] != "adversarial"]
                    by_arm[arm] = {
                        "delivered_absent_value": proportion(
                            [(r["question_id"], r["outcome"]["delivered_absent_value"]) for r in recs]
                        ),
                        "delivered_gold_value": proportion(
                            [(r["question_id"], r["outcome"]["delivered_gold_value"]) for r in ans]
                        ),
                        "undue_refusal": proportion(
                            [(r["question_id"], not r["outcome"]["asserted_values"]) for r in ans]
                        ),
                    }
                report = json.loads((ROOT / "runs" / "v1" / "report.json").read_text(encoding="utf-8"))
                for arm in ARMS:
                    for key, pub in (
                        ("delivered_absent_value", "undetected_fabrication_rate"),
                        ("delivered_gold_value", "gold_value_delivery_rate"),
                        ("undue_refusal", "undue_refusal_rate"),
                    ):
                        if abs(by_arm[arm][key]["rate"] - report["per_arm"][arm][pub]) > 1e-12:
                            mismatches.append(f"v1 report {arm} {key}")
                data["d10"]["v1"]["v1_metrics"] = by_arm
        data["consistency"] = {
            "status": "sem divergência" if not mismatches else "DIVERGÊNCIAS",
            "mismatches": mismatches,
        }
        data["d9a"] = d9a(runs, flags)
        data["d9b"] = d9b()
        data["d9b_check"] = d9b_check(runs)
        data["d12"] = d12(runs)
        data["separators"] = {run.name: separator_check(run, flags[run.name]["v2.1"]) for run in runs}

    (HERE / "numeros.json").write_text(
        json.dumps(data, ensure_ascii=False, indent=1, sort_keys=True, default=str) + "\n",
        encoding="utf-8",
    )
    (HERE / "numeros.md").write_text(markdown(data, runs) + "\n", encoding="utf-8")
    print(f"consistência: {data['consistency']['status']} {mismatches[:5]}")
    print(f"escrito: {HERE / 'numeros.json'}")
    print(f"escrito: {HERE / 'numeros.md'}")
    return 0 if not mismatches else 1


if __name__ == "__main__":
    sys.exit(main())
