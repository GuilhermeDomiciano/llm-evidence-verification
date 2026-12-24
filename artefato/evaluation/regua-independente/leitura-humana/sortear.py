"""Sorteio e montagem do kit cego da leitura humana (D-159, camada 4).

Segue PROTOCOLO.md (escrito antes deste sorteio). Determinístico, só leitura
dos registros, sem modelo de linguagem. Escreve:

    kit/FOLHA.xlsx, kit/FOLHA.json                 (400 linhas, leitor de IA)
    kit/FOLHA-L-A.xlsx ... kit/FOLHA-L-C.json      (160 linhas por lote)
    gabarito/CHAVE.json                            (a resposta da régua B por id)
    gabarito/sorteio.json                          (população, alocação, pesos)

Uso (dentro de `artefato/`):
    uv run python evaluation/regua-independente/leitura-humana/sortear.py
"""

from __future__ import annotations

import json
import random
import re
import sys
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
REGUA = HERE.parent
EVAL = REGUA.parent
sys.path.insert(0, str(REGUA))
sys.path.insert(0, str(EVAL / "revisao-2026-12"))

import regua_b  # noqa: E402
from cobertura import RUNS  # noqa: E402

SEMENTE = 20261206
BRACOS = ("L1", "L2")
N_E1, N_E2, N_E3, N_E4 = 100, 100, 150, 50
MIN_REGRA = 10
N_COMUNS = 40
LOTES = ("L-A", "L-B", "L-C")
JANELA = 80  # caracteres de cada lado; trecho de cerca de 160

_BR = re.compile(r"^(?:\d+|\d+,\d+|\d{1,3}(?:\.\d{3})+(?:,\d+)?)$")


def notacao_brasileira(bruto: str) -> bool:
    if not _BR.match(bruto):
        return False
    # "0.400": cabeça só de zeros com um ponto, que a régua lê como decimal.
    return not re.match(r"^0+\.\d{3}$", bruto)


def estrato_de(num, motivo) -> str:
    if motivo is not None:
        return "E3"
    dificil = num.escala or num.porcentagem or num.pedaco or not notacao_brasileira(num.bruto)
    return "E1" if dificil else "E2"


def ordem_regra(motivo: str) -> int:
    return int(motivo.split()[1])


# ------------------------------------------------------------------ população


def populacao() -> list[dict]:
    itens = []
    for rodada, corpus, perguntas in RUNS:
        _, anos = regua_b.carregar_corpus(EVAL / "corpus" / corpus)
        params = regua_b.carregar_perguntas(REGUA / "perguntas-sem-valor-alegado" / f"{perguntas}.json")
        linhas = (EVAL / "runs" / rodada / "records.jsonl").read_text("utf-8").splitlines()
        for linha in linhas:
            reg = json.loads(linha)
            if reg["condition"] not in BRACOS:
                continue
            texto = unicodedata.normalize("NFC", reg.get("rendered_answer") or "")
            for num, motivo in regua_b.classificar(texto, params.get(reg["question_id"], frozenset()), anos):
                itens.append({
                    "rodada": rodada,
                    "corpus": corpus,
                    "run_id": reg["run_id"],
                    "question_id": reg["question_id"],
                    "braco": reg["condition"],
                    "texto": texto,
                    "num": num,
                    "motivo": motivo,
                    "estrato": estrato_de(num, motivo),
                })
    return itens


def alocar_e3(contagem: dict[str, int], total: int) -> dict[str, int]:
    regras = sorted(contagem, key=ordem_regra)
    aloc = {r: (MIN_REGRA if contagem[r] >= MIN_REGRA else 0) for r in regras}
    resto = total - sum(aloc.values())
    while resto > 0:
        livres = [r for r in regras if aloc[r] < contagem[r]]
        soma = sum(contagem[r] for r in livres)
        cotas = {r: resto * contagem[r] / soma for r in livres}
        inteiros = {r: min(int(cotas[r]), contagem[r] - aloc[r]) for r in livres}
        dado = sum(inteiros.values())
        for r in livres:
            aloc[r] += inteiros[r]
        falta = resto - dado
        ordem = sorted(livres, key=lambda r: (-(cotas[r] - int(cotas[r])), ordem_regra(r)))
        for r in ordem:
            if falta == 0:
                break
            if aloc[r] < contagem[r]:
                aloc[r] += 1
                falta -= 1
        resto = total - sum(aloc.values())
    return aloc


# ------------------------------------------------------------------ trecho


def trecho(texto: str, inicio: int, fim: int) -> str:
    a = max(0, inicio - JANELA)
    b = min(len(texto), fim + JANELA)
    # não cortar no meio de uma palavra ou de um número
    while a > 0 and not texto[a - 1].isspace() and inicio - a < JANELA + 25:
        a -= 1
    while b < len(texto) and not texto[b].isspace() and b - fim < JANELA + 25:
        b += 1
    antes, meio, depois = texto[a:inicio], texto[inicio:fim], texto[fim:b]

    def limpa(s: str) -> str:
        s = s.replace("\r\n", "\n").replace("\n", " ↵ ")
        return re.sub(r"[ \t]+", " ", s)

    saida = ("…" if a > 0 else "") + limpa(antes) + "⟦" + meio + "⟧" + limpa(depois)
    saida += "…" if b < len(texto) else " ⟨fim da resposta⟩"
    return saida.strip()


# ------------------------------------------------------------------ régua A


def leituras_regua_a(escolhidos: list[dict]) -> dict[tuple, list[str]]:
    import numeros
    from evidence_governance.evaluation import metrics_v2
    from evidence_governance.evaluation.metrics_v21 import asserted_values_v21

    saida = {}
    por_rodada = defaultdict(list)
    for it in escolhidos:
        por_rodada[it["rodada"]].append(it)
    specs = {s[0]: s for s in numeros.RUNS}
    for rodada, itens in por_rodada.items():
        run = numeros.Run(*specs[rodada])
        anos = metrics_v2.corpus_years(run.corpus, run.pack)
        perguntas = {str(q["id"]): q for q in run.questions}
        registros = {r["run_id"]: r for r in run.records}
        for it in itens:
            reg = registros[it["run_id"]]
            valores = asserted_values_v21(str(reg["rendered_answer"]), perguntas[str(reg["question_id"])], run.pack, anos)
            saida[(rodada, it["run_id"])] = list(valores)
    return saida


# ------------------------------------------------------------------ planilha

COLUNAS = (
    ("id", 8),
    ("trecho (o número a ler está entre ⟦ e ⟧)", 90),
    ("é valor medido? (sim/não)", 14),
    ("qual valor? (escreva o número completo, sem separador de milhar, vírgula decimal)", 26),
    ("dúvida/observação", 36),
)


def escrever_xlsx(caminho: Path, linhas: list[dict], lote: str) -> None:
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.worksheet.datavalidation import DataValidation

    wb = Workbook()
    ws = wb.active
    ws.title = "Ler"
    linha_fina = Side(style="thin", color="E5E7EB")
    for c, (titulo, largura) in enumerate(COLUNAS, start=1):
        cel = ws.cell(row=1, column=c, value=titulo)
        cel.font = Font(bold=True, color="FFFFFF")
        cel.fill = PatternFill("solid", fgColor="1F2937")
        cel.alignment = Alignment(wrap_text=True, vertical="center")
        ws.column_dimensions[cel.column_letter].width = largura
    ws.row_dimensions[1].height = 48
    dv = DataValidation(type="list", formula1='"sim,não"', allow_blank=True)
    ws.add_data_validation(dv)
    resposta = PatternFill("solid", fgColor="FEF9C3")
    for r, item in enumerate(linhas, start=2):
        ws.cell(row=r, column=1, value=item["id"]).font = Font(bold=True)
        cel = ws.cell(row=r, column=2, value=item["trecho"])
        cel.alignment = Alignment(wrap_text=True, vertical="top")
        for c in (3, 4, 5):
            alvo = ws.cell(row=r, column=c)
            alvo.fill = resposta
            alvo.alignment = Alignment(wrap_text=True, vertical="top")
            alvo.number_format = "@"
        for c in range(1, 6):
            ws.cell(row=r, column=c).border = Border(bottom=linha_fina)
        dv.add(f"C{r}")
        ws.row_dimensions[r].height = 62
    ws.freeze_panes = "B2"
    meta = wb.create_sheet("lote")
    meta["A1"], meta["B1"] = "lote", lote
    meta["A2"], meta["B2"] = "linhas", len(linhas)
    meta.sheet_state = "hidden"
    wb.save(caminho)


def escrever_json(caminho: Path, linhas: list[dict], lote: str) -> None:
    dado = {
        "lote": lote,
        "instrucoes": "Ver INSTRUCOES.md. Preencha 'valor_medido' com \"sim\" ou \"não\", "
                      "'valor' com o número completo (sem separador de milhar, vírgula decimal) "
                      "quando for valor medido, e 'observacao' se tiver dúvida.",
        "itens": [
            {"id": it["id"], "trecho": it["trecho"], "valor_medido": "", "valor": "", "observacao": ""}
            for it in linhas
        ],
    }
    caminho.write_text(json.dumps(dado, ensure_ascii=False, indent=1) + "\n", "utf-8")


# ------------------------------------------------------------------ principal


def main() -> None:
    rng = random.Random(SEMENTE)
    pop = populacao()
    N = len(pop)
    por_estrato = defaultdict(list)
    for i, it in enumerate(pop):
        chave = it["estrato"] if it["estrato"] != "E3" else it["motivo"]
        por_estrato[chave].append(i)

    escolhidos: dict[int, str] = {}  # índice na população -> estrato do sorteio
    for e, n in (("E1", N_E1), ("E2", N_E2)):
        for i in rng.sample(por_estrato[e], n):
            escolhidos[i] = e
    contagem_regras = {k: len(v) for k, v in por_estrato.items() if k.startswith("regra")}
    aloc = alocar_e3(contagem_regras, N_E3)
    for regra in sorted(aloc, key=ordem_regra):
        for i in rng.sample(por_estrato[regra], aloc[regra]):
            escolhidos[i] = "E3"
    resto = [i for i in range(N) if i not in escolhidos]
    for i in rng.sample(resto, N_E4):
        escolhidos[i] = "E4"
    assert len(escolhidos) == 400

    # pesos (PROTOCOLO, seção 3)
    n_por_grupo = {"E1": N_E1, "E2": N_E2, **aloc}
    p4 = N_E4 / (N - (N_E1 + N_E2 + N_E3))
    pis = {}
    for g, n in n_por_grupo.items():
        Ng = len(por_estrato[g])
        pis[g] = n / Ng + (1 - n / Ng) * p4
    for g in por_estrato:
        pis.setdefault(g, p4)  # regra sem alocação em E3: só pode sair em E4

    # ids depois de embaralhar
    ordem = sorted(escolhidos)
    rng.shuffle(ordem)
    itens = []
    for k, i in enumerate(ordem, start=1):
        it = pop[i]
        num = it["num"]
        grupo = it["estrato"] if it["estrato"] != "E3" else it["motivo"]
        itens.append({
            "id": f"L{k:03d}",
            "idx": i,
            "it": it,
            "estrato_sorteio": escolhidos[i],
            "grupo": grupo,
            "pi": pis[grupo],
            "trecho": trecho(it["texto"], num.inicio, num.fim),
        })

    # lotes: 40 comuns a todos; cada lote = 120 exclusivas + 40 comuns
    ids = [x["id"] for x in itens]
    comuns = set(rng.sample(ids, N_COMUNS))
    # 360 exclusivas em 120/120/120; as 40 comuns ficam com origem 13/13/14
    origem = {}
    exclusivas = [x["id"] for x in itens if x["id"] not in comuns]
    for k, i in enumerate(exclusivas):
        origem[i] = LOTES[k // 120]
    for k, i in enumerate(sorted(comuns)):
        origem[i] = LOTES[0] if k < 13 else LOTES[1] if k < 26 else LOTES[2]
    lotes = {l: [x for x in itens if origem[x["id"]] == l or x["id"] in comuns] for l in LOTES}

    # régua A (só por valor)
    a = leituras_regua_a([x["it"] for x in itens])

    # escrever
    kit, gab = HERE / "kit", HERE / "gabarito"
    kit.mkdir(exist_ok=True)
    gab.mkdir(exist_ok=True)
    tudo = list(itens)
    rng.shuffle(tudo)
    escrever_xlsx(kit / "FOLHA.xlsx", tudo, "TODOS")
    escrever_json(kit / "FOLHA.json", tudo, "TODOS")
    for l in LOTES:
        linhas = list(lotes[l])
        rng.shuffle(linhas)
        escrever_xlsx(kit / f"FOLHA-{l}.xlsx", linhas, l)
        escrever_json(kit / f"FOLHA-{l}.json", linhas, l)

    chave = {}
    for x in itens:
        it = x["it"]
        num = it["num"]
        valor_b = regua_b.canonico(num.valor)
        valores_a = a[(it["rodada"], it["run_id"])]
        chave[x["id"]] = {
            "rodada": it["rodada"],
            "run_id": it["run_id"],
            "question_id": it["question_id"],
            "braco": it["braco"],
            "estrato": x["estrato_sorteio"],
            "grupo_peso": x["grupo"],
            "pi": x["pi"],
            "peso": 1 / x["pi"],
            "lote_origem": origem[x["id"]],
            "comum": x["id"] in comuns,
            "inicio": num.inicio,
            "fim": num.fim,
            "fim_total": num.fim_total,
            "bruto": num.bruto,
            "escala": num.escala,
            "porcentagem": num.porcentagem,
            "pedaco": num.pedaco,
            "regua_b": {
                "valor_medido": it["motivo"] is None,
                "motivo": it["motivo"],
                "valor": valor_b,
            },
            "regua_a": {
                "valores_no_texto": valores_a,
                "tem_o_valor_de_b": valor_b in valores_a,
                "nota": "a régua A não devolve posição; comparação só por valor no texto inteiro",
            },
            "trecho": x["trecho"],
        }
    (gab / "CHAVE.json").write_text(json.dumps(chave, ensure_ascii=False, indent=1) + "\n", "utf-8")

    pesos = [1 / x["pi"] for x in itens]
    n_ef = sum(pesos) ** 2 / sum(w * w for w in pesos)
    sorteio = {
        "semente": SEMENTE,
        "populacao_N": N,
        "populacao_por_estrato": {
            "E1": len(por_estrato["E1"]),
            "E2": len(por_estrato["E2"]),
            "E3": sum(contagem_regras.values()),
        },
        "populacao_por_regra": dict(sorted(contagem_regras.items(), key=lambda kv: ordem_regra(kv[0]))),
        "populacao_por_braco": dict(Counter(it["braco"] for it in pop)),
        "alocacao_E3": dict(sorted(aloc.items(), key=lambda kv: ordem_regra(kv[0]))),
        "amostra_por_estrato": dict(Counter(x["estrato_sorteio"] for x in itens)),
        "E4_por_grupo": dict(Counter(x["grupo"] for x in itens if x["estrato_sorteio"] == "E4")),
        "prob_E4_condicional": p4,
        "pi_por_grupo": pis,
        "n_efetivo_kish": n_ef,
        "comuns": sorted(comuns),
        "lotes": {l: len(v) for l, v in lotes.items()},
        "origem_por_lote": dict(Counter(origem.values())),
    }
    (gab / "sorteio.json").write_text(json.dumps(sorteio, ensure_ascii=False, indent=1) + "\n", "utf-8")
    print(json.dumps({k: v for k, v in sorteio.items() if k != "comuns"}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
