#!/usr/bin/env python3
"""After `semantic.py setup`: does semantic recall work with the real models, and do the plain-`python3` entry points
switch to the extras' environment by themselves? CI runs it on Linux, macOS and Windows (.github/workflows/extras.yml).

    python skill/krouter/scripts/semantic.py setup
    python scripts/extras_smoke.py
"""

from __future__ import annotations

import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SCRIPTS = REPO / "skill/krouter/scripts"
sys.path.insert(0, str(SCRIPTS))

import krouter_home  # noqa: E402

PAGES = {
    "Handbook/API deprecation.md": "---\ntitle: API deprecation\n---\nWe retire old API fields after two minor versions "
                                   "and announce each removal in the changelog.",
    "Handbook/Coffee.md": "# Coffee\n\nThe office espresso machine is on floor 3.",
    "Handbook/Release.md": "# Release\n\nWe deploy on Fridays, after the whole test suite passes.",
}


def check(ok: bool, what: str) -> None:
    print(("ok   " if ok else "FAIL ") + what, flush=True)
    if not ok:
        raise SystemExit(1)


def main() -> int:
    py = krouter_home.extras_python()
    check(py is not None, f"the extras' Python exists ({py})")
    tmp = Path(tempfile.mkdtemp())
    vault = tmp / "vault"
    for rel, text in PAGES.items():
        (vault / rel).parent.mkdir(parents=True, exist_ok=True)
        (vault / rel).write_text(text, encoding="utf-8")
    env = {k: v for k, v in os.environ.items() if not k.startswith("KROUTER_")}
    env.update(KROUTER_VAULT=str(vault), KROUTER_NO_QUERY_LOG="1", KROUTER_STATE_DIR=str(tmp / "state"),
               PYTHONIOENCODING="utf-8")

    # 1. the real models, in the extras' environment: a page found in other words
    probe = (
        "import sys, json; from pathlib import Path; sys.path.insert(0, sys.argv[1]);"
        "import recall_index as ri, semantic, rerank; v = Path(sys.argv[2]); db = ri.cache_path(v);"
        "con = ri.connect(db); ri.refresh(v, con); semantic.sync(v, con, db, None);"
        "sem = semantic.search(v, 'how long until legacy attributes are removed', con, db, k=3);"
        "res = ri.recall(v, 'when are old API fields removed', gate=False, assoc=False);"
        "print(json.dumps({'semantic': semantic.available(), 'rerank': rerank.available(), 'sem': sem,"
        "'hits': [[h['rel'], h.get('sem'), h.get('rr')] for h in res['hits']]}))")
    t = time.time()
    out = subprocess.run([str(py), "-c", probe, str(SCRIPTS), str(vault)], env={**env, "KROUTER_CACHE_DIR": str(tmp / "c1")},
                         capture_output=True, text=True, encoding="utf-8")
    print(out.stderr[-2000:], file=sys.stderr)
    got = json.loads(out.stdout.strip().splitlines()[-1])
    check(got["semantic"] and got["rerank"], "semantic recall and the reranker are available")
    check(bool(got["sem"]) and got["sem"][0][0] == "Handbook/API deprecation.md",
          f"a question sharing no word finds the page by meaning ({got['sem'][:2] if got['sem'] else got['sem']})")
    check(bool(got["hits"]) and got["hits"][0][0] == "Handbook/API deprecation.md" and got["hits"][0][1] is not None
          and got["hits"][0][2] is not None,
          f"a lookup fuses the semantic arm and reranks ({got['hits'][:2]}, {time.time() - t:.1f}s)")

    # 2. the lookup started with plain python3 switches to the extras' environment (it embeds into a fresh cache)
    cache = tmp / "c2"
    t = time.time()
    r = subprocess.run([sys.executable, str(SCRIPTS / "route_knowledge.py"), "search", "API deprecation"],
                       env={**env, "KROUTER_CACHE_DIR": str(cache)}, capture_output=True, text=True, encoding="utf-8")
    check(r.returncode == 0 and "API deprecation" in r.stdout, f"plain-python3 lookup answers ({time.time() - t:.1f}s)")
    stores = list(cache.glob("semantic-*.sqlite"))
    rows = sqlite3.connect(stores[0]).execute("SELECT COUNT(*) FROM pages").fetchone()[0] if stores else 0
    check(rows > 0, f"that lookup ran in the extras' environment (it embedded {rows} pages)")

    # 3. the prompt hook, started the way hooks are often set up (python3 session_hook.py prompt)
    t = time.time()
    h = subprocess.run([sys.executable, str(SCRIPTS / "session_hook.py"), "prompt"],
                       input=json.dumps({"prompt": "should we sunset that API field", "session_id": "smoke"}),
                       env={**env, "KROUTER_CACHE_DIR": str(cache)}, capture_output=True, text=True, encoding="utf-8",
                       timeout=60)
    dt = time.time() - t
    check(h.returncode == 0 and dt < 10, f"the prompt hook returns in {dt:.1f}s (Claude Code allows 10)")
    shutil.rmtree(tmp, ignore_errors=True)
    print("extras smoke: all checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
