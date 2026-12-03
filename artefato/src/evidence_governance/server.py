import json
from datetime import UTC, datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from evidence_governance.audit import JsonlHashChainAudit
from evidence_governance.corpus import load_corpus
from evidence_governance.domains import get_pack
from evidence_governance.export_run import export_run
from evidence_governance.generators import DeterministicGenerator, OllamaGenerator
from evidence_governance.pipeline import GovernancePipeline
from evidence_governance.retrieval import LexicalRetriever
from evidence_governance.verification import ControlledVerifier, derivable_values

LOOPBACK = {"127.0.0.1", "localhost", "::1"}


class ServerBindError(ValueError):
    """Raised when the server is asked to listen outside loopback."""


def _fresh_run(audit_dir: Path) -> tuple[str, Path]:
    """Um identificador e um caminho que nenhuma execução anterior usou.

    A trilha é append-only. Se duas execuções compartilharem arquivo, o registro
    deixa de descrever uma decisão e passa a descrever duas misturadas, o que já
    aconteceu com dois cliques no mesmo segundo.
    """
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%S%f")
    run_id = stamp
    attempt = 0
    while (audit_dir / f"live-{run_id}.jsonl").exists():
        attempt += 1
        run_id = f"{stamp}-{attempt}"
    return run_id, audit_dir / f"live-{run_id}.jsonl"


def run_live(
    question: str,
    manifest: Path,
    generator_name: str,
    top_k: int,
    audit_dir: Path,
) -> dict[str, object]:
    """Execute the pipeline and return the same shape the exporter returns."""
    corpus = load_corpus(manifest)
    generator = (
        OllamaGenerator.from_evaluation_root(manifest.parents[2])
        if generator_name == "ollama"
        else DeterministicGenerator()
    )
    audit_dir.mkdir(parents=True, exist_ok=True)
    run_id, audit_path = _fresh_run(audit_dir)
    GovernancePipeline(
        retriever=LexicalRetriever(corpus.units),
        generator=generator,
        verifier=ControlledVerifier(
            corpus.contexts,
            derivable_values(corpus.units),
            get_pack(corpus.domain).identifier_columns,
        ),
        audit=JsonlHashChainAudit(audit_path),
    ).run(question, corpus, top_k=top_k)
    return export_run(audit_path, run_id=run_id, source="live")


class _Handler(BaseHTTPRequestHandler):
    manifest: Path
    audit_dir: Path

    def do_POST(self) -> None:
        if self.path.rstrip("/") != "/ask":
            self._json(404, {"error": "rota desconhecida"})
            return
        length = int(self.headers.get("Content-Length", "0"))
        try:
            body = json.loads(self.rfile.read(length) or b"{}")
        except json.JSONDecodeError:
            self._json(400, {"error": "corpo não é JSON válido"})
            return
        question = str(body.get("question", "")).strip()
        if not question:
            self._json(400, {"error": "pergunta ausente"})
            return
        try:
            run = run_live(
                question,
                self.manifest,
                str(body.get("generator", "ollama")),
                int(body.get("top_k", 5)),
                self.audit_dir,
            )
        except Exception as error:  # noqa: BLE001 - the screen must see the reason
            self._json(500, {"error": str(error)})
            return
        self._json(200, run)

    def do_GET(self) -> None:
        self._json(405, {"error": "use POST /ask"})

    def do_OPTIONS(self) -> None:
        self.send_response(204)
        self._cors()
        self.end_headers()

    def log_message(self, format: str, *args: object) -> None:
        return

    def _cors(self) -> None:
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Access-Control-Allow-Methods", "POST, OPTIONS")

    def _json(self, status: int, payload: dict[str, object]) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self._cors()
        self.end_headers()
        self.wfile.write(body)


def build_server(host: str, port: int, manifest: Path, audit_dir: Path) -> ThreadingHTTPServer:
    """Serve the pipeline on loopback only.

    The server runs the pipeline on request, and D-116 was reopened on the
    condition that it stays on one machine. Refusing a non-loopback host in code
    is what keeps that condition true rather than merely documented.
    """
    if host not in LOOPBACK:
        raise ServerBindError("o servidor só escuta em loopback: 127.0.0.1")
    audit_dir.mkdir(parents=True, exist_ok=True)
    handler = type("BoundHandler", (_Handler,), {"manifest": manifest, "audit_dir": audit_dir})
    return ThreadingHTTPServer((host, port), handler)
