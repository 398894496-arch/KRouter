"""`decision_gate.py` (`gemini-decision-2` refusal gate + per-page filter):

- Enabled by default when `GEMINI_API_KEY` is in KRouter's keys file (`~/.dsh-krouter-keys.env`), unless
  `KROUTER_DECISION_GATE=0`.
- Does NOT silently pick up a bare ambient `GEMINI_API_KEY` environment variable unless `KROUTER_DECISION_GATE=1`.
- Secret pages never leave the machine; questions and page text are redacted.
- Any error, HTTP 429/402, timeout, or exhausted daily cap falls back silently to the local lexical gate.
- No test calls a real model; HTTP calls go to a local mock server or monkeypatched `_call`.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
SCRIPTS = REPO / "skill/krouter/scripts"
sys.path.insert(0, str(SCRIPTS))
QUESTION = "How long do we keep backups of the customer database?"
KEYLIKE = "sk-" + "Abc123XyZ" * 4


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    root = tmp_path_factory.mktemp("decisiongate")
    v = root / "vault"
    shutil.copytree(REPO / "bench/memory_honesty/vault3", v)
    env = {k: val for k, val in os.environ.items() if not k.endswith("_API_KEY") and not k.startswith("KROUTER_")}
    env.update(
        KROUTER_VAULT=str(v),
        OBSIDIAN_VAULT=str(v),
        KROUTER_CACHE_DIR=str(root / "cache"),
        KROUTER_STATE_DIR=str(root / "state0"),
        KROUTER_NO_QUERY_LOG="1",
        KROUTER_KEYS_ENV=str(root / "none.env"),
    )
    subprocess.run(
        [sys.executable, str(SCRIPTS / "recall_index.py"), "--vault", str(v), "--stats"],
        env=env,
        capture_output=True,
        check=True,
        timeout=180,
    )
    return {"vault": v, "root": root}


@pytest.fixture()
def box(built, tmp_path, monkeypatch):
    for k in list(os.environ):
        if k.endswith("_API_KEY") or k.startswith("KROUTER_") or k == "OBSIDIAN_VAULT":
            monkeypatch.delenv(k, raising=False)
    keys = tmp_path / "keys.env"
    monkeypatch.setenv("KROUTER_CACHE_DIR", str(built["root"] / "cache"))
    monkeypatch.setenv("KROUTER_STATE_DIR", str(tmp_path / "state"))
    monkeypatch.setenv("KROUTER_KEYS_ENV", str(keys))
    monkeypatch.setenv("KROUTER_NO_QUERY_LOG", "1")
    return {"vault": built["vault"], "keys": keys, "state": tmp_path / "state"}


def test_opt_in_rules_keys_file_vs_ambient_env(box, monkeypatch):
    import decision_gate as dg

    # 什么都没配：关闭
    assert dg.conf() is None

    # 仅有全局环境变量 GEMINI_API_KEY、但没开开关：绝不悄悄外发
    monkeypatch.setenv("GEMINI_API_KEY", "test-ambient-key")
    assert dg.conf() is None

    # 显式设 KROUTER_DECISION_GATE=1 + 环境变量：开启
    monkeypatch.setenv("KROUTER_DECISION_GATE", "1")
    c = dg.conf()
    assert c is not None and c["key"] == "test-ambient-key"
    monkeypatch.delenv("KROUTER_DECISION_GATE")
    monkeypatch.delenv("GEMINI_API_KEY")

    # 写入 KRouter 专属密钥文件：默认开启
    box["keys"].write_text("GEMINI_API_KEY=AQ.testkeyfromfile\n", encoding="utf-8")
    c = dg.conf()
    assert c is not None and c["key"] == "AQ.testkeyfromfile"

    # 显式设 KROUTER_DECISION_GATE=0：强制关闭
    monkeypatch.setenv("KROUTER_DECISION_GATE", "0")
    assert dg.conf() is None


def test_secret_page_and_redaction_before_sending(box):
    import decision_gate as dg

    v = box["vault"]
    sec = v / "Handbook" / "secret-test-key.md"
    sec.write_text(f"---\ntitle: Secret Key\nsecret: true\n---\nTOP_SECRET_VALUE_9999 {KEYLIKE}\n", encoding="utf-8")
    pub = v / "Handbook" / "public-note.md"
    pub.write_text(f"---\ntitle: Public Note\n---\nNormal text with {KEYLIKE} inside.\n", encoding="utf-8")
    try:
        payload = dg.build_payload(v, f"check {KEYLIKE}", ["Handbook/secret-test-key.md", "Handbook/public-note.md"])
        inp = payload["input"]
        assert "TOP_SECRET_VALUE_9999" not in inp
        assert dg.SECRET in inp
        assert KEYLIKE not in inp
        assert set(payload["questions"]) == {"answerable", "p1", "p2"}
    finally:
        sec.unlink(missing_ok=True)
        pub.unlink(missing_ok=True)


def test_decide_over_local_mock_http_picks_and_refuses(box, monkeypatch):
    import decision_gate as dg

    # 同时验证 requests 路径与纯标准库 urllib 兜底路径（CI 环境无 requests）
    for use_urllib in (False, True):
        monkeypatch.setattr(dg, "_SESSION", False if use_urllib else None)
        _run_mock_http_roundtrip(box, monkeypatch)


def _run_mock_http_roundtrip(box, monkeypatch):
    import decision_gate as dg

    box["keys"].write_text("GEMINI_API_KEY=AQ.localmock\n", encoding="utf-8")
    seen: list[dict] = []
    reply_mode = {"mode": "pick"}

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            length = int(self.headers.get("Content-Length", "0"))
            body = json.loads(self.rfile.read(length).decode("utf-8"))
            seen.append({"path": self.path, "key": self.headers.get("x-goog-api-key"), "body": body})
            if reply_mode["mode"] == "429":
                err_out = b'{"error":{"message":"rate limit"}}'
                self.send_response(429)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(err_out)))
                self.send_header("Connection", "close")
                self.end_headers()
                self.wfile.write(err_out)
                return
            qs = body["questions"]
            if reply_mode["mode"] == "refuse":
                ans = {k: {"type": "noul", "noul": 0.01, "confidence": 0.99} for k in qs}
            else:
                # 标第 2 页最相关、其余页低分
                ans = {"answerable": {"type": "noul", "noul": 0.96, "confidence": 0.96}}
                for k in qs:
                    if k != "answerable":
                        ans[k] = {"type": "noul", "noul": 0.92 if k == "p2" else 0.02, "confidence": 0.92}
            out = json.dumps({"answers": ans}).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(out)))
            self.send_header("Connection", "close")
            self.end_headers()
            self.wfile.write(out)

        def log_message(self, *args):
            pass

    srv = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    port = srv.server_address[1]
    th = threading.Thread(target=srv.serve_forever, daemon=True)
    th.start()
    try:
        monkeypatch.setenv("KROUTER_DECISION_URL", f"http://127.0.0.1:{port}/v1beta/decisions")
        # 1. 命中并按单页概率筛选，把 p2 排到第一且过滤噪音页
        res = dg.decide(box["vault"], QUESTION)
        assert res is not None
        assert res["judged"] == "picked"
        assert res["confidence"] == "high"
        assert len(res["hits"]) == 1
        assert seen[-1]["key"] == "AQ.localmock"
        assert "decision_gate:" in res["judge_note"]

        # 2. 拒答模式：返回 confidence="none", hits=[]
        reply_mode["mode"] = "refuse"
        res2 = dg.decide(box["vault"], QUESTION)
        assert res2 is not None
        assert res2["judged"] == "none"
        assert res2["confidence"] == "none"
        assert res2["hits"] == []

        # 3. 遇到 429：静默返回 None，回退到本地门控
        reply_mode["mode"] = "429"
        res3 = dg.decide(box["vault"], QUESTION)
        assert res3 is None

        # 4. 审计日志落盘且不记录问题原文
        log_text = (box["state"] / "judge.jsonl").read_text(encoding="utf-8")
        assert '"route": "decision"' in log_text
        assert "HTTP_429" in log_text
        assert QUESTION not in log_text
    finally:
        srv.shutdown()
        srv.server_close()


def test_llm_recognizes_aq_prefix():
    import llm

    assert llm._name_for("AQ.Ab8RN6ExampleKey", "") == "GEMINI_API_KEY"
