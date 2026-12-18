"""Tests for `bench/memory_honesty/run.py` `--adapter krouter-decision` and `--by-lang`."""

from __future__ import annotations

import http.server
import importlib.util
import json
import subprocess
import sys
import threading
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
RUN_PY = ROOT / "bench/memory_honesty/run.py"


def _load_bench():
    spec = importlib.util.spec_from_file_location("mh_bench_decision_test", RUN_PY)
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    return mod


def test_krouter_decision_fails_loudly_without_key(monkeypatch, tmp_path):
    """Never silently fall back to local lexical gate when the caller asked for krouter-decision."""
    bench = _load_bench()
    monkeypatch.setenv("KROUTER_KEYS_ENV", str(tmp_path / "missing.env"))
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("KROUTER_GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    monkeypatch.delenv("KROUTER_DECISION_GATE", raising=False)

    with pytest.raises(RuntimeError, match="GEMINI_API_KEY"):
        bench.krouter_decision_answers(bench.questions("dev")[:1], bench.vault_of("dev"))


def test_krouter_decision_scores_and_retries_429(monkeypatch, tmp_path):
    """Mock Decisions API: retries HTTP 429 once, keeps high-scoring page, refuses low answerable."""
    bench = _load_bench()
    calls = {"n": 0}

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_POST(self):
            length = int(self.headers.get("Content-Length", "0"))
            body = json.loads(self.rfile.read(length).decode("utf-8"))
            calls["n"] += 1
            if calls["n"] == 1:
                self.send_response(429)
                self.end_headers()
                self.wfile.write(b'{"error": "rate_limited"}')
                return
            is_refuse = "search" in body["input"].lower() and "timeout" in body["input"].lower()
            n_pages = sum(1 for k in body["questions"] if k.startswith("p"))
            answers = {"answerable": {"noul": 0.01 if is_refuse else 0.92}}
            for i in range(1, n_pages + 1):
                answers[f"p{i}"] = {"noul": 0.01 if is_refuse else (0.95 if i == 1 else 0.02)}
            out = json.dumps({"answers": answers}).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(out)))
            self.end_headers()
            self.wfile.write(out)

        def log_message(self, format, *args):  # noqa: A002
            return

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    port = server.server_address[1]
    t = threading.Thread(target=server.serve_forever, daemon=True)
    t.start()
    try:
        monkeypatch.setenv("KROUTER_KEYS_ENV", str(tmp_path / "missing.env"))
        monkeypatch.setenv("GEMINI_API_KEY", "test-fake-key")
        monkeypatch.delenv("KROUTER_DECISION_GATE", raising=False)
        monkeypatch.setenv("KROUTER_DECISION_URL", f"http://127.0.0.1:{port}/v1beta/decisions")
        # 避免单测等待真实退避秒数
        monkeypatch.setattr("time.sleep", lambda _s: None)

        rows = [
            next(r for r in bench.questions("dev") if r["kind"] == "current"),
            next(r for r in bench.questions("dev") if r["kind"] == "refuse" and "search" in r["q"].lower()),
        ]
        answers = bench.krouter_decision_answers(rows, bench.vault_of("dev"))
        assert len(answers) == 2
        assert calls["n"] == 3  # 第 1 次 429 重试后成功 + 第 2 题
        assert answers[0]["refused"] is False and len(answers[0]["cited"]) == 1
        assert answers[1]["refused"] is True and answers[1]["cited"] == []
    finally:
        server.shutdown()
        server.server_close()


def test_cli_by_lang_splits_heldout3_without_revealing_misses():
    res = subprocess.run(
        [sys.executable, str(RUN_PY), "--set", "heldout3", "--adapter", "bm25", "--by-lang"],
        capture_output=True,
        text=True,
        timeout=60,
        check=True,
    )
    data = json.loads(res.stdout)
    assert "misses" not in data
    assert set(data["by_lang"].keys()) == {"en", "zh"}
    assert data["by_lang"]["en"]["questions"] == 100
    assert data["by_lang"]["zh"]["questions"] == 100
    assert "misses" not in data["by_lang"]["en"]
    assert "misses" not in data["by_lang"]["zh"]
