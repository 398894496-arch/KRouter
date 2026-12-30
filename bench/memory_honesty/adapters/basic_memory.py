#!/usr/bin/env python3
"""Adapter: basic-memory (github.com/basicmachines-co/basic-memory) on the memory honesty bench.

Index the bench vault as a basic-memory project, then ask each question with its own search tool and write one answer
line per question. basic-memory's defaults are used; `--mode hybrid` / `--mode vector` pick its other retrieval modes.
A question counts as refused only when the search returns nothing, since that is the only refusal basic-memory has.

    export HOME=$(mktemp -d)            # keep basic-memory's config and index out of your own
    basic-memory project add bench bench/memory_honesty/vault && basic-memory project default bench
    basic-memory reindex --project bench
    python3 bench/memory_honesty/adapters/basic_memory.py --set dev > bm.jsonl
    python3 bench/memory_honesty/run.py --answers bm.jsonl

Sets on the other vaults (`dev3`, `heldout2` on vault2/, `heldout3` on vault3/) need a project on that vault; the
Dockerfile makes one per vault.

`BASIC_MEMORY_CMD` overrides the command (default `basic-memory`; e.g. `uvx --from basic-memory basic-memory`).
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import shlex
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
# 题集、压缩的留出集和各自的库都以 run.py 为准，这里不另写一份
_spec = importlib.util.spec_from_file_location("mh_bench_bm", HERE / "run.py")
bench = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(bench)


def ask(cmd: list[str], q: str, mode: str, project: str) -> list[tuple[str, float]]:
    import re

    # basic-memory >= 1.0 renamed `tool search-notes` to `tool search` and uses `--mode hybrid|text|semantic` + `--json --local`.
    argv = [*cmd, "tool", "search", q, "--page-size", "3", "--project", project, "--local", "--json"]
    if mode != "default":
        argv.extend(["--mode", "semantic" if mode == "vector" else mode])
    proc = subprocess.run(argv, capture_output=True, text=True, timeout=300)
    out = proc.stdout or ""
    if proc.returncode != 0 and "No such command 'search'" in (proc.stderr or out):
        # Fallback for basic-memory 0.23.x CLI
        legacy = [*cmd, "tool", "search-notes", q, "--page-size", "3", "--project", project]
        if mode != "default":
            legacy.append(f"--{mode}")
        out = subprocess.run(legacy, capture_output=True, text=True, timeout=300).stdout
    cited: list[tuple[str, float]] = []
    try:
        data = json.loads(out[out.index("{"):])
        for r in data.get("results") or []:
            path = r.get("file_path") or ""
            if path and path not in [c for c, _ in cited]:
                cited.append((path, float(r.get("score") or 0.0)))
        if cited:
            return cited
    except ValueError:
        pass
    for m in re.finditer(r"^- ([^|\n]+?\.md)\s*\|[^|\n]*\|\s*score\s+([0-9.eE+-]+)", out, re.M):
        path = m.group(1).strip()
        if path and path not in [c for c, _ in cited]:
            cited.append((path, float(m.group(2))))
    return cited


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", choices=sorted(bench.SETS), default="dev")
    ap.add_argument("--mode", choices=["default", "hybrid", "vector"], default="default")
    ap.add_argument("--project", default="bench")
    args = ap.parse_args()
    cmd = shlex.split(os.environ.get("BASIC_MEMORY_CMD", "basic-memory"))
    rows = bench.questions(args.set)
    for it in rows:
        hits = ask(cmd, it["q"], args.mode, args.project)
        # scores 和 cited 一一对应：floor.py 用它在开发集上选下限（docs/BENCHMARK.md「Matched baselines」）
        print(json.dumps({"id": it["id"], "cited": [c for c, _ in hits], "scores": [sc for _, sc in hits],
                          "refused": not hits}, ensure_ascii=False))
        sys.stdout.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
