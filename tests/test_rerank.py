"""The optional passage reranker (rerank.py): which passages it reads, the date in front, the order it gives back, and
that recall is unchanged when it is off, missing or broken. A stand-in model, so no download and no fastembed."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "skill/krouter/scripts"))

import recall_index as ri  # noqa: E402
import rerank  # noqa: E402


class Fake:
    """Scores a passage by how often it says `coffee`; remembers what it was given."""

    def __init__(self):
        self.seen: list[str] = []

    def rerank(self, query, docs, batch_size=4):
        self.seen.extend(docs)
        return [float(d.count("coffee")) * 4 - 2 for d in docs]


@pytest.fixture()
def fake(monkeypatch):
    m = Fake()
    monkeypatch.setattr(rerank, "_STATE", {"ok": True, "m": m})
    monkeypatch.setattr(rerank, "_SCORES", {})
    monkeypatch.delenv("KROUTER_RERANK", raising=False)
    return m


def page(vault: Path, rel: str, text: str) -> dict:
    p = vault / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")
    return {"rel": rel}


def test_passages_pack_paragraphs_and_keep_the_best():
    text = "---\ndate: 2023-05-20\n---\n" + "\n".join(f"line {i} about tea" for i in range(60)) + "\ncoffee beans here"
    got = rerank.passages(text, {"coffee", "beans"}, ri.tokens, 2)
    assert len(got) == 2 and "coffee beans" in got[0]
    assert all(len(c) <= rerank.PASSAGE * 3 for c in rerank.chunks(text))
    assert "date:" not in "".join(rerank.chunks(text))  # 前言不进段落


def test_date_goes_in_front_from_frontmatter_or_file_name():
    assert rerank.page_date("a.md", "---\ndate: 2023-05-20\n---\nx") == "2023-05-20"
    assert rerank.page_date("log/2026-11-29｜notes.md", "no front matter") == "2026-11-29"
    assert rerank.page_date("a.md", "nothing") is None
    assert rerank.dated("2023-05-20", "x") == "[Date: May 20, 2023 (2023-05-20)] x"
    assert rerank.dated(None, "x") == "x"


def test_order_puts_the_best_passage_first_and_keeps_the_tail(tmp_path, fake):
    hits = [page(tmp_path, "a.md", "tea only"), page(tmp_path, "b.md", "---\ndate: 2023-01-02\n---\ncoffee coffee"),
            page(tmp_path, "c.md", "coffee once")]
    got = rerank.order(tmp_path, "what coffee do I drink", hits + [{"rel": "tail.md"}], ri.tokens)
    assert [h["rel"] for h in got] == ["b.md", "c.md", "a.md", "tail.md"]
    assert got[0]["rr"] > got[1]["rr"] > got[2]["rr"]
    assert any(s.startswith("[Date: January 02, 2023 (2023-01-02)]") for s in fake.seen)


def test_only_the_first_pages_are_read(tmp_path, fake, monkeypatch):
    monkeypatch.setenv("KROUTER_RERANK_PAGES", "2")
    hits = [page(tmp_path, f"p{i}.md", "page " + "coffee " * i) for i in range(4)]
    got = rerank.order(tmp_path, "coffee", hits, ri.tokens)
    assert [h["rel"] for h in got] == ["p1.md", "p0.md", "p2.md", "p3.md"]
    assert len(fake.seen) == 2


def test_off_missing_or_broken_gives_none(tmp_path, fake, monkeypatch):
    hits = [page(tmp_path, "a.md", "coffee")]
    monkeypatch.setenv("KROUTER_RERANK", "0")
    assert rerank.order(tmp_path, "coffee", hits, ri.tokens) is None
    monkeypatch.delenv("KROUTER_RERANK")

    class Broken:
        def rerank(self, *a, **k):
            raise RuntimeError("model gone")

    monkeypatch.setattr(rerank, "_STATE", {"ok": True, "m": Broken()})
    assert rerank.order(tmp_path, "coffee", hits, ri.tokens) is None
    monkeypatch.setattr(rerank, "_STATE", {})
    monkeypatch.setenv("KROUTER_RERANK_MODEL", str(tmp_path / "no-model"))
    assert rerank.available() is False


def test_recall_uses_the_reranked_order(tmp_path, fake, monkeypatch):
    monkeypatch.setenv("KROUTER_CACHE_DIR", str(tmp_path / "cache"))
    v = tmp_path / "vault"
    page(v, "drinks/morning drink.md", "# Morning drink\n\nMorning drink: tea, every day, with the morning drink list.")
    page(v, "drinks/coffee order.md", "# Coffee order\n\nThe morning drink I order is coffee coffee coffee.")
    off = ri.recall(v, "what is my morning drink", gate=False, assoc=False)
    assert off["hits"][0]["rel"] == "drinks/coffee order.md"  # 重排：说 coffee 最多的一段排前
    monkeypatch.setenv("KROUTER_RERANK", "0")
    plain = ri.recall(v, "what is my morning drink", gate=False, assoc=False)
    assert plain["hits"][0]["rel"] == "drinks/morning drink.md"  # 关掉：关键词排序照旧
    assert "rr" not in plain["hits"][0]


@pytest.mark.parametrize("query, expected", [
    ("What is the current drink policy?", "current"),
    ("Which drink policy replaced the previous one?", "current"),
    ("What superseded the previous drink policy?", "current"),
    ("What was the previous drink policy?", "old"),
    ("What was the drink policy before the switch?", "old"),
    ("Which drink policy was retired?", "old"),
    ("现在的饮品规定是什么？", "current"),
    ("以前的饮品规定是什么？", "old"),
    ("什么取代了旧版饮品规定？", "current"),
    ("哪条规则替代了以前的饮品规定？", "current"),
])
def test_recall_status_with_local_reranker(tmp_path, fake, monkeypatch, query, expected):
    monkeypatch.setenv("KROUTER_CACHE_DIR", str(tmp_path / "cache"))
    monkeypatch.setenv("KROUTER_DECISION_GATE", "0")
    vault = tmp_path / "vault"
    page(vault, "a/current.md", "---\nstatus: active\n---\nDrink policy 饮品规定: tea.")
    page(vault, "a/old.md", "---\nstatus: superseded\n---\nDrink policy 饮品规定: coffee coffee coffee.")
    hits = ri.recall(vault, query, gate=False, assoc=False)["hits"]
    assert {h["rel"] for h in hits} == {"a/current.md", "a/old.md"}
    assert hits[0]["rel"] == f"a/{expected}.md"


@pytest.mark.parametrize("status", sorted(ri.DEAD_STATUS))
def test_demote_dead_after_rerank_keeps_unscored_tail_and_relative_order(status):
    hits = [{"status": status, "rr": 0.98}, {"rr": 0.95}, {"status": "provisional", "rr": 0.8},
            {"status": "retired", "rr": 0.7}, {"status": "active", "rr": 0.6}, {"status": "active"}]
    assert ri.demote_dead_after_rerank("What rule applies?", hits) == [hits[i] for i in (2, 1, 4, 0, 3, 5)]
    assert ri.demote_dead_after_rerank("Show past decisions", hits) == hits
    assert ri.demote_dead_after_rerank("What rule applies?", hits[:2]) == hits[:2]


def test_demote_dead_after_rerank_without_passage_scores():
    old = {"tier": "dead"}
    current = {"status": "ACTIVE"}
    assert ri.demote_dead_after_rerank("Which policy replaced the old one?", [old, current]) == [current, old]
    assert ri.demote_dead_after_rerank("Which policy was superseded?", [old, current]) == [old, current]


def test_out_of_time_gives_the_lexical_order(tmp_path, fake, monkeypatch):
    import time as _time

    hits = [page(tmp_path, f"p{i}.md", "page " + "coffee " * i) for i in range(12)]
    quick = fake.rerank

    def slow(query, docs, batch_size=4):
        _time.sleep(0.05)
        return quick(query, docs, batch_size)

    monkeypatch.setattr(fake, "rerank", slow)
    with rerank.limits(passages=1, budget=0.02):
        assert rerank.order(tmp_path, "coffee", hits, ri.tokens) is None
    got = rerank.order(tmp_path, "coffee", hits, ri.tokens)  # 出了块就不再受限
    assert got is not None and got[0]["rel"] in ("p10.md", "p11.md")  # 分数在 1.0 饱和，并列按原顺序


def test_the_hook_reads_one_passage_a_page(tmp_path, fake):
    text = "\n".join(["coffee " * 20 + f"para {i}" + "x" * 900 for i in range(4)])
    hits = [page(tmp_path, "a.md", text)]
    with rerank.limits(passages=1):
        rerank.order(tmp_path, "coffee", hits, ri.tokens)
    assert len(fake.seen) == 1


def test_passages_are_measured_in_tokens_not_characters():
    en = "We run the tests before each release.\n" * 60
    zh = "我们在每次发版之前都要先跑完整套测试。\n" * 60
    assert max(len(c) for c in rerank.chunks(en)) > 900  # 英文：约 1000 字一段，和以前一样
    assert max(len(c) for c in rerank.chunks(zh)) < 300  # 中文一个字约一个 token：约 250 字一段，不是 1000
    assert all(rerank.weight(c.strip()) <= 2 * rerank.PASSAGE for c in rerank.chunks("字" * 5000))  # 超长段落按 token 量截


def test_a_query_rerank_has_a_default_time_limit(tmp_path, fake, monkeypatch):
    import time as _time

    hits = [page(tmp_path, f"p{i}.md", "page " + "coffee " * i) for i in range(12)]
    quick = fake.rerank

    def slow(query, docs, batch_size=4):
        _time.sleep(0.05)
        return quick(query, docs, batch_size)

    monkeypatch.setattr(fake, "rerank", slow)
    monkeypatch.setenv("KROUTER_RERANK_BUDGET", "0.02")
    assert rerank.order(tmp_path, "coffee", hits, ri.tokens) is None  # 没设 limits 也有上限：超时回到原来的排序
    monkeypatch.setenv("KROUTER_RERANK_BUDGET", "0")
    assert rerank.order(tmp_path, "coffee", hits, ri.tokens) is not None  # 0：不限时


def test_a_lookup_reads_one_passage_a_page_unless_asked(tmp_path, fake, monkeypatch):
    text = "\n".join(["coffee " * 20 + f"para {i}" + "x" * 900 for i in range(4)])
    hits = [page(tmp_path, "a.md", text)]
    rerank.order(tmp_path, "coffee", hits, ri.tokens)
    assert len(fake.seen) == 1  # 默认 1 段：中文库上 3 段每次查询多 7.5 秒，1 段 3.9 秒，LME 只少 2 题
    fake.seen.clear()
    rerank._SCORES.clear()
    monkeypatch.setenv("KROUTER_RERANK_PASSAGES", "3")
    rerank.order(tmp_path, "coffee", hits, ri.tokens)
    assert len(fake.seen) == 3


def test_anchored_keeps_the_first_lexical_pages_in_the_first_three_places():
    lex = [{"rel": f"p{i}"} for i in range(8)]
    order = [lex[5], lex[6], lex[7], *lex[:5]]
    rels = lambda o: [h["rel"] for h in o]  # noqa: E731
    assert rels(ri.anchored(order, lex, 1)) == ["p5", "p6", "p0", "p7", "p1", "p2", "p3", "p4"]
    assert rels(ri.anchored(order, lex, 2)) == ["p5", "p0", "p1", "p6", "p7", "p2", "p3", "p4"]
    assert rels(ri.anchored(lex, lex, 2)) == rels(lex)  # 已经在前面：不动
    assert sorted(rels(ri.anchored(order, lex, 3))) == sorted(rels(order))  # 只挪位置，不丢页


def rescue_vault(v: Path) -> None:
    page(v, "a/morning.md", "# Morning\n\nEvery morning I drink coffee coffee at the cafe near work.")
    page(v, "a/garden.md", "# Garden\n\nThe tomatoes need water twice a week.")
    page(v, "a/books.md", "# Books\n\nReading list for the winter.")


def test_a_lexical_refusal_is_answered_when_the_reranker_reads_a_good_passage(tmp_path, fake, monkeypatch):
    monkeypatch.setenv("KROUTER_CACHE_DIR", str(tmp_path / "cache"))
    v = tmp_path / "vault"
    rescue_vault(v)
    q = "which beverage do I have at the cafe"
    assert ri.recall(v, q, assoc=False)["confidence"] == "none"  # 默认：只看字面，拒答
    monkeypatch.setattr(ri, "RESCUE_RR", 0.5)
    res = ri.recall(v, q, assoc=False)
    assert res["confidence"] == "low" and res.get("rerank_rescued") and res["hits"][0]["rel"] == "a/morning.md"
    monkeypatch.setattr(ri, "RESCUE_RR", 0.999)  # 最好的一段也不够高：照旧拒答
    assert ri.recall(v, q, assoc=False)["confidence"] == "none"


def test_no_reranker_no_rescue(tmp_path, fake, monkeypatch):
    monkeypatch.setenv("KROUTER_CACHE_DIR", str(tmp_path / "cache"))
    monkeypatch.setenv("KROUTER_RERANK", "0")
    monkeypatch.setattr(ri, "RESCUE_RR", 0.0)
    v = tmp_path / "vault"
    rescue_vault(v)
    assert ri.recall(v, "which beverage do I have at the cafe", assoc=False)["confidence"] == "none"
