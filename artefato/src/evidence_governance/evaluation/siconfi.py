"""Collector for domain 2: Palmas municipal spending by function (SICONFI).

The RREO, Anexo 02, lists each government function followed by its
subfunctions, all under the same account code: the hierarchy exists only in
the order of the rows. A function is therefore recognised by arithmetic, not
by name: it is the row whose value equals the sum of the rows that follow it,
to the cent, in all four measured columns at once. A year that does not close
this way is refused, never written partially.
"""

import json
import re
import urllib.request
from collections.abc import Callable
from decimal import Decimal
from difflib import SequenceMatcher
from pathlib import Path

from evidence_governance.numbers import format_number

SICONFI_URL = (
    "https://apidatalake.tesouro.gov.br/ords/siconfi/tt/rreo?an_exercicio={year}"
    "&nr_periodo=6&co_tipo_demonstrativo=RREO&no_anexo=RREO-Anexo%2002&id_ente=1721000"
)
BLOCK = "Total das Despesas Exceto"
TOTAL_PREFIX = "DESPESAS (EXCETO INTRA-ORÇAMENTÁRIAS)"
# Linhas (II) e (III) vêm no mesmo bloco, depois das funções.
BLOCK_END = ("DESPESAS (INTRA-ORÇAMENTÁRIAS)", "TOTAL (III)")
COLUMNS = {
    "DOTAÇÃO INICIAL": "dotacao_inicial",
    "DOTAÇÃO ATUALIZADA (a)": "dotacao_atualizada",
    "DESPESAS EMPENHADAS ATÉ O BIMESTRE (b)": "empenhado",
    "DESPESAS LIQUIDADAS ATÉ O BIMESTRE (d)": "liquidado",
}
TABLE_COLUMNS = ("exercicio", "funcao", *COLUMNS.values())
CENT = Decimal("0.01")
COLLECTION_DATE = re.compile(r"\*\*Data da coleta:\*\* (\d{4}-\d{2}-\d{2})")


def corpus_fields(collected_on: str) -> dict[str, str]:
    """Manifest fields of the frozen SICONFI corpus, dated by its own collection."""
    return {
        "corpus_id": "siconfi-despesa-funcao-palmas-v1",
        "domain": "siconfi",
        "provenance": f"API de dados abertos do SICONFI (Tesouro Nacional), coletada em {collected_on} pelo comando collect-siconfi.",
        "scope": "RREO Anexo 02, bimestre 6, Palmas/TO (IBGE 1721000), despesas exceto intraorçamentárias, nível de função, exercícios 2017-2025.",
        "reporting_gap_rule": "Valores do RREO podem ser retificados pela prefeitura; o corpus vale para a data de coleta e não sustenta afirmação sobre exercício fora de 2017-2025.",
    }


def read_collection_date(methodology: Path) -> str:
    """The collection date the collector wrote, so the manifest never guesses it."""
    match = COLLECTION_DATE.search(methodology.read_text(encoding="utf-8"))
    if match is None:
        raise SiconfiStructureError(0, methodology.name, "metodologia sem data de coleta")
    return match.group(1)


def refuse_overwrite(path: Path, force: bool) -> None:
    """A frozen artefact is replaced only on explicit request."""
    if path.exists() and not force:
        raise FileExistsError(f"{path} já existe e está congelado; use --force para recriar")


class SiconfiStructureError(ValueError):
    """Raised when a year's rows do not close into functions and a total."""

    def __init__(self, year: int, funcao: str, detail: str) -> None:
        super().__init__(f"exercício {year}, {funcao}: {detail}")
        self.year = year
        self.funcao = funcao


def http_get(url: str) -> dict:
    with urllib.request.urlopen(url, timeout=60) as response:
        return json.loads(response.read().decode("utf-8"))


def fetch_rreo(year: int, transport: Callable[[str], dict] = http_get) -> list[dict]:
    """The RREO Anexo 02 items of one year, as the API returns them."""
    payload = transport(SICONFI_URL.format(year=year))
    if payload.get("hasMore"):
        raise SiconfiStructureError(year, "-", "a API devolveu resposta paginada")
    return list(payload["items"])


def _cents(value: object) -> Decimal:
    return Decimal(str(value)).quantize(CENT)


def _name(conta: str) -> str:
    return " ".join(conta.split())


def _columns(items: list[dict], year: int) -> tuple[list[str], dict[str, list[Decimal]]]:
    """Row names and one value list per measured column, aligned row by row.

    A column omits the rows that are zero in it, and a year may repeat a
    subfunction name, so rows cannot be matched by position nor by name. They
    are aligned as sequences: a row missing from one column is zero there.
    """
    block = [item for item in items if str(item.get("rotulo") or "").startswith(BLOCK)]
    names: list[str] = []
    values: dict[str, list[Decimal]] = {}
    for source, target in COLUMNS.items():
        rows = [item for item in block if item["coluna"] == source]
        column_names = [_name(str(item["conta"])) for item in rows]
        column_values = [_cents(item["valor"]) for item in rows]
        if not names:
            names = column_names
            values[target] = column_values
            continue
        matcher = SequenceMatcher(None, names, column_names, autojunk=False)
        merged_names: list[str] = []
        merged = {key: [] for key in values} | {target: []}
        for tag, i1, i2, j1, j2 in matcher.get_opcodes():
            if tag in ("equal", "delete", "replace"):
                span = range(i1, i2)
                merged_names.extend(names[i] for i in span)
                for key in values:
                    merged[key].extend(values[key][i] for i in span)
                if tag == "equal":
                    merged[target].extend(column_values[j1:j2])
                else:
                    merged[target].extend(Decimal(0) for _ in span)
            if tag in ("insert", "replace"):
                merged_names.extend(column_names[j1:j2])
                for key in values:
                    merged[key].extend(Decimal(0) for _ in range(j1, j2))
                merged[target].extend(column_values[j1:j2])
        names, values = merged_names, merged
    if not names or not names[0].startswith(TOTAL_PREFIX):
        raise SiconfiStructureError(year, "-", "bloco sem o total (I) na primeira linha")
    end = next(
        (index for index, name in enumerate(names) if index and name.startswith(BLOCK_END)),
        len(names),
    )
    return names[:end], {key: column[:end] for key, column in values.items()}


def function_rows(items: list[dict], year: int) -> list[dict[str, str]]:
    """One row per government function, with the four measured columns."""
    names, values = _columns(items, year)
    targets = list(COLUMNS.values())
    rows: list[dict[str, str]] = []
    index = 1
    while index < len(names):
        funcao = names[index]
        if funcao.startswith("FU"):
            raise SiconfiStructureError(year, funcao, "subfunção sem função antes dela")
        expected = {target: values[target][index] for target in targets}
        accumulated = {target: Decimal(0) for target in targets}
        cursor = index + 1
        while accumulated != expected:
            if cursor >= len(names):
                if cursor == index + 1:
                    # A última linha do bloco sem subfunções (ex.: Reserva de
                    # Contingência) é uma função inteira por si mesma.
                    break
                raise SiconfiStructureError(year, funcao, "subfunções não somam a função")
            for target in targets:
                accumulated[target] += values[target][cursor]
            cursor += 1
        # Subfunções zeradas logo após o fechamento ainda pertencem à função.
        while cursor < len(names) and names[cursor].startswith("FU"):
            if any(values[target][cursor] for target in targets):
                raise SiconfiStructureError(year, names[cursor], "subfunção fora de função")
            cursor += 1
        rows.append(
            {
                "exercicio": str(year),
                "funcao": funcao,
                **{target: format_number(expected[target]) for target in targets},
            }
        )
        index = cursor
    for target in targets:
        total = sum((Decimal(row[target].replace(",", ".")) for row in rows), Decimal(0))
        if total != values[target][0]:
            raise SiconfiStructureError(year, "total (I)", f"funções não somam o total em {target}")
    return rows


def write_table(rows: list[dict[str, str]], path: Path) -> None:
    lines = [";".join(TABLE_COLUMNS)]
    lines.extend(";".join(row[column] for column in TABLE_COLUMNS) for row in rows)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


METHODOLOGY = """# Metodologia de coleta — despesa por função de Palmas/TO (SICONFI)

- **Fonte:** API de dados abertos do SICONFI, Tesouro Nacional.
- **Relatório:** RREO, Anexo 02 (Demonstrativo da Execução das Despesas por Função/Subfunção), bimestre 6 (fechamento do exercício).
- **Ente:** município de Palmas/TO, código IBGE 1721000.
- **Exercícios:** {years}.
- **Data da coleta:** {collected_on} (UTC). A prefeitura pode retificar relatórios; este retrato vale para essa data.
- **Recorte:** bloco "Total das Despesas Exceto Intra-Orçamentárias", nível de função.
- **Colunas:** dotação inicial, dotação atualizada, despesas empenhadas até o bimestre e despesas liquidadas até o bimestre.

## Como função e subfunção foram separadas

A API não marca a hierarquia: todas as linhas têm o mesmo código de conta, e cada função vem seguida das suas subfunções. Uma linha é tratada como função quando o seu valor é igual, ao centavo e nas quatro colunas ao mesmo tempo, à soma das linhas que a seguem. As colunas omitem linhas zeradas, então as linhas são alinhadas como sequência antes da soma. Ao final, a soma das funções precisa ser igual ao total (I) em cada coluna. Um exercício que não fecha assim é recusado, nunca gravado pela metade.

Os exercícios 2015 e 2016 foram recusados por essa regra: o bloco não começa pelo total (I) no formato dos anos seguintes.

## URLs consultadas

{urls}
"""


def collect(
    years: list[int],
    output: Path,
    transport: Callable[[str], dict] = http_get,
    collected_on: str = "",
) -> list[dict[str, str]]:
    """Fetch every year, keep the raw answers, write the table and its methodology."""
    raw_dir = output / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    rows: list[dict[str, str]] = []
    for year in years:
        payload = transport(SICONFI_URL.format(year=year))
        (raw_dir / f"{year}.json").write_text(
            json.dumps(payload, ensure_ascii=False, indent=1) + "\n", encoding="utf-8"
        )
        if payload.get("hasMore"):
            raise SiconfiStructureError(year, "-", "a API devolveu resposta paginada")
        rows.extend(function_rows(list(payload["items"]), year))
    write_table(rows, output / "despesa_funcao_anual.csv")
    (output / "metodologia-coleta.md").write_text(
        METHODOLOGY.format(
            years=f"{min(years)}–{max(years)}" if len(years) > 1 else str(years[0]),
            collected_on=collected_on,
            urls="\n".join(f"- {SICONFI_URL.format(year=year)}" for year in years),
        ),
        encoding="utf-8",
    )
    return rows
