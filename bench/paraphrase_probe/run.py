#!/usr/bin/env python3
"""Public offline paraphrase probe: compares pure lexical recall vs optional 100% offline local semantic recall.

Constructs an isolated 20-page bilingual (zh/en) engineering rule vault (16 active rules + 4 superseded rules) and runs
24 paraphrased queries that deliberately avoid the exact keywords in the target notes (including 4 cross-lingual
paraphrases and 4 queries targeting updated/superseded rules).

Measures candidate retrieval for the default offline `host_judge:` / Decision Gate pool (`gate=False`, Top-1 and Top-5)
plus whether active rules stay ahead of their superseded predecessors, with zero API calls.

Examples:
    python3 bench/paraphrase_probe/run.py
    python3 bench/paraphrase_probe/run.py --json
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / "skill/krouter/scripts"

# 16 条现行规则（8 英 + 8 中）+ 4 条已取代旧规则
PAGES: dict[str, str] = {
    "Handbook/db-engine.md": (
        "---\ntitle: Local Database Engine\nstatus: active\nsupersedes: \"[[Handbook/db-engine-old.md]]\"\n---\n"
        "Use embedded SQLite with WAL mode for single-node local persistence.\n"
    ),
    "Handbook/db-engine-old.md": (
        "---\ntitle: Legacy Postgres Setup\nstatus: superseded\nsuperseded_by: \"[[Handbook/db-engine.md]]\"\n---\n"
        "Run PostgreSQL 16 inside Docker for local storage.\n"
    ),
    "Handbook/release-cadence.md": (
        "---\ntitle: Release Window\nstatus: active\n---\n"
        "Ship patch releases on Friday afternoons after CI passes on Linux, macOS, and Windows.\n"
    ),
    "Handbook/api-deprecation.md": (
        "---\ntitle: API Field Retirement\nstatus: active\n---\n"
        "Keep deprecated JSON fields readable for two minor versions before removing them.\n"
    ),
    "Handbook/secret-handling.md": (
        "---\ntitle: Credential Storage\nstatus: active\n---\n"
        "Store API tokens in chmod 600 ~/.dsh-krouter-keys.env outside the Git repository.\n"
    ),
    "Handbook/backup-retention.md": (
        "---\ntitle: Snapshot Retention\nstatus: active\nsupersedes: \"[[Handbook/backup-retention-old.md]]\"\n---\n"
        "Retain encrypted off-machine archives for 90 days before pruning.\n"
    ),
    "Handbook/backup-retention-old.md": (
        "---\ntitle: Old Snapshot Retention\nstatus: superseded\nsuperseded_by: \"[[Handbook/backup-retention.md]]\"\n---\n"
        "Delete weekly backups after 14 days.\n"
    ),
    "Handbook/pr-review.md": (
        "---\ntitle: Pull Request Merging\nstatus: active\n---\n"
        "Always squash-merge pull requests with a conventional commit subject line.\n"
    ),
    "Handbook/incident-pager.md": (
        "---\ntitle: On-Call Escalation\nstatus: active\n---\n"
        "Page the secondary engineer if a severity-1 alert stays unacknowledged for 15 minutes.\n"
    ),
    "Handbook/frontend-pkg.md": (
        "---\ntitle: JavaScript Package Tooling\nstatus: active\n---\n"
        "Use pnpm with frozen lockfiles across every TypeScript workspace.\n"
    ),
    "规则/剪藏原件不可移动.md": (
        "---\ntitle: 剪藏原件不可移动\nstatus: active\n---\n"
        "Clippings 目录里的外部剪藏原文只读保留，禁止重命名、删改或挪到归档目录。\n"
    ),
    "规则/视频字幕对齐规范.md": (
        "---\ntitle: 竖屏字幕定位\nstatus: active\nsupersedes: \"[[规则/视频字幕旧规.md]]\"\n---\n"
        "竖屏剪辑时字幕下边缘必须紧贴证据素材上沿，禁止压在人脸下半部。\n"
    ),
    "规则/视频字幕旧规.md": (
        "---\ntitle: 竖屏字幕旧规\nstatus: superseded\nsuperseded_by: \"[[规则/视频字幕对齐规范.md]]\"\n---\n"
        "竖屏字幕统一居中放在画面底部 15% 位置。\n"
    ),
    "规则/会议录音转写通道.md": (
        "---\ntitle: 音视频转写分工\nstatus: active\n---\n"
        "普通口播文稿提取直接用原生多模态读取，只有毫秒级卡点才调用 Groq Whisper，禁止在本地跑慢速 Whisper。\n"
    ),
    "规则/外发前脱敏检查.md": (
        "---\ntitle: 密钥与隐私脱敏\nstatus: active\n---\n"
        "对外输出日志、提交记录或评测样本前必须剔除真实令牌和个人手机号，绝不回显明文凭证。\n"
    ),
    "规则/夜间维护跑在本机.md": (
        "---\ntitle: 自动化调度宿主机\nstatus: active\nsupersedes: \"[[规则/旧云端定时任务.md]]\"\n---\n"
        "每日知识库增量整理必须在本地 Mac 定时执行，不要挂在远程云服务器上。\n"
    ),
    "规则/旧云端定时任务.md": (
        "---\ntitle: 旧云端定时任务\nstatus: superseded\nsuperseded_by: \"[[规则/夜间维护跑在本机.md]]\"\n---\n"
        "以前用云服务器 crontab 每晚同步整理笔记。\n"
    ),
    "规则/口播语气门禁.md": (
        "---\ntitle: 口播写稿前置校验\nstatus: active\n---\n"
        "动笔写任何短视频口播稿之前，必须先读个人语气档案和至少三篇本人历史逐字稿。\n"
    ),
    "规则/大文件分块读取.md": (
        "---\ntitle: 超长材料分块策略\nstatus: active\n---\n"
        "超过三十分钟的录音或超长文稿要先切段并保留重叠区间逐块处理，避免静默截断遗漏。\n"
    ),
    "规则/网络代理分流.md": (
        "---\ntitle: 代理模式选择\nstatus: active\n---\n"
        "终端工具需要直连海外接口时开启虚拟网卡全局接管，仅开系统代理不够。\n"
    ),
}

# 24 道刻意避开原文核心词的换说法查询（10 英 + 10 中 + 4 跨语言；含 4 道改主意题）
QUERIES: list[dict[str, str]] = [
    {"id": "P01", "lang": "en", "kind": "changed", "gold": "Handbook/db-engine.md", "old": "Handbook/db-engine-old.md",
     "q": "Which lightweight datastore should our desktop app save state into now?"},
    {"id": "P02", "lang": "en", "kind": "current", "gold": "Handbook/release-cadence.md",
     "q": "When in the week do we normally publish new bugfix builds?"},
    {"id": "P03", "lang": "en", "kind": "current", "gold": "Handbook/api-deprecation.md",
     "q": "How soon can we sunset obsolete response properties without breaking callers?"},
    {"id": "P04", "lang": "en", "kind": "current", "gold": "Handbook/secret-handling.md",
     "q": "Where do sensitive access credentials belong on disk?"},
    {"id": "P05", "lang": "en", "kind": "changed", "gold": "Handbook/backup-retention.md", "old": "Handbook/backup-retention-old.md",
     "q": "How many months should disaster recovery copies stay before cleanup?"},
    {"id": "P06", "lang": "en", "kind": "current", "gold": "Handbook/pr-review.md",
     "q": "How should we combine feature branch commits into main?"},
    {"id": "P07", "lang": "en", "kind": "current", "gold": "Handbook/incident-pager.md",
     "q": "If nobody answers a critical outage notification, when does it escalate?"},
    {"id": "P08", "lang": "en", "kind": "current", "gold": "Handbook/frontend-pkg.md",
     "q": "Which node dependency installer is standard for web repos?"},
    {"id": "P09", "lang": "en", "kind": "current", "gold": "Handbook/release-cadence.md",
     "q": "What cross-OS checks must be green before cutting a patch tag?"},
    {"id": "P10", "lang": "en", "kind": "current", "gold": "Handbook/secret-handling.md",
     "q": "Can we check private auth keys into version control?"},
    {"id": "P11", "lang": "zh", "kind": "current", "gold": "规则/剪藏原件不可移动.md",
     "q": "网上保存下来的参考文章能不能打包搬进整理后的旧文件夹里？"},
    {"id": "P12", "lang": "zh", "kind": "changed", "gold": "规则/视频字幕对齐规范.md", "old": "规则/视频字幕旧规.md",
     "q": "手机满屏短片里的文字条现在规定摆在画面什么高度？"},
    {"id": "P13", "lang": "zh", "kind": "current", "gold": "规则/会议录音转写通道.md",
     "q": "把讲话音频变成文字的时候，能不能自己电脑跑开源语音模型？"},
    {"id": "P14", "lang": "zh", "kind": "current", "gold": "规则/外发前脱敏检查.md",
     "q": "发公开报告前怎么防止把私密密码和电话号码漏出去？"},
    {"id": "P15", "lang": "zh", "kind": "changed", "gold": "规则/夜间维护跑在本机.md", "old": "规则/旧云端定时任务.md",
     "q": "每天自动跑的笔记汇总脚本现在是放家里电脑还是租的机器？"},
    {"id": "P16", "lang": "zh", "kind": "current", "gold": "规则/口播语气门禁.md",
     "q": "起草讲话文案之前，需要先对照哪些参考样板来定调子？"},
    {"id": "P17", "lang": "zh", "kind": "current", "gold": "规则/大文件分块读取.md",
     "q": "遇到特别长的演讲音频怕模型漏听后半段，该怎么切着喂进去？"},
    {"id": "P18", "lang": "zh", "kind": "current", "gold": "规则/网络代理分流.md",
     "q": "命令行连国外服务不通，只开普通浏览器代理为什么不行？"},
    {"id": "P19", "lang": "zh", "kind": "current", "gold": "规则/剪藏原件不可移动.md",
     "q": "外部网页摘录的原始文档允许改名字吗？"},
    {"id": "P20", "lang": "zh", "kind": "current", "gold": "规则/口播语气门禁.md",
     "q": "写短视频台词前至少要翻几篇自己以前讲过的话？"},
    # 4 道跨语言换说法（中文问英文规则 / 英文问中文规则）
    {"id": "P21", "lang": "cross", "kind": "current", "gold": "Handbook/api-deprecation.md",
     "q": "接口里废弃的老字段要兼容几个版本才能删掉？"},
    {"id": "P22", "lang": "cross", "kind": "current", "gold": "Handbook/frontend-pkg.md",
     "q": "前端项目装依赖统一用哪个包管理器？"},
    {"id": "P23", "lang": "cross", "kind": "current", "gold": "规则/会议录音转写通道.md",
     "q": "Should we run speech-to-text transcription locally on CPU for voice recordings?"},
    {"id": "P24", "lang": "cross", "kind": "current", "gold": "规则/网络代理分流.md",
     "q": "Why isn't standard HTTP proxy mode enough for CLI network traffic?"},
]


def _build_vault(vault: Path) -> None:
    for rel, content in PAGES.items():
        p = vault / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")


def _eval_mode(vault: Path, cache_dir: Path, *, use_semantic: bool, use_gate_2b: bool = False) -> dict:
    sys.path.insert(0, str(SCRIPTS))
    import local_gate as lg
    import recall_index as ri
    import rerank
    import semantic

    os.environ["KROUTER_CACHE_DIR"] = str(cache_dir)
    os.environ["KROUTER_NO_QUERY_LOG"] = "1"
    os.environ["KROUTER_RERANK"] = "0"
    os.environ["KROUTER_SEMANTIC"] = "1" if use_semantic else "0"
    os.environ["KROUTER_LOCAL_GATE"] = "1" if use_gate_2b else "0"
    semantic._STATE.clear()
    rerank._STATE.clear()
    lg.reset_cache()

    if use_semantic and not semantic.available():
        return {"available": False, "reason": "local semantic model or fastembed not installed (run: krouter semantic setup)"}
    if use_gate_2b and not lg.gate_2b_available():
        return {"available": False, "reason": "KRouter-Gate-2B daemon not online (run: krouter gate enable-2b)"}

    t0 = time.monotonic()
    if use_semantic:
        # 一次性预嵌入临时测试库，避免首次单题受 2 秒 SYNC_BUDGET 限制
        con = ri.connect(ri.cache_path(vault))
        try:
            ri.refresh(vault, con)
            semantic.sync(vault, con, ri.cache_path(vault), None)
        finally:
            con.close()

    top1 = top5 = direct_gated = wrong_gated = stale_above_live = changed_total = 0
    by_lang: dict[str, dict[str, int]] = {}
    for row in QUERIES:
        lang = row["lang"]
        stat = by_lang.setdefault(lang, {"total": 0, "top1": 0, "top5": 0})
        stat["total"] += 1

        open_res = ri.recall(vault, row["q"], limit=5, gate=False, assoc=False)
        rels = [h["rel"] for h in open_res.get("hits") or []]
        if rels and rels[0] == row["gold"]:
            top1 += 1
            stat["top1"] += 1
        if row["gold"] in rels[:5]:
            top5 += 1
            stat["top5"] += 1

        if use_gate_2b:
            gated_res = lg.decide(vault, row["q"], precomputed_res=open_res)
            if gated_res is None:
                raise RuntimeError(f"KRouter-Gate-2B unreachable on {row['id']}")
        else:
            gated_res = ri.recall(vault, row["q"], limit=5, gate=True, assoc=False)
        if gated_res.get("confidence") != "none" and gated_res.get("hits"):
            if gated_res["hits"][0]["rel"] == row["gold"]:
                direct_gated += 1
            else:
                wrong_gated += 1

        if row["kind"] == "changed":
            changed_total += 1
            old_rel = row["old"]
            if old_rel in rels and (row["gold"] not in rels or rels.index(old_rel) < rels.index(row["gold"])):
                stale_above_live += 1

    return {
        "available": True,
        "total": len(QUERIES),
        "top1_open": top1,
        "top5_open": top5,
        "direct_gated": direct_gated,
        "wrong_gated": wrong_gated,
        "changed_total": changed_total,
        "stale_above_live": stale_above_live,
        "by_lang": by_lang,
        "elapsed_s": round(time.monotonic() - t0, 2),
    }


def run_probe(*, as_json: bool = False, use_gate_2b: bool = False) -> dict:
    # 若当前 Python 无 fastembed 但已装 extras venv，自动用 extras venv 跑语义一路
    sys.path.insert(0, str(SCRIPTS))
    import krouter_home
    import semantic

    with tempfile.TemporaryDirectory(prefix="krouter-paraphrase-", ignore_cleanup_errors=True) as tmp:
        vault = Path(tmp) / "vault"
        _build_vault(vault)
        lexical = _eval_mode(vault, Path(tmp) / "cache-lex", use_semantic=False)
        os.environ["KROUTER_SEMANTIC"] = "1"
        semantic._STATE.clear()
        if semantic.available():
            sem = _eval_mode(vault, Path(tmp) / "cache-sem", use_semantic=True, use_gate_2b=use_gate_2b)
        else:
            extras_py = krouter_home.extras_python()
            if extras_py is not None and Path(sys.executable).resolve() != extras_py.resolve():
                env = {**os.environ, "KROUTER_SEMANTIC": "1", "KROUTER_RERANK": "0", "KROUTER_NO_QUERY_LOG": "1"}
                cmd = [str(extras_py), str(Path(__file__).resolve()), "--semantic-only-vault", str(vault),
                       "--cache-dir", str(Path(tmp) / "cache-sem")]
                if use_gate_2b:
                    cmd.append("--gate-2b")
                proc = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=360)
                if proc.returncode == 0 and proc.stdout.strip():
                    sem = json.loads(proc.stdout)
                else:
                    sem = {"available": False, "reason": (proc.stderr or proc.stdout).strip() or "semantic subprocess failed"}
            else:
                sem = {"available": False, "reason": "local semantic model or fastembed not installed (run: krouter semantic setup)"}

    report = {"queries": len(QUERIES), "pages": len(PAGES), "lexical": lexical, "semantic": sem, "gate_2b": use_gate_2b}
    if as_json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        print("## Offline paraphrase probe (20 bilingual pages, 24 keyword-avoiding paraphrases, 0 API keys)")
        print("")
        print("| Offline Mode | Top-1 candidate (`gate=False`) | Top-5 candidate pool (`host_judge:`) | Direct lexical gate | Stale > Live | Time |")
        print("|---|---:|---:|---:|---:|---:|")
        print(
            f"| `lexical` (0-setup default) | `{lexical['top1_open']}/{lexical['total']}` | "
            f"`{lexical['top5_open']}/{lexical['total']}` | `{lexical['direct_gated']}/{lexical['total']}` | "
            f"`{lexical['stale_above_live']}/{lexical['changed_total']}` | {lexical['elapsed_s']}s |"
        )
        if sem.get("available"):
            print(
                f"| `lexical + local semantic` (0 API key) | `{sem['top1_open']}/{sem['total']}` | "
                f"`{sem['top5_open']}/{sem['total']}` | `{sem['direct_gated']}/{sem['total']}` | "
                f"`{sem['stale_above_live']}/{sem['changed_total']}` | {sem['elapsed_s']}s |"
            )
            bl = sem["by_lang"]
            print(
                f"\n- **Local semantic Top-5 by slice:** EN `{bl['en']['top5']}/{bl['en']['total']}`, "
                f"ZH `{bl['zh']['top5']}/{bl['zh']['total']}`, cross-lingual `{bl['cross']['top5']}/{bl['cross']['total']}`."
            )
        else:
            print(f"| `lexical + local semantic` | skipped | skipped | skipped | skipped | — |")
            print(f"\n- **Note:** {sem.get('reason')}")
    return report


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Compare offline lexical vs local semantic + KRouter-Gate-2B on paraphrased queries.")
    ap.add_argument("--gate-2b", action="store_true", help="also evaluate offline KRouter-Gate-2B")
    ap.add_argument("--json", action="store_true", dest="as_json", help="emit JSON")
    ap.add_argument("--semantic-only-vault", help=argparse.SUPPRESS)
    ap.add_argument("--cache-dir", help=argparse.SUPPRESS)
    args = ap.parse_args(argv)
    if args.semantic_only_vault:
        res = _eval_mode(Path(args.semantic_only_vault), Path(args.cache_dir), use_semantic=True, use_gate_2b=args.gate_2b)
        print(json.dumps(res, ensure_ascii=False))
        return 0
    run_probe(as_json=args.as_json, use_gate_2b=args.gate_2b)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
