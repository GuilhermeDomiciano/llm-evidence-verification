"""Ablação do aviso na instrução do L1 (curiosidade do autor, fora do artigo).

Pergunta: o aviso "A resposta será decomposta em afirmações e governada por
verificador independente após a geração; não realize autoverificação.", que
L1 e L2 recebem na instrução de sistema (l2.txt), deixa o L1 mais cauteloso?

Desenho: roda só o braço L1, com o Qwen2.5 7B declarado (temperatura 0,
semente 42, teto de 256 tokens), a mesma recuperação (top_k do protocolo v2)
e o mesmo corpus, perguntas e gabarito das rodadas v2, trocando apenas a
instrução de sistema por l1.txt (idêntica a l2.txt sem a linha do aviso).
Compara com o L1 gravado da rodada original, pergunta a pergunta.

Não toca nas rodadas congeladas: trilhas e registros ficam nesta pasta.
Retomável: uma trilha completa é reaproveitada, não regenerada.

Uso (de artefato/):
  uv run python evaluation/revisao-2026-12/ablacao-aviso-l1/ablacao_aviso_l1.py rodar siconfi
  uv run python evaluation/revisao-2026-12/ablacao-aviso-l1/ablacao_aviso_l1.py rodar internacoes-v2
  uv run python evaluation/revisao-2026-12/ablacao-aviso-l1/ablacao_aviso_l1.py comparar
"""
import json
import sys
from pathlib import Path

from evidence_governance.corpus import load_corpus
from evidence_governance.domains import get_pack
from evidence_governance.evaluation.arms import run_l1
from evidence_governance.evaluation.baselines import _record, corpus_values, summarize
from evidence_governance.evaluation.metrics_v2 import summarize as summarize_v2
from evidence_governance.evaluation.replay import is_complete, replay_trail
from evidence_governance.generators import OllamaGenerator, declared_model

ROOT = Path("evaluation")
AQUI = Path(__file__).resolve().parent
MODEL = "qwen2.5-7b"
ORIGINAL = {"siconfi": "v2-siconfi-qwen7b", "internacoes-v2": "v2-internacoes-qwen7b"}


def config():
    return json.loads((ROOT / "config" / "v2" / "experiment.json").read_text(encoding="utf-8"))


def carregar(dominio):
    decl = config()["domains"][dominio]
    corpus = load_corpus(ROOT / "corpus" / decl["corpus"] / "manifest.json")
    gold = [json.loads(l) for l in (ROOT / "gold" / decl["gold"] / "gold.jsonl").read_text(encoding="utf-8").splitlines()]
    pack = get_pack(corpus.domain)
    return decl, corpus, gold, pack


def rodar(dominio):
    decl, corpus, gold, pack = carregar(dominio)
    prompts = ROOT / "prompts" / decl["prompts"]
    sem_aviso = (prompts / "l1.txt").read_text(encoding="utf-8").strip()
    com_aviso = (prompts / "l2.txt").read_text(encoding="utf-8").strip()
    assert com_aviso.startswith(sem_aviso) and com_aviso != sem_aviso, "l1.txt deveria ser l2.txt sem o aviso"
    l0 = (prompts / "l0.txt").read_text(encoding="utf-8").strip()
    gen = OllamaGenerator.from_declaration(declared_model(ROOT, MODEL), sem_aviso, l0)
    top_k = int(config()["top_k"])
    values = corpus_values(corpus)
    by_id = {str(q["id"]): q for q in pack.questions()}
    trilhas = AQUI / "trilhas" / dominio
    trilhas.mkdir(parents=True, exist_ok=True)
    saida = AQUI / f"records-{dominio}.jsonl"
    registros = []
    feitos = 0
    for entry in gold:
        q = by_id[str(entry["question_id"])]
        for rep in (1, 2, 3):
            path = trilhas / f"{entry['question_id']}-L1-{rep}.jsonl"
            if is_complete(path):
                run = replay_trail(path, "L1", corpus.corpus_id)
            else:
                path.unlink(missing_ok=True)
                run = run_l1(str(q["question"]), corpus, gen, path, top_k=top_k)
                feitos += 1
            registros.append(_record(run, q, entry, rep, values, pack))
    saida.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in registros), encoding="utf-8")
    print(f"{dominio}: {len(registros)} registros ({feitos} gerados agora) -> {saida.name}")


def metricas(records, gold, dominio):
    _, corpus, _, pack = carregar(dominio)
    l1 = [r for r in records if r["condition"] == "L1"]
    base = summarize(l1, gold)["per_arm"]["L1"]
    v2 = summarize_v2(l1, gold, pack.questions(), corpus_values(corpus), pack, corpus)
    return base, v2


def comparar():
    out = {}
    for dominio, run in ORIGINAL.items():
        f = AQUI / f"records-{dominio}.jsonl"
        if not f.exists():
            print(f"{dominio}: ainda não rodado")
            continue
        _, _, gold, _ = carregar(dominio)
        novo = [json.loads(l) for l in f.read_text(encoding="utf-8").splitlines()]
        orig = [json.loads(l) for l in (ROOT / "runs" / run / "records.jsonl").read_text(encoding="utf-8").splitlines()]
        orig_l1 = [r for r in orig if r["condition"] == "L1"]
        b_novo, v_novo = metricas(novo, gold, dominio)
        b_orig, v_orig = metricas(orig_l1, gold, dominio)
        par = {(r["question_id"], r["repetition"]): r for r in orig_l1}
        iguais = sum(1 for r in novo if par[(r["question_id"], r["repetition"])]["raw_answer"] == r["raw_answer"])
        # pareado por execução: número sem fonte exibido (métrica principal v2)
        so_com = sum(1 for r in novo if par[(r["question_id"], r["repetition"])]["outcome"]["delivered_absent_value"] and not r["outcome"]["delivered_absent_value"])
        so_sem = sum(1 for r in novo if r["outcome"]["delivered_absent_value"] and not par[(r["question_id"], r["repetition"])]["outcome"]["delivered_absent_value"])
        out[dominio] = {
            "com_aviso_original": b_orig, "sem_aviso": b_novo,
            "v2_com_aviso": v_orig.get("per_arm", {}).get("L1", v_orig), "v2_sem_aviso": v_novo.get("per_arm", {}).get("L1", v_novo),
            "respostas_brutas_identicas": iguais, "execucoes": len(novo),
            "numero_sem_fonte_so_com_aviso": so_com, "numero_sem_fonte_so_sem_aviso": so_sem,
        }
    (AQUI / "resultado.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=2)[:6000])


if __name__ == "__main__":
    if sys.argv[1] == "rodar":
        rodar(sys.argv[2])
    else:
        comparar()
