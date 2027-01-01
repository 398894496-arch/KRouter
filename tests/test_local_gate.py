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


def test_query_focused_snippet_for_long_pages(tmp_path):
    import local_gate as lg

    vault = tmp_path / "v"
    vault.mkdir()
    filler = "We talked about indoor plants and guitar lessons for a long time. " * 40
    body = f"---\ntitle: Long Session\ndate: 2026-10-01\n---\n\n{filler}My Spotify playlist is named Midnight Jazz.\n{filler}"
    (vault / "long.md").write_text(body, encoding="utf-8")

    # Without query: head slice misses the deep fact
    head_txt, stale = lg.format_passage(vault, "long.md", max_chars=240)
    assert stale is False
    assert "Midnight Jazz" not in head_txt

    # With query: sliding window centers on the Spotify playlist passage
    win_txt, stale2 = lg.format_passage(vault, "long.md", max_chars=240, query="What is the name of my Spotify playlist?")
    assert stale2 is False
    assert "Midnight Jazz" in win_txt


def test_gate_2b_soft_downgrade_only_for_long_docs(tmp_path, monkeypatch):
    import local_gate as lg

    monkeypatch.setenv("KROUTER_GATE_2B_VERIFY", "0")
    monkeypatch.setattr(lg, "gate_2b_url", lambda: "http://127.0.0.1:18080")
    monkeypatch.setattr(lg, "call_gate_2b", lambda url, prompt, timeout=15.0: "0")

    # 1. Short rule vault (< 1200 bytes): choice=0 MUST stay strict hard refusal
    short_v = tmp_path / "short_v"
    short_v.mkdir()
    (short_v / "rule.md").write_text("---\ntitle: Parking\nstatus: active\n---\nNight vehicles park in East B2.\n", encoding="utf-8")
    res_s = lg.decide(short_v, "What is the monthly parking pass fee?")
    assert res_s is not None
    assert res_s["confidence"] == "none" and res_s["judged"] == "none" and res_s["hits"] == []

    # 2. Long session vault (>= 1200 bytes): choice=0 downgrades to related with top candidates for host check
    long_v = tmp_path / "long_v"
    long_v.mkdir()
    filler = "We discussed camping gear, lightweight tents, and hiking trails in Colorado. " * 25
    (long_v / "session1.md").write_text(f"---\ntitle: Session 1\nstatus: active\n---\n{filler}\n", encoding="utf-8")
    res_l = lg.decide(long_v, "Recommend a tent based on my camping gear preferences")
    assert res_l is not None
    assert res_l["confidence"] == "related" and res_l["judged"] == "related"
    assert [h["rel"] for h in res_l["hits"]] == ["session1.md"]

    # 3. Mixed vault (short rule ranks #1, single unrelated long doc trails at #2): choice=0 stays hard refusal
    mixed_v = tmp_path / "mixed_v"
    mixed_v.mkdir()
    (mixed_v / "parking_short.md").write_text(
        "---\ntitle: Parking Policy\nstatus: active\n---\nNight vehicles park in East B2.\n", encoding="utf-8"
    )
    (mixed_v / "long_manual.md").write_text(
        "---\ntitle: Annual Manual\nstatus: active\n---\n" + ("parking overview " + filler), encoding="utf-8"
    )
    res_m = lg.decide(mixed_v, "What is the monthly parking pass fee?")
    assert res_m is not None
    assert res_m["confidence"] == "none" and res_m["judged"] == "none" and res_m["hits"] == []


def test_gate_2b_history_query_allows_superseded_while_current_filters_it(mini_vault, monkeypatch):
    import local_gate as lg

    monkeypatch.setenv("KROUTER_GATE_2B_URL", "http://127.0.0.1:18080")
    prompts: list[str] = []

    def spy_call(url, prompt, timeout=15.0):
        prompts.append(prompt)
        return "1"

    monkeypatch.setattr(lg, "call_gate_2b", spy_call)

    # Pure historical question must allow superseded candidate into Gate-2B relabeled as [historical]
    res_hist = lg.decide(mini_vault, "What was the previous parking rule before the switch?")
    assert res_hist is not None and prompts
    assert "[historical]" in prompts[-1]
    assert "[superseded]" not in prompts[-1].split("Candidates:\n", 1)[1]
    assert "historical" in prompts[-1].lower()

    # Current question must still strictly exclude [superseded]
    prompts.clear()
    res_cur = lg.decide(mini_vault, "Where do night-shift vehicles park now?")
    assert res_cur is not None and prompts
    assert "[superseded]" not in prompts[-1].split("Candidates:\n", 1)[1]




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

    # 3. Keyword-style lookup (non-exact-title) uses keyword prompt (Issue #144)
    kw = lg.decide(mini_vault, "East B2")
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


def test_gate_2b_max_chars_server_cmd_and_keyword_fast_path(mini_vault, monkeypatch):
    import local_gate as lg

    # 1. `_build_server_cmd` enables KV prefix cache reuse by default & honors 4 GB GPU overrides
    cmd_default = lg._build_server_cmd("llama-server", Path("/tmp/b.gguf"), Path("/tmp/l.gguf"))
    assert "--cache-reuse" in cmd_default and cmd_default[cmd_default.index("--cache-reuse") + 1] == "256"
    assert "-c" in cmd_default and cmd_default[cmd_default.index("-c") + 1] == "4096"

    monkeypatch.setenv("KROUTER_GATE_2B_CTX", "2048")
    monkeypatch.setenv("KROUTER_GATE_2B_PARALLEL", "1")
    cmd_small = lg._build_server_cmd("llama-server", Path("/tmp/b.gguf"), Path("/tmp/l.gguf"), host="0.0.0.0")
    assert cmd_small[cmd_small.index("-c") + 1] == "2048"
    assert cmd_small[cmd_small.index("-np") + 1] == "1"
    assert cmd_small[cmd_small.index("--host") + 1] == "0.0.0.0"

    # Windows drive-letter colon guard & relative_lora flag (`#139` Ethan report)
    cmd_rel = lg._build_server_cmd(
        "llama-server", Path("/tmp/b.gguf"), Path("/tmp/models/krouter-gate-2b-lora.gguf"), relative_lora=True
    )
    assert cmd_rel[cmd_rel.index("--lora-scaled") + 1] == "krouter-gate-2b-lora.gguf:0.65"
    cmd_win = lg._build_server_cmd(
        "llama-server", Path("/tmp/b.gguf"), Path(r"C:\Users\dev\.cache\krouter-gate-2b-lora.gguf")
    )
    lora_val = cmd_win[cmd_win.index("--lora-scaled") + 1]
    assert lora_val.count(":") == 1 and lora_val.endswith(":0.65")

    # 2. `KROUTER_GATE_2B_MAX_CHARS` trims prompt excerpts for low-latency CPU deployments
    monkeypatch.setenv("KROUTER_GATE_2B_URL", "http://127.0.0.1:18080")
    monkeypatch.setenv("KROUTER_GATE_2B_MAX_CHARS", "120")
    (mini_vault / "Rules" / "long_cpu.md").write_text(
        "---\ntitle: Long CPU Note\nstatus: active\n---\n" + ("alpha beta gamma " * 40) + "\n",
        encoding="utf-8",
    )
    seen_prompts: list[str] = []

    def spy_call(url, prompt, timeout=15.0):
        seen_prompts.append(prompt)
        return "1"

    monkeypatch.setattr(lg, "call_gate_2b", spy_call)
    res_q = lg.decide(mini_vault, "What is inside the Long CPU Note?")
    assert res_q is not None and len(seen_prompts) == 1
    cand_line = [ln for ln in seen_prompts[0].splitlines() if "Long CPU Note" in ln][0]
    assert len(cand_line) < 220

    # 3. Exact keyword title hit skips Gate-2B (`fast-path`), while natural QA still calls Gate-2B
    seen_prompts.clear()
    fast_res = lg.decide(mini_vault, "Night Parking Rule")
    assert fast_res is not None
    assert fast_res["judged"] == "picked"
    assert fast_res["hits"][0]["rel"] == "Rules/parking.md"
    assert "fast-path skipped" in fast_res["judge_note"]
    assert len(seen_prompts) == 0

    # Disabling fast path routes the same keyword query back to Gate-2B
    monkeypatch.setenv("KROUTER_GATE_2B_FAST_PATH", "0")
    slow_res = lg.decide(mini_vault, "Night Parking Rule")
    assert slow_res is not None and len(seen_prompts) == 1
    assert "User Search Keywords:" in seen_prompts[0]


def test_gate_2b_cpu_profile_and_weak_tail_pruning(tmp_path, monkeypatch):
    import local_gate as lg

    monkeypatch.setenv("KROUTER_STATE_DIR", str(tmp_path / "state"))
    monkeypatch.delenv("KROUTER_GATE_2B_PROFILE", raising=False)
    monkeypatch.delenv("KROUTER_LOCAL_GATE_K", raising=False)
    monkeypatch.delenv("KROUTER_GATE_2B_MAX_CHARS", raising=False)
    monkeypatch.delenv("KROUTER_GATE_2B_PRUNE_RATIO", raising=False)
    monkeypatch.delenv("KROUTER_GATE_2B_URL", raising=False)

    # Default profile
    assert lg._gate_2b_profile() == "default"
    assert lg._gate_2b_k() == 5
    assert lg._gate_2b_max_chars() == 440
    assert lg._gate_2b_prune_ratio() == 0.0

    # Managed state `profile="cpu"` activates compact K=3, 240 chars, and 0.35 weak-tail pruning automatically
    lg._write_managed_state({"url": "http://127.0.0.1:18080", "profile": "cpu"})
    assert lg._gate_2b_profile() == "cpu"
    assert lg._gate_2b_k() == 3
    assert lg._gate_2b_max_chars() == 240
    assert lg._gate_2b_prune_ratio() == 0.35

    # Weak-tail pruning keeps top-2, keeps semantic/assoc hits, and drops low-score lexical tails
    items = [
        ({"rel": "a.md", "score": 10.0}, "p1", 100),
        ({"rel": "b.md", "score": 1.0}, "p2", 100),   # index 1: always preserved
        ({"rel": "c.md", "score": 2.0}, "p3", 100),   # < 3.5 lexical tail -> pruned
        ({"rel": "d.md", "score": 1.5, "semantic": True}, "p4", 100),  # semantic -> kept
        ({"rel": "e.md", "score": 1.0}, "p5", 100),   # assoc -> kept
    ]
    pruned = lg._prune_weak_tail(items, {"assoc": [{"rel": "e.md"}]})
    assert [it[0]["rel"] for it in pruned] == ["a.md", "b.md", "d.md", "e.md"]

    # Explicit `KROUTER_GATE_2B_PROFILE=default` overrides managed CPU state
    monkeypatch.setenv("KROUTER_GATE_2B_PROFILE", "default")
    assert lg._gate_2b_profile() == "default"
    assert len(lg._prune_weak_tail(items, {"assoc": []})) == 5


def test_local_gate_blocks_out_of_vault_traversal_and_symlinks(tmp_path):
    import local_gate as lg

    vault = tmp_path / "vault"
    vault.mkdir()
    outside = tmp_path / "secret_outside.md"
    outside.write_text("TOP SECRET OUTSIDE VAULT", encoding="utf-8")
    (vault / "inside.md").write_text("---\ntitle: Inside\n---\nSafe body.\n", encoding="utf-8")
    link = vault / "escape_link.md"
    link.symlink_to(outside)

    assert lg._safe_vault_file(vault, "inside.md") == (vault / "inside.md").resolve()
    assert lg._safe_vault_file(vault, "../secret_outside.md") is None
    assert lg._safe_vault_file(vault, str(outside)) is None
    assert lg._safe_vault_file(vault, "escape_link.md") is None
    with pytest.raises(ValueError, match="outside vault"):
        lg.format_passage(vault, "../secret_outside.md")
    with pytest.raises(ValueError, match="outside vault"):
        lg.format_passage(vault, "escape_link.md")


def test_consolidate_topics_includes_global_profile_card(tmp_path, monkeypatch):
    import consolidate_topics as ct

    vault = tmp_path / "vault"
    (vault / "05 时间日志" / "2026-12").mkdir(parents=True)
    (vault / "05 时间日志" / "2026-12" / "30｜测试.md").write_text(
        "用户说对花生过敏，平时喜欢吃川菜。\n",
        encoding="utf-8",
    )
    monkeypatch.delenv("KROUTER_PROFILE_CARD", raising=False)
    topics = ct.load_list(vault)
    prof = [t for t in topics if t["slug"] == ct.PROFILE_SLUG]
    assert len(prof) == 1 and prof[0]["is_profile"] is True
    ev, srcs, latest = ct.gather(vault, prof[0])
    assert "花生过敏" in ev and srcs and latest == "2026-12-30"

    monkeypatch.setenv("KROUTER_PROFILE_CARD", "0")
    assert all(t["slug"] != ct.PROFILE_SLUG for t in ct.load_list(vault))


def test_decide_hook_2b_uses_logprobs_threshold(mini_vault, monkeypatch):
    import local_gate as lg
    import recollect

    monkeypatch.setenv("KROUTER_GATE_2B_URL", "http://127.0.0.1:18080")
    monkeypatch.setattr(recollect, "candidates", lambda vault, said, have, k, today: [
        {"rel": "Rules/parking.md", "real": "Rules/parking.md", "title": "Night Parking Rule", "how": "East B2"}
    ])

    # Default threshold 0.50 keeps quiet when argmax is "0" (0.60 vs 0.38)
    monkeypatch.delenv("KROUTER_HOOK_GATE_2B_THRESHOLD", raising=False)
    monkeypatch.setattr(lg, "call_gate_2b_probs", lambda url, prompt, max_n, timeout=8.0: ("0", {0: 0.60, 1: 0.38}))
    assert lg.decide_hook_2b(mini_vault, "where do night shift cars park?") == []

    # Opt-in lower threshold (0.15) triggers when candidate [1] prob 0.38 >= 0.15
    monkeypatch.setenv("KROUTER_HOOK_GATE_2B_THRESHOLD", "0.15")
    hits = lg.decide_hook_2b(mini_vault, "where do night shift cars park?")
    assert hits and hits[0]["real"] == "Rules/parking.md"

    # Candidate [1] prob 0.02 < 0.15 -> stays quiet
    monkeypatch.setattr(lg, "call_gate_2b_probs", lambda url, prompt, max_n, timeout=8.0: ("0", {0: 0.97, 1: 0.02}))
    assert lg.decide_hook_2b(mini_vault, "nice weather today") == []


def test_local_gate_filters_all_dead_statuses_including_retired_and_rejected(tmp_path, monkeypatch):
    """Unified DEAD_STATUS filter: `retired` and `rejected` pages must never be offered to or picked by Gate-2B."""
    import local_gate as lg
    import recall_index as ri

    v = tmp_path / "vault"
    (v / "rules").mkdir(parents=True)
    (v / "rules" / "retired_db.md").write_text(
        "---\ntitle: Retired DB Rule\nstatus: retired\n---\nProduction database uses MySQL 5.7.\n",
        encoding="utf-8",
    )
    (v / "rules" / "rejected_db.md").write_text(
        "---\ntitle: Rejected DB Proposal\nstatus: rejected\n---\nProposal to use MongoDB for billing.\n",
        encoding="utf-8",
    )
    (v / "rules" / "active_db.md").write_text(
        "---\ntitle: Active DB Rule\nstatus: active\n---\nProduction database uses PostgreSQL 16.\n",
        encoding="utf-8",
    )
    assert ri.tier_of("rules/active_db.md", "active") == "rule"
    assert ri.tier_of("notes/custom.md", "active", "decision") == "rule"
    for st in ("superseded", "retired", "rejected", "deprecated", "archived"):
        p_file = v / "rules" / f"st_{st}.md"
        p_file.write_text(f"---\ntitle: {st}\nstatus: {st}\n---\nBody.\n", encoding="utf-8")
        _, is_stale = lg.format_passage(v, f"rules/st_{st}.md")
        assert is_stale is True, f"status={st} must be marked stale"

    monkeypatch.setattr(lg, "gate_2b_url", lambda: "http://127.0.0.1:18080")
    prompts: list[str] = []

    def spy(url, prompt, timeout=15.0):
        prompts.append(prompt)
        return "1"

    monkeypatch.setattr(lg, "call_gate_2b", spy)
    res = lg.decide(v, "Which production database do we use?")
    assert res is not None and res["hits"][0]["rel"] == "rules/active_db.md"
    cands = prompts[0].split("Candidates:\n", 1)[1]
    assert "Retired DB Rule" not in cands
    assert "Rejected DB Proposal" not in cands


def test_long_page_tail_answer_e2e_with_local_gate_and_bounded_search(tmp_path, monkeypatch, capsys):
    """End-to-end check on a >2,000-char page whose answer sits near the very end (not in the first 440 chars)."""
    import local_gate as lg
    import route_knowledge as rk

    v = tmp_path / "vault"
    v.mkdir()
    filler = "这是大段关于团队例会、迭代排期、测试环境搭建与日常协作流程的背景记录。 " * 60
    tail_fact = "最终定论：本季度线上告警值班轮值周期改为每周三上午十点交接，值班总负责联系张伟。"
    (v / "long_policy.md").write_text(
        f"---\ntitle: 研发协作长手册\nstatus: active\ntype: rule\n---\n{filler}\n\n{tail_fact}\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("KROUTER_CACHE_DIR", str(tmp_path / "cache"))
    monkeypatch.setenv("KROUTER_NO_QUERY_LOG", "1")
    monkeypatch.setenv("KROUTER_SEMANTIC", "0")
    monkeypatch.setenv("KROUTER_RERANK", "0")
    monkeypatch.setattr(lg, "gate_2b_url", lambda: "http://127.0.0.1:18080")

    captured: list[str] = []

    def spy_pick(url, prompt, timeout=15.0):
        captured.append(prompt)
        return "1"

    monkeypatch.setattr(lg, "call_gate_2b", spy_pick)
    monkeypatch.setattr(lg, "call_gate_2b_verify", lambda url, prompt, timeout=15.0, max_tokens=140: "Same Entity: YES\nVERDICT: ANSWERED")
    rk.bounded_search(v, v, v / "none.psv", "search", "线上告警值班轮值周期是什么时候交接？")
    out = capsys.readouterr().out
    assert captured and "每周三上午十点交接" in captured[0], "Query-focused window must deliver the tail answer to Gate-2B"
    assert "long_policy.md" in out

    # Even if Gate-2B outputs 0 on a long doc (with verify off), Route A downgrades to `related` and keeps `host_judge:` passages
    monkeypatch.setenv("KROUTER_GATE_2B_VERIFY", "0")
    monkeypatch.setattr(lg, "call_gate_2b", lambda url, prompt, timeout=15.0: "0")
    rk.bounded_search(v, v, v / "none.psv", "search", "线上告警值班轮值周期是什么时候交接？")
    out2 = capsys.readouterr().out
    assert "recall_confidence: related" in out2 and "host_judge:" in out2


def test_gate_2b_step2_verifier_and_date_history_wide_pool(tmp_path, monkeypatch):
    """Step-2 verifier blocks entity/detail mismatches, enforces Same Entity: NO, and date-aware history mode pulls superseded pages from wide pool."""
    import local_gate as lg

    assert lg.parse_gate_2b_verify("Target: x\nFound: y\nSame Entity: NO\nVERDICT: ANSWERED") is False
    assert lg.parse_gate_2b_verify("Target: x\nFound: y\nSame Entity: YES\nVERDICT: ANSWERED") is True
    assert lg.parse_gate_2b_verify("Target: x\nFound: not stated\nSame Entity: YES\nVERDICT: MISSING") is False

    v = tmp_path / "vault"
    v.mkdir()
    (v / "old_rule.md").write_text(
        "---\ntitle: 暂存旧规\nstatus: superseded\nupdated: 2041-10-01\n---\n适用期 2041-01 至 2041-09：暂存保留 7 天。\n",
        encoding="utf-8",
    )
    (v / "new_rule.md").write_text(
        "---\ntitle: 暂存现行规则\nstatus: active\nupdated: 2041-10-01\n---\n自 2041-10-01 起，暂存保留 14 天。\n",
        encoding="utf-8",
    )
    for i in range(5):
        (v / f"pad{i}.md").write_text(
            f"---\ntitle: 暂存日常记录 {i}\nstatus: active\nupdated: 2042-01-0{i+1}\n---\n暂存日常巡检无异常。\n",
            encoding="utf-8",
        )
    monkeypatch.setenv("KROUTER_CACHE_DIR", str(tmp_path / "cache"))
    monkeypatch.setenv("KROUTER_NO_QUERY_LOG", "1")
    monkeypatch.setenv("KROUTER_SEMANTIC", "0")
    monkeypatch.setenv("KROUTER_RERANK", "0")
    monkeypatch.setenv("KROUTER_GATE_2B_VERIFY", "1")
    monkeypatch.setattr(lg, "gate_2b_url", lambda: "http://127.0.0.1:18080")

    # 1. Date-aware history trigger (2041-08 < active 2041-10) must pull superseded old_rule.md into Top-5 even with 5 active pads
    seen_prompts: list[str] = []

    def spy_hist(url, prompt, timeout=15.0):
        seen_prompts.append(prompt)
        return "1"

    monkeypatch.setattr(lg, "call_gate_2b", spy_hist)
    monkeypatch.setattr(lg, "call_gate_2b_verify", lambda url, prompt, timeout=15.0, max_tokens=140: "Same Entity: YES\nVERDICT: ANSWERED")
    res_h = lg.decide(v, "2041 年 8 月那会儿，暂存文件放几天？")
    assert res_h is not None and res_h["judged"] == "picked"
    assert res_h["hits"][0]["rel"] == "old_rule.md"
    assert seen_prompts and "[historical]" in seen_prompts[0] and "暂存旧规" in seen_prompts[0]

    # 2. Verifier rejecting a short page converts Step-1 false positive into hard refusal
    monkeypatch.setattr(lg, "call_gate_2b", lambda url, prompt, timeout=15.0: "1")
    monkeypatch.setattr(lg, "call_gate_2b_verify", lambda url, prompt, timeout=15.0, max_tokens=140: "Same Entity: YES\nVERDICT: MISSING")
    res_r = lg.decide(v, "暂存文件清掉后还能找回吗？")
    assert res_r is not None and res_r["judged"] == "none" and res_r["hits"] == []


def test_pre_action_before_queries_do_not_expose_superseded_rules(tmp_path, monkeypatch):
    """Pre-action questions containing '之前' / 'before' / 'old' / '过去' (e.g. '部署之前要检查什么？')
    must stay in current-rule mode and keep superseded pages hidden."""
    import local_gate as lg
    import recall_index as ri

    non_history_queries = [
        "部署之前要检查什么？",
        "发版之前需要做什么？",
        "上线之前要注意什么？",
        "动剪藏之前有什么规定？",
        "过去30天有哪些新需求？",
        "Before deploying, what should we check?",
        "Who has to sign off before merging?",
        "When must an old feature flag be removed?",
        "How long do we keep logs before deleting them?",
    ]
    for q in non_history_queries:
        assert not ri.is_history_query(q), f"False-positive history trigger on: {q}"
        assert not ri.is_pure_history_query(q), f"False-positive pure history trigger on: {q}"

    true_history_queries = [
        "我们之前用的是什么部署工具？",
        "之前的部署规则是什么？",
        "部署之前用的是哪套方案？",
        "过去的规定是什么？",
        "2025年3月之前的规定是什么？",
        "What was the old deploy rule?",
        "What did we use before?",
        "What was the policy before the switch?",
        "Show me the superseded policy",
    ]
    for q in true_history_queries:
        assert ri.is_history_query(q), f"Missed true history query: {q}"

    # End-to-end check: superseded rule must remain excluded from Gate-2B prompt on pre-action queries
    v = tmp_path / "vault"
    v.mkdir()
    (v / "old_deploy.md").write_text(
        "---\ntitle: 旧部署检查清单\nstatus: superseded\nupdated: 2025-01-01\n---\n"
        "部署之前只需跑 smoke.sh（已作废）。\n",
        encoding="utf-8",
    )
    (v / "new_deploy.md").write_text(
        "---\ntitle: 现行部署检查清单\nstatus: active\nupdated: 2026-06-01\n---\n"
        "部署之前必须先跑完整 pytest 并核对 SHA-256。\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("KROUTER_CACHE_DIR", str(tmp_path / "cache"))
    monkeypatch.setenv("KROUTER_NO_QUERY_LOG", "1")
    monkeypatch.setenv("KROUTER_SEMANTIC", "0")
    monkeypatch.setenv("KROUTER_RERANK", "0")
    monkeypatch.setenv("KROUTER_GATE_2B_VERIFY", "0")
    monkeypatch.setattr(lg, "gate_2b_url", lambda: "http://127.0.0.1:18080")

    prompts: list[str] = []

    def spy_pick(url, prompt, timeout=15.0):
        prompts.append(prompt)
        return "1"

    monkeypatch.setattr(lg, "call_gate_2b", spy_pick)
    res = lg.decide(v, "部署之前要检查什么？")
    assert res is not None and res["judged"] == "picked"
    assert res["hits"][0]["rel"] == "new_deploy.md"
    cands_block = prompts[-1].split("Candidates:\n", 1)[1]
    assert "旧部署检查清单" not in cands_block
    assert "[historical]" not in cands_block
    assert "[superseded]" not in cands_block


def test_step2_verifier_is_opt_in_by_default(monkeypatch):
    """Step-2 140-token verifier must be opt-in (`KROUTER_GATE_2B_VERIFY=1`) so default lookups preserve
    Step-1's ~446 ms latency and registered heldout3/paraphrase_probe/entity_isolation baselines."""
    import local_gate as lg

    monkeypatch.delenv("KROUTER_GATE_2B_VERIFY", raising=False)
    monkeypatch.delenv("KROUTER_GATE_2B_PROFILE", raising=False)
    assert lg._gate_2b_verify_enabled() is False
    monkeypatch.setenv("KROUTER_GATE_2B_VERIFY", "1")
    assert lg._gate_2b_verify_enabled() is True
    monkeypatch.setenv("KROUTER_GATE_2B_VERIFY", "0")
    assert lg._gate_2b_verify_enabled() is False

