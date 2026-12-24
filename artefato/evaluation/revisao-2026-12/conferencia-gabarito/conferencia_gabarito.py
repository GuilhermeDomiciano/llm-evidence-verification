"""Conferência independente e cega do gabarito do domínio 1 (internações), refeita no TabNet.

Dois passos (a partir de artefato/):

  uv run python evaluation/revisao-2026-12/conferencia-gabarito/conferencia_gabarito.py gerar
      Sorteia 10 perguntas não adversariais do domínio de internações (semente 2026,
      estratificado pelo tipo de consulta: 3 totais anuais, 1 total mensal, 3 diferenças
      entre anos, 3 contagens por faixa etária), grava a planilha cega
      `conferencia-gabarito.xlsx` (sem a resposta do autor) e guarda a chave em
      `conferencia-gabarito.chave.json`.

  uv run python evaluation/revisao-2026-12/conferencia-gabarito/conferencia_gabarito.py comparar [planilha.xlsx]
      Lê a planilha preenchida pelo conferente e imprime, item a item, a concordância com o
      gabarito (exata e com tolerância) e com o valor que o TabNet devolveu em 03/12/2026.

A planilha não mostra o gabarito: o conferente recalcula sem ver a resposta do autor.

Por que tolerância. O corpus veio dos microdados RD do Tocantins (arquivos RDTO), que só
trazem internações em hospitais do TO. O TabNet "por local de residência" soma também as
residentes de Palmas internadas em outras UFs, e reflete reprocessamentos. Em 03/12/2026 os
totais anuais do TabNet ficaram 3 a 43 internações acima do gabarito (até 1,0%), e as 50
perguntas não adversariais divergiram no máximo 1,7% da base (AGE-011: 662 contra 651).
A tolerância (2% da base, mínimo 3 internações) foi fixada depois dessa medição, para
separar diferença estrutural de erro; por isso o relatório também mostra a concordância
exata com o gabarito e com o TabNet de 03/12/2026, sem tolerância.
"""

from __future__ import annotations

import csv
import html
import json
import math
import random
import re
import sys
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill

AQUI = Path(__file__).resolve().parent
EVAL = AQUI.parents[1]
PERGUNTAS = EVAL / "questions" / "v1" / "questions.json"
GABARITO = EVAL / "gold" / "v1" / "gold.csv"
TABNET = AQUI / "tabnet-2026-12-03.json"
PLANILHA = AQUI / "conferencia-gabarito.xlsx"
CHAVE = AQUI / "conferencia-gabarito.chave.json"
SEMENTE = 2026
# Alocação proporcional por maior resto: 16, 4, 15 e 15 perguntas -> 3, 1, 3, 3.
ESTRATOS = [("annual_total", 3), ("monthly_total", 1), ("annual_difference", 3), ("age_count", 3)]
TOL_REL, TOL_MIN = 0.02, 3

MESES = ["Janeiro", "Fevereiro", "Março", "Abril", "Maio", "Junho", "Julho", "Agosto",
         "Setembro", "Outubro", "Novembro", "Dezembro"]
MES_CURTO = ["Jan", "Fev", "Mar", "Abr", "Mai", "Jun", "Jul", "Ago", "Set", "Out", "Nov", "Dez"]

# Faixa do corpus -> colunas da "Faixa Etária 2" do TabNet que somam essa faixa.
FAIXAS = {
    "< 10": ["Menor 1 ano", "1 a 4 anos", "5 a 9 anos"],
    "10-14 (adolesc. precoce)": ["10 a 14 anos"],
    "15-19 (adolescente)": ["15 a 19 anos"],
    "20-24": ["20 a 24 anos"],
    "25-29": ["25 a 29 anos"],
    "30-34": ["30 a 34 anos"],
    "35-39 (idade avançada)": ["35 a 39 anos"],
    "40-49 (idade avançada)": ["40 a 44 anos", "45 a 49 anos"],
    "50+": ["50 a 54 anos", "55 a 59 anos", "60 a 64 anos", "65 a 69 anos", "70 a 74 anos",
            "75 a 79 anos", "80 anos e mais"],
}

COMUM = ("Filtros: Município = 172100 PALMAS; Capítulo CID-10 = XV. Gravidez parto e puerpério; "
         "Conteúdo = Internações.")


def _gabarito() -> dict[str, int]:
    """Valor numérico do gabarito; 'Não há registro' vale 0 internações."""
    out = {}
    for r in csv.DictReader(GABARITO.open(encoding="utf-8")):
        m = re.match(r"-?\d+", r["reference_answer"])
        out[r["question_id"]] = int(m.group()) if m else 0
    return out


def _tabela(texto: str) -> list[list[str]]:
    linhas = [l for l in html.unescape(texto).splitlines() if l.startswith('"')]
    return [[c.strip().strip('"') for c in l.split(";")] for l in linhas]


def _tabnet() -> tuple[dict, dict, dict]:
    t = json.loads(TABNET.read_text(encoding="utf-8"))["tabelas"]
    anual = {int(r[0]): int(r[1]) for r in _tabela(t["A_anual"]["texto"])[1:] if r[0].isdigit()}
    mensal = {}
    for r in _tabela(t["C_mensal"]["texto"])[1:]:
        m = re.match(r"\.\.(\S+)/(\d{4})", r[0])
        if m:
            mensal[(int(m.group(2)), MESES.index(m.group(1)) + 1)] = int(r[1])
    fx = _tabela(t["B_anual_faixa"]["texto"])
    faixa = {}
    for r in fx[1:]:
        if r[0].isdigit():
            cel = {h: (0 if v == "-" else int(v)) for h, v in zip(fx[0][1:], r[1:])}
            for nome, cols in FAIXAS.items():
                faixa[(int(r[0]), nome)] = sum(cel.get(c, 0) for c in cols)
    return anual, mensal, faixa


def _instrucao(q: dict) -> str:
    p, k = q["parameters"], q["query_kind"]
    if k == "annual_total":
        return (f"TABELA A. Leia a linha \"{p['year']}\", coluna Internações. {COMUM}")
    if k == "monthly_total":
        y, m = p["year"], p["month"]
        return (f"TABELA C de {y} (Linha = Ano/mês processamento; Períodos = Jan/{y} a Dez/{y}). "
                f"Leia a linha \"..{MESES[m - 1]}/{y}\". {COMUM} "
                f"Palmas aqui é o município de RESIDÊNCIA e o mês é o de PROCESSAMENTO.")
    if k == "annual_difference":
        a, b = p["left_year"], p["right_year"]
        return (f"TABELA A. Anote o valor de {b} MENOS o valor de {a} (o ano mais recente menos o "
                f"mais antigo; se {b} for menor, o resultado é negativo, escreva com o sinal -). {COMUM}")
    if k == "age_count":
        cols = FAIXAS[p["age"]]
        if len(cols) == 1:
            ler = f"a coluna \"{cols[0]}\""
        else:
            ler = "a SOMA das colunas " + " + ".join(f"\"{c}\"" for c in cols)
            ler += " (coluna que não aparecer ou célula com \"-\" vale 0)"
        return (f"TABELA B. Linha \"{p['year']}\", {ler}. Não use a coluna Total. {COMUM}")
    raise ValueError(k)


def _base(q: dict, gab: int, anual_gab: dict[int, int]) -> int:
    if q["query_kind"] == "annual_difference":
        p = q["parameters"]
        return max(anual_gab[p["left_year"]], anual_gab[p["right_year"]])
    return abs(gab)


def sortear() -> list[dict]:
    qs = json.loads(PERGUNTAS.read_text(encoding="utf-8"))
    rng = random.Random(SEMENTE)
    amostra = []
    for kind, n in ESTRATOS:
        ids = sorted(q["id"] for q in qs if q["query_kind"] == kind)
        escolhidos = rng.sample(ids, n)
        amostra += [q for i in sorted(escolhidos) for q in qs if q["id"] == i]
    return amostra


def gerar() -> None:
    amostra = sortear()
    gab = _gabarito()
    qs = json.loads(PERGUNTAS.read_text(encoding="utf-8"))
    anual_gab = {q["parameters"]["year"]: gab[q["id"]] for q in qs if q["query_kind"] == "annual_total"}
    anual, mensal, faixa = _tabnet()

    wb = Workbook()
    ws = wb.active
    ws.title = "Conferência"
    ws.append(["Nº", "Pergunta (como o leitor leria)", "Como achar no TabNet",
               "Valor encontrado", "Observação"])
    for c in ws[1]:
        c.font = Font(bold=True)
        c.fill = PatternFill("solid", fgColor="DDDDDD")
    chave = []
    for i, q in enumerate(amostra, start=1):
        ws.append([i, q["question"], _instrucao(q), None, None])
        p, k = q["parameters"], q["query_kind"]
        tab = (anual[p["year"]] if k == "annual_total"
               else mensal[(p["year"], p["month"])] if k == "monthly_total"
               else anual[p["right_year"]] - anual[p["left_year"]] if k == "annual_difference"
               else faixa[(p["year"], p["age"])])
        base = _base(q, gab[q["id"]], anual_gab)
        chave.append({
            "n": i, "question_id": q["id"], "query_kind": k, "parameters": p,
            "gabarito": gab[q["id"]],
            "tabnet_2026_12_03": tab,
            "base_tolerancia": base,
            "tolerancia": max(TOL_MIN, math.ceil(TOL_REL * base)),
        })
    for col, largura in zip("ABCDE", (5, 48, 70, 18, 40)):
        ws.column_dimensions[col].width = largura
    for linha in ws.iter_rows():
        for c in linha:
            c.alignment = Alignment(wrap_text=True, vertical="top")
    ws.freeze_panes = "A2"

    ws2 = wb.create_sheet("Comece aqui")
    for texto in (
        "CONFERÊNCIA DE GABARITO: leia o arquivo INSTRUCOES antes de começar.",
        "",
        "1. Para cada linha da aba Conferência, monte a tabela indicada no TabNet e escreva o número na coluna D (Valor encontrado).",
        "2. Escreva só o número, sem ponto de milhar: 1234, e não 1.234. Diferença negativa leva o sinal: -56.",
        "3. Célula com \"-\" no TabNet quer dizer zero. Coluna que não aparece também vale zero.",
        "4. Leitura cega: você não vê a resposta do autor, e não deve pedir, procurar nem adivinhar.",
        "5. Não use IA (ChatGPT, Gemini, Claude, Copilot etc.) para achar, somar ou conferir valores.",
        "6. Não converse com o autor sobre os valores até devolver a planilha. Dúvida sobre o TabNet: anote em Observação e siga o seu melhor entendimento.",
        "7. Se fizer uma conta (soma ou diferença), escreva a conta em Observação, por exemplo: 1500 - 1380.",
        "8. Se o TabNet estiver fora do ar ou uma opção tiver outro nome, siga a seção 7 das instruções e anote em Observação.",
        "9. Anote na Observação da linha 1 a data e a hora da consulta.",
        "10. Ao terminar, salve com o seu nome no arquivo (conferencia-gabarito-SEUNOME.xlsx) e devolva ao autor.",
        "",
        "Filtros comuns a todas as tabelas: Município = 172100 PALMAS; Capítulo CID-10 = XV. Gravidez parto e puerpério; Conteúdo = Internações.",
        "TABELA A: Linha = Ano processamento; Coluna = Não ativa; Períodos = Jan/2008 a Dez/2025.",
        "TABELA B: Linha = Ano processamento; Coluna = Faixa Etária 2; Períodos = Jan/2008 a Dez/2025.",
        "TABELA C: Linha = Ano/mês processamento; Coluna = Não ativa; Períodos = os 12 meses do ano pedido.",
    ):
        ws2.append([texto])
    ws2.column_dimensions["A"].width = 130
    for linha in ws2.iter_rows():
        for c in linha:
            c.alignment = Alignment(wrap_text=True, vertical="top")
    ws2["A1"].font = Font(bold=True)
    wb.move_sheet("Comece aqui", offset=-1)
    wb.active = 0
    wb.save(PLANILHA)
    CHAVE.write_text(json.dumps({
        "semente": SEMENTE,
        "estratos": dict(ESTRATOS),
        "tolerancia": f"max({TOL_MIN}, ceil({TOL_REL} x base)); base = |gabarito| ou, na diferença, o maior dos dois totais anuais do gabarito",
        "itens": chave,
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"planilha: {PLANILHA} ({len(amostra)} perguntas); chave guardada em {CHAVE.name}")
    for c in chave:
        print(f"  {c['n']:>2} {c['question_id']} {c['query_kind']}")


def _numero(valor) -> int | None:
    if valor is None:
        return None
    if isinstance(valor, (int, float)):
        return int(round(valor))
    v = str(valor).strip().replace("−", "-").replace("–", "-").replace(" ", "")
    if v in ("-", "0", "zero"):
        return 0
    v = v.replace(".", "").replace(",", "")
    return int(v) if re.fullmatch(r"-?\d+", v) else None


def comparar() -> None:
    planilha = Path(sys.argv[2]) if len(sys.argv) > 2 else PLANILHA
    chave = {c["n"]: c for c in json.loads(CHAVE.read_text(encoding="utf-8"))["itens"]}
    ws = load_workbook(planilha)["Conferência"]
    exato = tol = tabnet = n = 0
    print(f"{'Nº':>2} {'pergunta':<8} {'conferente':>10} {'gabarito':>9} {'dif':>5} {'tol':>4} "
          f"{'TabNet 03/12':>12}  resultado")
    for linha in ws.iter_rows(min_row=2, values_only=True):
        i, achado, obs = linha[0], _numero(linha[3]), linha[4]
        if i is None or i not in chave:
            continue
        c = chave[i]
        if achado is None:
            print(f"{i:>2} {c['question_id']:<8} {'(vazio)':>10} {c['gabarito']:>9}   -- sem valor legível: {linha[3]!r}")
            continue
        n += 1
        dif = achado - c["gabarito"]
        e, t, tb = dif == 0, abs(dif) <= c["tolerancia"], achado == c["tabnet_2026_12_03"]
        exato += e
        tol += t
        tabnet += tb
        res = "exato" if e else "dentro da tolerância" if t else "FORA DA TOLERÂNCIA"
        res += "; igual ao TabNet de 03/12" if tb else "; difere do TabNet de 03/12"
        print(f"{i:>2} {c['question_id']:<8} {achado:>10} {c['gabarito']:>9} {dif:>+5} {c['tolerancia']:>4} "
              f"{c['tabnet_2026_12_03']:>12}  {res}" + (f"  [obs: {obs}]" if obs else ""))
    print(f"\nconcordância exata com o gabarito: {exato}/{n}")
    print(f"concordância com tolerância:       {tol}/{n}")
    print(f"igual ao TabNet de 03/12/2026:     {tabnet}/{n}")


if __name__ == "__main__":
    {"gerar": gerar, "comparar": comparar}[sys.argv[1] if len(sys.argv) > 1 else "gerar"]()
