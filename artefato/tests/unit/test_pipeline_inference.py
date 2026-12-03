import json
from pathlib import Path

from evidence_governance.audit import JsonlHashChainAudit
from evidence_governance.corpus import load_corpus
from evidence_governance.domain import Decision
from evidence_governance.domains import get_pack
from evidence_governance.evaluation.arms import run_l2
from evidence_governance.evaluation.replay import replay_trail
from evidence_governance.inference import InferenceScores, InferenceVerifier
from evidence_governance.pipeline import GovernancePipeline
from evidence_governance.retrieval import LexicalRetriever
from evidence_governance.verification import ControlledVerifier, derivable_values

EVALUATION = Path(__file__).parents[2] / "evaluation"
CORPUS = load_corpus(EVALUATION / "corpus" / "siconfi-v1" / "manifest.json")
QUESTION = (
    "Quanto Palmas liquidou na função Habitação em 2022, no recorte exceto intraorçamentárias?"
)
CAVEAT = "O recorte exclui as despesas intraorçamentárias."


class FixedGenerator:
    def __init__(self, answer: str) -> None:
        self.answer = answer

    def generate(self, question: str, evidences: list[object]) -> str:
        return self.answer


class EntailsCaveats:
    """Entails any hypothesis about intra-budget spending; neutral otherwise."""

    model_id = "fake-nli"
    revision = "r0"

    def __init__(self) -> None:
        self.hypotheses: list[str] = []

    def classify(self, premise: str, hypothesis: str) -> InferenceScores:
        self.hypotheses.append(hypothesis)
        if "intraorçamentárias" in hypothesis and "Intra-Orçamentárias" in premise:
            return InferenceScores(0.97, 0.02, 0.01)
        return InferenceScores(0.05, 0.9, 0.05)


def liquidated_2022_habitacao() -> str:
    gold = [
        json.loads(line)
        for line in (EVALUATION / "gold" / "siconfi-v1" / "gold.jsonl")
        .read_text("utf-8")
        .splitlines()
    ]
    for entry in gold:
        rows = entry.get("evidence", {}).get("matching_rows", [])
        for row in rows:
            if row.get("exercicio") == "2022" and "Habita" in str(row.get("funcao", "")):
                return str(row["liquidado"])
    raise AssertionError("linha de Habitação 2022 não encontrada no gabarito")


def pipeline(answer: str, path: Path, inference: InferenceVerifier | None) -> GovernancePipeline:
    return GovernancePipeline(
        retriever=LexicalRetriever(CORPUS.units),
        generator=FixedGenerator(answer),
        verifier=ControlledVerifier(
            CORPUS.contexts,
            derivable_values(CORPUS.units),
            get_pack(CORPUS.domain).identifier_columns,
        ),
        audit=JsonlHashChainAudit(path),
        inference=inference,
    )


def decided(path: Path) -> list[dict]:
    events = [json.loads(line) for line in path.read_text("utf-8").splitlines()]
    return [event["payload"] for event in events if event["event_type"] == "claim_decided"]


def test_without_inference_nothing_is_judged_and_the_caveat_stays_marked(tmp_path: Path) -> None:
    result = pipeline(CAVEAT, tmp_path / "t.jsonl", None).run(QUESTION, CORPUS, top_k=20)

    assert [item.decision for item in result.governed_claims] == [Decision.UNVERIFIED]
    assert "inference" not in decided(tmp_path / "t.jsonl")[0]
    assert result.rendered_answer.endswith("[não verificado]")


def test_a_promoted_sentence_renders_without_mark_and_says_how(tmp_path: Path) -> None:
    classifier = EntailsCaveats()
    verifier = InferenceVerifier(classifier, tau=0.9, kappa=0.1)
    result = pipeline(CAVEAT, tmp_path / "t.jsonl", verifier).run(QUESTION, CORPUS, top_k=20)

    item = result.governed_claims[0]
    assert item.decision is Decision.VERIFIED
    assert item.verified_by == "inference"
    assert item.evidence is not None
    assert result.rendered_answer == CAVEAT
    payload = decided(tmp_path / "t.jsonl")[0]
    assert payload["verified_by"] == "inference"
    assert payload["inference"]["promoted"] is True
    assert payload["context_sha256"] == item.evidence.context_sha256


def test_sentences_with_numbers_are_never_judged(tmp_path: Path) -> None:
    value = liquidated_2022_habitacao()
    answer = (
        f"Em 2022 a função Habitação liquidou {value}. Também foram 9.999.999,99 em outra conta."
    )
    classifier = EntailsCaveats()
    verifier = InferenceVerifier(classifier, tau=0.9, kappa=0.1)
    result = pipeline(answer, tmp_path / "t.jsonl", verifier).run(QUESTION, CORPUS, top_k=20)

    assert classifier.hypotheses == []
    payloads = decided(tmp_path / "t.jsonl")
    assert all("inference" not in payload for payload in payloads)
    verified = [p for p in payloads if p["decision"] == "verified"]
    assert all(p["verified_by"] == "rule" for p in verified)
    assert result.governed_claims[0].verified_by in ("rule", None)


def test_replay_rebuilds_a_promotion(tmp_path: Path) -> None:
    verifier = InferenceVerifier(EntailsCaveats(), tau=0.9, kappa=0.1)
    run = run_l2(
        QUESTION,
        CORPUS,
        FixedGenerator(CAVEAT),
        tmp_path / "L2.jsonl",
        top_k=20,
        inference=verifier,
    )
    replayed = replay_trail(tmp_path / "L2.jsonl", "L2", CORPUS.corpus_id)

    assert run.claims[0]["verified_by"] == "inference"
    assert replayed.claims == run.claims
    assert replayed.displayed_text == CAVEAT


def test_inference_never_overrides_a_safety_downgrade(tmp_path: Path) -> None:
    from dataclasses import replace

    from evidence_governance.domain import Claim, Verdict

    def caveat_rule(claim, verdict):  # regra programática fictícia sobre frase sem número
        if verdict is Verdict.SUPPORTED:
            return Verdict.NEUTRAL, "regra de teste"
        return verdict, None

    classifier = EntailsCaveats()
    pipe = pipeline(CAVEAT, tmp_path / "t.jsonl", InferenceVerifier(classifier, 0.9, 0.1))
    checked = pipe.verifier.verify
    pipe.verifier.verify = lambda c, r: replace(checked(c, r), verdict=Verdict.SUPPORTED)
    pipe._contexts = dict(CORPUS.contexts)
    retrieved = pipe._retrieve(QUESTION, 20)
    governed = pipe._decide(Claim("c1", CAVEAT, CORPUS.corpus_id), retrieved, (caveat_rule,))

    assert governed.decision is Decision.UNVERIFIED
    assert classifier.hypotheses == []
