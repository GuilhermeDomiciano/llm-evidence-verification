"""Teste de corrigir.py com folhas preenchidas a partir da própria chave.

1. Folhas perfeitas (três lotes em xlsx + folha completa em json): 100 % de
   concordância, zero discordâncias, kappa 1.
2. As mesmas folhas com 5 erros introduzidos em leituras primárias e 2
   variações de escrita que NÃO são erro ("165.790.000", "R$ 1.234,5"): a
   correção tem de achar exatamente os 5 erros.

Uso (dentro de `artefato/`):
    uv run python evaluation/regua-independente/leitura-humana/gabarito/testar_corrigir.py
"""

import json
import random
import sys
from decimal import Decimal
from pathlib import Path

from openpyxl import load_workbook

HERE = Path(__file__).resolve().parent
KIT = HERE.parent / "kit"
SAIDA = HERE / "testes"
sys.path.insert(0, str(HERE))
import corrigir  # noqa: E402

CHAVE = json.loads((HERE / "CHAVE.json").read_text("utf-8"))


def resposta_certa(i: str) -> tuple[str, str]:
    b = CHAVE[i]["regua_b"]
    if not b["valor_medido"]:
        return "não", ""
    return "sim", b["valor"].replace(".", ",")


def milhar(valor: str) -> str:
    """Escreve o valor da régua com ponto de milhar e vírgula decimal."""
    inteiro, _, dec = valor.partition(".")
    grupos = []
    while len(inteiro) > 3:
        grupos.insert(0, inteiro[-3:])
        inteiro = inteiro[:-3]
    grupos.insert(0, inteiro)
    return "R$ " + ".".join(grupos) + ("," + dec if dec else "")


def preencher(alteracoes: dict[str, tuple[str, str]], sufixo: str) -> list[str]:
    caminhos = []
    for lote in ("L-A", "L-B", "L-C"):
        wb = load_workbook(KIT / f"FOLHA-{lote}.xlsx")
        ws = wb["Ler"]
        for row in ws.iter_rows(min_row=2):
            i = row[0].value
            sim, valor = alteracoes.get((lote, i), resposta_certa(i))
            row[2].value, row[3].value = sim, valor
        destino = SAIDA / f"FOLHA-{lote}-{sufixo}.xlsx"
        wb.save(destino)
        caminhos.append(f"leitor-{lote}={destino}")
    dado = json.loads((KIT / "FOLHA.json").read_text("utf-8"))
    for it in dado["itens"]:
        it["valor_medido"], it["valor"] = resposta_certa(it["id"])
    destino = SAIDA / f"FOLHA-ia-{sufixo}.json"
    destino.write_text(json.dumps(dado, ensure_ascii=False, indent=1) + "\n", "utf-8")
    caminhos.append(f"ia={destino}")
    return caminhos


def main() -> None:
    SAIDA.mkdir(exist_ok=True)

    # 1. perfeito
    r = corrigir.corrigir(preencher({}, "perfeita"), HERE / "CHAVE.json")
    for g in r["grupos"]:
        assert g["amostra_sem_peso"]["n"] == 400, g
        assert g["amostra_sem_peso"]["discordancias"] == 0, g
    assert not r["discordancias"], r["discordancias"][:3]
    assert all(v["proporcao_concorda"] == 1 for v in r["por_leitor"].values())
    k = r["kappa_comuns"]
    assert k["itens"] == 40 and k["fleiss_resposta_completa"] == 1.0, k
    print("perfeita: 400/400 em cada grupo, 0 discordâncias, Fleiss =", k["fleiss_resposta_completa"],
          "| Wilson sup. sem peso =", f"{r['grupos'][0]['amostra_sem_peso']['wilson95'][1]:.6f}",
          "| ponderado =", f"{r['grupos'][0]['populacao_ponderada']['wilson95'][1]:.6f}",
          f"(n_ef = {r['grupos'][0]['populacao_ponderada']['n_efetivo_kish']:.1f})")

    # 2. cinco erros em leituras primárias (exclusivas, para não mexer no kappa) + 2 variações inócuas
    rng = random.Random(7)
    exclusivas = {lote: sorted(i for i, it in CHAVE.items() if it["lote_origem"] == lote and not it["comum"])
                  for lote in ("L-A", "L-B", "L-C")}
    medidos = lambda lote, f=lambda it: True: [i for i in exclusivas[lote] if CHAVE[i]["regua_b"]["valor_medido"] and f(CHAVE[i])]  # noqa: E731
    excluidos = lambda lote: [i for i in exclusivas[lote] if not CHAVE[i]["regua_b"]["valor_medido"]]  # noqa: E731
    e1 = rng.choice(medidos("L-A"))                       # diz "não" a um valor medido
    e2 = rng.choice(excluidos("L-A"))                     # diz "sim" a um excluído
    e3 = rng.choice(medidos("L-B", lambda it: it["escala"]) or medidos("L-B"))  # esquece a escala / valor errado
    e4 = rng.choice([i for i in medidos("L-B") if i != e3])  # "sim" sem valor
    e5 = rng.choice(medidos("L-C"))                       # erro de dígito
    grandes = [i for i in medidos("L-C") if i != e5 and Decimal(CHAVE[i]["regua_b"]["valor"]) >= 1000]
    v1 = rng.choice(grandes)                              # escreve com ponto de milhar: não é erro
    v2 = rng.choice([i for i in medidos("L-A") if i != e1])  # escreve com R$ e espaço: não é erro

    def errado(valor: str) -> str:
        d = Decimal(valor)
        return corrigir.canonico(d / 1000000 if d >= 1000000 else d + 1).replace(".", ",")

    alteracoes = {
        ("L-A", e1): ("não", ""),
        ("L-A", e2): ("sim", "1"),
        ("L-B", e3): ("sim", errado(CHAVE[e3]["regua_b"]["valor"])),
        ("L-B", e4): ("sim", ""),
        ("L-C", e5): ("sim", corrigir.canonico(Decimal(CHAVE[e5]["regua_b"]["valor"]) + 1).replace(".", ",")),
        ("L-C", v1): ("sim", milhar(CHAVE[v1]["regua_b"]["valor"])),
        ("L-A", v2): ("sim", "R$ " + CHAVE[v2]["regua_b"]["valor"].replace(".", ",")),
    }
    r = corrigir.corrigir(preencher(alteracoes, "cinco-erros"), HERE / "CHAVE.json")
    lotes = r["grupos"][0]
    assert lotes["grupo"] == "lotes" and lotes["amostra_sem_peso"]["discordancias"] == 5, lotes
    achados = {d["id"] for d in r["discordancias"] if d["leitor"].startswith("leitor-")}
    esperados = {e1, e2, e3, e4, e5}
    assert achados == esperados, (achados, esperados)
    assert r["grupos"][1]["amostra_sem_peso"]["discordancias"] == 0  # a folha completa continua perfeita
    print("cinco erros: achou", sorted(achados), "= esperados; variações inócuas",
          v1, repr(alteracoes[("L-C", v1)][1]), "e", v2, repr(alteracoes[("L-A", v2)][1]), "não contaram")
    for d in r["discordancias"]:
        print(f"  {d['id']} {d['leitor']}: {d['motivo']} | B: {d['regua_b']} | leitor: {d['leitor_diz']}")
    print("OK")


if __name__ == "__main__":
    main()
