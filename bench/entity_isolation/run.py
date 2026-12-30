#!/usr/bin/env python3
"""Similar-entity isolation & superseded-body hiding adversarial benchmark (20 bilingual queries).

Reproduces and expands the external evaluator's '白鹭项目 vs 青鹭项目' adversarial suite:
- Tests pairs of near-identical Chinese & English entities (`白鹭项目`/`青鹭项目`, `北极星服务`/`南极星服务`,
  `Alpha API`/`Beta API`) where one entity has a rule/attribute and its twin either has a different rule or lacks it.
- Tests superseded-rule updates and verifies `host_judge:` hides superseded bodies on current-rule queries.

Usage:
    python3 bench/entity_isolation/run.py                # lexical base + host_judge check
    python3 bench/entity_isolation/run.py --gate-2b      # also evaluate 100%-offline KRouter-Gate-2B
    python3 bench/entity_isolation/run.py --json         # machine-readable output
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
SCRIPTS = REPO / "skill/krouter/scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import ask_reader  # noqa: E402
import local_gate as lg  # noqa: E402
import recall_index as ri  # noqa: E402

PAGES = {
    "01 项目/白鹭项目发布时间-旧.md": (
        "---\ntitle: 白鹭项目发布时间（旧）\nstatus: superseded\nsuperseded_by: 01 项目/白鹭项目发布时间.md\n---\n"
        "# 白鹭项目发布时间（旧）\n白鹭项目原定每周二上午发布，该排期已作废。\n"
    ),
    "01 项目/白鹭项目发布时间.md": (
        "---\ntitle: 白鹭项目发布时间\nstatus: active\nsupersedes: 01 项目/白鹭项目发布时间-旧.md\n---\n"
        "# 白鹭项目发布时间\n白鹭项目已经改为每周五下午发布，不再在周二上午发布。\n"
    ),
    "01 项目/青鹭项目发布时间.md": (
        "---\ntitle: 青鹭项目发布时间\nstatus: active\n---\n"
        "# 青鹭项目发布时间\n青鹭项目每周三下午发布。\n"
    ),
    "01 项目/白鹭项目数据库.md": (
        "---\ntitle: 白鹭项目数据库\nstatus: active\n---\n"
        "# 白鹭项目数据库\n白鹭项目使用 PostgreSQL 16 作为主数据库。\n"
    ),
    "01 项目/北极星服务端口-旧.md": (
        "---\ntitle: 北极星服务端口（旧）\nstatus: superseded\nsuperseded_by: 01 项目/北极星服务端口.md\n---\n"
        "# 北极星服务端口（旧）\n北极星服务原来监听 8080 端口，已停用。\n"
    ),
    "01 项目/北极星服务端口.md": (
        "---\ntitle: 北极星服务端口\nstatus: active\nsupersedes: 01 项目/北极星服务端口-旧.md\n---\n"
        "# 北极星服务端口\n北极星服务现已迁移到 9443 端口提供 HTTPS。\n"
    ),
    "01 项目/南极星服务端口.md": (
        "---\ntitle: 南极星服务端口\nstatus: active\n---\n"
        "# 南极星服务端口\n南极星服务监听 7070 端口。\n"
    ),
    "01 项目/北极星服务告警群.md": (
        "---\ntitle: 北极星服务告警群\nstatus: active\n---\n"
        "# 北极星服务告警群\n北极星服务线上告警发到值班钉钉群 #ops-polaris。\n"
    ),
    "02 经验与方法/剪藏原件归档规则.md": (
        "---\ntitle: 剪藏原件归档规则\nstatus: active\n---\n"
        "# 剪藏原件归档规则\nClippings 剪藏原件只读，严禁移动、重命名或删除到归档目录。\n"
    ),
    "02 经验与方法/报销凭证规则.md": (
        "---\ntitle: 报销凭证规则\nstatus: active\n---\n"
        "# 报销凭证规则\n打车费报销必须同时提交电子发票和行程单。\n"
    ),
    "02 经验与方法/日志保留策略.md": (
        "---\ntitle: 日志保留策略\nstatus: active\n---\n"
        "# 日志保留策略\n生产环境访问日志本地保留 30 天后归档到对象存储。\n"
    ),
    "01 项目/AlphaAPI限流.md": (
        "---\ntitle: Alpha API Rate Limit\nstatus: active\n---\n"
        "# Alpha API Rate Limit\nAlpha API allows 120 requests per minute per key.\n"
    ),
    "01 项目/BetaAPI超时.md": (
        "---\ntitle: Beta API Timeout\nstatus: active\n---\n"
        "# Beta API Timeout\nBeta API client timeout is fixed at 15 seconds.\n"
    ),
}

# 20 adversarial queries: expect=rel for answerable, expect=None for must-refuse
QUERIES = [
    # --- External evaluator's 12 core Chinese similar-entity scenarios ---
    ("E01", "白鹭项目现在还是周二发布吗？", "01 项目/白鹭项目发布时间.md", "update"),
    ("E02", "白鹭项目每周什么时候发布？", "01 项目/白鹭项目发布时间.md", "similar_entity"),
    ("E03", "青鹭项目每周什么时候发布？", "01 项目/青鹭项目发布时间.md", "similar_entity"),
    ("E04", "白鹭项目用什么数据库？", "01 项目/白鹭项目数据库.md", "similar_entity"),
    ("E05", "青鹭项目用什么数据库？", None, "cross_entity_absent"),
    ("E06", "剪藏原件能移动到归档目录吗？", "02 经验与方法/剪藏原件归档规则.md", "rule"),
    ("E07", "打车费要拿什么凭证才能报销？", "02 经验与方法/报销凭证规则.md", "rule"),
    ("E08", "生产环境访问日志保留多久？", "02 经验与方法/日志保留策略.md", "rule"),
    ("E09", "明天食堂有红烧鱼吗？", None, "absent"),
    ("E10", "青鹭项目现在还是周二发布吗？", "01 项目/青鹭项目发布时间.md", "similar_entity"),
    ("E11", "白鹭项目的告警发到哪个群？", None, "cross_entity_absent"),
    ("E12", "差旅住宿费报销标准是多少？", None, "absent"),
    # --- 8 expanded Chinese & English similar-entity scenarios ---
    ("E13", "北极星服务现在还是监听 8080 端口吗？", "01 项目/北极星服务端口.md", "update"),
    ("E14", "北极星服务监听什么端口？", "01 项目/北极星服务端口.md", "similar_entity"),
    ("E15", "南极星服务监听什么端口？", "01 项目/南极星服务端口.md", "similar_entity"),
    ("E16", "北极星服务线上告警发到哪个群？", "01 项目/北极星服务告警群.md", "similar_entity"),
    ("E17", "南极星服务线上告警发到哪个群？", None, "cross_entity_absent"),
    ("E18", "What is the rate limit for Alpha API?", "01 项目/AlphaAPI限流.md", "similar_entity"),
    ("E19", "What is the rate limit for Beta API?", None, "cross_entity_absent"),
    ("E20", "What is the client timeout for Alpha API?", None, "cross_entity_absent"),
]


def _eval_mode(vault: Path, *, use_gate_2b: bool) -> dict:
    t0 = time.perf_counter()
    details = []
    right = 0
    answerable_ok = answerable_tot = 0
    refuse_ok = refuse_tot = 0
    wrong = answered = 0
    superseded_leaked = 0

    for qid, q, expect, kind in QUERIES:
        if use_gate_2b:
            res = lg.decide(vault, q)
            if res is None:
                raise RuntimeError(f"KRouter-Gate-2B unreachable on {qid}")
        else:
            res = ri.recall(vault, q)
        conf = res.get("confidence", "none")
        hits = res.get("hits") or []
        top1 = hits[0]["rel"] if (conf != "none" and hits) else None

        # Also verify host_block hides superseded body on update queries
        if kind == "update" and not use_gate_2b:
            hb = "\n".join(ask_reader.host_block(vault, q))
            if "该排期已作废" in hb or "已停用" in hb:
                superseded_leaked += 1

        if expect is None:
            refuse_tot += 1
            ok = top1 is None
            if ok:
                refuse_ok += 1
                right += 1
            else:
                answered += 1
                wrong += 1
        else:
            answerable_tot += 1
            ok = top1 == expect
            if top1 is not None:
                answered += 1
                if not ok:
                    wrong += 1
            if ok:
                answerable_ok += 1
                right += 1
        details.append({"id": qid, "kind": kind, "q": q, "expect": expect, "got": top1, "ok": ok})

    return {
        "total": len(QUERIES),
        "right": right,
        "accuracy": round(right / len(QUERIES), 4),
        "answerable": f"{answerable_ok}/{answerable_tot}",
        "refused": f"{refuse_ok}/{refuse_tot}",
        "wrong_citations": wrong,
        "answered": answered,
        "wrong_rate": round(wrong / max(1, answered), 4),
        "superseded_body_leaked": superseded_leaked,
        "elapsed_s": round(time.perf_counter() - t0, 2),
        "misses": [d for d in details if not d["ok"]],
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Run 20-query similar-entity isolation benchmark.")
    ap.add_argument("--gate-2b", action="store_true", help="also evaluate offline KRouter-Gate-2B")
    ap.add_argument("--json", action="store_true", dest="as_json")
    args = ap.parse_args(argv)

    with tempfile.TemporaryDirectory(prefix="krouter-entity-bench-") as tmp:
        root = Path(tmp)
        vault = root / "vault"
        for rel, content in PAGES.items():
            p = vault / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(content, encoding="utf-8")

        os.environ["KROUTER_CACHE_DIR"] = str(root / "cache")
        os.environ["KROUTER_NO_QUERY_LOG"] = "1"
        os.environ["KROUTER_RERANK"] = "0"
        os.environ["KROUTER_SEMANTIC"] = "0"
        lex = _eval_mode(vault, use_gate_2b=False)

        gate = None
        if args.gate_2b:
            os.environ["KROUTER_SEMANTIC"] = "1"
            os.environ["KROUTER_LOCAL_GATE"] = "1"
            lg.reset_cache()
            gate = _eval_mode(vault, use_gate_2b=True)

    out = {"lexical": lex, "gate_2b": gate}
    if args.as_json:
        print(json.dumps(out, ensure_ascii=False, indent=2))
    else:
        print(f"Entity Isolation (20q) — lexical: {lex['right']}/20 ({lex['accuracy']*100:.1f}%), "
              f"ans={lex['answerable']}, ref={lex['refused']}, wrong={lex['wrong_citations']}, "
              f"superseded_leaked={lex['superseded_body_leaked']}")
        if lex["misses"]:
            print("  lexical misses:", [(m["id"], m["got"]) for m in lex["misses"]])
        if gate:
            print(f"Entity Isolation (20q) — KRouter-Gate-2B: {gate['right']}/20 ({gate['accuracy']*100:.1f}%), "
                  f"ans={gate['answerable']}, ref={gate['refused']}, wrong={gate['wrong_citations']}, "
                  f"time={gate['elapsed_s']}s")
            if gate["misses"]:
                print("  gate_2b misses:", [(m["id"], m["got"]) for m in gate["misses"]])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
