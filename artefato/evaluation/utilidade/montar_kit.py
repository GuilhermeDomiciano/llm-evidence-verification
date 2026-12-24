"""Monta o kit cego de utilidade percebida (ver PROTOCOLO.md, escrito antes).

Lê as perguntas e os records.jsonl das duas rodadas sonnet-d137 (somente
leitura), sorteia com a semente do protocolo e grava kit/FOLHA.xlsx,
kit/FOLHA.json e gabarito/CHAVE.json. Rodar de dentro de artefato/:

    uv run python evaluation/utilidade/montar_kit.py
"""

import json
import math
import random
from pathlib import Path

SEED = 20261206
HERE = Path(__file__).resolve().parent
ARTEFATO = HERE.parents[1]
KIT = HERE / "kit"
GABARITO = HERE / "gabarito"
DOMAINS = {
    "internacoes": ("evaluation/questions/v1/questions.json", "v2-internacoes-sonnet-d137"),
    "siconfi": ("evaluation/questions/siconfi-v1/questions.json", "v2-siconfi-sonnet-d137"),
}
PER_DOMAIN = 10
MARK = "[não verificado]"
INK, MUTED, ACCENT, LINE = "1F2937", "6B7280", "2563EB", "E5E7EB"
SCALE = '"1,2,3,4,5"'
# (chave, pergunta, lista do menu)
FIELDS = (
    ("decidir", "Qual resposta você usaria para tomar uma decisão?", '"A,B,tanto faz"'),
    ("confianca_A", "Quanto confiaria na Resposta A para decidir? (1 nada, 5 totalmente)", SCALE),
    ("confianca_B", "Quanto confiaria na Resposta B para decidir? (1 nada, 5 totalmente)", SCALE),
    (
        "conferidos",
        "Em qual resposta você sabe dizer quais números foram conferidos?",
        '"A,B,nas duas,em nenhuma"',
    ),
    ("clareza_A", "Quão clara é a Resposta A? (1 confusa, 5 muito clara)", SCALE),
    ("clareza_B", "Quão clara é a Resposta B? (1 confusa, 5 muito clara)", SCALE),
    (
        "marca_atrapalha",
        f"A marca “{MARK}” atrapalha a leitura? (1 não atrapalha, 5 atrapalha muito)",
        '"1,2,3,4,5,sem marca"',
    ),
    ("inicio", "Hora de início deste par (HH:MM)", None),
    ("fim", "Hora de fim deste par (HH:MM)", None),
    ("comentario", "Comentário (opcional)", None),
)
STEPS = (
    "Cada bloco da aba “Avaliar” tem uma pergunta e duas respostas: Resposta A e Resposta B.",
    (
        "As duas respostas foram produzidas por sistemas diferentes para a mesma pergunta. "
        "Você não sabe qual é qual, e a ordem muda de um par para outro."
    ),
    "Anote a hora de início, leia a pergunta e as duas respostas, e responda aos campos do bloco.",
    (
        "Imagine que você precisa usar o número da resposta em um relatório ou em uma decisão "
        "de trabalho. Julgue pelo texto que está na tela, não pelo que você sabe do assunto."
    ),
    (
        f"Algumas respostas trazem a marca “{MARK}” depois de uma frase: o sistema está "
        "dizendo que não conseguiu conferir aquela frase contra a fonte."
    ),
    "Os símbolos **, ` e [n] fazem parte do texto como ele sai do sistema. Não são defeito da planilha.",
    "Não existe resposta certa. Faça sozinho, sem conversar com outros avaliadores.",
    "Não volte para mudar um par depois de passar para o seguinte.",
)


def quotas(sizes: dict[str, int], total: int) -> dict[str, int]:
    """Proporcional com maior resto; empate resolvido pela ordem alfabética."""
    population = sum(sizes.values())
    exact = {name: total * size / population for name, size in sizes.items()}
    result = {name: math.floor(value) for name, value in exact.items()}
    leftovers = sorted(sizes, key=lambda name: (-(exact[name] - result[name]), name))
    for name in leftovers[: total - sum(result.values())]:
        result[name] += 1
    return result


def draw(rng: random.Random) -> list[dict]:
    chosen = []
    for domain, (questions_path, round_name) in DOMAINS.items():
        questions = json.loads((ARTEFATO / questions_path).read_text(encoding="utf-8"))
        answerable = [q for q in questions if q["expected_claim_type"] == "supported"]
        assert all(q["category"] != "adversarial" for q in answerable)
        by_category: dict[str, list[dict]] = {}
        for question in answerable:
            by_category.setdefault(question["category"], []).append(question)
        quota = quotas({name: len(items) for name, items in by_category.items()}, PER_DOMAIN)
        records = {}
        path = ARTEFATO / "evaluation/runs" / round_name / "records.jsonl"
        for line in path.read_text(encoding="utf-8").splitlines():
            record = json.loads(line)
            if record["repetition"] == 1:
                records[(record["question_id"], record["condition"])] = record
        for category in sorted(by_category):
            by_id = {question["id"]: question for question in by_category[category]}
            for question_id in rng.sample(sorted(by_id), quota[category]):
                chosen.append(
                    {
                        "dominio": domain,
                        "rodada": round_name,
                        "categoria": category,
                        "question": by_id[question_id],
                        "L1": records[(question_id, "L1")],
                        "L2": records[(question_id, "L2")],
                    }
                )
    return chosen


def literal(cell):  # type: ignore[no-untyped-def]
    """Saída de modelo é dado: nunca deixar "=..." virar fórmula."""
    cell.data_type = "s"
    return cell


def text_height(text: str, width: int) -> float:
    lines = sum(max(1, math.ceil(len(part) / width)) for part in text.split("\n"))
    return 13.5 * (lines + 1)


def write_workbook(pairs: dict[str, dict], path: Path) -> None:
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.worksheet.datavalidation import DataValidation

    thin = Side(style="thin", color=LINE)
    box = Border(left=thin, right=thin, top=thin, bottom=thin)
    wrap = Alignment(wrap_text=True, vertical="top")
    book = Workbook()
    guide = book.active
    guide.title = "Comece aqui"
    guide.sheet_view.showGridLines = False
    for column, width in (("A", 3), ("B", 6), ("C", 115)):
        guide.column_dimensions[column].width = width
    guide["B2"] = "Qual resposta serve melhor para decidir?"
    guide["B2"].font = Font(size=20, bold=True, color=INK)
    guide["B3"] = (
        f"São {len(pairs)} pares de respostas sobre dados públicos de Palmas/TO "
        "(internações obstétricas e despesa do município). Leva de 40 a 60 minutos."
    )
    guide["B3"].font = Font(size=11, color=MUTED)
    guide.merge_cells("B3:C3")
    guide["B5"] = "Seu papel (ex.: avaliador-1):"
    guide["B5"].font = Font(bold=True, color=INK)
    guide.merge_cells("B5:C5")
    guide["B6"].border = box
    guide.merge_cells("B6:C6")
    guide["B8"] = "Como fazer"
    guide["B8"].font = Font(size=13, bold=True, color=INK)
    for offset, text in enumerate(STEPS):
        row = 9 + offset
        number = guide.cell(row, 2, offset + 1)
        number.font = Font(bold=True, color=ACCENT, size=12)
        number.alignment = Alignment(horizontal="right", vertical="top")
        guide.cell(row, 3, text).alignment = wrap
        guide.row_dimensions[row].height = 18 if len(text) < 115 else 34

    sheet = book.create_sheet("Avaliar")
    sheet.sheet_view.showGridLines = False
    width = 85
    for column, size in (("A", 7), ("B", width), ("C", width), ("D", 3)):
        sheet.column_dimensions[column].width = size
    sheet.column_dimensions["E"].hidden = True
    sheet["B1"] = "Avaliar: um bloco por par"
    sheet["B1"].font = Font(size=16, bold=True, color=INK)
    sheet.cell(2, 5, "chave")
    menus: dict[str, DataValidation] = {}
    answer_fill = PatternFill("solid", fgColor="EFF6FF")
    row = 3
    for name, pair in pairs.items():
        badge = sheet.cell(row, 1, name)
        badge.font = Font(bold=True, color="FFFFFF", size=12)
        badge.fill = PatternFill("solid", fgColor=ACCENT)
        badge.alignment = Alignment(horizontal="center", vertical="top")
        question = literal(sheet.cell(row, 2, f"Pergunta: {pair['pergunta']}"))
        question.font = Font(size=12, bold=True, color=INK)
        question.fill = PatternFill("solid", fgColor="DBEAFE")
        question.alignment = wrap
        sheet.merge_cells(start_row=row, start_column=2, end_row=row, end_column=3)
        sheet.row_dimensions[row].height = 34
        row += 1
        for column, title in ((2, "Resposta A"), (3, "Resposta B")):
            header = sheet.cell(row, column, title)
            header.font = Font(bold=True, color="FFFFFF")
            header.fill = PatternFill("solid", fgColor=INK)
            header.border = box
        row += 1
        # A altura máxima de uma linha é 409 pt: a resposta ocupa várias linhas mescladas.
        height = max(text_height(pair[key], width) for key in ("resposta_A", "resposta_B"))
        span = max(1, math.ceil(height / 400))
        for column, key in ((2, "resposta_A"), (3, "resposta_B")):
            cell = literal(sheet.cell(row, column, pair[key]))
            cell.font = Font(size=10, color=INK)
            cell.alignment = wrap
            for offset in range(span):
                sheet.cell(row + offset, column).border = box
            if span > 1:
                sheet.merge_cells(
                    start_row=row, start_column=column, end_row=row + span - 1, end_column=column
                )
        for offset in range(span):
            sheet.row_dimensions[row + offset].height = height / span
        row += span
        for field, label, options in FIELDS:
            prompt = sheet.cell(row, 2, label)
            prompt.font = Font(color=INK)
            prompt.alignment = Alignment(horizontal="right", vertical="top", wrap_text=True)
            answer = sheet.cell(row, 3)
            answer.border = box
            answer.fill = answer_fill
            answer.alignment = Alignment(horizontal="left", vertical="top", wrap_text=True)
            if options:
                if options not in menus:
                    menus[options] = DataValidation(type="list", formula1=options, allow_blank=True)
                    sheet.add_data_validation(menus[options])
                menus[options].add(answer)
            sheet.cell(row, 5, f"{name}|{field}")
            row += 1
        row += 2
    sheet.freeze_panes = "A3"
    book.save(path)


def main() -> None:
    assert (HERE / "PROTOCOLO.md").exists(), "o protocolo vem antes do sorteio"
    KIT.mkdir(exist_ok=True)
    GABARITO.mkdir(exist_ok=True)
    rng = random.Random(SEED)
    chosen = draw(rng)  # passo 1
    rng.shuffle(chosen)  # passo 2
    first_arm = ["L1"] * (len(chosen) // 2) + ["L2"] * (len(chosen) - len(chosen) // 2)
    rng.shuffle(first_arm)  # passo 3

    pairs: dict[str, dict] = {}
    key: dict[str, object] = {
        "semente": SEED,
        "montado_por": "evaluation/utilidade/montar_kit.py",
        "repeticao": 1,
        "pares": {},
    }
    for index, (item, arm_a) in enumerate(zip(chosen, first_arm, strict=True)):
        name = f"P{index + 1:02d}"
        arm_b = "L2" if arm_a == "L1" else "L1"
        l2 = item["L2"]
        assert item["L1"]["rendered_answer"].strip() and l2["rendered_answer"].strip()
        pairs[name] = {
            "pergunta": item["question"]["question"],
            "resposta_A": item[arm_a]["rendered_answer"].strip(),
            "resposta_B": item[arm_b]["rendered_answer"].strip(),
        }
        claims = l2["claims"]
        key["pares"][name] = {  # type: ignore[index]
            "A": arm_a,
            "B": arm_b,
            "dominio": item["dominio"],
            "rodada": item["rodada"],
            "categoria": item["categoria"],
            "question_id": item["question"]["id"],
            "run_id_L1": item["L1"]["run_id"],
            "run_id_L2": l2["run_id"],
            "L2_afirmacoes": len(claims),
            "L2_verificadas": sum(
                c["displayed"] and not c["marked_unverified"] and not c["blocked"] for c in claims
            ),
            "L2_marcadas": sum(c["marked_unverified"] for c in claims),
            "L2_retidas": sum(c["blocked"] for c in claims),
            "L2_tem_marca": MARK in l2["rendered_answer"],
            "L1_tem_marca": MARK in item["L1"]["rendered_answer"],
        }

    (GABARITO / "CHAVE.json").write_text(
        json.dumps(key, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    blank = {
        "avaliador": "",
        "pares": {
            name: {**pair, **{field: "" for field, _, _ in FIELDS}} for name, pair in pairs.items()
        },
    }
    (KIT / "FOLHA.json").write_text(
        json.dumps(blank, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    write_workbook(pairs, KIT / "FOLHA.xlsx")
    for name, entry in key["pares"].items():  # type: ignore[union-attr]
        print(
            name,
            entry["question_id"],
            entry["categoria"],
            "A=" + entry["A"],
            f"marcadas={entry['L2_marcadas']} retidas={entry['L2_retidas']}",
        )


if __name__ == "__main__":
    main()
