"""Conferências sobre respostas gravadas, pedidas pela terceira leva de leitores (D-167).

Só leitura, sem modelo:
1. frases que saíam verificadas e passaram a marcadas (ou retidas) na versão final,
   na rodada principal (-d148 contra -d160) e na confirmatória (v3 contra v3-d160);
2. frases retidas distintas na rodada principal adotada (-d148);
3. régua independente e varredura das frases sem marca aplicadas às rodadas -d148.

Uso (em `artefato/`): uv run python evaluation/revisao-2026-12/conferencias_finais.py
"""

import json
import re
import sys
from collections import Counter
from decimal import localcontext
from pathlib import Path

HERE = Path(__file__).resolve().parent
EVAL = HERE.parent
REGUA = EVAL / "regua-independente"
sys.path.insert(0, str(REGUA))
import regua_b

MODELS = ("qwen7b", "qwen14b", "granite8b", "sonnet", "opus")
DOMAINS = {"internacoes": ("v2", "v1"), "siconfi": ("siconfi-v1", "siconfi-v1")}


def l2(run: str) -> dict:
    path = EVAL / "runs" / run / "records.jsonl"
    rows = (json.loads(line) for line in path.read_text("utf-8").splitlines())
    return {r["run_id"]: r for r in rows if r["condition"] == "L2"}


def status(claim: dict) -> str:
    if not claim.get("displayed"):
        return "retida"
    return "marcada" if claim.get("marked_unverified") else "verificada"


def changes(before: str, after: str) -> list[dict]:
    old, new, out = l2(before), l2(after), []
    for run_id, record in old.items():
        a, b = record["claims"], new[run_id]["claims"]
        if [c["text"] for c in a] != [c["text"] for c in b]:
            out.append({"run_id": run_id, "de": "?", "para": "?", "texto": "frases divididas de outro modo"})
            continue
        for x, y in zip(a, b, strict=True):
            if status(x) == "verificada" != status(y):
                out.append({"run_id": run_id, "pergunta": record["question_id"], "de": status(x),
                            "para": status(y), "texto": x["text"], "motivo": y.get("rationale") or y.get("reason")})
    return out


def sweep(run: str, corpus: str, questions: str) -> dict:
    fontes, anos = regua_b.carregar_corpus(EVAL / "corpus" / corpus)
    fontes = fontes | regua_b.carregar_derivados(REGUA / f"derivados-{corpus}.json")
    params = regua_b.carregar_perguntas(REGUA / "perguntas-sem-valor-alegado" / f"{questions}.json")
    total = Counter()
    for record in l2(run).values():
        for claim in record["claims"]:
            if status(claim) != "verificada":
                continue
            text = claim["text"]
            read = regua_b.classificar(text, params.get(record["question_id"], frozenset()), anos)
            total["frases"] += 1
            values = [n for n, reason in read if reason is None]
            total["frases_sem_valor"] += not values
            total["valor_sem_fonte"] += sum(n.valor not in fontes for n in values)
            for match in re.finditer(r"\d+", text):
                total["sequencias"] += 1
                inside = any(n.inicio <= match.start() and match.end() <= n.fim for n, _ in read)
                total["sem_destino"] += not inside
    return dict(total)


def main() -> None:
    result: dict = {"principal": {}, "confirmatoria": {}, "retidas_d148": {}, "regua_b_d148": {}, "varredura_d148": {}}
    out = HERE / "conferencias-finais"
    out.mkdir(exist_ok=True)
    detail = []
    for model in MODELS:
        for domain, (corpus, questions) in DOMAINS.items():
            run = f"v2-{domain}-{model}"
            rows = changes(f"{run}-d148", f"{run}-d160")
            result["principal"][run] = dict(Counter(r["para"] for r in rows))
            detail += [{"rodada": run, **r} for r in rows]
            held = [(r["question_id"], c["text"]) for r in l2(f"{run}-d148").values()
                    for c in r["claims"] if status(c) == "retida"]
            result["retidas_d148"][run] = {"total": len(held), "distintas": len(set(held))}
            with localcontext() as ctx, open("/dev/null", "w") as null:
                ctx.prec = 60
                result["regua_b_d148"][run] = regua_b.executar(
                    EVAL / "runs" / f"{run}-d148" / "records.jsonl",
                    REGUA / "perguntas-sem-valor-alegado" / f"{questions}.json",
                    EVAL / "corpus" / corpus, REGUA / f"derivados-{corpus}.json",
                    out / f"regua-b-{run}-d148.jsonl", saida=null)
                result["varredura_d148"][run] = sweep(f"{run}-d148", corpus, questions)
        run = f"v3-siconfi-{model}"
        rows = changes(run, f"{run}-d160")
        result["confirmatoria"][run] = dict(Counter(r["para"] for r in rows))
        detail += [{"rodada": run, **r} for r in rows]
    (out / "resultado.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", "utf-8")
    (out / "frases-rebaixadas.json").write_text(json.dumps(detail, ensure_ascii=False, indent=1) + "\n", "utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
