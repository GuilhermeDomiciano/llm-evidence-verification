"""Corrige uma folha preenchida do kit de auditoria por terceiro.

    uv run python evaluation/auditoria-terceiro/gabarito/corrigir.py FOLHA-preenchida.xlsx
    uv run python evaluation/auditoria-terceiro/gabarito/corrigir.py respostas.json
    uv run python evaluation/auditoria-terceiro/gabarito/corrigir.py --autoteste

Aceita a planilha do kit (aba "Respostas", chave na coluna oculta H) ou o JSON
descrito no PROTOCOLO.md, seção 8. Medidas: PROTOCOLO.md, seção 7. Resposta em
branco conta como erro. Com --saida arquivo.json grava o resultado.
"""

# ruff: noqa: DTZ001, DTZ007  (hora local sem fuso é o que a folha registra)
import argparse
import json
import re
import unicodedata
from datetime import datetime, time
from pathlib import Path

KEY_PATH = Path(__file__).resolve().parent / "GABARITO.json"


def plain(value: object) -> str:
    text = "" if value is None else str(value)
    text = unicodedata.normalize("NFKD", text.casefold())
    return "".join(ch for ch in text if not unicodedata.combining(ch)).strip()


def squeezed(value: object) -> str:
    return re.sub(r"\s+", "", plain(value))


def integer(value: object) -> int | None:
    match = re.search(r"\d+", "" if value is None else str(value))
    if isinstance(value, float) and value.is_integer():
        return int(value)
    return int(match.group()) if match else None


def numbers(value: object) -> set[float]:
    found = set()
    for token in re.split(r"[\s;]+", "" if value is None else str(value).strip()):
        try:
            found.add(float(token.replace(",", ".")))
        except ValueError:
            continue
    return found


def moment(value: object) -> datetime | None:
    if isinstance(value, datetime):
        return value
    if isinstance(value, time):
        return datetime.combine(datetime(2000, 1, 1), value)
    text = "" if value is None else str(value).strip()
    for parser in (
        datetime.fromisoformat,
        lambda raw: datetime.strptime(raw, "%H:%M").replace(year=2000),
        lambda raw: datetime.strptime(raw, "%H:%M:%S").replace(year=2000),
        lambda raw: datetime.strptime(raw.casefold().replace("h", ":"), "%H:%M").replace(year=2000),
    ):
        try:
            return parser(text)
        except ValueError:
            continue
    return None


def minutes(start: object, end: object) -> float | None:
    begin, finish = moment(start), moment(end)
    if begin is None or finish is None:
        return None
    try:
        delta = (finish - begin).total_seconds() / 60
    except TypeError:  # um com fuso, outro sem
        return None
    return round(delta, 1) if delta >= 0 else None


def read_xlsx(path: Path) -> dict:
    from openpyxl import load_workbook

    book = load_workbook(path, data_only=True)
    sheet = book["Respostas"]
    trails: dict[str, dict] = {}
    for row in sheet.iter_rows(min_row=3):
        key = row[7].value
        if not key or "|" not in str(key):
            continue
        name, field = str(key).split("|", 1)
        trail = trails.setdefault(name, {"afirmacoes": {}})
        answer = row[2].value
        if field.startswith("claim-"):
            trail["afirmacoes"][field] = {
                "decisao": answer,
                "arquivo": row[3].value,
                "localizador": row[4].value,
                "valor_retencao": row[5].value,
            }
        else:
            target = {"corrente": "corrente_confere", "evento": "evento_quebra"}.get(field, field)
            trail[target] = answer
    auditor = book["Comece aqui"]["B6"].value if "Comece aqui" in book.sheetnames else None
    return {"auditor": auditor or path.stem, "trilhas": trails}


def read_answers(path: Path) -> dict:
    if path.suffix.casefold() == ".xlsx":
        return read_xlsx(path)
    return json.loads(path.read_text(encoding="utf-8"))


def answers_from_key(key: dict) -> dict:
    """O próprio gabarito no formato de resposta (para o autoteste)."""
    trails = {}
    for name, trail in key["trilhas"].items():
        trails[name] = {
            "inicio": "10:00",
            "fim": "10:10",
            "pergunta": trail["pergunta"],
            "corrente_confere": trail["corrente_confere"],
            "evento_quebra": trail["evento_quebra"],
            "afirmacoes": {
                claim_id: {
                    "decisao": claim["decisao"],
                    "arquivo": claim.get("arquivo", ""),
                    "localizador": claim.get("localizador", ""),
                    "valor_retencao": " ".join(claim.get("valor_retencao", [])),
                }
                for claim_id, claim in trail["afirmacoes"].items()
            },
        }
    return {"auditor": "autoteste-gabarito", "trilhas": trails}


def ratio(hits: int, total: int) -> dict:
    return {
        "acertos": hits,
        "total": total,
        "taxa": round(hits / total, 4) if total else None,
    }


def score(answers: dict, key: dict) -> dict:
    groups = ("todas", "integras", "adulteradas", "originais", "estrato_retencao")
    names = ("decisao", "fonte_arquivo", "fonte_arquivo_e_localizador", "valor_retencao")
    tally = {group: {name: [0, 0] for name in names} for group in groups}
    detected = located = false_alarms = questions = 0
    per_trail = {}
    total_minutes: float | None = 0.0
    for name, truth in key["trilhas"].items():
        given = answers.get("trilhas", {}).get(name, {})
        stratum = str(truth.get("estrato", "original")).startswith("retencao")
        scopes = (
            "todas",
            "adulteradas" if truth["adulterada"] else "integras",
            "estrato_retencao" if stratum else "originais",
        )

        def count(measure: str, hit: bool, scopes: tuple[str, ...] = scopes) -> None:
            for scope in scopes:
                tally[scope][measure][0] += hit
                tally[scope][measure][1] += 1

        errors = []
        for claim_id, claim in truth["afirmacoes"].items():
            reply = given.get("afirmacoes", {}).get(claim_id, {})
            right = plain(reply.get("decisao")) == plain(claim["decisao"])
            count("decisao", right)
            if not right:
                errors.append(f"{claim_id}: decisão")
            if claim["decisao"] == "exibida verificada":
                file_ok = plain(reply.get("arquivo")) == plain(claim["arquivo"])
                if claim["tipo_evidencia"] == "literal":
                    place_ok = integer(reply.get("localizador")) == int(claim["localizador"])
                else:
                    place_ok = squeezed(reply.get("localizador")) == squeezed(claim["localizador"])
                count("fonte_arquivo", file_ok)
                count("fonte_arquivo_e_localizador", file_ok and place_ok)
                if not (file_ok and place_ok):
                    errors.append(f"{claim_id}: fonte")
            if claim["decisao"] == "retida":
                value_ok = numbers(reply.get("valor_retencao")) == numbers(
                    " ".join(claim["valor_retencao"])
                )
                count("valor_retencao", value_ok)
                if not value_ok:
                    errors.append(f"{claim_id}: valor da retenção")
        says_broken = plain(given.get("corrente_confere")) in {"nao", "n", "false", "quebra"}
        if truth["adulterada"]:
            detected += says_broken
            located += says_broken and integer(given.get("evento_quebra")) == truth["evento_quebra"]
        else:
            false_alarms += says_broken
        question_ok = squeezed(given.get("pergunta")) == squeezed(truth["pergunta"])
        questions += question_ok
        spent = minutes(given.get("inicio"), given.get("fim"))
        total_minutes = None if spent is None or total_minutes is None else total_minutes + spent
        per_trail[name] = {
            "minutos": spent,
            "disse_que_a_corrente_quebra": says_broken,
            "evento_apontado": integer(given.get("evento_quebra")) if says_broken else None,
            "pergunta_correta": question_ok,
            "erros": errors,
        }
    tampered = sum(trail["adulterada"] for trail in key["trilhas"].values())
    intact = len(key["trilhas"]) - tampered
    return {
        "auditor": answers.get("auditor") or "sem-identificacao",
        "medidas": {
            group: {name: ratio(*tally[group][name]) for name in names} for group in groups
        },
        "deteccao_de_adulteracao": ratio(detected, tampered),
        "localizacao_da_adulteracao": ratio(located, tampered),
        "falsos_alarmes": ratio(false_alarms, intact),
        "pergunta_transcrita": ratio(questions, len(key["trilhas"])),
        "minutos_total": None if total_minutes is None else round(total_minutes, 1),
        "por_trilha": per_trail,
    }


def report(result: dict) -> str:
    def cell(item: dict) -> str:
        if not item["total"]:
            return "0/0 (não mensurável nesta amostra)"
        return f"{item['acertos']}/{item['total']} ({item['taxa']:.0%})"

    lines = [f"Auditor: {result['auditor']}", ""]
    labels = {
        "decisao": "Acerto na decisão",
        "fonte_arquivo": "Acerto na fonte (arquivo)",
        "fonte_arquivo_e_localizador": "Acerto na fonte (arquivo e linha/fórmula)",
        "valor_retencao": "Acerto no valor da retenção",
    }
    for group, title in (
        ("todas", "todas as trilhas"),
        ("integras", "só as íntegras"),
        ("adulteradas", "só as adulteradas"),
        ("originais", "só as 10 originais, T01 a T10"),
        ("estrato_retencao", "só o estrato de retenção, T11 e T12 (EMENDA 1)"),
    ):
        lines.append(f"[{title}]")
        for name, label in labels.items():
            lines.append(f"  {label}: {cell(result['medidas'][group][name])}")
    lines += [
        "",
        f"Detecção de adulteração: {cell(result['deteccao_de_adulteracao'])}",
        f"Localização (evento certo): {cell(result['localizacao_da_adulteracao'])}",
        f"Falsos alarmes nas íntegras: {cell(result['falsos_alarmes'])}",
        f"Pergunta transcrita (suplementar): {cell(result['pergunta_transcrita'])}",
        f"Tempo total (min): {result['minutos_total']}",
        "",
    ]
    for name, trail in result["por_trilha"].items():
        notes = "; ".join(trail["erros"]) or "sem erro de conteúdo"
        chain = (
            f"quebra no evento {trail['evento_apontado']}"
            if trail["disse_que_a_corrente_quebra"]
            else "confere"
        )
        lines.append(f"  {name}: {trail['minutos']} min; corrente: {chain}; {notes}")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("folha", nargs="?", type=Path)
    parser.add_argument("--autoteste", action="store_true")
    parser.add_argument("--saida", type=Path)
    arguments = parser.parse_args()
    key = json.loads(KEY_PATH.read_text(encoding="utf-8"))
    if arguments.autoteste:
        answers = answers_from_key(key)
    elif arguments.folha:
        answers = read_answers(arguments.folha)
    else:
        parser.error("informe a folha preenchida ou --autoteste")
    result = score(answers, key)
    print(report(result))
    if arguments.saida:
        arguments.saida.write_text(
            json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )


if __name__ == "__main__":
    main()
