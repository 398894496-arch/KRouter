"""v4.0 single-tier offline architecture invariants.

Locks down:
- Zero cloud Decision Gate calls on default paths even when `GEMINI_API_KEY` is present.
- Auto-discovery of managed `gate2b.json` loopback server without manual `KROUTER_GATE_2B_URL`.
- Single `recall()` call in `route_knowledge.bounded_search` when `KRouter-Gate-2B` is online (no duplicate latency).
- `recollect.judged` routes per-message subconscious hooks through offline `local_gate.decide_hook_2b`.
- `krouter doctor` reports `KRouter-Gate-2B` status instead of legacy ONNX.
"""

from __future__ import annotations

import json
import os
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import threading

import pytest

REPO = Path(__file__).resolve().parents[1]
SCRIPTS = REPO / "skill/krouter/scripts"
SDK = REPO / "sdk"
for p in (str(SCRIPTS), str(SDK)):
    if p not in sys.path:
        sys.path.insert(0, p)


def _start_mock_gate_2b(reply_text: str):
    calls: list[dict] = []

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path == "/health":
                out = b'{"status":"ok"}'
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(out)))
                self.end_headers()
                self.wfile.write(out)
                return
            self.send_response(404)
            self.end_headers()

        def do_POST(self):
            n = int(self.headers.get("Content-Length", "0"))
            body = json.loads(self.rfile.read(n).decode("utf-8"))
            calls.append(body)
            out = json.dumps({"choices": [{"message": {"content": reply_text}}]}).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(out)))
            self.end_headers()
            self.wfile.write(out)

        def log_message(self, *args):
            pass

    srv = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    port = srv.server_address[1]
    th = threading.Thread(target=srv.serve_forever, daemon=True)
    th.start()
    return srv, f"http://127.0.0.1:{port}", calls


@pytest.fixture()
def v4_vault(tmp_path: Path, monkeypatch):
    for k in list(os.environ):
        if k.endswith("_API_KEY") or k.startswith("KROUTER_") or k == "OBSIDIAN_VAULT":
            monkeypatch.delenv(k, raising=False)
    v = tmp_path / "vault"
    (v / "02 经验与方法").mkdir(parents=True)
    (v / "02 经验与方法/发布规范.md").write_text(
        "---\ntitle: 发布规范\nstatus: active\n---\n所有正式版本必须在周五下午之前完成发布检查。\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("KROUTER_CACHE_DIR", str(tmp_path / "cache"))
    monkeypatch.setenv("KROUTER_STATE_DIR", str(tmp_path / "state"))
    monkeypatch.setenv("KROUTER_KEYS_ENV", str(tmp_path / "keys.env"))
    monkeypatch.setenv("KROUTER_NO_QUERY_LOG", "1")
    monkeypatch.setenv("KROUTER_SEMANTIC", "0")
    monkeypatch.setenv("KROUTER_RERANK", "0")
    import local_gate as lg

    lg.reset_cache()
    yield v
    lg.reset_cache()


def test_v4_default_path_never_calls_cloud_decision_gate(v4_vault: Path, tmp_path: Path, monkeypatch, capsys):
    import decision_gate as dg
    import recollect
    import route_knowledge as rk

    (tmp_path / "keys.env").write_text("GEMINI_API_KEY=AQ.fake\nKROUTER_HOOK_DECISION=1\n", encoding="utf-8")
    monkeypatch.setenv("GEMINI_API_KEY", "AQ.fake")
    monkeypatch.setenv("KROUTER_DECISION_GATE", "1")
    monkeypatch.setattr(dg, "decide", lambda *a, **kw: (_ for _ in ()).throw(AssertionError("cloud decide called!")))
    monkeypatch.setattr(dg, "decide_hook", lambda *a, **kw: (_ for _ in ()).throw(AssertionError("cloud hook called!")))

    rk.bounded_search(v4_vault, v4_vault, v4_vault / "none.psv", "search", "正式版本什么时候发布检查？")
    out = capsys.readouterr().out
    assert "发布规范.md" in out

    assert recollect.judged(v4_vault, "我们准备下午做一下正式版本发布检查") == []


def test_v4_managed_autodiscovery_single_recall_and_hook(v4_vault: Path, tmp_path: Path, monkeypatch, capsys):
    import local_gate as lg
    import recall_index as ri
    import recollect
    import route_knowledge as rk

    srv, url, calls = _start_mock_gate_2b("1")
    try:
        # Write managed daemon state WITHOUT setting KROUTER_GATE_2B_URL
        lg._write_managed_state({"url": url, "pid": os.getpid(), "port": int(url.rsplit(":", 1)[1])})
        lg.reset_cache()
        assert lg.gate_2b_url() == url
        assert lg.gate_2b_available() is True

        # Ensure bounded_search runs recall() only ONCE (no duplicate recall latency)
        orig_recall = ri.recall
        count = {"n": 0}

        def counted_recall(*a, **kw):
            count["n"] += 1
            return orig_recall(*a, **kw)

        monkeypatch.setattr(ri, "recall", counted_recall)
        rk.bounded_search(v4_vault, v4_vault, v4_vault / "none.psv", "search", "正式版本什么时候发布检查？")
        out = capsys.readouterr().out
        assert "KRouter-Gate-2B" in out
        assert "发布规范.md" in out
        assert count["n"] == 1, f"Expected single recall() pass, got {count['n']}"

        # Hook routes through offline Gate-2B (`route == "gate_2b"`)
        got = recollect.judged(v4_vault, "我下午打算提前做正式版本的发布检查流程")
        assert len(got) == 1
        assert got[0]["route"] == "gate_2b"
        assert "发布规范.md" in got[0]["real"]
        assert len(calls) >= 2
    finally:
        srv.shutdown()


def test_v4_doctor_reports_gate_2b_status(v4_vault: Path, monkeypatch, capsys):
    import local_gate as lg
    from krouter import doctor

    srv, url, _ = _start_mock_gate_2b("1")
    try:
        lg._write_managed_state({"url": url, "pid": os.getpid()})
        lg.reset_cache()
        monkeypatch.setenv("KROUTER_VAULT", str(v4_vault))
        doctor.run(str(v4_vault))
        out = capsys.readouterr().out
        assert "KRouter-Gate-2B" in out
        assert "krouter-gate-m3" not in out
    finally:
        srv.shutdown()
