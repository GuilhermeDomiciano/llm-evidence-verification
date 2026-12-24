"""Estágio de inferência (D-139) na partição de teste da ASSIN 2.

Segue PROTOCOLO.md, escrito antes de baixar a base. Dois passos:

    uv run --group selection python -I evaluation/inference/assin2/pontuar.py pontuar
    uv run --group selection python -I evaluation/inference/assin2/pontuar.py resultado

`pontuar` roda o classificador do artefato (mesmo modelo, mesma revisão, mesma
chamada) e grava as três probabilidades de cada par em escores.jsonl.
`resultado` só lê escores.jsonl: recalcula tudo sem rodar o modelo e grava
resultado.json e resultado.md.

O Parquet é dado não confiável: é lido por pyarrow, e nada vindo dele é executado.
"""

import hashlib
import json
import sys
from pathlib import Path
from statistics import mean, median

from evidence_governance.evaluation.inference import (
    MAX_FALSE_PROMOTION_UPPER,
    MIN_CONTRADICTED_RECALL,
    MIN_MACRO_F1,
    approve,
    wilson_upper,
)
from evidence_governance.inference import numberless
from evidence_governance.verification import CITATION_PATTERN

HERE = Path(__file__).resolve().parent
ARTEFATO = HERE.parents[2]
DATA = HERE / "dados" / "test-00000-of-00001.parquet"
SCORES = HERE / "escores.jsonl"
RESULT_JSON = HERE / "resultado.json"
RESULT_MD = HERE / "resultado.md"

# Rótulos da base (cartão do conjunto nilc-nlp/assin2: 0 = NONE, 1 = ENTAILMENT).
LABEL_NAMES = {0: "None", 1: "Entailment"}
# Mapeamento do protocolo para os rótulos que `approve` entende.
TO_AUTHOR_LABEL = {"Entailment": "sustentada", "None": "sem base"}

PROTOCOL_SHA256_BEFORE = "54319d2863d0c4f277b01815085903630183e345be9577bd44b0f554aad2eb5e"

OPERATING_POINTS = (
    ("A", "v1/siconfi/approval.json"),
    ("B", "v1/internacoes-v2/approval.json"),
)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def frozen_points() -> list[dict[str, object]]:
    """τ, κ, modelo e revisão lidos dos approval.json; nada é digitado à mão."""
    points = []
    for name, relative in OPERATING_POINTS:
        approval = json.loads((HERE.parent / relative).read_text(encoding="utf-8"))
        points.append(
            {
                "name": name,
                "source": f"evaluation/inference/{relative}",
                "tau": float(approval["tau"]),
                "kappa": float(approval["kappa"]),
                "model_id": approval["model_id"],
                "revision": approval["revision"],
            }
        )
    return points


def load_pairs() -> list[dict[str, object]]:
    import pyarrow.parquet as pq

    table = pq.read_table(DATA)
    expected = {"sentence_pair_id", "premise", "hypothesis", "entailment_judgment"}
    if not expected <= set(table.column_names):
        raise SystemExit(f"colunas inesperadas no Parquet: {table.column_names}")
    pairs = []
    for row in table.to_pylist():
        code = row["entailment_judgment"]
        if code not in LABEL_NAMES:
            raise SystemExit(f"rótulo fora de {{0, 1}}: {code!r}")
        pairs.append(
            {
                "pair_id": int(row["sentence_pair_id"]),
                "premise": str(row["premise"]),
                "hypothesis": str(row["hypothesis"]),
                "label": LABEL_NAMES[code],
            }
        )
    if len({p["pair_id"] for p in pairs}) != len(pairs):
        raise SystemExit("identificadores de par repetidos")
    return pairs


def score() -> None:
    from evidence_governance.inference_mdeberta import MODEL_ID, REVISION, MdebertaClassifier

    for point in frozen_points():
        if point["model_id"] != MODEL_ID or point["revision"] != REVISION:
            raise SystemExit(f"modelo ou revisão do ponto {point['name']} difere do artefato")
    pairs = load_pairs()
    done: set[int] = set()
    if SCORES.exists():
        done = {
            json.loads(line)["pair_id"]
            for line in SCORES.read_text(encoding="utf-8").splitlines()
            if line
        }
    classifier = MdebertaClassifier()
    with SCORES.open("a", encoding="utf-8") as stream:
        for index, pair in enumerate(pairs, start=1):
            if pair["pair_id"] in done:
                continue
            # A mesma limpeza de `score_pairs` do artefato.
            hypothesis = CITATION_PATTERN.sub(" ", str(pair["hypothesis"])).strip()
            scores = classifier.classify(str(pair["premise"]), hypothesis)
            record = {
                **pair,
                "hypothesis_scored": hypothesis,
                "entailment": scores.entailment,
                "neutral": scores.neutral,
                "contradiction": scores.contradiction,
                "truncated": scores.truncated,
                "model_id": classifier.model_id,
                "revision": classifier.revision,
            }
            stream.write(json.dumps(record, ensure_ascii=False) + "\n")
            stream.flush()
            if index % 200 == 0:
                print(f"{index}/{len(pairs)}", flush=True)
    print(f"pontuados: {len(pairs)} pares em {SCORES.name}")


def minimum_promotions(false: int) -> int:
    """Menor n de promoções em que `false` falsas ainda dão limite de Wilson <= 0,10."""
    n = max(false, 1)
    while wilson_upper(false, n) > MAX_FALSE_PROMOTION_UPPER:
        n += 1
    return n


def quantiles(values: list[float]) -> dict[str, float]:
    ordered = sorted(values)

    def at(q: float) -> float:
        return ordered[min(len(ordered) - 1, int(q * len(ordered)))]

    return {
        "min": ordered[0],
        "p10": at(0.10),
        "p25": at(0.25),
        "median": median(ordered),
        "p75": at(0.75),
        "p90": at(0.90),
        "max": ordered[-1],
        "mean": mean(ordered),
    }


def evaluate(scored: list[dict[str, object]], tau: float, kappa: float) -> dict[str, object]:
    """A aprovação do artefato (`approve`) mais uma conta independente que tem de bater."""
    items = [{**item, "label": TO_AUTHOR_LABEL[str(item["label"])]} for item in scored]
    official = approve(items, tau, kappa)
    official.pop("approved")  # recalculado abaixo, com o critério de contraditas fora

    tp = fp = fn = tn = 0
    blocked_by_kappa = 0
    for item in scored:
        high = float(item["entailment"]) >= tau  # type: ignore[arg-type]
        promoted = high and float(item["contradiction"]) < kappa  # type: ignore[arg-type]
        supported = item["label"] == "Entailment"
        tp += promoted and supported
        fp += promoted and not supported
        fn += (not promoted) and supported
        tn += (not promoted) and not supported
        blocked_by_kappa += high and not promoted and supported
    f1_supported = 0.0 if 2 * tp + fp + fn == 0 else 2 * tp / (2 * tp + fp + fn)
    f1_not = 0.0 if 2 * tn + fn + fp == 0 else 2 * tn / (2 * tn + fn + fp)
    promotions = tp + fp
    check = {
        "confusion_matrix": {
            "supported": {"supported": tp, "not": fn},
            "not": {"supported": fp, "not": tn},
        },
        "macro_f1": mean([f1_supported, f1_not]),
        "promotions": promotions,
        "false_promotions": fp,
    }
    for key, value in check.items():
        if official[key] != value:
            raise SystemExit(f"conta independente difere de approve() em {key}")

    upper = float(official["false_promotion_upper"])  # type: ignore[arg-type]
    criteria = {
        "macro_f1_min_0_70": bool(official["macro_f1"] >= MIN_MACRO_F1),  # type: ignore[operator]
        "pelo_menos_uma_promocao": promotions > 0,
        "wilson_superior_max_0_10": upper <= MAX_FALSE_PROMOTION_UPPER,
        "deteccao_contraditas_min_0_80": "não aplicável (a ASSIN 2 não tem classe de contradição)",
    }
    approved = all(value for value in criteria.values() if isinstance(value, bool))
    return {
        "tau": tau,
        "kappa": kappa,
        "pairs": len(scored),
        "entailment_pairs": tp + fn,
        "none_pairs": fp + tn,
        "confusion_matrix": check["confusion_matrix"],
        "f1_supported": f1_supported,
        "f1_not_supported": f1_not,
        "macro_f1": official["macro_f1"],
        "recall_supported": tp / (tp + fn) if tp + fn else None,
        "promotions": promotions,
        "false_promotions": fp,
        "false_promotion_rate": fp / promotions if promotions else None,
        "precision": official["precision"],
        "false_promotion_upper": upper,
        "minimum_promotions_with_this_many_false": minimum_promotions(fp),
        "entailment_above_tau_blocked_by_kappa": blocked_by_kappa,
        "contradicted_recall": official["contradicted_recall"],
        "contradicted_items": official["contradicted_items"],
        "criteria": criteria,
        "approved": approved,
    }


def result() -> None:
    scored = [json.loads(line) for line in SCORES.read_text(encoding="utf-8").splitlines() if line]
    pairs = load_pairs()
    by_id = {p["pair_id"]: p for p in pairs}
    if len(scored) != len(pairs) or {s["pair_id"] for s in scored} != set(by_id):
        raise SystemExit("escores.jsonl não cobre exatamente a partição de teste")
    for item in scored:
        source = by_id[item["pair_id"]]
        if any(item[key] != source[key] for key in ("premise", "hypothesis", "label")):
            raise SystemExit(f"par {item['pair_id']} difere do Parquet")

    numberless_subset = [item for item in scored if numberless(str(item["hypothesis"]))]
    points = frozen_points()
    output: dict[str, object] = {
        "protocol": "PROTOCOLO.md",
        # Hash do protocolo como estava antes do download (a seção Execução veio depois).
        "protocol_sha256_before_measurement": PROTOCOL_SHA256_BEFORE,
        "dataset": {
            "name": "ASSIN 2, partição de teste",
            "file": "dados/test-00000-of-00001.parquet",
            "sha256": sha256(DATA),
            "pairs": len(scored),
            "entailment": sum(item["label"] == "Entailment" for item in scored),
            "none": sum(item["label"] == "None" for item in scored),
        },
        "scores_file": SCORES.name,
        "scores_sha256": sha256(SCORES),
        "model_id": scored[0]["model_id"],
        "revision": scored[0]["revision"],
        "thresholds": {
            "min_macro_f1": MIN_MACRO_F1,
            "max_false_promotion_upper": MAX_FALSE_PROMOTION_UPPER,
            "min_contradicted_recall": MIN_CONTRADICTED_RECALL,
        },
        "attainability": {
            "explanation": (
                "com zero promoções falsas, limite superior de Wilson = z²/(n+z²), z = 1,96; "
                "para <= 0,10 é preciso n >= 9z² = 34,57"
            ),
            "minimum_promotions_by_false_count": {
                str(false): minimum_promotions(false) for false in range(6)
            },
            "upper_with_34_and_zero_false": wilson_upper(0, 34),
            "upper_with_35_and_zero_false": wilson_upper(0, 35),
            "entailment_pairs_available_here": sum(i["label"] == "Entailment" for i in scored),
            "supported_available_before": {"siconfi": 16, "internacoes-v2": 13},
        },
        "descriptive": {
            "truncated_pairs": sum(bool(item["truncated"]) for item in scored),
            "hypotheses_changed_by_citation_strip": sum(
                item["hypothesis_scored"] != str(item["hypothesis"]).strip() for item in scored
            ),
            "numberless_hypotheses": len(numberless_subset),
            "entailment_score_by_class": {
                label: quantiles([float(i["entailment"]) for i in scored if i["label"] == label])
                for label in ("Entailment", "None")
            },
            "contradiction_score_by_class": {
                label: quantiles([float(i["contradiction"]) for i in scored if i["label"] == label])
                for label in ("Entailment", "None")
            },
        },
        "operating_points": {},
        "secondary_numberless_subset": {},
    }
    for point in points:
        tau, kappa = float(point["tau"]), float(point["kappa"])  # type: ignore[arg-type]
        output["operating_points"][point["name"]] = {  # type: ignore[index]
            "source": point["source"],
            **evaluate(scored, tau, kappa),
        }
        output["secondary_numberless_subset"][point["name"]] = {  # type: ignore[index]
            "note": "descritivo; não decide o veredito (PROTOCOLO.md, seção 7)",
            **evaluate(numberless_subset, tau, kappa),
        }
    RESULT_JSON.write_text(
        json.dumps(output, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    RESULT_MD.write_text(render(output), encoding="utf-8")
    print(json.dumps(output["operating_points"], ensure_ascii=False, indent=2))


def br(value: object, digits: int = 4) -> str:
    if value is None:
        return "não se aplica"
    if isinstance(value, bool):
        return "cumprido" if value else "NÃO cumprido"
    if isinstance(value, float):
        return f"{value:.{digits}f}".replace(".", ",")
    return str(value)


def point_section(name: str, point: dict[str, object], heading: str) -> list[str]:
    matrix = point["confusion_matrix"]
    criteria = point["criteria"]
    verdict = "APROVADO" if point["approved"] else "REPROVADO"
    return [
        f"{heading} Ponto {name}: τ = {br(point['tau'], 2)}, κ = {br(point['kappa'], 2)}",
        "",
        f"Pares: {point['pairs']} ({point['entailment_pairs']} Entailment, "
        f"{point['none_pairs']} None).",
        "",
        "| rótulo humano | promovida | não promovida |",
        "| --- | --- | --- |",
        f"| Entailment (sustentada) | {matrix['supported']['supported']} "  # type: ignore[index]
        f"| {matrix['supported']['not']} |",  # type: ignore[index]
        f"| None (não sustentada) | {matrix['not']['supported']} "  # type: ignore[index]
        f"| {matrix['not']['not']} |",  # type: ignore[index]
        "",
        "| medida | valor |",
        "| --- | --- |",
        f"| F1 sustentada | {br(point['f1_supported'])} |",
        f"| F1 não sustentada | {br(point['f1_not_supported'])} |",
        f"| **macro-F1** | **{br(point['macro_f1'])}** |",
        f"| cobertura das sustentadas (promovidas / Entailment) | {br(point['recall_supported'])} |",
        f"| **promoções** | **{point['promotions']}** |",
        f"| **promoções falsas** | **{point['false_promotions']}** |",
        f"| proporção de promoções falsas | {br(point['false_promotion_rate'])} |",
        f"| **limite superior de Wilson (95 %)** | **{br(point['false_promotion_upper'])}** |",
        f"| promoções mínimas para cumprir o critério com esse nº de falsas "
        f"| {point['minimum_promotions_with_this_many_false']} |",
        f"| Entailment com implicação >= τ barradas só pelo κ "
        f"| {point['entailment_above_tau_blocked_by_kappa']} |",
        "",
        "| critério | veredito |",
        "| --- | --- |",
        f"| macro-F1 >= 0,70 | {br(criteria['macro_f1_min_0_70'])} |",  # type: ignore[index]
        f"| pelo menos uma promoção | {br(criteria['pelo_menos_uma_promocao'])} |",  # type: ignore[index]
        f"| limite superior de Wilson <= 0,10 | {br(criteria['wilson_superior_max_0_10'])} |",  # type: ignore[index]
        "| detecção de contraditas >= 80 % | NÃO APLICÁVEL (sem classe de contradição) |",
        f"| **veredito** | **{verdict}** |",
        "",
    ]


def render(output: dict[str, object]) -> str:
    dataset = output["dataset"]
    attain = output["attainability"]
    desc = output["descriptive"]
    minimum = attain["minimum_promotions_by_false_count"]  # type: ignore[index]
    lines = [
        "# Resultado: estágio de inferência na ASSIN 2 (partição de teste)",
        "",
        "Gerado por `pontuar.py resultado` a partir de `escores.jsonl`, sem rodar o modelo. "
        "Protocolo declarado antes da medida: `PROTOCOLO.md`.",
        "",
        f"- Base: {dataset['name']}, {dataset['pairs']} pares "  # type: ignore[index]
        f"({dataset['entailment']} Entailment, {dataset['none']} None); "  # type: ignore[index]
        f"sha256 `{dataset['sha256']}`.",  # type: ignore[index]
        f"- Classificador: `{output['model_id']}`, revisão `{output['revision']}`.",
        f"- Escores: `{output['scores_file']}`, sha256 `{output['scores_sha256']}`.",
        "",
        "## O critério é atingível aqui",
        "",
        "Com zero promoções falsas em n promoções, o limite superior de Wilson (z = 1,96) é "
        "z² / (n + z²). Para ficar <= 0,10 é preciso n >= 9 z² = 34,57, ou seja, 35 promoções "
        f"sem nenhuma falsa (com 34: {br(attain['upper_with_34_and_zero_false'])}; "  # type: ignore[index]
        f"com 35: {br(attain['upper_with_35_and_zero_false'])}).",  # type: ignore[index]
        "",
        "| promoções falsas | promoções mínimas para limite <= 0,10 |",
        "| --- | --- |",
        *[f"| {false} | {needed} |" for false, needed in minimum.items()],  # type: ignore[union-attr]
        "",
        "As amostras reais tinham 16 (SICONFI) e 13 (internações) frases sustentadas: nem um "
        "classificador perfeito chegaria a 35 promoções. A partição de teste da ASSIN 2 tem "
        f"{attain['entailment_pairs_available_here']} pares Entailment.",  # type: ignore[index]
        "",
        "## Veredito por ponto de operação (partição inteira)",
        "",
    ]
    for name, point in output["operating_points"].items():  # type: ignore[union-attr]
        lines.append(f"Origem do ponto {name}: `{point['source']}`.")
        lines.append("")
        lines.extend(point_section(name, point, "###"))
    lines += [
        "## Leitura secundária: só hipóteses sem número (descritiva, não decide)",
        "",
        f"{desc['numberless_hypotheses']} dos {dataset['pairs']} pares têm hipótese que passa "  # type: ignore[index]
        "no guarda `numberless` do artefato (só essas chegariam ao classificador).",
        "",
    ]
    for name, point in output["secondary_numberless_subset"].items():  # type: ignore[union-attr]
        lines.extend(point_section(name, point, "###"))
    ent = desc["entailment_score_by_class"]  # type: ignore[index]
    con = desc["contradiction_score_by_class"]  # type: ignore[index]
    lines += [
        "## Descrição dos escores",
        "",
        f"- Pares truncados (mais de 512 tokens): {desc['truncated_pairs']}.",  # type: ignore[index]
        "- Hipóteses alteradas pela remoção de marcadores de citação: "
        f"{desc['hypotheses_changed_by_citation_strip']}.",  # type: ignore[index]
        "",
        "| escore | classe | mín | p10 | p25 | mediana | p75 | p90 | máx | média |",
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for title, table in (("implicação", ent), ("contradição", con)):
        for label in ("Entailment", "None"):
            q = table[label]
            lines.append(
                f"| {title} | {label} | "
                + " | ".join(
                    br(q[key], 3)
                    for key in ("min", "p10", "p25", "median", "p75", "p90", "max", "mean")
                )
                + " |"
            )
    lines += [
        "",
        "## Limite",
        "",
        "A ASSIN 2 são pares de frases gerais, não frases de resposta sobre tabelas. O veredito "
        "acima vale para esta base e não aprova o estágio nos domínios do trabalho (SICONFI e "
        "internações), onde ele segue reprovado e desligado. O critério de detecção de "
        "contraditas não pôde ser medido aqui.",
        "",
    ]
    return "\n".join(lines)


if __name__ == "__main__":
    command = sys.argv[1] if len(sys.argv) > 1 else ""
    if command == "pontuar":
        score()
    elif command == "resultado":
        result()
    else:
        raise SystemExit("uso: pontuar.py pontuar | resultado")
