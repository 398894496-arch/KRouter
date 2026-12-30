"""Regression tests for P0-1 (Chinese similar-entity isolation) & P0-2 (hiding superseded bodies by default)."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "skill/krouter/scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import ask_reader  # noqa: E402
import recall_index as ri  # noqa: E402
import route_knowledge as rk  # noqa: E402


def _make_egret_vault(tmp_path: Path) -> Path:
    """Reproduce the external evaluator's '白鹭项目 vs 青鹭项目' similar-entity adversarial vault."""
    v = tmp_path / "vault"
    (v / "01 项目").mkdir(parents=True)
    (v / "02 经验与方法").mkdir(parents=True)

    (v / "01 项目/白鹭项目发布时间-旧.md").write_text(
        "---\ntitle: 白鹭项目发布时间（旧）\nstatus: superseded\nsuperseded_by: 01 项目/白鹭项目发布时间.md\n---\n"
        "# 白鹭项目发布时间（旧）\n白鹭项目原定每周二上午发布，现已废弃。\n",
        encoding="utf-8",
    )
    (v / "01 项目/白鹭项目发布时间.md").write_text(
        "---\ntitle: 白鹭项目发布时间\nstatus: active\nsupersedes: 01 项目/白鹭项目发布时间-旧.md\n---\n"
        "# 白鹭项目发布时间\n白鹭项目已经改为每周五下午发布，不再周二上午发布。\n",
        encoding="utf-8",
    )
    (v / "01 项目/青鹭项目发布时间.md").write_text(
        "---\ntitle: 青鹭项目发布时间\nstatus: active\n---\n"
        "# 青鹭项目发布时间\n青鹭项目每周三下午发布。\n",
        encoding="utf-8",
    )
    (v / "01 项目/白鹭项目数据库.md").write_text(
        "---\ntitle: 白鹭项目数据库\nstatus: active\n---\n"
        "# 白鹭项目数据库\n白鹭项目使用 PostgreSQL 作为主数据库。\n",
        encoding="utf-8",
    )
    (v / "02 经验与方法/剪藏原件归档规则.md").write_text(
        "---\ntitle: 剪藏原件归档规则\nstatus: active\n---\n"
        "# 剪藏原件归档规则\nClippings 剪藏原件只读，严禁移动到归档目录。\n",
        encoding="utf-8",
    )
    (v / "02 经验与方法/报销凭证规则.md").write_text(
        "---\ntitle: 报销凭证规则\nstatus: active\n---\n"
        "# 报销凭证规则\n打车费报销必须同时提供电子发票和行程单。\n",
        encoding="utf-8",
    )
    return v


def test_similar_chinese_entity_ranking_and_cross_entity_refusal(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("KROUTER_CACHE_DIR", str(tmp_path / "cache"))
    monkeypatch.setenv("KROUTER_SEMANTIC", "0")
    monkeypatch.setenv("KROUTER_RERANK", "0")
    v = _make_egret_vault(tmp_path)

    # 1. 白鹭发布时间：白鹭必须稳稳排第一，绝不能被青鹭反超
    r1 = ri.recall(v, "白鹭项目每周什么时候发布？")
    assert r1["confidence"] != "none"
    assert r1["hits"][0]["rel"] == "01 项目/白鹭项目发布时间.md"

    # 2. 青鹭发布时间：青鹭必须排第一
    r2 = ri.recall(v, "青鹭项目每周什么时候发布？")
    assert r2["confidence"] != "none"
    assert r2["hits"][0]["rel"] == "01 项目/青鹭项目发布时间.md"

    # 3. 白鹭数据库：命中白鹭数据库
    r3 = ri.recall(v, "白鹭项目用什么数据库？")
    assert r3["confidence"] != "none"
    assert r3["hits"][0]["rel"] == "01 项目/白鹭项目数据库.md"

    # 4. 青鹭数据库（青鹭没有记录数据库）：必须拒答，绝不能串到白鹭数据库或青鹭发布时间
    r4 = ri.recall(v, "青鹭项目用什么数据库？")
    assert r4["confidence"] == "none", f"Expected refusal for missing entity attribute, got {r4['hits'][:2]}"

    # 5. 白鹭现在还是周二发布吗：命中新规则页，且不把旧页排第一
    r5 = ri.recall(v, "白鹭项目现在还是周二发布吗？")
    assert r5["confidence"] != "none"
    assert r5["hits"][0]["rel"] == "01 项目/白鹭项目发布时间.md"

    # 6. 库外无关题：正确拒答
    r6 = ri.recall(v, "明天食堂有红烧鱼吗？")
    assert r6["confidence"] == "none"


def test_host_block_hides_superseded_body_by_default_and_exposes_on_history(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("KROUTER_CACHE_DIR", str(tmp_path / "cache"))
    monkeypatch.setenv("KROUTER_SEMANTIC", "0")
    monkeypatch.setenv("KROUTER_RERANK", "0")
    monkeypatch.delenv("KROUTER_INCLUDE_HISTORY", raising=False)
    v = _make_egret_vault(tmp_path)

    # 现行查询：host_block 绝不能暴露已失效旧页的正文“原定每周二上午发布，现已废弃”
    lines = ask_reader.host_block(v, "白鹭项目每周什么时候发布？")
    joined = "\n".join(lines)
    assert "白鹭项目发布时间.md" in joined
    assert "白鹭项目发布时间-旧.md" not in joined
    assert "现已废弃" not in joined

    # 显式询问历史时：允许查看历史旧页正文
    hist_lines = ask_reader.host_block(v, "白鹭项目以前原来是什么时候发布？")
    hist_joined = "\n".join(hist_lines)
    assert "白鹭项目发布时间-旧.md" in hist_joined
    assert "原定每周二上午发布" in hist_joined

    # 强制 KROUTER_INCLUDE_HISTORY=1 时也允许展开
    monkeypatch.setenv("KROUTER_INCLUDE_HISTORY", "1")
    inc_lines = ask_reader.host_block(v, "白鹭项目每周什么时候发布？")
    assert "白鹭项目发布时间-旧.md" in "\n".join(inc_lines)


def test_print_recall_hides_superseded_body_for_current_queries(tmp_path: Path, monkeypatch, capsys):
    monkeypatch.setenv("KROUTER_CACHE_DIR", str(tmp_path / "cache"))
    monkeypatch.setenv("KROUTER_SEMANTIC", "0")
    monkeypatch.setenv("KROUTER_RERANK", "0")
    monkeypatch.delenv("KROUTER_INCLUDE_HISTORY", raising=False)
    v = _make_egret_vault(tmp_path)

    fake_res = {
        "hits": [
            {"rel": "01 项目/白鹭项目发布时间-旧.md", "tier": "dead", "status": "superseded", "score": 5.0, "how": "旧规"},
        ],
        "query_tokens": ["白鹭", "发布"],
        "confidence": "low",
        "margin": 1.0,
        "strong": 2,
    }
    rk.print_recall(fake_res, v, 2, "白鹭项目什么时候发布？")
    out = capsys.readouterr().out
    assert "superseded — body hidden" in out
    assert "原定每周二上午发布" not in out

    # 问历史时展开
    rk.print_recall(fake_res, v, 4, "白鹭项目以前什么时候发布？")
    out_hist = capsys.readouterr().out
    assert "superseded — body hidden" not in out_hist
    assert "原定每周二上午发布" in out_hist
