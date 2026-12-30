"""Unit and integration tests for `local_gate.py` (100% offline ONNX refusal gate).

Verifies without downloading any weights or calling real models:
- Disabled cleanly when model files are absent or `KROUTER_LOCAL_GATE=0`.
- Secret pages are replaced with `SECRET` placeholder and sensitive tokens are redacted.
- Active pages are ordered ahead of `[superseded]` pages before scoring.
- High/medium confidence selection and honest refusal (`confidence="none"`, `hits=[]`).
- Runtime inference exceptions fall back silently to `None` (lexical gate).
- `fetch()` rejects unsafe tar path traversal members (`..`).
- `route_knowledge.bounded_search` uses `local_gate` when cloud `decision_gate` is inactive.
"""

from __future__ import annotations

import io
import os
import sys
import tarfile
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
SCRIPTS = REPO / "skill/krouter/scripts"
sys.path.insert(0, str(SCRIPTS))


@pytest.fixture()
def mini_vault(tmp_path, monkeypatch):
    for k in list(os.environ):
        if k.endswith("_API_KEY") or k.startswith("KROUTER_") or k == "OBSIDIAN_VAULT":
            monkeypatch.delenv(k, raising=False)
    v = tmp_path / "vault"
    (v / "Rules").mkdir(parents=True)
    (v / "Rules" / "parking.md").write_text(
        "---\ntitle: Night Parking Rule\nstatus: active\ndate: 2026-10-01\n---\n"
        "Night-shift vehicles park on East B2.\n",
        encoding="utf-8",
    )
    (v / "Rules" / "parking-old.md").write_text(
        "---\ntitle: Old Parking Rule\nstatus: superseded\ndate: 2025-01-01\n---\n"
        "Previously parked outside South Gate.\n",
        encoding="utf-8",
    )
    (v / "Rules" / "api-keys.md").write_text(
        "---\ntitle: API Keys\nstatus: active\nsecret: true\n---\n"
        "Super secret token sk-Abc123XyZAbc123XyZAbc123XyZAbc123XyZ\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("KROUTER_CACHE_DIR", str(tmp_path / "cache"))
    monkeypatch.setenv("KROUTER_STATE_DIR", str(tmp_path / "state"))
    monkeypatch.setenv("KROUTER_KEYS_ENV", str(tmp_path / "none.env"))
    monkeypatch.setenv("KROUTER_NO_QUERY_LOG", "1")
    monkeypatch.setenv("KROUTER_SEMANTIC", "0")
    monkeypatch.setenv("KROUTER_RERANK", "0")
    import local_gate as lg

    lg.reset_cache()
    yield v
    lg.reset_cache()


def test_disabled_when_missing_or_switched_off(tmp_path, monkeypatch):
    import local_gate as lg

    lg.reset_cache()
    monkeypatch.setenv("KROUTER_LOCAL_GATE_DIR", str(tmp_path / "empty"))
    assert lg.available() is False
    assert lg.decide(tmp_path, "where do night cars park?") is None

    monkeypatch.setenv("KROUTER_LOCAL_GATE", "0")
    assert lg.enabled() is False
    assert lg.available() is False


def test_format_passage_secret_and_stale_flags(mini_vault):
    import local_gate as lg

    act_text, act_stale = lg.format_passage(mini_vault, "Rules/parking.md")
    assert act_stale is False
    assert act_text.startswith("[active] [Date: 2026-10-01] Night Parking Rule:")
    assert "East B2" in act_text

    old_text, old_stale = lg.format_passage(mini_vault, "Rules/parking-old.md")
    assert old_stale is True
    assert old_text.startswith("[superseded] [Date: 2025-01-01] Old Parking Rule:")

    sec_text, sec_stale = lg.format_passage(mini_vault, "Rules/api-keys.md")
    assert sec_stale is False
    assert lg.SECRET in sec_text
    assert "sk-Abc123" not in sec_text


def test_decide_picked_and_refused_and_fallback(mini_vault, monkeypatch):
    import local_gate as lg

    monkeypatch.setattr(lg, "available", lambda: True)

    # 1. Picked: active page passes threshold, stale page dropped
    captured_pairs: list[tuple[str, str]] = []

    def fake_score_pick(pairs):
        captured_pairs.clear()
        captured_pairs.extend(pairs)
        return [0.95 if p.startswith("[active]") and "East B2" in p else 0.01 for _, p in pairs]

    monkeypatch.setattr(lg, "score_pairs", fake_score_pick)
    res = lg.decide(mini_vault, "Where do night-shift vehicles park?")
    assert res is not None
    assert res["judged"] == "picked"
    assert res["confidence"] == "high"
    assert res["hits"][0]["rel"] == "Rules/parking.md"
    assert "local_gate:" in res["judge_note"]
    # Verify active passages were ordered before superseded passages
    statuses = [p.split("]", 1)[0] for _, p in captured_pairs]
    if "[superseded" in statuses and "[active" in statuses:
        assert statuses.index("[active") < statuses.index("[superseded")

    # 2. Honest refusal when all candidates score below threshold
    monkeypatch.setattr(lg, "score_pairs", lambda pairs: [0.02 for _ in pairs])
    ref = lg.decide(mini_vault, "How much is the monthly parking pass?")
    assert ref is not None
    assert ref["judged"] == "none"
    assert ref["confidence"] == "none"
    assert ref["hits"] == []
    assert "found none answering" in ref["judge_note"]

    # 3. Any inference error falls back cleanly to None
    def boom(pairs):
        raise RuntimeError("onnx runtime boom")

    monkeypatch.setattr(lg, "score_pairs", boom)
    assert lg.decide(mini_vault, "Where do night-shift vehicles park?") is None


def test_route_knowledge_uses_local_gate_when_cloud_absent(mini_vault, monkeypatch, capsys):
    import local_gate as lg
    import route_knowledge as rk

    monkeypatch.setattr(lg, "available", lambda: True)
    monkeypatch.setattr(lg, "score_pairs", lambda pairs: [0.01 for _ in pairs])

    rk.bounded_search(mini_vault, mini_vault, mini_vault / "none.psv", "search", "Night Parking Rule monthly fee?")
    out = capsys.readouterr().out
    assert "local_gate:" in out
    assert "recall: none" in out


def test_fetch_rejects_path_traversal(tmp_path):
    import local_gate as lg

    bad_tar = tmp_path / "evil.tar.gz"
    with tarfile.open(bad_tar, "w:gz") as tf:
        info = tarfile.TarInfo(name="../escape.txt")
        data = b"nope"
        info.size = len(data)
        tf.addfile(info, io.BytesIO(data))

    with pytest.raises(RuntimeError, match="Unsafe tar member"):
        lg.fetch(url=bad_tar.as_uri(), dest=tmp_path / "dest", verify_sha=False)


def test_gate_2b_loopback_guard(monkeypatch):
    import local_gate as lg

    monkeypatch.setenv("KROUTER_LOCAL_GATE", "1")
    monkeypatch.setenv("KROUTER_GATE_2B_URL", "https://evil.example.com:18080")
    monkeypatch.delenv("KROUTER_GATE_2B_ALLOW_REMOTE", raising=False)
    assert lg.gate_2b_url() == ""
    assert lg.gate_2b_available() is False

    monkeypatch.setenv("KROUTER_GATE_2B_URL", "http://127.0.0.1:18080/")
    assert lg.gate_2b_url() == "http://127.0.0.1:18080"
    assert lg.gate_2b_available() is True

    monkeypatch.setenv("KROUTER_LOCAL_GATE", "0")
    assert lg.gate_2b_available() is False


def test_gate_2b_parse_choice():
    import local_gate as lg

    assert lg.parse_gate_2b_choice("2", 5) == 2
    assert lg.parse_gate_2b_choice("<thought>check</thought>\n0", 5) == 0
    assert lg.parse_gate_2b_choice("99", 5) == 0
    assert lg.parse_gate_2b_choice("none", 5) == 0


def test_gate_2b_decide_pick_refuse_keyword_and_fallback(mini_vault, monkeypatch):
    import local_gate as lg

    monkeypatch.setenv("KROUTER_GATE_2B_URL", "http://127.0.0.1:18080")
    prompts: list[str] = []

    def fake_call(url, prompt, timeout=15.0):
        prompts.append(prompt)
        if "monthly parking pass" in prompt:
            return "0"
        return "1"

    monkeypatch.setattr(lg, "call_gate_2b", fake_call)

    # 1. Natural question: picks active page, filters superseded before prompt
    res = lg.decide(mini_vault, "Where do night-shift vehicles park?")
    assert res is not None
    assert res["judged"] == "picked"
    assert res["local_gate_backend"] == lg.GATE_2B_MODEL_ID
    assert res["hits"][0]["rel"] == "Rules/parking.md"
    cands_part = prompts[-1].split("Candidates:\n", 1)[1]
    assert "[superseded]" not in cands_part
    assert "Old Parking Rule" not in cands_part
    assert "User Question:" in prompts[-1]

    # 2. Honest refusal
    ref = lg.decide(mini_vault, "How much is the monthly parking pass?")
    assert ref is not None
    assert ref["judged"] == "none"
    assert ref["confidence"] == "none"
    assert ref["hits"] == []

    # 3. Keyword-style lookup uses keyword prompt (Issue #144)
    kw = lg.decide(mini_vault, "Night Parking Rule")
    assert kw is not None
    assert kw["judged"] == "picked"
    assert "User Search Keywords:" in prompts[-1]

    # 3b. Zero recall candidates returns clean refusal instead of None/unreachable
    zero = lg.decide(mini_vault, "quantum banana xylophone zxqv999")
    assert zero is not None
    assert zero["judged"] == "none"
    assert zero["hits"] == []

    # 4. Connection error falls back silently to None when ONNX is absent
    def offline(url, prompt, timeout=15.0):
        raise ConnectionRefusedError("down")

    monkeypatch.setattr(lg, "call_gate_2b", offline)
    monkeypatch.setenv("KROUTER_LOCAL_GATE_DIR", str(mini_vault / "no-onnx"))
    lg.reset_cache()
    assert lg.decide(mini_vault, "Where do night-shift vehicles park?") is None
