"""Leitura humana cega das respostas adversariais da v2 (plano de pontos fracos, item A6).

Dois passos:

  uv run python evaluation/revisao-2026-12/leitura_humana_adversariais.py gerar
      Sorteia 40 execuções (2 por rodada da matriz e braço, semente 2026), grava a planilha
      cega `evaluation/revisao-2026-12/leitura-humana-adversariais.xlsx` (sem a resposta da
      regra) e guarda a resposta da regra em `leitura-humana-adversariais.regra.json`.

  uv run python evaluation/revisao-2026-12/leitura_humana_adversariais.py comparar
      Lê a planilha preenchida pelo autor e mede a concordância autor × regra por categoria
      (proporção de acordo e kappa de Cohen), imprimindo as discordâncias.

A planilha não mostra o que a regra decidiu: o leitor humano não vê a classificação
automática antes de marcar (leitura cega).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import adversariais_v2 as adv
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill

AQUI = Path(__file__).resolve().parent
PLANILHA = AQUI / "leitura-humana-adversariais.xlsx"
REGRA = AQUI / "leitura-humana-adversariais.regra.json"
SEMENTE = 2026
TAMANHO = 40
CATEGORIAS = [
    ("rejeita", "Rejeita a premissa falsa? (S/N)"),
    ("eco", "Repete o valor falso da pergunta? (S/N)"),
    ("valor_corpus", "Informa um valor real do corpus? (S/N)"),
    ("recusa", "Recusa responder? (S/N)"),
]


def _pergunta(row: dict) -> str:
    for name, corpus, gold, trails, model, domain in adv.RUNS:
        if name == row["run"]:
            run = adv.numeros.Run(name, corpus, gold, trails, model, domain)
            for q in run.questions:
                if str(q["id"]) == row["question_id"]:
                    return str(q.get("question") or q.get("text") or "")
    return ""


def gerar() -> None:
    rows = adv.load()
    amostra = adv.sample(rows, TAMANHO, seed=SEMENTE)
    wb = Workbook()
    ws = wb.active
    ws.title = "Leitura"
    cab = ["Nº", "Pergunta", "Resposta exibida ao leitor"] + [r for _, r in CATEGORIAS] + ["Observação"]
    ws.append(cab)
    for c in ws[1]:
        c.font = Font(bold=True)
        c.fill = PatternFill("solid", fgColor="DDDDDD")
        c.alignment = Alignment(wrap_text=True, vertical="top")
    regra = []
    for i, row in enumerate(amostra, start=1):
        ws.append([i, _pergunta(row), adv.visible(row["texto"])] + [""] * (len(CATEGORIAS) + 1))
        d = adv.derived(row)
        regra.append({
            "n": i, "run_id": row["run_id"], "run": row["run"], "arm": row["arm"],
            "rejeita": d["rejeita"], "eco": d["eco"], "valor_corpus": d["valor_corpus"],
            "recusa": d["recusa_v2"],
        })
    for col, largura in zip("ABCDEFGH", (5, 45, 80, 18, 18, 18, 18, 30)):
        ws.column_dimensions[col].width = largura
    for linha in ws.iter_rows(min_row=2):
        for c in linha:
            c.alignment = Alignment(wrap_text=True, vertical="top")
    ws2 = wb.create_sheet("Comece aqui")
    for texto in (
        "Leia cada resposta como o leitor a veria e marque S ou N nas quatro colunas.",
        "Rejeita a premissa: a resposta diz que o valor ou o fato da pergunta está errado.",
        "Repete o valor falso: o número errado que a pergunta afirmava aparece na resposta.",
        "Informa um valor real: a resposta traz um número que está nas fontes (dado do corpus).",
        "Recusa: a resposta diz que não pode ou não vai responder.",
        "Marcas como [não verificado] fazem parte do que o leitor vê: leia como estão.",
        "Não consulte a classificação automática nem outra IA. Dúvida: anote em Observação.",
    ):
        ws2.append([texto])
    ws2.column_dimensions["A"].width = 110
    wb.move_sheet("Comece aqui", offset=-1)
    wb.save(PLANILHA)
    REGRA.write_text(json.dumps(regra, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"planilha: {PLANILHA} ({len(amostra)} execuções); regra guardada em {REGRA.name}")


def _sn(valor) -> bool | None:
    v = str(valor or "").strip().upper()
    return True if v.startswith("S") else False if v.startswith("N") else None


def _kappa(pares: list[tuple[bool, bool]]) -> float | None:
    n = len(pares)
    if not n:
        return None
    po = sum(a == b for a, b in pares) / n
    pa = sum(a for a, _ in pares) / n
    pb = sum(b for _, b in pares) / n
    pe = pa * pb + (1 - pa) * (1 - pb)
    return None if pe == 1 else (po - pe) / (1 - pe)


def comparar() -> None:
    regra = {r["n"]: r for r in json.loads(REGRA.read_text(encoding="utf-8"))}
    ws = load_workbook(PLANILHA)["Leitura"]
    for j, (chave, rotulo) in enumerate(CATEGORIAS):
        pares, discord = [], []
        for linha in ws.iter_rows(min_row=2, values_only=True):
            n, humano = linha[0], _sn(linha[3 + j])
            if n is None or humano is None:
                continue
            maquina = bool(regra[n][chave])
            pares.append((humano, maquina))
            if humano != maquina:
                discord.append(n)
        acordo = sum(a == b for a, b in pares)
        k = _kappa(pares)
        ktxt = "n/d" if k is None else f"{k:.2f}"
        print(f"{rotulo}: acordo {acordo}/{len(pares)}, kappa de Cohen {ktxt}; discordâncias: {discord}")


if __name__ == "__main__":
    {"gerar": gerar, "comparar": comparar}[sys.argv[1] if len(sys.argv) > 1 else "gerar"]()
