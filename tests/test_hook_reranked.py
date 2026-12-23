"""The per-message hook brings a page on the reranker's word (set 60): with semantic recall installed, the reranker's
first page is brought when its score is high enough and leads the best page of another topic by enough; otherwise
nothing changes. No model is loaded here: the lookup is stood in for."""

from __future__ import annotations

import shutil
import sys
from datetime import date
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "skill/krouter/scripts"))

import recall_index as ri  # noqa: E402
import recollect  # noqa: E402
import rerank  # noqa: E402
import semantic  # noqa: E402

PAGE = "Handbook/API deprecation.md"
OTHER = "Handbook/Browser support.md"


@pytest.fixture()
def vault(tmp_path, monkeypatch):
    v = tmp_path / "vault"
    shutil.copytree(REPO / "bench/memory_honesty/vault3", v)
    monkeypatch.setenv("KROUTER_CACHE_DIR", str(tmp_path / "cache"))
    monkeypatch.setenv("KROUTER_STATE_DIR", str(tmp_path / "state"))
    monkeypatch.setenv("KROUTER_NO_QUERY_LOG", "1")
    monkeypatch.setenv("KROUTER_KEYS_ENV", str(tmp_path / "none.env"))
    for k in ("KROUTER_HOOK_RERANKED", "KROUTER_RECALL_JUDGE", "KROUTER_HOOK_DECISION", "KROUTER_DECISION_GATE"):
        monkeypatch.delenv(k, raising=False)
    con = ri.connect(ri.cache_path(v))
    ri.refresh(v, con)
    con.close()
    recollect._RERANKED.clear()
    recollect._PAGES.clear()
    monkeypatch.setattr(semantic, "available", lambda: True)
    monkeypatch.setattr(rerank, "available", lambda: True)
    assert (v / PAGE).is_file() and (v / OTHER).is_file()
    return v


def stand_in(monkeypatch, scores: list[tuple[str, float]]):
    calls = []

    def recall(v, said, **kw):
        calls.append(kw)
        return {"hits": [{"rel": r, "rr": s} for r, s in scores], "query_tokens": ["old", "field"]}

    monkeypatch.setattr(ri, "recall", recall)
    return calls


def test_a_clear_first_page_is_brought(vault, monkeypatch):
    calls = stand_in(monkeypatch, [(OTHER, 0.05), (PAGE, 0.40)])
    got = recollect._reranked_hits(vault, "can we finally get rid of that old field", date.today(), set())
    assert [h["real"] for h in got] == [PAGE] and got[0]["route"] == "reranked"
    assert calls[0]["gate"] is False and calls[0]["assoc"] is False


@pytest.mark.parametrize("scores", [
    [(PAGE, 0.13), (OTHER, 0.0)],          # 分数不够
    [(PAGE, 0.40), (OTHER, 0.35)],         # 领先另一主题不够
])
def test_a_weak_or_close_first_page_is_not(vault, monkeypatch, scores):
    stand_in(monkeypatch, scores)
    assert recollect._reranked_hits(vault, "something else entirely", date.today(), set()) == []


def test_off_switch_missing_extras_and_pages_already_brought(vault, monkeypatch):
    stand_in(monkeypatch, [(PAGE, 0.9)])
    assert recollect._reranked_hits(vault, "q1", date.today(), {PAGE}) == []
    monkeypatch.setenv("KROUTER_HOOK_RERANKED", "0")
    assert recollect._reranked_hits(vault, "q2", date.today(), set()) == []
    monkeypatch.delenv("KROUTER_HOOK_RERANKED")
    monkeypatch.setattr(rerank, "available", lambda: False)
    assert recollect._reranked_hits(vault, "q3", date.today(), set()) == []


def test_machine_pages_are_never_brought(vault, monkeypatch):
    auto = vault / "90 系统文件/自动化/下意识.md"
    auto.parent.mkdir(parents=True, exist_ok=True)
    auto.write_text("# index\n\nAPI deprecation\n", encoding="utf-8")
    stand_in(monkeypatch, [("90 系统文件/自动化/下意识.md", 0.9), (PAGE, 0.1)])
    assert recollect._reranked_hits(vault, "check the automated index status now", date.today(), set()) == []


@pytest.mark.parametrize("short_msg", ["好了吗", "点完了", "卸载完了", "ok", "go on"])
def test_short_casual_replies_are_blocked_by_weight_gate(vault, monkeypatch, short_msg):
    calls = stand_in(monkeypatch, [(PAGE, 0.95), (OTHER, 0.01)])
    assert recollect._reranked_hits(vault, short_msg, date.today(), set()) == []
    assert calls == []  # 轻句直接拦截，甚至不跑重排


def test_yields_to_active_hook_judge_unless_forced(vault, monkeypatch):
    calls = stand_in(monkeypatch, [(PAGE, 0.90), (OTHER, 0.05)])
    monkeypatch.setattr(recollect, "_has_hook_judge", lambda: True)
    msg = "can we finally get rid of that old field"
    # 默认未设 KROUTER_HOOK_RERANKED 时让位给更强的模型裁判
    assert recollect._reranked_hits(vault, msg, date.today(), set()) == []
    assert calls == []
    # 显式设 KROUTER_HOOK_RERANKED=force 才强制启用
    monkeypatch.setenv("KROUTER_HOOK_RERANKED", "force")
    got = recollect._reranked_hits(vault, msg, date.today(), set())
    assert [h["real"] for h in got] == [PAGE] and len(calls) == 1
