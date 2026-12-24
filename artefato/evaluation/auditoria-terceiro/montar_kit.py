"""Monta o kit cego de auditoria por terceiro (ver PROTOCOLO.md, escrito antes).

Lê records.jsonl e as trilhas originais (somente leitura), sorteia com a semente
do protocolo, copia as trilhas para kit/trilhas/T01..T12.jsonl (T11 e T12: EMENDA 1), adultera duas
cópias e grava gabarito/GABARITO.json. Rodar de dentro de artefato/:

    uv run python evaluation/auditoria-terceiro/montar_kit.py
"""

import hashlib
import json
import random
import re
import shutil
from pathlib import Path

SEED = 20261206
HERE = Path(__file__).resolve().parent
ARTEFATO = HERE.parents[1]
KIT = HERE / "kit"
GABARITO = HERE / "gabarito"
DOMAINS = {"internacoes": "evaluation/corpus/v2", "siconfi": "evaluation/corpus/siconfi-v1"}
MODELS = ("qwen7b", "qwen14b", "granite8b", "opus", "sonnet-d137")
ROUNDS = [(d, f"v2-{d}-{m}") for d in DOMAINS for m in MODELS]
DECISION = {
    "verified": "exibida verificada",
    "unverified": "exibida com marca",
    "blocked": "retida",
}
# Campos de texto que podem receber a adulteração, por tipo de evento.
TARGETS = ("evidence_retrieved", "answer_generated", "claim_decided", "response_rendered")
INK, MUTED, ACCENT, LINE = "1F2937", "6B7280", "2563EB", "E5E7EB"


def canonical_json(value: object) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), sort_keys=True)


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def claim_state(claim: dict) -> str:
    if claim["blocked"]:
        return "blocked"
    if claim["marked_unverified"]:
        return "unverified"
    assert claim["displayed"], claim
    return "verified"


def l2_records(round_name: str) -> list[dict]:
    path = ARTEFATO / "evaluation/runs" / round_name / "records.jsonl"
    records = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    return [record for record in records if record["condition"] == "L2"]


def draw_sample(rng: random.Random) -> list[dict]:
    drawn = []
    for domain, round_name in ROUNDS:
        records = {record["run_id"]: record for record in l2_records(round_name)}
        strict, relaxed = [], []
        for run_id, record in records.items():
            states = {claim_state(claim) for claim in record["claims"]}
            if states & {"blocked", "unverified"}:
                relaxed.append(run_id)
                if "verified" in states:
                    strict.append(run_id)
        pool = sorted(strict) or sorted(relaxed)
        run_id = rng.choice(pool)
        drawn.append(
            {
                "dominio": domain,
                "rodada": round_name,
                "run_id": run_id,
                "record": records[run_id],
                "elegiveis": len(pool),
                "criterio_relaxado": not strict,
            }
        )
    return drawn


def draw_retention_stratum(rng: random.Random, already: list[dict]) -> list[dict]:
    """EMENDA 1: uma execução com retenção por domínio, fora as dez já sorteadas."""
    taken = {(item["rodada"], item["run_id"]) for item in already}
    pools: dict[str, dict[tuple[str, str], dict]] = {}
    for domain, round_name in ROUNDS:
        for record in l2_records(round_name):
            blocked = any(claim["blocked"] for claim in record["claims"])
            if blocked and (round_name, record["run_id"]) not in taken:
                pools.setdefault(domain, {})[(round_name, record["run_id"])] = record
    drawn = []
    for domain in DOMAINS:
        source = domain if pools.get(domain) else next(d for d in DOMAINS if pools.get(d))
        pool = {key: rec for key, rec in pools[source].items() if key not in taken}
        round_name, run_id = rng.choice(sorted(pool))
        taken.add((round_name, run_id))
        drawn.append(
            {
                "dominio": source,
                "rodada": round_name,
                "run_id": run_id,
                "record": pool[(round_name, run_id)],
                "elegiveis": len(pool),
                "criterio_relaxado": False,
                "dominio_substituto": source != domain,
            }
        )
    return drawn


def line_of(text: str, offset: int) -> int:
    return text.count("\n", 0, offset) + 1


def answer_key(item: dict, corpus_dir: Path) -> dict:
    """Respostas corretas de uma trilha, tiradas da trilha ORIGINAL e do registro."""
    record = item["record"]
    trail = ARTEFATO / record["audit_path"]
    assert sha256_file(trail) == record["audit_hash"], f"âncora não confere: {trail}"
    events = [json.loads(line) for line in trail.read_text(encoding="utf-8").splitlines()]
    for raw, event in zip(trail.read_text(encoding="utf-8").splitlines(), events, strict=True):
        assert raw == canonical_json(event), "linha da trilha não está na forma canônica"
    question = next(e for e in events if e["event_type"] == "question_received")
    corpus_id = events[0]["payload"]["corpus_id"]
    evidences = {
        evidence["unit_id"]: evidence
        for event in events
        if event["event_type"] == "evidence_retrieved"
        for evidence in event["payload"]["evidences"]
    }
    decided = [e["payload"] for e in events if e["event_type"] == "claim_decided"]
    assert [d["decision"] for d in decided] == [claim_state(c) for c in record["claims"]]
    assert [d["text"] for d in decided] == [c["text"] for c in record["claims"]]
    claims = {}
    for payload in decided:
        entry: dict[str, object] = {
            "texto": payload["text"],
            "decisao": DECISION[payload["decision"]],
            "justificativa_registrada": payload["rationale"],
        }
        if "safety_downgrade" in payload:
            entry["rebaixamento_safety"] = payload["safety_downgrade"]
        if payload["decision"] == "verified":
            evidence = evidences[payload["cited_unit_id"]]
            source = (corpus_dir / evidence["source_name"]).read_text(encoding="utf-8")
            entry["unit_id"] = payload["cited_unit_id"]
            entry["arquivo"] = evidence["source_name"]
            entry["tipo_evidencia"] = evidence["kind"]
            if evidence["kind"] == "literal":
                start, end = evidence["span_start"], evidence["span_end"]
                assert source[start:end] == evidence["span_text"]
                assert line_of(source, start) == line_of(source, end - 1)
                entry["localizador"] = str(line_of(source, start))
                entry["trecho"] = evidence["span_text"]
            else:
                derivation = payload["derivation"]
                assert derivation["formula"] == evidence["formula"]
                entry["localizador"] = derivation["formula"]
                entry["valor_calculado"] = derivation["value"]
                entry["linhas_dos_operandos"] = [
                    line_of(source, operand["span_start"]) for operand in derivation["inputs"]
                ]
        if payload["decision"] == "blocked":
            prefix = "valor ausente de toda fonte registrada do corpus: "
            assert payload["rationale"].startswith(prefix), payload["rationale"]
            entry["valor_retencao"] = payload["rationale"][len(prefix) :].split()
        claims[payload["claim_id"]] = entry
    return {
        "rodada": item["rodada"],
        "run_id": item["run_id"],
        "modelo": record["model"],
        "categoria": record["category"],
        "elegiveis_na_rodada": item["elegiveis"],
        "criterio_relaxado": item["criterio_relaxado"],
        "trilha_original": record["audit_path"],
        "audit_hash_original": record["audit_hash"],
        "corpus_id": corpus_id,
        "eventos": len(events),
        "pergunta": question["payload"]["question"],
        "adulterada": False,
        "corrente_confere": "sim",
        "evento_quebra": None,
        "afirmacoes": claims,
    }


def tamper(rng: random.Random, path: Path) -> dict:
    """Troca UM dígito em um campo de texto de um evento; não recalcula hash nenhum."""
    lines = path.read_text(encoding="utf-8").splitlines()
    events = [json.loads(line) for line in lines]

    def fields(event: dict) -> list[tuple[str, dict, str]]:
        payload = event["payload"]
        if event["event_type"] == "evidence_retrieved":
            return [
                (f"payload.evidences[{i}].span_text", evidence, "span_text")
                for i, evidence in enumerate(payload["evidences"])
            ]
        if event["event_type"] == "claim_decided":
            return [("payload.text", payload, "text")]
        return [("payload.answer", payload, "answer")]

    def with_digit(event: dict) -> list[tuple[str, dict, str]]:
        return [field for field in fields(event) if re.search(r"\d", field[1][field[2]])]

    candidates = [
        index
        for index, event in enumerate(events)
        if event["event_type"] in TARGETS and with_digit(event)
    ]
    index = rng.choice(candidates)
    label, holder, key = rng.choice(with_digit(events[index]))
    before = holder[key]
    position = rng.choice([m.start() for m in re.finditer(r"\d", before)])
    new_digit = str((int(before[position]) + 1) % 10)
    holder[key] = before[:position] + new_digit + before[position + 1 :]
    lines[index] = canonical_json(events[index])  # event_hash antigo fica como estava
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    window = slice(max(0, position - 30), position + 30)
    return {
        "evento": index + 1,
        "tipo_evento": events[index]["event_type"],
        "campo": label,
        "posicao_no_campo": position,
        "digito_original": before[position],
        "digito_adulterado": new_digit,
        "contexto_original": before[window],
        "contexto_adulterado": holder[key][window],
    }


def copy_sources() -> dict[str, str]:
    corpus_ids = {}
    for domain, relative in DOMAINS.items():
        source = ARTEFATO / relative
        corpus_id = json.loads((source / "manifest.json").read_text(encoding="utf-8"))["corpus_id"]
        target = KIT / "fontes" / corpus_id
        target.mkdir(parents=True)
        for file in sorted(source.iterdir()):
            shutil.copyfile(file, target / file.name)
        corpus_ids[domain] = corpus_id
    return corpus_ids


def blank_sheet(key: dict) -> dict:
    return {
        "auditor": "",
        "trilhas": {
            name: {
                "inicio": "",
                "fim": "",
                "pergunta": "",
                "corrente_confere": "",
                "evento_quebra": None,
                "afirmacoes": {
                    claim_id: {
                        "decisao": "",
                        "arquivo": "",
                        "localizador": "",
                        "valor_retencao": "",
                    }
                    for claim_id in trail["afirmacoes"]
                },
            }
            for name, trail in key["trilhas"].items()
        },
    }


STEPS = (
    "Leia o GUIA.md antes de começar. Ele explica a trilha e a conferência do hash.",
    "Uma trilha por vez. Anote a hora de início antes de abrir o arquivo e a de fim ao terminar.",
    "Transcreva a pergunta feita, como aparece na trilha.",
    (
        "Para cada afirmação (uma linha por afirmação, já numerada como na trilha), "
        "escolha a decisão no menu: exibida verificada, exibida com marca ou retida."
    ),
    (
        "Se foi exibida verificada: escreva o arquivo-fonte e a linha desse arquivo que a "
        "sustenta (a primeira linha do arquivo é a 1). Se a evidência é um valor calculado, "
        "escreva no lugar da linha a fórmula como registrada."
    ),
    "Se foi retida: escreva o valor (ou os valores) que motivou a retenção, como registrado.",
    "Se foi exibida com marca: basta a decisão.",
    (
        "Confira a corrente de hash da trilha e responda sim ou não. Se não, escreva o número "
        "do evento em que ela quebra (a primeira linha do arquivo é o evento 1)."
    ),
    "Use só o que está no kit. Não peça ajuda ao autor nem a outro auditor.",
)


def write_workbook(key: dict, path: Path) -> None:
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.worksheet.datavalidation import DataValidation

    thin = Side(style="thin", color=LINE)
    box = Border(left=thin, right=thin, top=thin, bottom=thin)
    wrap = Alignment(wrap_text=True, vertical="top")
    book = Workbook()
    guide = book.active
    guide.title = "Comece aqui"
    guide.sheet_view.showGridLines = False
    for column, width in (("A", 3), ("B", 6), ("C", 110)):
        guide.column_dimensions[column].width = width
    guide["B2"] = "Auditoria da trilha: folha de respostas"
    guide["B2"].font = Font(size=20, bold=True, color=INK)
    guide["B3"] = (
        "Você recebeu registros de execuções de um sistema que confere por código os números "
        "de respostas geradas por modelo de linguagem. Sua tarefa é dizer, só com os registros, "
        "o que o sistema decidiu sobre cada afirmação e se o registro está íntegro."
    )
    guide["B3"].font = Font(size=11, color=MUTED)
    guide["B3"].alignment = Alignment(wrap_text=True, vertical="top")
    guide.merge_cells("B3:C3")
    guide.row_dimensions[3].height = 48
    guide["B5"] = "Seu papel (ex.: auditor-1):"
    guide["B5"].font = Font(bold=True, color=INK)
    guide.merge_cells("B5:C5")
    guide["B6"].border = Border(left=thin, right=thin, top=thin, bottom=thin)
    guide.merge_cells("B6:C6")
    guide["B8"] = "Como fazer"
    guide["B8"].font = Font(size=13, bold=True, color=INK)
    for offset, text in enumerate(STEPS):
        row = 9 + offset
        number = guide.cell(row, 2, offset + 1)
        number.font = Font(bold=True, color=ACCENT, size=12)
        number.alignment = Alignment(horizontal="right", vertical="top")
        guide.cell(row, 3, text).alignment = wrap
        guide.row_dimensions[row].height = 18 if len(text) < 110 else 34

    sheet = book.create_sheet("Respostas")
    sheet.sheet_view.showGridLines = False
    widths = (("A", 8), ("B", 34), ("C", 24), ("D", 30), ("E", 44), ("F", 26), ("G", 40))
    for column, width in widths:
        sheet.column_dimensions[column].width = width
    sheet.column_dimensions["H"].hidden = True
    sheet["B1"] = "Respostas: um bloco por trilha"
    sheet["B1"].font = Font(size=16, bold=True, color=INK)
    decisions = DataValidation(
        type="list", formula1='"' + ",".join(DECISION.values()) + '"', allow_blank=True
    )
    yes_no = DataValidation(type="list", formula1='"sim,não"', allow_blank=True)
    sheet.add_data_validation(decisions)
    sheet.add_data_validation(yes_no)
    answer_fill = PatternFill("solid", fgColor="EFF6FF")
    row = 3
    for name, trail in key["trilhas"].items():
        badge = sheet.cell(row, 1, name)
        badge.font = Font(bold=True, color="FFFFFF", size=12)
        badge.fill = PatternFill("solid", fgColor=ACCENT)
        badge.alignment = Alignment(horizontal="center")
        title = sheet.cell(row, 2, f"Trilha {name}  (arquivo trilhas/{name}.jsonl)")
        title.font = Font(bold=True, size=12, color=INK)
        row += 1
        meta = (
            ("inicio", "Hora de início (HH:MM)"),
            ("pergunta", "Pergunta feita"),
            ("corrente", "A corrente de hash confere? (sim/não)"),
            ("evento", "Se não: em qual evento quebra? (número)"),
        )
        for field, label in meta:
            sheet.cell(row, 2, label).font = Font(color=INK)
            cell = sheet.cell(row, 3)
            cell.border = box
            cell.fill = answer_fill
            cell.alignment = wrap
            if field == "pergunta":
                sheet.merge_cells(start_row=row, start_column=3, end_row=row, end_column=7)
                sheet.row_dimensions[row].height = 30
            if field == "corrente":
                yes_no.add(cell)
            sheet.cell(row, 8, f"{name}|{field}")
            row += 1
        headers = (
            "Afirmação",
            "Decisão",
            "Se verificada: arquivo-fonte",
            "Se verificada: linha do arquivo (ou fórmula, se calculada)",
            "Se retida: valor que motivou",
            "Observação (opcional)",
        )
        for column, header in enumerate(headers, start=2):
            cell = sheet.cell(row, column, header)
            cell.font = Font(bold=True, color="FFFFFF", size=10)
            cell.fill = PatternFill("solid", fgColor=INK)
            cell.alignment = wrap
            cell.border = box
        sheet.row_dimensions[row].height = 30
        row += 1
        for claim_id in trail["afirmacoes"]:
            sheet.cell(row, 2, claim_id).font = Font(color=INK)
            for column in range(3, 8):
                cell = sheet.cell(row, column)
                cell.border = box
                cell.alignment = wrap
                cell.number_format = "@"
                if column < 7:
                    cell.fill = answer_fill
            decisions.add(sheet.cell(row, 3))
            sheet.cell(row, 8, f"{name}|{claim_id}")
            row += 1
        sheet.cell(row, 2, "Hora de fim (HH:MM)").font = Font(color=INK)
        sheet.cell(row, 3).border = box
        sheet.cell(row, 3).fill = answer_fill
        sheet.cell(row, 8, f"{name}|fim")
        row += 3
    sheet.cell(2, 8, "chave")
    sheet.freeze_panes = "A3"
    book.save(path)


def main() -> None:
    assert (HERE / "PROTOCOLO.md").exists(), "o protocolo vem antes do sorteio"
    for name in ("trilhas", "fontes"):
        shutil.rmtree(KIT / name, ignore_errors=True)
    (KIT / "trilhas").mkdir(parents=True)
    GABARITO.mkdir(exist_ok=True)
    corpus_ids = copy_sources()

    rng = random.Random(SEED)
    drawn = draw_sample(rng)  # passo 1
    rng.shuffle(drawn)  # passo 2
    tampered = sorted(rng.sample(range(10), 2))  # passo 3

    key: dict[str, object] = {
        "semente": SEED,
        "montado_por": "evaluation/auditoria-terceiro/montar_kit.py",
        "fontes_no_kit": corpus_ids,
        "trilhas": {},
    }

    def place(index: int, item: dict) -> None:
        name = f"T{index + 1:02d}"
        corpus_dir = ARTEFATO / DOMAINS[item["dominio"]]
        entry = answer_key(item, corpus_dir)
        assert entry["corpus_id"] == corpus_ids[item["dominio"]]
        target = KIT / "trilhas" / f"{name}.jsonl"
        shutil.copyfile(ARTEFATO / item["record"]["audit_path"], target)
        if index in tampered:  # passo 4
            change = tamper(rng, target)
            entry.update(
                adulterada=True,
                corrente_confere="nao",
                evento_quebra=change["evento"],
                adulteracao=change,
            )
        else:
            assert sha256_file(target) == entry["audit_hash_original"]
        entry["sha256_no_kit"] = sha256_file(target)
        entry["estrato"] = "retencao (EMENDA 1)" if index >= 10 else "original"
        if index >= 10:
            entry["elegiveis_no_dominio"] = item["elegiveis"]
            entry["dominio_substituto"] = item["dominio_substituto"]
        key["trilhas"][name] = entry  # type: ignore[index]

    for index, item in enumerate(drawn):
        place(index, item)
    # passo 5 (EMENDA 1): só depois do passo 4, para os passos 1 a 4 ficarem como estavam
    for index, item in enumerate(draw_retention_stratum(rng, drawn), start=len(drawn)):
        place(index, item)

    (GABARITO / "GABARITO.json").write_text(
        json.dumps(key, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (KIT / "FOLHA.json").write_text(
        json.dumps(blank_sheet(key), ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    write_workbook(key, KIT / "FOLHA.xlsx")
    for name, entry in key["trilhas"].items():  # type: ignore[union-attr]
        mark = f"ADULTERADA no evento {entry['evento_quebra']}" if entry["adulterada"] else ""
        print(name, entry["rodada"], entry["run_id"], len(entry["afirmacoes"]), mark)


if __name__ == "__main__":
    main()
