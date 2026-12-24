"""Monta a folha cega de julgamento das discordâncias (protocolo, seção 8).

Uso (dentro de artefato/):
    uv run python evaluation/regua-independente/leitura-humana/julgamento/montar.py

Entrada: discordancias-leitura.json (saída de gabarito/corrigir.py --json,
copiada para cá depois dos três lotes). Uma linha por ocorrência primária.

Cegamento: o julgador vê o trecho e duas leituras, "leitura 1" e "leitura 2",
sem saber qual é a da régua B e qual é a do leitor. A ordem é sorteada por
ocorrência (semente fixa). A correspondência fica em CHAVE-JULGAMENTO.json,
que não vai para o julgador.
"""

from __future__ import annotations

import json
import random
from decimal import Decimal
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

AQUI = Path(__file__).resolve().parent
SEMENTE = 20261207
OPCOES = ["leitura 1 certa", "leitura 2 certa", "as duas erradas", "não dá para decidir"]


def frase(leitura: str) -> str:
    """'valor medido = 17129816.09' -> 'é valor medido: 17.129.816,09'."""
    if not leitura.startswith("valor medido"):
        return "não é valor medido"
    bruto = leitura.split("=", 1)[1].strip()
    d = Decimal(bruto)
    inteiro, _, frac = f"{d:f}".partition(".")
    inteiro = f"{int(inteiro):,}".replace(",", ".")
    return f"é valor medido: {inteiro}" + (f",{frac}" if frac else "")


def main() -> int:
    dados = json.loads((AQUI / "discordancias-leitura.json").read_text(encoding="utf-8"))
    prim = [x for x in dados["discordancias"] if x["primaria"]]
    prim.sort(key=lambda x: x["id"])
    rng = random.Random(SEMENTE)
    chave = {}

    wb = Workbook()
    ini = wb.active
    ini.title = "Comece aqui"
    texto = [
        "Julgamento de leituras de números",
        f"São {len(prim)} linhas. Em cada uma, um número de uma resposta está entre ⟦ e ⟧, e duas leituras dele discordam.",
        "Para cada linha, diga qual leitura está certa, segundo a regra abaixo. Não importa quem fez cada leitura.",
        "",
        "Regra (a mesma que os leitores receberam):",
        "• É valor medido: uma quantidade que a resposta afirma sobre os dados (internações, reais, soma, diferença, porcentagem, média).",
        "• Não é valor medido: o número só identifica ou numera algo (ano, data, citação [12], item de lista, lei, código, função 16, ordinal, nome de arquivo).",
        "• O valor é o número completo como ele vale: '165,79 milhões' vale 165.790.000.",
        "",
        "Opções:",
        "• leitura 1 certa / leitura 2 certa",
        "• as duas erradas: nenhuma das duas lê o número como ele vale",
        "• não dá para decidir: o texto permite mais de uma leitura razoável (por exemplo, número malformado)",
        "",
        "Faça sozinho, sem conversar com outro julgador. Use a coluna de comentário sempre que tiver dúvida.",
        "Seu papel (ex.: julgador-1):",
    ]
    for i, t in enumerate(texto, 1):
        ini.cell(i, 2, t).alignment = Alignment(wrap_text=True)
    ini["B1"].font = Font(bold=True, size=14)
    ini.cell(len(texto) + 1, 2).fill = PatternFill("solid", fgColor="FFF2CC")
    ini.column_dimensions["B"].width = 120

    ws = wb.create_sheet("Julgar")
    cab = ["linha", "trecho", "leitura 1", "leitura 2", "qual está certa?", "comentário"]
    for j, c in enumerate(cab, 1):
        ws.cell(1, j, c).font = Font(bold=True)
    dv = DataValidation(type="list", formula1='"' + ",".join(OPCOES) + '"', allow_blank=True)
    ws.add_data_validation(dv)
    for i, x in enumerate(prim, 2):
        regua, leitor = frase(x["regua_b"]), frase(x["leitor_diz"])
        regua_primeiro = rng.random() < 0.5
        l1, l2 = (regua, leitor) if regua_primeiro else (leitor, regua)
        chave[x["id"]] = {"regua_b_e": 1 if regua_primeiro else 2, "estrato": x["estrato"],
                          "leitor": x["leitor"], "motivo": x["motivo"], "regua_b": x["regua_b"],
                          "leitor_diz": x["leitor_diz"], "observacao_leitor": x["observacao"]}
        for j, v in enumerate([x["id"], x["trecho"], l1, l2, None, None], 1):
            ws.cell(i, j, v).alignment = Alignment(wrap_text=True, vertical="top")
        ws.cell(i, 5).fill = PatternFill("solid", fgColor="FFF2CC")
        dv.add(ws.cell(i, 5))
    for col, w in zip("ABCDEF", [8, 90, 28, 28, 22, 40]):
        ws.column_dimensions[col].width = w
    ws.freeze_panes = "A2"

    wb.save(AQUI / "JULGAR.xlsx")
    (AQUI / "CHAVE-JULGAMENTO.json").write_text(
        json.dumps({"semente": SEMENTE, "opcoes": OPCOES, "itens": chave}, ensure_ascii=False, indent=1),
        encoding="utf-8")
    print(f"{len(prim)} linhas -> JULGAR.xlsx; chave em CHAVE-JULGAMENTO.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
