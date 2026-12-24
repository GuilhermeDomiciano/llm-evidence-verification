"""Ligação do valor à célula (D-160).

O verificador ligava o valor à linha pelo identificador numérico que abre o
trecho (o ano). Um valor de outra coluna da mesma linha, ou de outra função do
mesmo ano, saía como verificado. Este módulo confere, para cada valor que a
frase afirma, se a célula em que ele está registrado é a que a frase nomeia:
a coluna medida (pelo rótulo mais próximo) e o identificador textual da linha
(a função, pelo nome mais próximo).

A regra só rebaixa. Ela nunca verifica o que o verificador não verificou, e só
age quando a frase NOMEIA uma coluna ou uma função diferente da célula. Frase
que não nomeia nada fica como estava: é limite declarado.
"""

import re
import unicodedata
from dataclasses import dataclass

from evidence_governance.numbers import NUMBER_TEXT, canonical_number

KEY = re.compile(r"(?:^|\s)([a-z_]+)=")
NUMBER = re.compile(NUMBER_TEXT)
CITATION = re.compile(r"\[[^\]\n]{0,40}\]")
WHOLE_TABLE = re.compile(r"\btodas as func|\btotal\b|\bsoma\b|\bsomando\b|\bao todo\b")
DERIVED_PREFIXES = ("diferenca_",)


def normalize(text: str) -> str:
    """Minúsculas e sem acento, com o mesmo comprimento do texto em NFC."""
    out = []
    for char in unicodedata.normalize("NFC", text):
        base = unicodedata.normalize("NFD", char)[0]
        out.append(base.casefold() if len(base.casefold()) == 1 else base)
    return "".join(out)


def cells(projected_text: str) -> dict[str, str]:
    """`coluna=valor` de um trecho tabular; o valor vai até a próxima coluna."""
    marks = list(KEY.finditer(projected_text))
    out = {}
    for index, mark in enumerate(marks):
        end = marks[index + 1].start() if index + 1 < len(marks) else len(projected_text)
        out[mark.group(1)] = projected_text[mark.end() : end].strip()
    return out


def base_column(column: str) -> str:
    for prefix in DERIVED_PREFIXES:
        if column.startswith(prefix):
            return column[len(prefix) :]
    return column


@dataclass(frozen=True)
class Mention:
    start: int
    end: int
    what: frozenset[str]


# Entre o valor e uma menção que o segue só podem vir conectivos: "R$ 4.510.400, na
# dotação inicial", "321.377.379,30 em Urbanismo", "R$ 9 milhões (empenhado)".
# Só espaço não basta: em "dotacao_atualizada=X liquidado=Y" o rótulo seguinte é de Y.
# Um particípio no meio ("R$ Y liquidados em Urbanismo") ainda liga o valor ao nome.
ATTACHED_AFTER = re.compile(
    # vírgula sozinha separa itens de lista ("inicial de X, atualizada de Y"): só liga
    # seguida de preposição ("X, na dotação inicial"); parêntese liga sozinho ("X (empenhado)").
    r"\s*(?:reais\s*)?(?:\(\s*|,\s*(?:na|no|em|da|do|de|para\s+a|para\s+o|com|como)\s+"
    r"|(?:\w+(?:ad|id)[oa]s?\s+)?(?:na|no|em|da|do|de|para\s+a|para\s+o|para)\s+"
    r"(?:despesas?\s+)?)"
    r"(?:(?:a|o)\s+)?(?:funcao\s+)?(?:(?:a|o)\s+)?"
)
# Rótulo colado antes por "=" ou ":" rege o valor, como numa linha transcrita.
GLUED_BEFORE = re.compile(r"\s*[=:]\s*(?:r\$\s*)?")


def _governing(
    mentions: list[Mention], start: int, end: int, text: str = ""
) -> frozenset[str] | None:
    """O que rege um valor.

    A menção colada logo depois dele, ligada só por conectivo; senão a que
    termina antes dele, mais próxima; senão a primeira depois.
    """
    before = [m for m in mentions if m.end <= start]
    if before and text:
        last = max(before, key=lambda m: m.end)
        if GLUED_BEFORE.fullmatch(text[last.end : start]):
            return last.what
    after = [m for m in mentions if m.start >= end]
    if after and text:
        first = min(after, key=lambda m: m.start)
        if ATTACHED_AFTER.fullmatch(text[end : first.start]):
            return first.what
    before = [m for m in mentions if m.end <= start]
    if before:
        return max(before, key=lambda m: m.end).what
    after = [m for m in mentions if m.start >= end]
    if after:
        return min(after, key=lambda m: m.start).what
    return None


@dataclass(frozen=True)
class CellBinding:
    """O vocabulário de um domínio para dizer de que célula a frase fala."""

    # (expressão regular sobre o texto normalizado, colunas que ela nomeia)
    measure_labels: tuple[tuple[str, frozenset[str]], ...]
    text_identifier_columns: frozenset[str]
    identifier_columns: frozenset[str]
    names: frozenset[str]  # valores normalizados das colunas de identificador textual

    @classmethod
    def from_units(
        cls,
        units: list[object],
        measure_labels: tuple[tuple[str, frozenset[str]], ...],
        text_identifier_columns: frozenset[str],
        identifier_columns: frozenset[str],
    ) -> CellBinding:
        names = {
            normalize(value)
            for unit in units
            for column, value in cells(unit.projected_text).items()
            if column in text_identifier_columns and value
        }
        return cls(measure_labels, text_identifier_columns, identifier_columns, frozenset(names))

    def _label_mentions(self, text: str) -> list[Mention]:
        found: list[Mention] = []
        # rótulo mais específico primeiro: "dotacao inicial" antes de "dotacao"
        for pattern, columns in sorted(self.measure_labels, key=lambda item: -len(item[0])):
            for match in re.finditer(pattern, text):
                if any(m.start < match.end() and match.start() < m.end for m in found):
                    continue
                found.append(Mention(match.start(), match.end(), columns))
        return found

    def _name_mentions(self, text: str) -> list[Mention]:
        found: list[Mention] = []
        for name in sorted(self.names, key=len, reverse=True):
            for match in re.finditer(rf"(?<![a-z0-9]){re.escape(name)}(?![a-z0-9])", text):
                if any(m.start < match.end() and match.start() < m.end for m in found):
                    continue
                found.append(Mention(match.start(), match.end(), frozenset({name})))
        return found

    def mismatch(self, claim_text: str, evidence_texts: list[str]) -> str | None:
        """Por que algum valor da frase não está na célula que ela nomeia; None se está tudo certo."""
        text = normalize(CITATION.sub(lambda m: " " * len(m.group()), claim_text))
        labels = self._label_mentions(text)
        names = self._name_mentions(text)
        claim_numbers = {canonical_number(m.group().rstrip(".")) for m in NUMBER.finditer(text)}
        whole = bool(WHOLE_TABLE.search(text))
        rows = []
        for evidence in evidence_texts:
            row = cells(evidence)
            if not row:
                continue
            row_names = {normalize(v) for c, v in row.items() if c in self.text_identifier_columns}
            measured = {}
            for column, value in row.items():
                if column in self.identifier_columns or column in self.text_identifier_columns:
                    continue
                if NUMBER.fullmatch(value) or NUMBER.fullmatch(value.lstrip("-")):
                    measured[column] = canonical_number(value.lstrip("-"))
            identifiers = {
                canonical_number(v) for c, v in row.items() if c in self.identifier_columns
            }
            rows.append((row_names, measured, identifiers))
        identifiers = set().union(*(r[2] for r in rows)) if rows else set()
        for match in NUMBER.finditer(text):
            value = canonical_number(match.group().rstrip("."))
            if value in identifiers:
                continue
            where = [
                (row_names, base_column(column), row_identifiers)
                for row_names, measured, row_identifiers in rows
                for column, recorded in measured.items()
                if recorded == value
            ]
            if not where:
                continue
            named_columns = _governing(labels, match.start(), match.end(), text)
            named_row = _governing(names, match.start(), match.end(), text)
            ok = any(
                # D-160, adendo: todo identificador da célula (o ano, ou os dois anos
                # de uma diferença) tem de estar na frase; "2018 a 2021" não é "2018 a 2025".
                row_identifiers <= claim_numbers
                and (named_columns is None or column in named_columns)
                and (
                    named_row is None
                    or (row_names and named_row <= row_names)
                    or (not row_names and whole)
                )
                for row_names, column, row_identifiers in where
            )
            if not ok:
                recorded_in = sorted(
                    {
                        f"{'/'.join(sorted(n)) or 'total'}:{column}:{'/'.join(sorted(ids))}"
                        for n, column, ids in where
                    }
                )
                said = "/".join(sorted(named_row or [])) or "-"
                said_columns = "/".join(sorted(named_columns or [])) or "-"
                return (
                    f"{match.group().rstrip('.')} está registrado em {', '.join(recorded_in)}, "
                    f"e a frase nomeia {said}:{said_columns}"
                )
        return None
