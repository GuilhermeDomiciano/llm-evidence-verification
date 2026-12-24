"""Junta os julgamentos das discordâncias e calcula a taxa de leitura errada da régua B.

Uso (dentro de artefato/):
    uv run python evaluation/regua-independente/leitura-humana/julgamento/julgar.py \
        julgador-1=FOLHA1.xlsx julgador-2=FOLHA2.xlsx [--json saida.json]

Regras, declaradas antes de qualquer julgamento (07/12/2026):
- "leitor certo" ou "as duas erradas" -> erro da régua B;
  "régua certa" -> erro do leitor; "não dá para decidir" -> caso ambíguo.
- Classe final de cada ocorrência: a dos julgadores, se todos concordam;
  se divergem, caso ambíguo (e a linha é listada).
- Taxa de leitura errada da régua B = ocorrências "erro da régua B" / 400,
  sem peso e com os pesos de inclusão do sorteio (Kish, Wilson 95 %).
  Dada sem os ambíguos (limite inferior) e contando os ambíguos como erro
  da régua (limite superior), como manda a seção 8 do protocolo.
- Concordância entre julgadores: Cohen (dois) ou Fleiss (três ou mais) nas três classes.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from openpyxl import load_workbook

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent / "gabarito"))
from corrigir import cohen, fleiss, ponderada, proporcao  # noqa: E402

CLASSES = ("erro da régua B", "erro do leitor", "caso ambíguo")


def classe(resposta: str | None, regua_e: int) -> str | None:
    r = (resposta or "").strip().lower()
    if not r:
        return None
    if r.startswith("não dá") or r.startswith("nao da"):
        return "caso ambíguo"
    if r.startswith("as duas"):
        return "erro da régua B"
    if r.startswith("leitura 1") or r.startswith("leitura 2"):
        certa = 1 if r.startswith("leitura 1") else 2
        return "erro do leitor" if certa == regua_e else "erro da régua B"
    raise ValueError(f"resposta não reconhecida: {resposta!r}")


def ler(caminho: Path) -> dict[str, str | None]:
    ws = load_workbook(caminho, data_only=True)["Julgar"]
    out = {}
    for linha in ws.iter_rows(min_row=2, values_only=True):
        if linha[0]:
            out[str(linha[0]).strip()] = linha[4]
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("folhas", nargs="+", help="papel=caminho.xlsx")
    ap.add_argument("--json")
    a = ap.parse_args(argv)

    chave = json.loads((AQUI / "CHAVE-JULGAMENTO.json").read_text(encoding="utf-8"))["itens"]
    sorteio = json.loads((AQUI.parent / "gabarito" / "CHAVE.json").read_text(encoding="utf-8"))
    juizes = {}
    for f in a.folhas:
        papel, _, cam = f.partition("=")
        resp = ler(Path(cam))
        juizes[papel] = {i: classe(resp.get(i), chave[i]["regua_b_e"]) for i in chave}
    papeis = sorted(juizes)

    faltam = {p: [i for i, c in juizes[p].items() if c is None] for p in papeis}
    final, divergentes = {}, []
    for i in chave:
        cs = [juizes[p][i] for p in papeis if juizes[p][i]]
        if not cs:
            continue
        if len(set(cs)) == 1 and len(cs) == len(papeis):
            final[i] = cs[0]
        else:
            final[i] = "caso ambíguo"
            divergentes.append({"id": i, **{p: juizes[p][i] for p in papeis}})

    completos = [i for i in chave if all(juizes[p][i] for p in papeis)]
    tab = [[juizes[p][i] for p in papeis] for i in completos]
    conc = {"itens": len(completos),
            "iguais": sum(len(set(t)) == 1 for t in tab)}
    if len(papeis) == 2:
        conc["cohen"] = cohen([t[0] for t in tab], [t[1] for t in tab])
    elif len(papeis) > 2:
        conc["fleiss"] = fleiss(tab)

    contagem = {c: sum(v == c for v in final.values()) for c in CLASSES}
    taxas = {}
    for nome, conta_amb in (("sem ambíguos", False), ("ambíguos como erro da régua", True)):
        erro = {i for i, c in final.items() if c == "erro da régua B" or (conta_amb and c == "caso ambíguo")}
        taxas[nome] = {
            "sem_peso": proporcao([i in erro for i in sorteio]),
            "ponderada": ponderada([(sorteio[i]["peso"], i in erro) for i in sorteio]),
        }
    por_estrato = {}
    for i, c in final.items():
        e = chave[i]["estrato"]
        por_estrato.setdefault(e, {k: 0 for k in CLASSES})[c] += 1

    r = {"julgadores": papeis, "sem_resposta": faltam, "concordancia_julgadores": conc,
         "classes": contagem, "por_estrato": por_estrato, "taxa_erro_regua_b": taxas,
         "divergentes": divergentes, "final": final}
    print(f"julgadores: {', '.join(papeis)}; ocorrências julgadas: {len(final)}/{len(chave)}")
    for p, f in faltam.items():
        if f:
            print(f"  AVISO {p} deixou em branco: {', '.join(f)}")
    print(f"concordância entre julgadores: {conc}")
    print(f"classes finais: {contagem}")
    print(f"por estrato: {por_estrato}")
    for nome, t in taxas.items():
        s, w = t["sem_peso"], t["ponderada"]
        print(f"taxa de erro da régua B ({nome}): {s['discordancias']}/{s['n']} = {s['proporcao']:.2%} "
              f"[Wilson {s['wilson95'][0]:.2%}; {s['wilson95'][1]:.2%}]; ponderada {w['proporcao_ponderada']:.2%} "
              f"[Wilson {w['wilson95'][0]:.2%}; {w['wilson95'][1]:.2%}], n_ef {w['n_efetivo_kish']:.1f}")
    for d in divergentes:
        print(f"  divergiu: {d}")
    if a.json:
        Path(a.json).write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
