import json
import threading
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import pytest

from evidence_governance.server import ServerBindError, build_server, run_live

MANIFEST = Path(__file__).parents[2] / "evaluation" / "corpus" / "v1" / "manifest.json"


def test_a_live_run_has_the_same_shape_as_an_exported_one(tmp_path) -> None:
    from evidence_governance.export_run import export_run

    live = run_live(
        "Quantas internações no ano 2008 e mes 1?",
        MANIFEST,
        "deterministic",
        5,
        tmp_path / "vivo",
    )
    recorded = export_run(Path(live["audit"]["path"]), run_id=live["run_id"])

    assert live["source"] == "live"
    assert set(live) == set(recorded)
    assert live["question"] == recorded["question"]
    assert live["counts"] == recorded["counts"]
    assert live["audit"]["chain_verified"] is True


def test_server_refuses_to_listen_outside_loopback(tmp_path) -> None:
    with pytest.raises(ServerBindError):
        build_server("0.0.0.0", 0, MANIFEST, tmp_path)


def test_post_ask_returns_a_run(tmp_path) -> None:
    server = build_server("127.0.0.1", 0, MANIFEST, tmp_path)
    port = server.server_address[1]
    threading.Thread(target=server.handle_request, daemon=True).start()

    request = Request(
        f"http://127.0.0.1:{port}/ask",
        data=json.dumps(
            {"question": "Quantas internações no ano 2008 e mes 1?", "top_k": 5}
        ).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urlopen(request, timeout=60) as response:
        payload = json.loads(response.read())

    server.server_close()
    assert payload["source"] == "live"
    assert payload["claims"]


def test_get_is_not_allowed(tmp_path) -> None:
    server = build_server("127.0.0.1", 0, MANIFEST, tmp_path)
    port = server.server_address[1]
    threading.Thread(target=server.handle_request, daemon=True).start()

    with pytest.raises(HTTPError) as raised:
        urlopen(f"http://127.0.0.1:{port}/ask", timeout=30)

    server.server_close()
    assert raised.value.code == 405


def test_two_runs_never_share_a_trail(tmp_path) -> None:
    audit_dir = tmp_path / "vivo"

    first = run_live("Quantas internações no ano 2008?", MANIFEST, "deterministic", 3, audit_dir)
    second = run_live("Quantas internações no ano 2009?", MANIFEST, "deterministic", 3, audit_dir)

    assert first["audit"]["path"] != second["audit"]["path"]
    assert first["run_id"] != second["run_id"]
    for run in (first, second):
        events = Path(run["audit"]["path"]).read_text(encoding="utf-8").splitlines()
        assert sum(1 for line in events if "corpus_loaded" in line) == 1
