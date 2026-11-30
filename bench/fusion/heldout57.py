#!/usr/bin/env python3
"""Set 57 part A (bench/memory_honesty/HELDOUT.md): LongMemEval S, the pages each configuration hands over, and
whether every answer session the authors labelled is among them. Mechanical, no model judges anything.

    KROUTER_NO_EXTRAS=1 ~/.local/share/krouter/venv/bin/python bench/fusion/heldout57.py run --out DIR [--split heldout]
    python3 bench/fusion/heldout57.py report --out DIR

Configurations (the engine at the registered commit, `ri.recall(vault, question, gate=False)` as the development
numbers were measured; the pages handed over are `hits`, `more` and `assoc`, in that order):

- `lexical`: semantic recall and reranking off (`KROUTER_SEMANTIC=0 KROUTER_RERANK=0`): the 2.3.0 engine.
- `default`: both on, as they ship (semantic recall, then the reranker reading one passage a page of the first 30).
- `semantic_only`: semantic recall on, reranking off. Reported; nothing is decided on it.
- `bm25_matched`: plain Okapi BM25 over the question's sessions (`qa.bm25_top`, the implementation sets 12 and 55 used),
  for each question exactly as many sessions as `default` handed over.

Each vault is embedded in full before its question is asked (`semantic.sync` with no time limit), in a cache folder
per question under `--out`, so a stopped run carries on where it stopped.
"""

from __future__ import annotations

import argparse
import json
import os
import random
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "skill/krouter/scripts"))
sys.path.insert(0, str(REPO / "bench/longmemeval"))

CFG = {"lexical": ("0", "0"), "default": ("1", "1"), "semantic_only": ("1", "0")}
SEED = 20261130
DATA = Path(os.path.expanduser("~/.cache/krouter-eval/lme-data/longmemeval_s_cleaned.json"))


def handed(res: dict) -> list[str]:
    return list(dict.fromkeys(h["rel"] for h in [*res.get("hits", []), *res.get("more", []), *res.get("assoc", [])]))


def run(out: Path, split: str, limit: int) -> None:
    import lme
    import qa
    import recall_index as ri
    import rerank
    import semantic

    rows = lme.load_questions()
    sp = lme.split_of(rows)
    items = [r for r in rows if sp[r["id"]] == split][: limit or None]
    raw = {x["question_id"]: x for x in json.loads(DATA.read_text(encoding="utf-8"))}
    out.mkdir(parents=True, exist_ok=True)
    res_file = out / f"{split}.jsonl"
    done = {json.loads(l)["id"] for l in res_file.read_text(encoding="utf-8").splitlines()} if res_file.exists() else set()
    t0 = time.time()
    for n, it in enumerate(items, 1):
        if it["id"] in done:
            continue
        os.environ["KROUTER_CACHE_DIR"] = str(out / "cache" / it["id"])
        v = Path(it["vault"])
        sid = lambda rel: it["pages"].get(rel, {}).get("sid")  # noqa: E731
        ans = set(it["answer_sessions"])
        db = ri.cache_path(v)
        con = ri.connect(db)
        ri.refresh(v, con)
        os.environ["KROUTER_SEMANTIC"] = "1"
        semantic._STATE.pop("ok", None)
        emb = semantic.sync(v, con, db, None)
        con.close()
        row = {"id": it["id"], "type": it["type"], "answer_sessions": sorted(ans), "embedded": emb["embedded"]}
        for name, (sem, rr) in CFG.items():
            os.environ["KROUTER_SEMANTIC"], os.environ["KROUTER_RERANK"] = sem, rr
            semantic._STATE.pop("ok", None)
            rerank._STATE.pop("ok", None)
            sids = list(dict.fromkeys(s for s in (sid(r) for r in handed(ri.recall(v, it["q"], "", gate=False))) if s))
            row[name] = {"sessions": len(sids), "ok": ans <= set(sids)}
        top = qa.bm25_top(raw[it["id"]], row["default"]["sessions"])
        row["bm25_matched"] = {"sessions": len(top), "ok": ans <= set(top)}
        with res_file.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row) + "\n")
        print(f"... {n}/{len(items)} {time.time() - t0:.0f}s " + " ".join(f"{k} {int(row[k]['ok'])}" for k in (*CFG, "bm25_matched")),
              flush=True)


def paired_ci(a: list[int], b: list[int], seed: int = SEED, reps: int = 10000) -> tuple[float, float]:
    rnd = random.Random(seed)
    d = [x - y for x, y in zip(a, b)]
    n = len(d)
    means = sorted(sum(d[rnd.randrange(n)] for _ in range(n)) for _ in range(reps))
    return means[int(0.025 * reps)], means[int(0.975 * reps) - 1]


def report(out: Path, split: str) -> None:
    rows = [json.loads(l) for l in (out / f"{split}.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    names = (*CFG, "bm25_matched")
    print(f"{split}: {len(rows)} questions")
    for k in names:
        ok = sum(r[k]["ok"] for r in rows)
        pages = sum(r[k]["sessions"] for r in rows) / len(rows)
        print(f"  {k:14s} {ok}/{len(rows)}  sessions handed over {pages:.2f} a question")
    col = {k: [int(r[k]["ok"]) for r in rows] for k in names}
    for a, b in (("default", "lexical"), ("default", "bm25_matched"), ("semantic_only", "lexical"), ("default", "semantic_only")):
        lo, hi = paired_ci(col[a], col[b])
        gained = sum(x and not y for x, y in zip(col[a], col[b]))
        lost = sum(y and not x for x, y in zip(col[a], col[b]))
        print(f"  {a} - {b}: {sum(col[a]) - sum(col[b]):+d} (gained {gained}, lost {lost}), paired 95% CI [{lo:+d}, {hi:+d}] questions")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["run", "report"])
    ap.add_argument("--out", required=True)
    ap.add_argument("--split", default="heldout", choices=["dev", "heldout"])
    ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args()
    if a.cmd == "run":
        run(Path(a.out).expanduser(), a.split, a.limit)
    else:
        report(Path(a.out).expanduser(), a.split)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
