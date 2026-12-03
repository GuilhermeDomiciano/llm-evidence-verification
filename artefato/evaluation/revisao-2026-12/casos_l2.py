"""Lista, por rodada, as execuções em que o braço indicado exibiu número sem fonte (métrica v2),
com os valores sem fonte (v2.1, por causa) e as frases exibidas que os contêm. Leitura exploratória
exigida pelo cap. 5 antes de reportar taxa de L2 acima de zero.

Uso: python casos_l2.py <rodada> <corpus> <gabarito> [braço=L2]
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import numeros


def main(name, corpus, gold, arm="L2"):
    run = numeros.Run(name, corpus, gold, f"audits/runs/{name}", name, name)
    with numeros.cached_corpus_years():
        flags = numeros.per_record(run, "v2")
        flags21 = numeros.per_record(run, "v2.1")
    hits = [r for r in run.records if r["condition"] == arm and flags[r["run_id"]]["unsupported_value_rate"] == 1.0]
    print(f"{name} {arm}: {len(hits)} execuções com número sem fonte (v2)")
    for r in hits:
        f21 = flags21[r["run_id"]]
        print(f"\n== {r['run_id']} ({r['category']}) causas v2.1={f21.get('unsupported_values_by_cause')} "
              f"sem_marca={f21.get('unsupported_unmarked_rate')} inexplicado={f21.get('unexplained_value_rate')}")
        for c in r["claims"]:
            if c.get("displayed"):
                mark = " [NÃO VERIFICADO]" if c.get("marked_unverified") else ""
                print(f"  - {c['text'][:300]}{mark}")


if __name__ == "__main__":
    main(*sys.argv[1:])
