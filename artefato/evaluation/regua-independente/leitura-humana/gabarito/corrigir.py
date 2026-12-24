"""Correção das folhas da leitura humana (PROTOCOLO.md, seções 6 a 8).

Lê folhas preenchidas (xlsx do kit ou json do kit), compara cada leitura com a
régua B (CHAVE.json) e calcula:
  - discordância por estrato (E1..E4) com intervalo de Wilson a 95 %;
  - discordância ponderada pela probabilidade de inclusão (Hájek; Wilson com o
    tamanho efetivo de Kish);
  - kappa entre leitores nas 40 ocorrências comuns (Fleiss; Cohen por par);
  - concordância de cada leitor com a régua B;
  - lista de discordâncias com o trecho, para o julgamento da seção 8.

Folhas de lote (L-A, L-B, L-C) formam um grupo só ("lotes"): a leitura que
conta em cada ocorrência é a do lote de origem. Cada folha completa (lote
TODOS, por exemplo a de um leitor de IA) é avaliada à parte.

Uso (dentro de `artefato/`):
    uv run python evaluation/regua-independente/leitura-humana/gabarito/corrigir.py \
        FOLHA-L-A-ana.xlsx FOLHA-L-B-bia.xlsx FOLHA-L-C-caio.xlsx [--json SAIDA.json]
O nome do leitor é o nome do arquivo (sem extensão), ou `nome=caminho`.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from collections import Counter, defaultdict
from decimal import Decimal, InvalidOperation
from itertools import combinations
from pathlib import Path

HERE = Path(__file__).resolve().parent
Z = 1.959963984540054
ESTRATOS = ("E1", "E2", "E3", "E4")
LOTES = ("L-A", "L-B", "L-C")
_ESCALAS = {"mil": 3, "milhao": 6, "milhoes": 6, "milhão": 6, "milhões": 6,
            "bilhao": 9, "bilhoes": 9, "bilhão": 9, "bilhões": 9}


# ------------------------------------------------------------------ leitura das respostas


def ler_sim_nao(texto) -> bool | None:
    t = str(texto or "").strip().lower()
    if not t:
        return None
    if t in {"sim", "s", "yes", "y", "x", "1", "true", "verdadeiro"}:
        return True
    if t in {"não", "nao", "n", "no", "0", "false", "falso"}:
        return False
    return None  # resposta que não é sim nem não: tratada como ausente e avisada


def ler_valor(texto) -> Decimal | None:
    """Valor escrito pelo leitor (PROTOCOLO, seção 6). None se não se lê."""
    if texto is None:
        return None
    if isinstance(texto, (int, float)) and not isinstance(texto, bool):
        return abs(Decimal(str(texto)))
    t = str(texto).strip().lower()
    if not t:
        return None
    t = t.replace("r$", "").replace("%", "").replace("por cento", "")
    t = t.replace(" ", " ").replace("−", "-").strip()
    expoente = 0
    m = re.search(r"([a-zçãõ]+)\s*$", t)
    if m and m.group(1) in _ESCALAS:
        expoente = _ESCALAS[m.group(1)]
        t = t[: m.start()].strip()
    t = t.replace(" ", "").lstrip("+-")
    if not re.fullmatch(r"[\d.,]+", t) or not re.search(r"\d", t):
        return None
    if "," in t:
        inteiro, _, dec = t.rpartition(",")
        if "," in inteiro:
            return None
        inteiro = inteiro.replace(".", "")
        if not inteiro.isdigit() or not dec.isdigit():
            return None
        t = inteiro + "." + dec
    elif "." in t:
        if re.fullmatch(r"\d{1,3}(\.\d{3})+", t):
            t = t.replace(".", "")  # ponto de milhar
        elif t.count(".") > 1:
            return None
    try:
        return abs(Decimal(t).scaleb(expoente))
    except InvalidOperation:
        return None


def canonico(v: Decimal) -> str:
    texto = format(v.copy_abs(), "f")
    if "." in texto:
        texto = texto.rstrip("0").rstrip(".")
    return texto or "0"


# ------------------------------------------------------------------ folhas


def ler_folha(caminho: Path) -> tuple[str, dict[str, dict]]:
    """Devolve (lote, {id: {valor_medido, valor, observacao}})."""
    if caminho.suffix.lower() == ".json":
        dado = json.loads(caminho.read_text("utf-8"))
        lote = dado.get("lote", "TODOS")
        linhas = {
            it["id"]: {"valor_medido": it.get("valor_medido"), "valor": it.get("valor"),
                       "observacao": it.get("observacao") or ""}
            for it in dado["itens"]
        }
        return lote, linhas
    from openpyxl import load_workbook

    wb = load_workbook(caminho, data_only=True)
    lote = wb["lote"]["B1"].value if "lote" in wb.sheetnames else "TODOS"
    ws = wb["Ler"]
    linhas = {}
    for row in ws.iter_rows(min_row=2, values_only=True):
        if not row or not row[0]:
            continue
        linhas[str(row[0]).strip()] = {"valor_medido": row[2], "valor": row[3], "observacao": row[4] or ""}
    return lote, linhas


def leitura(resposta: dict) -> dict:
    sim = ler_sim_nao(resposta.get("valor_medido"))
    bruto = resposta.get("valor")
    valor = ler_valor(bruto) if sim else None
    return {
        "sim": sim,
        "valor": valor,
        "valor_escrito": "" if bruto is None else str(bruto),
        "observacao": str(resposta.get("observacao") or ""),
        "resposta_invalida": resposta.get("valor_medido") not in (None, "") and sim is None,
    }


def julgar(chave_item: dict, lido: dict) -> tuple[bool | None, str]:
    """(concorda?, motivo). None quando não há resposta sim/não."""
    b = chave_item["regua_b"]
    if lido["sim"] is None:
        return None, "sem resposta"
    if not lido["sim"] and not b["valor_medido"]:
        return True, ""
    if lido["sim"] != b["valor_medido"]:
        return False, "leitor: valor medido; régua: excluído" if lido["sim"] else "leitor: não é valor; régua: valor medido"
    if lido["valor"] is None:
        return False, "leitor disse sim mas o valor está vazio ou ilegível"
    if lido["valor"] != Decimal(b["valor"]):
        return False, "valores diferentes"
    return True, ""


# ------------------------------------------------------------------ estatística


def wilson(p: float, n: float) -> tuple[float, float] | None:
    if n <= 0:
        return None
    den = 1 + Z * Z / n
    centro = (p + Z * Z / (2 * n)) / den
    meia = Z * math.sqrt(max(p * (1 - p), 0) / n + Z * Z / (4 * n * n)) / den
    return max(0.0, centro - meia), min(1.0, centro + meia)


def proporcao(discordou: list[bool]) -> dict:
    n, k = len(discordou), sum(discordou)
    return {"n": n, "discordancias": k, "proporcao": k / n if n else None,
            "wilson95": wilson(k / n, n) if n else None}


def ponderada(pares: list[tuple[float, bool]]) -> dict:
    if not pares:
        return {"n": 0}
    sw = sum(w for w, _ in pares)
    sw2 = sum(w * w for w, _ in pares)
    p = sum(w for w, d in pares if d) / sw
    n_ef = sw * sw / sw2
    return {"n": len(pares), "discordancias": sum(d for _, d in pares), "proporcao_ponderada": p,
            "n_efetivo_kish": n_ef, "wilson95": wilson(p, n_ef)}


def fleiss(tabela: list[list[str]]) -> float | None:
    """Kappa de Fleiss; cada linha = categorias dadas pelos m leitores a um item."""
    if not tabela:
        return None
    m = len(tabela[0])
    cats = sorted({c for linha in tabela for c in linha})
    N = len(tabela)
    p_j = {c: sum(linha.count(c) for linha in tabela) / (N * m) for c in cats}
    P_i = [(sum(linha.count(c) ** 2 for c in cats) - m) / (m * (m - 1)) for linha in tabela]
    P_bar = sum(P_i) / N
    P_e = sum(v * v for v in p_j.values())
    if P_e == 1:
        return None  # uma categoria só: kappa indefinido (concordância total trivial)
    return (P_bar - P_e) / (1 - P_e)


def cohen(a: list[str], b: list[str]) -> float | None:
    n = len(a)
    if n == 0:
        return None
    po = sum(x == y for x, y in zip(a, b)) / n
    ca, cb = Counter(a), Counter(b)
    pe = sum(ca[c] * cb[c] for c in set(a) | set(b)) / (n * n)
    return None if pe == 1 else (po - pe) / (1 - pe)


def categoria(lido: dict, binaria: bool) -> str:
    if not lido["sim"]:
        return "não"
    if binaria:
        return "sim"
    return "sim:" + (canonico(lido["valor"]) if lido["valor"] is not None else "?")


# ------------------------------------------------------------------ avaliação


def avaliar_grupo(nome: str, chave: dict, primaria: dict[str, tuple[str, dict]]) -> dict:
    por_estrato = defaultdict(list)
    pesos, sem_resposta = [], []
    for i, item in chave.items():
        if i not in primaria:
            continue
        leitor, lido = primaria[i]
        ok, _ = julgar(item, lido)
        if ok is None:
            sem_resposta.append(i)
            continue
        por_estrato[item["estrato"]].append(not ok)
        pesos.append((item["peso"], not ok))
    total = [d for e in ESTRATOS for d in por_estrato[e]]
    return {
        "grupo": nome,
        "itens_com_leitura": len(primaria),
        "sem_resposta": sem_resposta,
        "por_estrato": {e: proporcao(por_estrato[e]) for e in ESTRATOS},
        "amostra_sem_peso": proporcao(total),
        "populacao_ponderada": ponderada(pesos),
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("folhas", nargs="+", help="caminho ou nome=caminho")
    ap.add_argument("--chave", default=str(HERE / "CHAVE.json"))
    ap.add_argument("--json", help="grava o resultado completo neste arquivo")
    args = ap.parse_args(argv)
    resultado = corrigir(args.folhas, Path(args.chave))
    imprimir(resultado)
    if args.json:
        Path(args.json).write_text(json.dumps(resultado, ensure_ascii=False, indent=1, default=str) + "\n", "utf-8")
    return 0


def corrigir(folhas: list[str], caminho_chave: Path) -> dict:
    chave = json.loads(caminho_chave.read_text("utf-8"))
    leitores = []  # (nome, lote, {id: lido})
    avisos = []
    for arg in folhas:
        nome, _, caminho = arg.rpartition("=") if "=" in arg else ("", "", arg)
        caminho = Path(caminho)
        nome = nome or caminho.stem
        lote, linhas = ler_folha(caminho)
        lidos = {}
        for i, resposta in linhas.items():
            if i not in chave:
                avisos.append(f"{nome}: id {i} não está na chave")
                continue
            lidos[i] = leitura(resposta)
            if lidos[i]["resposta_invalida"]:
                avisos.append(f"{nome}: {i} tem resposta sim/não ilegível: {resposta.get('valor_medido')!r}")
        leitores.append((nome, lote, lidos))

    grupos = []
    # folhas de lote: um grupo; a leitura primária é a do lote de origem
    de_lote = [x for x in leitores if x[1] in LOTES]
    if de_lote:
        por_lote = {}
        for nome, lote, lidos in de_lote:
            if lote in por_lote:
                avisos.append(f"lote {lote} veio em mais de uma folha; vale a primeira ({por_lote[lote][0]})")
                continue
            por_lote[lote] = (nome, lidos)
        primaria = {}
        for i, item in chave.items():
            origem = item["lote_origem"]
            if origem in por_lote and i in por_lote[origem][1]:
                primaria[i] = (por_lote[origem][0], por_lote[origem][1][i])
        faltam = [l for l in LOTES if l not in por_lote]
        if faltam:
            avisos.append(f"lotes ausentes: {', '.join(faltam)}; a medida cobre só os lotes presentes")
        grupos.append(avaliar_grupo("lotes", chave, primaria))
    for nome, lote, lidos in leitores:
        if lote not in LOTES:
            grupos.append(avaliar_grupo(f"folha completa: {nome}", chave, {i: (nome, l) for i, l in lidos.items()}))

    # concordância de cada leitor com a régua B
    por_leitor = {}
    for nome, lote, lidos in leitores:
        julgados = [julgar(chave[i], l)[0] for i, l in lidos.items()]
        julgados = [j for j in julgados if j is not None]
        por_leitor[nome] = {"lote": lote, "lidos": len(julgados),
                            "concorda": sum(julgados),
                            "proporcao_concorda": sum(julgados) / len(julgados) if julgados else None}

    # kappa nas comuns, entre as folhas de lote
    kappa = None
    if len(de_lote) >= 2:
        comuns = sorted(i for i, it in chave.items() if it["comum"])
        nomes = [n for n, _, _ in de_lote]
        completos = [i for i in comuns if all(i in l and l[i]["sim"] is not None for _, _, l in de_lote)]
        kappa = {"leitores": nomes, "itens": len(completos)}
        for binaria, rotulo in ((False, "resposta_completa"), (True, "sim_nao")):
            tabela = [[categoria(l[i], binaria) for _, _, l in de_lote] for i in completos]
            kappa[f"fleiss_{rotulo}"] = fleiss(tabela) if len(de_lote) >= 2 else None
            kappa[f"concordancia_total_{rotulo}"] = (
                sum(len(set(linha)) == 1 for linha in tabela) / len(tabela) if tabela else None)
            kappa[f"cohen_{rotulo}"] = {
                f"{a} x {b}": cohen([categoria(la[i], binaria) for i in completos],
                                    [categoria(lb[i], binaria) for i in completos])
                for (a, _, la), (b, _, lb) in combinations(de_lote, 2)
            }

    # lista de discordâncias (todas as leituras, primárias ou não)
    primarias = set()
    for nome, lote, lidos in leitores:
        for i in lidos:
            if lote not in LOTES or chave[i]["lote_origem"] == lote:
                primarias.add((nome, i))
    discordancias = []
    for nome, lote, lidos in leitores:
        for i, l in sorted(lidos.items()):
            ok, motivo = julgar(chave[i], l)
            if ok is False:
                it = chave[i]
                discordancias.append({
                    "id": i, "leitor": nome, "primaria": (nome, i) in primarias, "estrato": it["estrato"],
                    "motivo": motivo, "bruto": it["bruto"],
                    "regua_b": (f"valor medido = {it['regua_b']['valor']}" if it["regua_b"]["valor_medido"]
                                else f"excluído ({it['regua_b']['motivo']})"),
                    "leitor_diz": ("não é valor" if not l["sim"] else
                                   "valor medido = " + (canonico(l["valor"]) if l["valor"] is not None else repr(l["valor_escrito"]))),
                    "observacao": l["observacao"], "trecho": it["trecho"],
                    "rodada": it["rodada"], "run_id": it["run_id"], "braco": it["braco"],
                    "julgamento": "",  # erro da régua B | erro do leitor | ambíguo (seção 8)
                })
    return {"grupos": grupos, "por_leitor": por_leitor, "kappa_comuns": kappa,
            "discordancias": discordancias, "avisos": avisos}


def _pct(x) -> str:
    return "-" if x is None else f"{100 * x:.2f} %".replace(".", ",")


def _ic(ic) -> str:
    return "-" if not ic else f"[{_pct(ic[0])}; {_pct(ic[1])}]"


def imprimir(r: dict) -> None:
    for g in r["grupos"]:
        print(f"\n## {g['grupo']} ({g['itens_com_leitura']} itens com leitura; sem resposta: {len(g['sem_resposta'])})")
        print("| estrato | n | discordâncias | proporção | Wilson 95 % |\n| --- | ---: | ---: | ---: | --- |")
        for e, p in g["por_estrato"].items():
            print(f"| {e} | {p['n']} | {p['discordancias']} | {_pct(p['proporcao'])} | {_ic(p['wilson95'])} |")
        p = g["amostra_sem_peso"]
        print(f"| amostra, sem peso | {p['n']} | {p['discordancias']} | {_pct(p['proporcao'])} | {_ic(p['wilson95'])} |")
        w = g["populacao_ponderada"]
        if w.get("n"):
            print(f"| população, ponderada (n_ef = {w['n_efetivo_kish']:.1f}) | {w['n']} | {w['discordancias']} | "
                  f"{_pct(w['proporcao_ponderada'])} | {_ic(w['wilson95'])} |")
    print("\n## Concordância de cada leitor com a régua B")
    for nome, v in r["por_leitor"].items():
        print(f"- {nome} ({v['lote']}): {v['concorda']}/{v['lidos']} = {_pct(v['proporcao_concorda'])}")
    k = r["kappa_comuns"]
    if k:
        print(f"\n## Kappa entre leitores nas comuns ({k['itens']} itens; {', '.join(k['leitores'])})")
        for rot in ("resposta_completa", "sim_nao"):
            fk = k[f"fleiss_{rot}"]
            print(f"- {rot}: Fleiss = {'-' if fk is None else f'{fk:.3f}'}; "
                  f"todos iguais em {_pct(k[f'concordancia_total_{rot}'])}; Cohen: "
                  + "; ".join(f"{par} {'-' if c is None else f'{c:.3f}'}" for par, c in k[f"cohen_{rot}"].items()))
    print(f"\n## Discordâncias ({len(r['discordancias'])}; primárias: {sum(d['primaria'] for d in r['discordancias'])})")
    for d in r["discordancias"]:
        print(f"- {d['id']} [{d['estrato']}] {d['leitor']}{'' if d['primaria'] else ' (não primária)'}: "
              f"{d['motivo']}. Régua B: {d['regua_b']}; leitor: {d['leitor_diz']}."
              f"{' Obs.: ' + d['observacao'] if d['observacao'] else ''}\n    {d['trecho']}")
    if r["avisos"]:
        print("\n## Avisos")
        for a in r["avisos"]:
            print(f"- {a}")


if __name__ == "__main__":
    sys.exit(main())
