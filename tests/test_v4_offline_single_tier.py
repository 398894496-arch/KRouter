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


def test_find_llama_server_override_and_platform_paths(tmp_path: Path, monkeypatch):
    import local_gate as lg

    monkeypatch.setattr(lg.shutil, "which", lambda _name: None)
    monkeypatch.setattr(lg.Path, "home", lambda: tmp_path / "home")

    # Explicit KROUTER_LLAMA_SERVER override wins when it exists, and fails closed when missing.
    custom = tmp_path / "custom-llama-server.exe"
    custom.write_bytes(b"")
    monkeypatch.setenv("KROUTER_LLAMA_SERVER", str(custom))
    assert lg.find_llama_server() == str(custom)

    monkeypatch.setenv("KROUTER_LLAMA_SERVER", str(tmp_path / "does-not-exist"))
    assert lg.find_llama_server() is None
    monkeypatch.delenv("KROUTER_LLAMA_SERVER", raising=False)

    # Windows fallback directory discovery (LOCALAPPDATA)
    win_bin = tmp_path / "localappdata/llama.cpp/llama-server.exe"
    win_bin.parent.mkdir(parents=True)
    win_bin.write_bytes(b"")
    monkeypatch.setattr(lg.os, "name", "nt")
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "localappdata"))
    monkeypatch.delenv("USERPROFILE", raising=False)
    monkeypatch.delenv("PROGRAMFILES", raising=False)
    assert lg.find_llama_server() == str(win_bin)

    # POSIX fallback directory discovery (~/.local/bin)
    posix_bin = tmp_path / "home/.local/bin/llama-server"
    posix_bin.parent.mkdir(parents=True)
    posix_bin.write_bytes(b"")
    monkeypatch.setattr(lg.os, "name", "posix")
    assert lg.find_llama_server() == str(posix_bin)


def test_llama_server_install_hint_and_daemon_kwargs(monkeypatch):
    import local_gate as lg

    monkeypatch.setattr(lg.sys, "platform", "darwin")
    monkeypatch.setattr(lg.os, "name", "posix")
    assert "brew install llama.cpp" in lg.llama_server_install_hint()
    assert lg._daemon_popen_kwargs() == {"start_new_session": True, "stdin": lg.subprocess.DEVNULL}

    monkeypatch.setattr(lg.sys, "platform", "linux")
    hint_linux = lg.llama_server_install_hint()
    assert "Linux" in hint_linux and "KROUTER_LLAMA_SERVER" in hint_linux

    monkeypatch.setattr(lg.sys, "platform", "win32")
    monkeypatch.setattr(lg.os, "name", "nt")
    hint_win = lg.llama_server_install_hint()
    assert "Windows" in hint_win and "winget" in hint_win and "llama-server.exe" in hint_win
    kwargs_win = lg._daemon_popen_kwargs()
    assert "start_new_session" not in kwargs_win
    assert kwargs_win["stdin"] == lg.subprocess.DEVNULL
    assert "creationflags" in kwargs_win


def test_pid_alive_and_disable_2b_stops_real_subprocess(v4_vault: Path):
    import subprocess
    import local_gate as lg

    assert lg._pid_alive(0) is False
    assert lg._pid_alive(-1) is False
    assert lg._pid_alive(os.getpid()) is True

    proc = subprocess.Popen(
        [sys.executable, "-c", "import time; time.sleep(60)"],
        **lg._daemon_popen_kwargs(),
    )
    try:
        assert lg._pid_alive(proc.pid) is True
        lg._write_managed_state({"pid": proc.pid, "url": "http://127.0.0.1:18080"})
        assert lg.disable_2b() == 0
        rc = proc.wait(timeout=5)
        assert rc is not None
        assert lg._pid_alive(proc.pid) is False
        assert not lg.state_file().exists()
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait(timeout=5)


def test_enable_serve_and_doctor_report_missing_llama_server(v4_vault: Path, tmp_path: Path, monkeypatch, capsys):
    import local_gate as lg
    from krouter import doctor

    monkeypatch.setattr(lg, "find_llama_server", lambda: None)
    assert lg.enable_2b() == 1
    err_en = capsys.readouterr().err
    assert "llama-server" in err_en and "KROUTER_LLAMA_SERVER" in err_en

    lora = tmp_path / "lora.gguf"
    base = tmp_path / "base.gguf"
    lora.write_bytes(b"l")
    base.write_bytes(b"b")
    assert lg.main(["serve-2b", "--lora", str(lora), "--base", str(base)]) == 1
    err_sv = capsys.readouterr().err
    assert "llama-server" in err_sv and "KROUTER_LLAMA_SERVER" in err_sv

    monkeypatch.setenv("KROUTER_VAULT", str(v4_vault))
    doctor.run(str(v4_vault))
    out = capsys.readouterr().out
    assert "llama-server" in out and ("missing" in out or "未找到" in out)
