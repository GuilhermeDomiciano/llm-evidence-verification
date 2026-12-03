"""The author's labelling workbook for the real sample (D-139).

One block per sentence: the sentence, a label cell with a four-option menu, and
the source passages numbered below it. A first sheet explains the labels with
examples. The item id lives in a hidden column, so reading the labels back never
depends on the layout the author sees. Needs the optional group `labels`.
"""

from pathlib import Path

INK = "1F2937"
MUTED = "6B7280"
ACCENT = "2563EB"
LINE = "E5E7EB"
GUIDE_SHEET = "Comece aqui"
EXAMPLE_SHEET = "Exemplo"
LABEL_SHEET = "Rotular"
LABEL_COLUMN = 3
ITEM_COLUMN = 5

# (rótulo, fundo, tinta, quando usar, exemplo)
LABEL_GUIDE = (
    (
        "sustentada",
        "D1FAE5",
        "065F46",
        "Algum trecho diz isso (com outras palavras, tudo bem).",
        (
            "Frase: “O recorte exclui as despesas intraorçamentárias.”  "
            "Trecho: “Recorte: despesas exceto intraorçamentárias.”"
        ),
    ),
    (
        "contradita",
        "FEE2E2",
        "991B1B",
        "Algum trecho diz o contrário.",
        (
            "Frase: “O recorte inclui as intraorçamentárias.”  "
            "Trecho: “despesas exceto intraorçamentárias.”"
        ),
    ),
    (
        "sem base",
        "FEF3C7",
        "92400E",
        (
            "Nenhum trecho fala disso, nem a favor nem contra. Também toda frase que "
            "fala dos próprios trechos (“os trechos não mostram X”)."
        ),
        "Frase: “Isso limita a generalização.”  (opinião do modelo; nenhum trecho fala disso)",
    ),
    (
        "ininteligível",
        "E5E7EB",
        "374151",
        "Não dá pra entender o que a frase afirma.",
        "Frase cortada, só um título solto, ou lixo de formatação.",
    ),
)

_RECORTE = (
    "Fonte: Tesouro Nacional, API do SICONFI.",
    "Recorte: despesas por função, exceto intraorçamentárias.",
    "Os dados seguem a competência de processamento (mês em que a AIH foi processada).",
)

# (frase, trechos, rótulo, por quê) — inventados, só para mostrar como fica.
EXAMPLES = (
    (
        "O recorte deixa de fora as despesas intraorçamentárias.",
        _RECORTE,
        "sustentada",
        "O trecho [2] diz a mesma coisa com outras palavras (“exceto”). Basta um trecho.",
    ),
    (
        "As datas seguem o mês em que a AIH foi processada.",
        _RECORTE,
        "sustentada",
        "O trecho [3] confirma. Não importa que os outros trechos falem de outra coisa.",
    ),
    (
        "O recorte inclui as despesas intraorçamentárias.",
        _RECORTE,
        "contradita",
        "O trecho [2] diz “exceto intraorçamentárias”: o contrário da frase.",
    ),
    (
        "Esse recorte torna a análise mais confiável.",
        _RECORTE,
        "sem base",
        "Nenhum trecho fala de confiabilidade. É opinião do modelo.",
    ),
    (
        "Os trechos não mostram a despesa de cada secretaria.",
        _RECORTE,
        "sem base",
        "Frase que fala dos próprios trechos é sempre “sem base”, mesmo sendo verdade.",
    ),
    (
        "Não confirmo.",
        _RECORTE,
        "sem base",
        "O modelo falando de si. Nenhum trecho confirma isso: “sem base”.",
    ),
    (
        "Limitações:",
        _RECORTE,
        "ininteligível",
        "Só um título solto. Não afirma nada.",
    ),
    (
        "Recorte: e as / ver acima",
        _RECORTE,
        "ininteligível",
        "Não dá para saber o que a frase afirma.",
    ),
)

STEPS = (
    "Olhe a aba “Exemplo”: 8 frases já rotuladas, com o porquê de cada rótulo.",
    "Vá para a aba “Rotular”. Cada bloco é uma frase.",
    (
        "Leia a frase (faixa azul). Se ela depende do que veio antes (“esses anos”), "
        "a pergunta e as frases anteriores aparecem em cinza logo abaixo. Depois leia "
        "os trechos numerados."
    ),
    "Escolha o rótulo na célula “Seu rótulo” (menu de 4 opções).",
    "Julgue só pelos trechos, não pelo que você sabe de Palmas ou do SUS.",
    (
        "Basta UM trecho confirmar para ser “sustentada”. "
        "Na dúvida entre sustentada e sem base, escolha “sem base”."
    ),
    (
        "Frase que fala dos próprios trechos ou do próprio modelo (“os trechos não "
        "mostram X”, “Não confirmo.”) é sempre “sem base”. Título solto "
        "(“Limitações:”) é “ininteligível”."
    ),
    (
        "Frase de duas partes (um fato + “as evidências não informam…”): só é "
        "“sustentada” se TODA a frase estiver nos trechos. Senão, “sem base”."
    ),
    "Não volte para mudar rótulos depois de entregar: a planilha é congelada.",
)


def _literal(cell):  # type: ignore[no-untyped-def]
    """Model output and source text are data: never let "=..." become a formula."""
    cell.data_type = "s"
    return cell


def _block(  # type: ignore[no-untyped-def]
    sheet,
    row: int,
    number: int,
    claim: str,
    premises: list,  # type: ignore[type-arg]
    question: str = "",
    before: list[str] | None = None,
) -> int:
    """One sentence block (badge, sentence, label cell, numbered passages); returns the next row."""
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

    thin = Side(style="thin", color=LINE)
    box = Border(left=thin, right=thin, top=thin, bottom=thin)
    accent = Side(style="medium", color=ACCENT)
    wrap = Alignment(wrap_text=True, vertical="top")
    badge = sheet.cell(row, 1, number)
    badge.font = Font(bold=True, color="FFFFFF", size=12)
    badge.fill = PatternFill("solid", fgColor=ACCENT)
    badge.alignment = Alignment(horizontal="center", vertical="top")
    text = _literal(sheet.cell(row, 2, claim))
    text.font = Font(size=12, bold=True, color=INK)
    text.fill = PatternFill("solid", fgColor="DBEAFE")
    for column in (2, 3, 4):
        sheet.cell(row, column).alignment = wrap
        sheet.cell(row, column).border = box
    sheet.cell(row, LABEL_COLUMN).border = Border(
        left=accent, right=accent, top=accent, bottom=accent
    )
    sheet.row_dimensions[row].height = max(22, 16 * (1 + len(claim) // 90))
    row += 1
    for title, value in (
        ("Pergunta", question),
        ("Antes desta frase, o modelo disse", " ".join(before or [])),
    ):
        if value:
            context = _literal(sheet.cell(row, 2, f"{title}: {value}"))
            context.font = Font(size=10, italic=True, color=MUTED)
            context.alignment = wrap
            sheet.row_dimensions[row].height = max(15, 14 * (1 + len(value) // 100))
            row += 1
    caption = sheet.cell(row, 2, f"Trechos da fonte ({len(premises)}) — basta um confirmar")
    caption.font = Font(size=9, bold=True, color=MUTED)
    row += 1
    for index, premise in enumerate(premises, start=1):
        marker = sheet.cell(row, 1, f"[{index}]")
        marker.font = Font(color=MUTED, size=9)
        marker.alignment = Alignment(horizontal="right", vertical="top")
        passage = str(premise["text"]) if isinstance(premise, dict) else str(premise)
        cell = _literal(sheet.cell(row, 2, passage))
        cell.font = Font(size=10, color="374151")
        cell.alignment = wrap
        sheet.row_dimensions[row].height = max(15, 14 * (1 + len(passage) // 105))
        row += 1
    return row + 2


def _example_sheet(book) -> None:  # type: ignore[no-untyped-def]
    from openpyxl.styles import Alignment, Font, PatternFill

    colours = {name: (fill, ink) for name, fill, ink, *_ in LABEL_GUIDE}
    sheet = book.create_sheet(EXAMPLE_SHEET)
    sheet.sheet_view.showGridLines = False
    for column, width in (("A", 6), ("B", 80), ("C", 18), ("D", 55)):
        sheet.column_dimensions[column].width = width
    sheet["B1"] = "Exemplo — assim fica uma planilha preenchida"
    sheet["B1"].font = Font(size=16, bold=True, color=INK)
    sheet["B2"] = "Frases inventadas, só para mostrar. Aqui não precisa preencher nada."
    sheet["B2"].font = Font(italic=True, color=MUTED)
    sheet["C3"] = "Rótulo escolhido"
    sheet["D3"] = "Por quê"
    for ref in ("C3", "D3"):
        sheet[ref].font = Font(bold=True, color=MUTED)
    row = 4
    for number, (claim, passages, label, reason) in enumerate(EXAMPLES, start=1):
        first = row
        row = _block(sheet, row, number, claim, list(passages))
        fill, ink = colours[label]
        chosen = _literal(sheet.cell(first, LABEL_COLUMN, label))
        chosen.fill = PatternFill("solid", fgColor=fill)
        chosen.font = Font(bold=True, color=ink)
        why = _literal(sheet.cell(first, 4, reason))
        why.font = Font(italic=True, color=INK)
        why.alignment = Alignment(wrap_text=True, vertical="top")
        sheet.row_dimensions[first].height = max(sheet.row_dimensions[first].height or 0, 34)


def write_workbook(items: list[dict[str, object]], path: Path) -> None:
    from openpyxl import Workbook
    from openpyxl.formatting.rule import FormulaRule
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.worksheet.datavalidation import DataValidation

    thin = Side(style="thin", color=LINE)
    box = Border(left=thin, right=thin, top=thin, bottom=thin)
    Side(style="medium", color=ACCENT)
    wrap = Alignment(wrap_text=True, vertical="top")

    book = Workbook()
    guide = book.active
    guide.title = GUIDE_SHEET
    guide.sheet_view.showGridLines = False
    for column, width in (("A", 3), ("B", 18), ("C", 55), ("D", 70)):
        guide.column_dimensions[column].width = width
    guide["B2"] = "Rotulagem da amostra real"
    guide["B2"].font = Font(size=20, bold=True, color=INK)
    guide["B3"] = (
        "Você vai ler frases que um modelo escreveu e dizer se os trechos da fonte "
        "confirmam cada uma. Não existe resposta certa “do sistema”: vale o seu julgamento."
    )
    guide["B3"].font = Font(size=11, color=MUTED)
    guide["B3"].alignment = Alignment(wrap_text=True)
    guide.merge_cells("B3:D3")
    guide.row_dimensions[3].height = 32
    guide["B5"] = "Como fazer"
    guide["B5"].font = Font(size=13, bold=True, color=INK)
    for offset, text in enumerate(STEPS):
        row = 6 + offset
        number = guide.cell(row, 2, offset + 1)
        number.font = Font(bold=True, color=ACCENT, size=12)
        number.alignment = Alignment(horizontal="right", vertical="top")
        guide.cell(row, 3, text).alignment = wrap
        guide.merge_cells(start_row=row, start_column=3, end_row=row, end_column=4)
        guide.row_dimensions[row].height = 20 if len(text) < 90 else 34
    start = 6 + len(STEPS) + 1
    guide.cell(start, 2, "Os 4 rótulos").font = Font(size=13, bold=True, color=INK)
    for column, title in zip((2, 3, 4), ("Rótulo", "Quando usar", "Exemplo"), strict=True):
        cell = guide.cell(start + 1, column, title)
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor=INK)
        cell.border = box
    for offset, (name, fill, ink, when, example) in enumerate(LABEL_GUIDE):
        row = start + 2 + offset
        guide.cell(row, 2, name).font = Font(bold=True, color=ink)
        guide.cell(row, 2).fill = PatternFill("solid", fgColor=fill)
        guide.cell(row, 3, when)
        guide.cell(row, 4, example).font = Font(italic=True, color=MUTED)
        for column in (2, 3, 4):
            guide.cell(row, column).alignment = wrap
            guide.cell(row, column).border = box
        guide.row_dimensions[row].height = 48

    _example_sheet(book)
    sheet = book.create_sheet(LABEL_SHEET)
    sheet.sheet_view.showGridLines = False
    for column, width in (("A", 6), ("B", 95), ("C", 18), ("D", 30)):
        sheet.column_dimensions[column].width = width
    sheet.column_dimensions["E"].hidden = True
    sentence_rows: list[int] = []
    row = 4
    for number, item in enumerate(items, start=1):
        sentence_rows.append(row)
        row = _block(
            sheet,
            row,
            number,
            str(item["claim"]),
            list(item["premises"]),  # type: ignore[call-overload]
            str(item.get("question", "")),
            [str(text) for text in item.get("before", [])],  # type: ignore[attr-defined]
        )
        _literal(sheet.cell(sentence_rows[-1], ITEM_COLUMN, str(item["item_id"])))

    sheet["B1"] = "Rotular — uma frase por bloco"
    sheet["B1"].font = Font(size=16, bold=True, color=INK)
    sheet["C1"] = "Seu rótulo"
    sheet["D1"] = "Observação (opcional)"
    for ref in ("C1", "D1"):
        sheet[ref].font = Font(bold=True, color=MUTED)
    counted = "+".join(f"COUNTA(C{r})" for r in sentence_rows) or "0"
    sheet["B2"] = f'="Feitas: "&({counted})&" de {len(items)}"'
    sheet["B2"].font = Font(bold=True, color=ACCENT)
    sheet.freeze_panes = "A4"

    menu = DataValidation(
        type="list",
        formula1='"' + ",".join(name for name, *_ in LABEL_GUIDE) + '"',
        allow_blank=True,
        showErrorMessage=True,
        errorTitle="Rótulo inválido",
        error="Escolha um dos 4 rótulos do menu.",
        showInputMessage=True,
        promptTitle="Seu rótulo",
        prompt="sustentada · contradita · sem base · ininteligível",
    )
    sheet.add_data_validation(menu)
    for sentence_row in sentence_rows:
        ref = f"C{sentence_row}"
        menu.add(ref)
        for name, fill, ink, *_ in LABEL_GUIDE:
            sheet.conditional_formatting.add(
                ref,
                FormulaRule(
                    formula=[f'{ref}="{name}"'],
                    fill=PatternFill("solid", fgColor=fill),
                    font=Font(bold=True, color=ink),
                ),
            )
    book.active = 0
    path.parent.mkdir(parents=True, exist_ok=True)
    book.save(path)


def read_workbook(path: Path) -> list[dict[str, str]]:
    """(item_id, label) per sentence block, in sheet order; the label as typed."""
    from openpyxl import load_workbook

    sheet = load_workbook(path, read_only=True)[LABEL_SHEET]
    rows = []
    for values in sheet.iter_rows(min_row=4, values_only=True):
        item_id = values[ITEM_COLUMN - 1] if len(values) >= ITEM_COLUMN else None
        if item_id:
            label = values[LABEL_COLUMN - 1]
            rows.append({"item_id": str(item_id), "label": "" if label is None else str(label)})
    return rows
