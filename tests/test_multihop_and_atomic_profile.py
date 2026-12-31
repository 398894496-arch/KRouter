"""Unit tests for `multihop.py`, adaptive wide long-doc pooling in `local_gate.py`,
and domain-split atomic fact cards in `consolidate_topics.py`.
"""

from __future__ import annotations

import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "skill/krouter/scripts"))


def test_multihop_intent_detection_and_entity_extraction():
    import multihop as mh

    assert mh.is_multihop_query("How did Martin's job at Huaxin Consulting affect his sabbatical?") is True
    assert mh.is_multihop_query("Where do night-shift cars park?") is False
    # Single-point temporal queries stay crisp Top-5 (validated in Set 80 Cat 2 ablation)
    assert mh.is_multihop_query("When did Caroline first visit the LGBTQ support group?") is False
    assert mh.is_timeline_query("When did Caroline first visit the LGBTQ support group?") is False
    assert mh.is_timeline_query("Put his career milestones in chronological order") is True
    assert mh.is_timeline_query("What is the database port?") is False
    assert mh.is_preference_query("What music would Martin enjoy to boost creativity?") is True

    passages = [
        "Martin worked at Huaxin Consulting in 2026 and later visited Albi B&B with Johnson Joseph.",
        "At Albi B&B, Johnson Joseph hosted strategic chess nights.",
    ]
    ents = mh.extract_bridge_entities(passages, "How did Martin's job affect his travel?")
    assert any("Huaxin Consulting" in e for e in ents)
    assert any("Albi B&B" in e or "Johnson Joseph" in e for e in ents)
    assert all("martin" not in e.lower() for e in ents)


def test_adaptive_wide_long_doc_pool_and_chronological_order(tmp_path, monkeypatch):
    import local_gate as lg

    vault = tmp_path / "vault"
    vault.mkdir()
    filler = "Discussion about long project history, camping gear, and travel milestones. " * 25
    dates = ["2026-05-01", "2026-01-10", "2026-09-15", "2026-03-20", "2026-07-07", "2026-02-14", "2026-08-01", "2026-04-04"]
    fake_hits = []
    for idx, d in enumerate(dates, 1):
        rel = f"s{idx:02d}.md"
        (vault / rel).write_text(f"---\ntitle: Session {idx}\ndate: {d}\nstatus: active\n---\n{filler}\n", encoding="utf-8")
        fake_hits.append({"rel": rel, "title": f"Session {idx}", "status": "active", "score": 20.0 - idx})

    monkeypatch.setattr(lg, "gate_2b_url", lambda: "http://127.0.0.1:18080")
    monkeypatch.setattr(lg, "call_gate_2b", lambda url, prompt, timeout=15.0: "1")
    monkeypatch.setattr(lg, "call_gate_2b_verify", lambda url, prompt, timeout=15.0, max_tokens=140: "VERDICT: YES")

    pre = {"hits": fake_hits, "more": [], "assoc": [], "confidence": "high", "margin": 1.0, "strong": 2}
    # 1. Standard factual query on long docs -> keeps default 5 pages in relevance order
    r_std = lg.decide(vault, "What camping tent brand was mentioned?", precomputed_res=pre)
    assert r_std is not None and len(r_std["hits"]) == 5
    assert r_std["hits"][0]["rel"] == "s01.md"

    # 2. Chronological multi-hop query on long docs -> widens to 8 pages and sorts ascending by date!
    r_chr = lg.decide(vault, "Put all travel milestones in chronological order", precomputed_res=pre)
    assert r_chr is not None and len(r_chr["hits"]) == 8
    rels_ordered = [h["rel"] for h in r_chr["hits"]]
    # s02 (2026-01-10) must come first and s03 (2026-09-15) last
    assert rels_ordered[0] == "s02.md" and rels_ordered[-1] == "s03.md"


def test_domain_split_atomic_profile_cards(tmp_path, monkeypatch):
    import consolidate_topics as ct

    vault = tmp_path / "vault"
    (vault / "05 时间日志" / "2026-12").mkdir(parents=True)
    (vault / "05 时间日志" / "2026-12" / "30｜记录.md").write_text(
        "用户对花生过敏，平时喜欢听古典音乐；工作上禁止自动提交代码；同事张三负责前端。\n",
        encoding="utf-8",
    )
    monkeypatch.delenv("KROUTER_PROFILE_CARD", raising=False)
    topics = ct.load_list(vault)
    slugs = {t["slug"] for t in topics}
    assert {"profile-preferences", "profile-work", "profile-people"} <= slugs

    # Opt-out disables all 3 domain cards cleanly
    monkeypatch.setenv("KROUTER_PROFILE_CARD", "0")
    assert not ({"profile-preferences", "profile-work", "profile-people"} & {t["slug"] for t in ct.load_list(vault)})
