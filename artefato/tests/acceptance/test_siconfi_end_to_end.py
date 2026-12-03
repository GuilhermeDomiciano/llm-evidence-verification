"""Domain 2 end to end: the frozen SICONFI corpus through the governed pipeline."""

import json
from pathlib import Path

from evidence_governance.audit import JsonlHashChainAudit
from evidence_governance.corpus import load_corpus
from evidence_governance.derivation import check_derivations
from evidence_governance.domain import Claim, Decision, Verdict
from evidence_governance.domains import get_pack
from evidence_governance.pipeline import GovernancePipeline
from evidence_governance.retrieval import LexicalRetriever, RetrievedEvidence
from evidence_governance.verification import ControlledVerifier, derivable_values

EVALUATION = Path(__file__).parents[2] / "evaluation"
MANIFEST = EVALUATION / "corpus" / "siconfi-v1" / "manifest.json"
# Com top-5, a recuperação lexical não traz a linha da função em 16 de 16 perguntas
# de total (achado da Fase 2, passo a passo); com top-20 traz em todas. Estes testes
# medem a governança, então usam o top-k em que a evidência chega ao verificador.
TOP_K = 20


class FixedGenerator:
    def __init__(self, answer: str) -> None:
        self.answer = answer

    def generate(self, question: str, evidences: list[object]) -> str:
        return self.answer


def _question_and_row() -> tuple[dict, dict]:
    questions = json.loads(
        (EVALUATION / "questions" / "siconfi-v1" / "questions.json").read_text(encoding="utf-8")
    )
    question = next(q for q in questions if q["query_kind"] == "function_total")
    gold = [
        json.loads(line)
        for line in (EVALUATION / "gold" / "siconfi-v1" / "gold.jsonl")
        .read_text(encoding="utf-8")
        .splitlines()
    ]
    row = next(g for g in gold if g["question_id"] == question["id"])["evidence"]["matching_rows"][
        0
    ]
    return question, row


def _decisions(answer: str, question: str, tmp_path: Path) -> list[Decision]:
    corpus = load_corpus(MANIFEST)
    result = GovernancePipeline(
        retriever=LexicalRetriever(corpus.units),
        generator=FixedGenerator(answer),
        verifier=ControlledVerifier(
            corpus.contexts,
            derivable_values(corpus.units),
            get_pack(corpus.domain).identifier_columns,
        ),
        audit=JsonlHashChainAudit(tmp_path / "trail.jsonl"),
    ).run(question, corpus, top_k=TOP_K)
    return [claim.decision for claim in result.governed_claims]


def test_siconfi_corpus_loads_and_its_derivations_check() -> None:
    corpus = load_corpus(MANIFEST)
    assert corpus.domain == "siconfi"
    assert check_derivations(corpus.units, corpus.contexts) == corpus.derived_count > 0


def test_the_right_amount_is_verified(tmp_path: Path) -> None:
    question, row = _question_and_row()
    answer = f"Em {row['exercicio']}, Palmas liquidou {row['liquidado']} reais na função {row['funcao']}."
    assert _decisions(answer, question["question"], tmp_path) == [Decision.VERIFIED]


def test_finding_an_amount_from_the_wrong_column_of_the_same_row_is_also_verified(
    tmp_path: Path,
) -> None:
    """ACHADO, não comportamento desejado: o verificador liga o valor à linha, não à coluna.

    A frase diz "liquidou" com o valor empenhado da mesma função e exercício. O número
    existe na linha recuperada, então passa. Este teste fixa o comportamento atual
    para que a Fase 3 o meça e, se decidir corrigir, veja este teste mudar.
    """
    question, row = _question_and_row()
    answer = f"Em {row['exercicio']}, Palmas liquidou {row['empenhado']} reais na função {row['funcao']}."
    assert _decisions(answer, question["question"], tmp_path) == [Decision.VERIFIED]


def test_a_correct_fall_is_never_blocked_without_the_derived_unit() -> None:
    """Uma queda correta, ancorada nas duas linhas literais, não pode virar contradição."""
    corpus = load_corpus(MANIFEST)
    rows = [
        unit
        for unit in corpus.units
        if unit.derivation is None
        and unit.span_text.startswith(("2017;Legislativa;", "2018;Legislativa;"))
    ]
    assert len(rows) == 2
    verifier = ControlledVerifier(
        corpus.contexts,
        derivable_values(corpus.units),
        get_pack(corpus.domain).identifier_columns,
    )
    claim = Claim(
        id="claim-001",
        text="Entre 2017 e 2018 a despesa liquidada na função Legislativa caiu 1.678.169,61 reais.",
        source_context_id=rows[0].context_id,
    )
    result = verifier.verify(claim, [RetrievedEvidence(unit=u, score=1.0) for u in rows])
    assert result.verdict is not Verdict.CONTRADICTED
