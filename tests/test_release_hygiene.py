"""Release & contract hygiene guardrails (runs on every CI push to prevent recurring P0/P1 regressions).

Mechanically blocks:
  1. Version drift across Python/JS/MCP/Plugin/Server manifests before tagging a release.
  2. Destructive shell one-liners in docs (e.g. `install -m 600 /dev/null ...` that truncate existing user files).
  3. Refusal-contract drift between `skill/krouter/SKILL.md` and `skill/krouter/scripts/mcp_server.py`.
  4. Offline reranker promoting `DEAD_STATUS` / `superseded` pages above live pages on current-rule queries (#143).
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "skill/krouter/scripts"


def _extract(path: Path, pattern: str) -> str:
    text = path.read_text(encoding="utf-8")
    m = re.search(pattern, text, re.M)
    assert m, f"Could not find pattern {pattern!r} in {path.relative_to(ROOT)}"
    return m.group(1)


def test_all_version_manifests_match():
    """Every shipped manifest and SDK version constant must stay 100% in sync."""
    plugin_ver = json.loads((ROOT / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))["version"]
    versions = {
        ".claude-plugin/plugin.json": plugin_ver,
        ".codex-plugin/plugin.json": json.loads((ROOT / ".codex-plugin/plugin.json").read_text(encoding="utf-8"))["version"],
        "package.json": json.loads((ROOT / "package.json").read_text(encoding="utf-8"))["version"],
        "extras/dsh/package.json": json.loads((ROOT / "extras/dsh/package.json").read_text(encoding="utf-8"))["version"],
        "sdk/js/package.json": json.loads((ROOT / "sdk/js/package.json").read_text(encoding="utf-8"))["version"],
        "server.json": json.loads((ROOT / "server.json").read_text(encoding="utf-8"))["version"],
        "pyproject.toml": _extract(ROOT / "pyproject.toml", r'^version\s*=\s*"([^"]+)"'),
        "sdk/krouter/__init__.py": _extract(ROOT / "sdk/krouter/__init__.py", r'^__version__\s*=\s*"([^"]+)"'),
        "sdk/js/index.js": _extract(ROOT / "sdk/js/index.js", r'name:\s*"krouter-js",\s*version:\s*"([^"]+)"'),
        "skill/krouter/scripts/mcp_server.py": _extract(
            ROOT / "skill/krouter/scripts/mcp_server.py", r'^\s*VERSION\s*=\s*"([^"]+)"'
        ),
    }
    mismatches = {k: v for k, v in versions.items() if v != plugin_ver}
    assert not mismatches, f"Version drift detected (expected {plugin_ver}): {mismatches}"


def test_no_destructive_install_dev_null_in_docs():
    """Docs must never tell users to run `install ... /dev/null <existing-config>` which silently truncates keys."""
    bad_re = re.compile(r"install\s+-[a-zA-Z0-9\s]*/dev/null\b")
    hits: list[str] = []
    for p in list(ROOT.glob("README*.md")) + list((ROOT / "docs").glob("*.md")):
        txt = p.read_text(encoding="utf-8", errors="replace")
        for lineno, line in enumerate(txt.splitlines(), 1):
            if bad_re.search(line):
                hits.append(f"{p.relative_to(ROOT)}:{lineno}: {line.strip()}")
    assert not hits, "Destructive `install ... /dev/null` command found in docs:\n" + "\n".join(hits)


def test_skill_and_mcp_agree_on_host_judge_refusal():
    """SKILL.md and mcp_server.py must both instruct agents to check `host_judge:` passages when present."""
    skill_txt = (ROOT / "skill/krouter/SKILL.md").read_text(encoding="utf-8")
    mcp_txt = (ROOT / "skill/krouter/scripts/mcp_server.py").read_text(encoding="utf-8")
    assert "host_judge:" in skill_txt, "SKILL.md must explain how to handle `host_judge:` passages below `recall: none`"
    assert "host_judge:" in mcp_txt, "mcp_server.py must document `host_judge:` handling"


def test_rerank_demotes_dead_status_for_current_queries_but_keeps_history():
    """Issue #143: offline reranker must not promote DEAD_STATUS pages above live pages on current-rule queries."""
    sys.path.insert(0, str(SCRIPTS))
    import recall_index as ri

    old_hit = {"rel": "old.md", "status": "superseded", "tier": "dead", "score": 10.0}
    live_hit = {"rel": "new.md", "status": "active", "tier": "rule", "score": 9.0}

    # Current-rule queries (en & zh): live page must precede superseded page
    assert [h["rel"] for h in ri.demote_dead_after_rerank("What password hashing algorithm do we use?", [old_hit, live_hit])] == [
        "new.md",
        "old.md",
    ]
    assert [h["rel"] for h in ri.demote_dead_after_rerank("现在接口规范是什么？", [old_hit, live_hit])] == [
        "new.md",
        "old.md",
    ]

    # Historical queries (en & zh): preserve reranker's top hit so past decisions remain reachable
    assert [h["rel"] for h in ri.demote_dead_after_rerank("What did we use before switching to argon2id?", [old_hit, live_hit])] == [
        "old.md",
        "new.md",
    ]
    assert [h["rel"] for h in ri.demote_dead_after_rerank("我们之前用的是什么方案？", [old_hit, live_hit])] == [
        "old.md",
        "new.md",
    ]


def test_argparse_help_strings_escape_percent_for_python314():
    """Python 3.14 strictly validates `%` inside argparse `help=` strings (`100%` without `%%` raises ValueError)."""
    bad_re = re.compile(r'help\s*=\s*["\'][^"\']*\d%(?!%)')
    hits: list[str] = []
    for base in (ROOT / "skill/krouter/scripts", ROOT / "sdk/krouter", ROOT / "bench"):
        for py in base.rglob("*.py"):
            txt = py.read_text(encoding="utf-8", errors="replace")
            for lineno, line in enumerate(txt.splitlines(), 1):
                if bad_re.search(line):
                    hits.append(f"{py.relative_to(ROOT)}:{lineno}: {line.strip()}")
    assert not hits, "Unescaped `%` in argparse help string (breaks Python 3.14):\n" + "\n".join(hits)
