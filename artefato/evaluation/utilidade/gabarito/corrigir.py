"""Agrega folhas preenchidas do kit de utilidade.

    uv run python evaluation/utilidade/gabarito/corrigir.py folha-1.xlsx folha-2.json ...

Aceita a planilha do kit (aba "Avaliar", chave na coluna oculta E) ou o JSON
descrito no PROTOCOLO.md, seção 8. Troca A/B pelo braço real (CHAVE.json) e
agrega por avaliador e no conjunto. Análise descritiva: PROTOCOLO.md, seção 7.
Resposta em branco fica fora do denominador e é contada à parte.
Com --saida arquivo.json grava o resultado.
"""

# ruff: noqa: DTZ001, DTZ007  (hora local sem fuso é o que a folha registra)
import argparse
import json
import re
import statistics
import unicodedata
from datetime import datetime, time
from pathlib import Path

KEY_PATH = Path(__file__).resolve().parent / "CHAVE.json"
FIELDS = (
    "decidir", "confianca_A", "confianca_B", "conferidos", "clareza_A", "clareza_B",
    "marca_atrapalha", "inicio", "fim", "comentario",
)  # fmt: skip


def plain(value: object) -> str:
    text = unicodedata.normalize("NFKD", ("" if value is None else str(value)).casefold())
    return " ".join("".join(ch for ch in text if not unicodedata.combining(ch)).split())


def grade(value: object) -> int | None:
    match = re.fullmatch(r"([1-5])(\.0)?", plain(value))
    return int(match.group(1)) if match else None


def moment(value: object) -> datetime | None:
    if isinstance(value, datetime):
        return value
    if isinstance(value, time):
        return datetime.combine(datetime(2000, 1, 1), value)
    raw = str(value).strip()
    for parser in (
        datetime.fromisoformat,
        lambda text: datetime.strptime(text, "%H:%M").replace(year=2000),
        lambda text: datetime.strptime(text, "%H:%M:%S").replace(year=2000),
        lambda text: datetime.strptime(text.casefold().replace("h", ":"), "%H:%M").replace(
            year=2000
        ),
    ):
        try:
            return parser(raw)
        except ValueError:
            continue
    return None


def minutes(start: object, end: object) -> float | None:
    begin, finish = moment(start), moment(end)
    if begin is None or finish is None:
        return None
    try:
        delta = (finish - begin).total_seconds() / 60
    except TypeError:
        return None
    return round(delta, 1) if delta >= 0 else None


def read_sheet(path: Path) -> dict:
    if path.suffix.casefold() != ".xlsx":
        return json.loads(path.read_text(encoding="utf-8"))
    from openpyxl import load_workbook

    book = load_workbook(path, data_only=True)
    pairs: dict[str, dict] = {}
    for row in book["Avaliar"].iter_rows(min_row=3):
        key = row[4].value
        if key and "|" in str(key):
            name, field = str(key).split("|", 1)
            pairs.setdefault(name, {})[field] = row[2].value
    who = book["Comece aqui"]["B6"].value if "Comece aqui" in book.sheetnames else None
    return {"avaliador": who or path.stem, "pares": pairs}


def unblind(sheet: dict, key: dict) -> list[dict]:
    """Uma linha por par, já com o braço real no lugar de A/B."""
    rows = []
    for name, truth in key["pares"].items():
        given = sheet.get("pares", {}).get(name, {})
        arm = {"a": truth["A"], "b": truth["B"]}
        decide = plain(given.get("decidir"))
        checked = plain(given.get("conferidos"))
        letter = {
            "L1": "A" if truth["A"] == "L1" else "B",
            "L2": "A" if truth["A"] == "L2" else "B",
        }
        rows.append(
            {
                "par": name,
                "dominio": truth["dominio"],
                "A_era": truth["A"],
                "L2_tem_marca": truth["L2_tem_marca"],
                "L2_retidas": truth["L2_retidas"],
                "decidir": arm.get(decide) or ("tanto faz" if decide == "tanto faz" else None),
                "conferidos": arm.get(checked)
                or (checked if checked in {"nas duas", "em nenhuma"} else None),
                "confianca_L1": grade(given.get(f"confianca_{letter['L1']}")),
                "confianca_L2": grade(given.get(f"confianca_{letter['L2']}")),
                "clareza_L1": grade(given.get(f"clareza_{letter['L1']}")),
                "clareza_L2": grade(given.get(f"clareza_{letter['L2']}")),
                "marca_atrapalha": grade(given.get("marca_atrapalha")),
                "minutos": minutes(given.get("inicio"), given.get("fim")),
                "comentario": str(given.get("comentario") or "").strip(),
            }
        )
    return rows


def shares(rows: list[dict], field: str, options: tuple[str, ...]) -> dict:
    answered = [row[field] for row in rows if row[field] is not None]
    result: dict[str, object] = {
        "respondidos": len(answered),
        "em_branco": len(rows) - len(answered),
    }
    for option in options:
        hits = answered.count(option)
        result[option] = {
            "n": hits,
            "proporcao": round(hits / len(answered), 4) if answered else None,
        }
    return result


def mean(rows: list[dict], field: str) -> dict:
    values = [row[field] for row in rows if row[field] is not None]
    return {"n": len(values), "media": round(statistics.mean(values), 3) if values else None}


def paired_difference(rows: list[dict], stem: str) -> dict:
    values = [
        row[f"{stem}_L2"] - row[f"{stem}_L1"]
        for row in rows
        if row[f"{stem}_L1"] is not None and row[f"{stem}_L2"] is not None
    ]
    return {"n": len(values), "media": round(statistics.mean(values), 3) if values else None}


def summarize(rows: list[dict]) -> dict:
    times = [row["minutos"] for row in rows if row["minutos"] is not None]
    marked = [row for row in rows if row["L2_tem_marca"]]
    return {
        "pares": len(rows),
        "decidir": shares(rows, "decidir", ("L1", "L2", "tanto faz")),
        "conferidos": shares(rows, "conferidos", ("L1", "L2", "nas duas", "em nenhuma")),
        "confianca_L1": mean(rows, "confianca_L1"),
        "confianca_L2": mean(rows, "confianca_L2"),
        "confianca_L2_menos_L1": paired_difference(rows, "confianca"),
        "clareza_L1": mean(rows, "clareza_L1"),
        "clareza_L2": mean(rows, "clareza_L2"),
        "clareza_L2_menos_L1": paired_difference(rows, "clareza"),
        "marca_atrapalha_nos_pares_com_marca": mean(marked, "marca_atrapalha"),
        "minutos_mediana_por_par": {
            "n": len(times),
            "mediana": statistics.median(times) if times else None,
        },
    }


def cuts(rows: list[dict]) -> dict:
    result = {"total": summarize(rows)}
    selections = {
        "dominio_internacoes": lambda row: row["dominio"] == "internacoes",
        "dominio_siconfi": lambda row: row["dominio"] == "siconfi",
        "L2_com_retencao": lambda row: row["L2_retidas"] > 0,
        "A_era_L1": lambda row: row["A_era"] == "L1",
        "A_era_L2": lambda row: row["A_era"] == "L2",
    }
    for name, keep in selections.items():
        result[name] = summarize([row for row in rows if keep(row)])
    return result


def report(title: str, summary: dict) -> str:
    def share(block: dict) -> str:
        parts = [
            f"{name} {value['n']} ({value['proporcao']:.0%})"
            for name, value in block.items()
            if isinstance(value, dict) and value["proporcao"] is not None
        ]
        blank = f"; em branco {block['em_branco']}" if block["em_branco"] else ""
        return (", ".join(parts) or "sem resposta") + f" [n={block['respondidos']}{blank}]"

    def avg(block: dict) -> str:
        return "sem resposta" if block["media"] is None else f"{block['media']} (n={block['n']})"

    total = summary["total"]
    lines = [
        f"== {title} ==",
        f"  Decidiria com: {share(total['decidir'])}",
        f"  Sabe dizer os números conferidos em: {share(total['conferidos'])}",
        (
            f"  Confiança (1-5): L1 {avg(total['confianca_L1'])}; "
            f"L2 {avg(total['confianca_L2'])}; "
            f"L2 menos L1 {avg(total['confianca_L2_menos_L1'])}"
        ),
        (
            f"  Clareza (1-5): L1 {avg(total['clareza_L1'])}; L2 {avg(total['clareza_L2'])}; "
            f"L2 menos L1 {avg(total['clareza_L2_menos_L1'])}"
        ),
        (
            "  Marca atrapalha (1-5, pares com marca): "
            f"{avg(total['marca_atrapalha_nos_pares_com_marca'])}"
        ),
        (
            f"  Tempo mediano por par (min): {total['minutos_mediana_por_par']['mediana']} "
            f"(n={total['minutos_mediana_por_par']['n']})"
        ),
    ]
    for name in (
        "dominio_internacoes",
        "dominio_siconfi",
        "L2_com_retencao",
        "A_era_L1",
        "A_era_L2",
    ):
        lines.append(f"  [{name}] decidiria com: {share(summary[name]['decidir'])}")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("folhas", nargs="+", type=Path)
    parser.add_argument("--saida", type=Path)
    arguments = parser.parse_args()
    key = json.loads(KEY_PATH.read_text(encoding="utf-8"))
    result: dict[str, object] = {"avaliadores": {}, "limite": "descritivo; poucos avaliadores"}
    pooled: list[dict] = []
    for index, path in enumerate(arguments.folhas, start=1):
        sheet = read_sheet(path)
        who = str(sheet.get("avaliador") or f"folha-{index}")
        rows = unblind(sheet, key)
        pooled += rows
        summary = cuts(rows)
        result["avaliadores"][who] = {  # type: ignore[index]
            "resumo": summary,
            "comentarios": {row["par"]: row["comentario"] for row in rows if row["comentario"]},
        }
        print(report(who, summary), end="\n\n")
    result["conjunto"] = cuts(pooled)
    print(report(f"conjunto ({len(arguments.folhas)} folhas)", result["conjunto"]))  # type: ignore[arg-type]
    print("\nAnálise descritiva. Poucos avaliadores, por conveniência: sem inferência.")
    if arguments.saida:
        arguments.saida.write_text(
            json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )


if __name__ == "__main__":
    main()
