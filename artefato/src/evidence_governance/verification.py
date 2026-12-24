import re

from evidence_governance.arithmetic import wrong_arithmetic
from evidence_governance.binding import CellBinding
from evidence_governance.domain import (
    Claim,
    ContextObject,
    EvidenceObject,
    Verdict,
    VerificationResult,
)
from evidence_governance.numbers import NUMBER_TEXT, canonical_number, format_number
from evidence_governance.retrieval import RetrievedEvidence

NUMBER_PATTERN = re.compile(NUMBER_TEXT)
PAIR_PATTERN = re.compile(r"([a-z_]+)=(\S+)")
# Colunas que dizem QUAL linha é, não QUANTO ela mede. Uma frase que só cita
# identificador — o ano, o mês, a faixa — não afirma medição alguma, e tratá-la
# como verificada faz uma recusa do modelo parecer confirmada pela fonte.
IDENTIFIER_KEYS = frozenset({"ano", "mes", "faixa_etaria", "ano_inicial", "ano_final"})
# D-160: a faixa "[14–19]" também é citação; antes só a lista "[1, 3]" era.
CITATION_PATTERN = re.compile(r"\[\s*\d+(?:\s*(?:[,;e]|[-–—]|a)\s*\d+)*\s*\]")
# D-160: o marcador de lista que abre a frase ("2. O exercício é 2021.") não é valor.
LEADING_MARKER = re.compile(r"^\s*\d{1,2}[.)]\s+(?=\D)")


def extract_numbers(text: str) -> list[str]:
    """Every quantity the text asserts.

    A bracketed citation marker such as "[2]" points at an evidence item; it
    is a reference, not a quantity the claim asserts. Reading it as a value
    would leave a correct claim unverified.
    """
    cleaned = CITATION_PATTERN.sub(" ", text)
    return [canonical_number(match.group()) for match in NUMBER_PATTERN.finditer(cleaned)]


def _evidence_values(projected_text: str) -> set[str]:
    """Every value the evidence records, whether tabular or written in prose.

    A number printed literally in a text span is recorded evidence just as much
    as a CSV field is. Ignoring it would turn a supported claim into a
    contradiction, and contradictions block.
    """
    pairs = {canonical_number(value) for _, value in PAIR_PATTERN.findall(projected_text)}
    return pairs | set(extract_numbers(projected_text))


def _identifier_values(
    projected_text: str, identifier_columns: frozenset[str] = IDENTIFIER_KEYS
) -> set[str]:
    """Os valores que apenas dizem qual linha é: ano, mês, faixa.

    Prosa não tem colunas para separar, então não contribui identificador: supor
    o contrário faria frases legítimas deixarem de ser conferidas.
    """
    pairs = PAIR_PATTERN.findall(projected_text)
    return {canonical_number(value) for key, value in pairs if key in identifier_columns}


def _row_key(projected_text: str) -> str | None:
    """The value that identifies the row an evidence unit records.

    Both the CSV rows and the fixed-width summary tables of this corpus lead
    with their identifier, so the first number of the unit is its key. A unit
    only backs a claim that names this key, which is what binds a value to the
    row it belongs to.
    """
    numbers = extract_numbers(projected_text)
    return numbers[0] if numbers else None


def _build_evidence(
    claim: Claim, item: RetrievedEvidence, context: ContextObject, verdict: Verdict
) -> EvidenceObject:
    return EvidenceObject(
        claim_id=claim.id,
        context_id=item.unit.context_id,
        context_sha256=context.sha256,
        span_text=item.unit.span_text,
        span_start=item.unit.span_start,
        span_end=item.unit.span_end,
        verdict=verdict,
    )


class ControlledVerifier:
    """Deterministic, auditable claim checker.

    This is a controlled verifier written as explicit rules, not an approved
    machine-learning verifier. HHEM 2.1 and MiniCheck were measured on this
    corpus and rejected (see evaluation/selection/v1/report.json).

    Contradiction is deliberately hard to reach, because it blocks. A value the
    claim states that is missing from the retrieved evidence but present
    somewhere else in the corpus means retrieval fell short, not that the claim
    is false: that is neutral. Only a value absent from every registered source
    contradicts.
    """

    def __init__(
        self,
        contexts: dict[str, ContextObject],
        derivable_values: set[str] | None = None,
        identifier_columns: frozenset[str] = IDENTIFIER_KEYS,
        binding: CellBinding | None = None,
    ) -> None:
        self.contexts = contexts
        self.binding = binding
        self.identifier_columns = identifier_columns
        self._corpus_values = {
            number for context in contexts.values() for number in extract_numbers(context.content)
        } | (derivable_values or set())

    def verify(self, claim: Claim, evidences: list[RetrievedEvidence]) -> VerificationResult:
        consulted = [item.unit.id for item in evidences]
        # D-148 (A5): uma conta escrita na frase com resultado errado é contradita
        # pela própria frase, ligada ou não a uma linha do corpus.
        wrong = wrong_arithmetic(claim.text)
        if wrong is not None:
            return VerificationResult(
                Verdict.CONTRADICTED,
                None,
                consulted,
                f"conta errada na própria frase: {wrong.expression} dá "
                f"{format_number(wrong.computed)}, não {format_number(wrong.stated)}",
            )
        claim_numbers = extract_numbers(LEADING_MARKER.sub("", claim.text))
        if not evidences:
            return VerificationResult(
                Verdict.NEUTRAL, None, consulted, "nenhuma evidência recuperada"
            )
        if not claim_numbers:
            return VerificationResult(
                Verdict.NEUTRAL,
                None,
                consulted,
                "a frase não afirma valor nenhum: não há o que conferir",
                checkable=False,
            )
        identifiers = {
            value
            for item in evidences
            for value in _identifier_values(item.unit.projected_text, self.identifier_columns)
        }
        if identifiers and set(claim_numbers) <= identifiers:
            return VerificationResult(
                Verdict.NEUTRAL,
                None,
                consulted,
                "a frase cita identificador, mas não afirma valor medido: não há o que conferir",
                checkable=False,
            )
        anchoring = [
            item for item in evidences if _row_key(item.unit.projected_text) in set(claim_numbers)
        ]
        if not anchoring:
            return VerificationResult(
                Verdict.NEUTRAL,
                None,
                consulted,
                "nenhuma evidência recuperada é identificada por um valor citado no claim",
            )
        recorded = {
            value for item in anchoring for value in _evidence_values(item.unit.projected_text)
        }
        cited = max(
            anchoring,
            key=lambda item: (
                len(_evidence_values(item.unit.projected_text) & set(claim_numbers)),
                # empate estável: o identificador decide, nunca a ordem de chegada
                [-ord(char) for char in item.unit.id],
            ),
        )
        context = self.contexts[cited.unit.context_id]
        unmatched = [number for number in claim_numbers if number not in recorded]
        if not unmatched and self.binding is not None:
            # D-160: o valor está na linha; falta conferir se está na célula nomeada.
            mismatch = self.binding.mismatch(
                LEADING_MARKER.sub("", claim.text),
                [item.unit.projected_text for item in anchoring],
            )
            if mismatch is not None:
                return VerificationResult(
                    Verdict.NEUTRAL,
                    None,
                    consulted,
                    f"valor consta da linha, mas não da célula que a frase nomeia: {mismatch}",
                )
        if not unmatched:
            return VerificationResult(
                Verdict.SUPPORTED,
                _build_evidence(claim, cited, context, Verdict.SUPPORTED),
                consulted,
                "todos os valores do claim constam da evidência recuperada",
                cited_unit_id=cited.unit.id,
            )
        elsewhere = [number for number in unmatched if number in self._corpus_values]
        if elsewhere:
            return VerificationResult(
                Verdict.NEUTRAL,
                None,
                consulted,
                f"valor consta do corpus mas fora da evidência recuperada: {', '.join(elsewhere)}",
            )
        return VerificationResult(
            Verdict.CONTRADICTED,
            _build_evidence(claim, cited, context, Verdict.CONTRADICTED),
            consulted,
            f"valor ausente de toda fonte registrada do corpus: {', '.join(unmatched)}",
            cited_unit_id=cited.unit.id,
        )


def governed_verifier(corpus: object) -> ControlledVerifier:
    """The verifier the artefact ships for a corpus, with the domain's cell binding (D-160)."""
    from evidence_governance.domains import get_pack

    pack = get_pack(corpus.domain)
    binding = (
        CellBinding.from_units(
            corpus.units,
            pack.measure_labels,
            pack.text_identifier_columns,
            pack.identifier_columns,
        )
        if pack.measure_labels
        else None
    )
    return ControlledVerifier(
        corpus.contexts, derivable_values(corpus.units), pack.identifier_columns, binding
    )


def derivable_values(units: list[object]) -> set[str]:
    """Every value the declared derivations produce.

    A derived value appears in no source line, so the verifier must know the
    derivable space before it is allowed to contradict a claim that cites one.
    """
    # Lido como o claim é lido: sem sinal. Quem escreve "caiu 1.678.169,61" afirma o
    # valor absoluto de uma diferença negativa; com o sinal, os dois lados nunca
    # se encontrariam e uma queda correta seria bloqueada como contradição.
    return {
        number
        for unit in units
        if getattr(unit, "derivation", None) is not None
        for number in extract_numbers(unit.derivation.value)
    }
