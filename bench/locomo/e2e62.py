#!/usr/bin/env python3
"""Set 62, end to end (bench/memory_honesty/HELDOUT.md): LoCoMo answer accuracy with set 59/61's reader and judge,
v3.3.0 `decision_gate` (T = 0.10, PT = 0.10) against v3.2.0 (`a1`), sharing set 61's prompt cache.

    DEEPSEEK_API_KEY=... python3 bench/locomo/e2e62.py answer
    DEEPSEEK_API_KEY=... python3 bench/locomo/e2e62.py judge
    python3 bench/locomo/e2e62.py score
"""

from __future__ import annotations

import argparse
import json
import os
import random
import statistics
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "bench/locomo"))
sys.path.insert(0, str(REPO / "skill/krouter/scripts"))

import decision_gate as dg  # noqa: E402
import e2e61  # noqa: E402

SEED = 20261218
D2_SCORES = Path(
    os.environ.get("KROUTER_SET62_SCORES")
    or "/Users/fe1/.gemini/antigravity/brain/c4476c5d-8ba5-4467-b2d8-ffd38095661e/scratch/locomo_set62_decision_gate.jsonl"
)


def selected_pages(threshold: float = dg.THRESHOLD, page_threshold: float = dg.PAGE_THRESHOLD) -> dict[str, list[str]]:
    off = {r["id"]: r for r in e2e61.jsonl(e2e61.CAPTURE / "locomo.a1.off.jsonl")}
    d2 = {r["id"]: r for r in e2e61.jsonl(D2_SCORES)}
    out: dict[str, list[str]] = {}
    for qid, rec in off.items():
        cands = (rec["handed"] or [])[:dg.K]
        hits = [{"rel": p} for p in cands]
        s = d2[qid]
        sel = dg.select_hits(hits, s["ans"], s["pages"], threshold=threshold, page_threshold=page_threshold)
        out[qid] = [h["rel"] for h in sel]
    return out


def prompts_d2() -> dict[str, str]:
    qs = e2e61.questions()
    pages_map = selected_pages()
    return {
        qid: e2e61.READER.format(e2e61.history(Path(qs[qid]["vault"]), pages_map[qid]), qs[qid]["q"])
        for qid in qs
        if qid in pages_map
    }


def answer(workers: int) -> None:
    e2e61.OUT.mkdir(parents=True, exist_ok=True)
    got = e2e61.ask(e2e61.OUT / "reader.jsonl", prompts_d2(), 8000, workers)
    (e2e61.OUT / "answers_d2.jsonl").write_text(
        "".join(json.dumps({"id": i, "response": r}, ensure_ascii=False) + "\n" for i, r in got.items()),
        encoding="utf-8",
    )


def judge(workers: int) -> None:
    e2e61.judge("d2", workers)


def score() -> None:
    qs = e2e61.questions()
    v = {arm: {r["id"]: r["correct"] for r in e2e61.jsonl(e2e61.OUT / f"verdicts_{arm}.jsonl")} for arm in ("a1", "d2")}
    ids = sorted(v["a1"].keys() & v["d2"].keys())

    # 计算两组读题的平均 prompt_tokens 与总 tokens
    usage_by_hash = {
        r["hash"]: r.get("usage") or {}
        for r in e2e61.jsonl(e2e61.OUT / "reader.jsonl")
        if r.get("response", "").strip()
    }
    p_a1 = e2e61.prompts("a1")
    p_d2 = prompts_d2()
    tok_a1 = [usage_by_hash.get(e2e61.h(p_a1[i]), {}).get("prompt_tokens", 0) for i in ids]
    tok_d2 = [usage_by_hash.get(e2e61.h(p_d2[i]), {}).get("prompt_tokens", 0) for i in ids]

    for label, pool in (
        ("all", ids),
        ("categories 1-4", [i for i in ids if not qs[i]["abs"]]),
        ("category 5 (adversarial)", [i for i in ids if qs[i]["abs"]]),
    ):
        a = [int(v["d2"][i]) for i in pool]
        b = [int(v["a1"][i]) for i in pool]
        rnd = random.Random(SEED)
        d = [x - y for x, y in zip(a, b)]
        n = len(d)
        means = sorted(sum(d[rnd.randrange(n)] for _ in range(n)) for _ in range(10000))
        print(
            f"{label}: v3.2(a1) {sum(b)}/{n} ({100 * sum(b) / n:.1f}%), "
            f"v3.3(d2) {sum(a)}/{n} ({100 * sum(a) / n:.1f}%), "
            f"v3.3 - v3.2 {sum(a) - sum(b):+d}, paired 95% CI [{means[250]:+d}, {means[9749]:+d}]"
        )
    for c in (1, 2, 3, 4, 5):
        pool = [i for i in ids if qs[i]["category"] == c]
        print(
            f"  category {c}: v3.2 {sum(v['a1'][i] for i in pool)}/{len(pool)}, "
            f"v3.3 {sum(v['d2'][i] for i in pool)}/{len(pool)} "
            f"({sum(v['d2'][i] for i in pool) - sum(v['a1'][i] for i in pool):+d})"
        )
    print(
        f"reader input tokens/q: v3.2 mean={statistics.mean(tok_a1):.0f} (median={statistics.median(tok_a1):.0f}, "
        f"total={sum(tok_a1):,}) -> v3.3 mean={statistics.mean(tok_d2):.0f} (median={statistics.median(tok_d2):.0f}, "
        f"total={sum(tok_d2):,}, {100*(sum(tok_d2)-sum(tok_a1))/max(1,sum(tok_a1)):+.1f}%)"
    )


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["check", "answer", "judge", "score"])
    ap.add_argument("--workers", type=int, default=8)
    args = ap.parse_args()
    if args.cmd == "check":
        have = {r["hash"] for r in e2e61.jsonl(e2e61.OUT / "reader.jsonl") if r.get("response", "").strip()}
        ps = prompts_d2()
        need = {e2e61.h(p): p for p in ps.values() if e2e61.h(p) not in have}
        chars = sum(len(p) for p in need.values())
        print(f"total={len(ps)}, cached_reuse={len(ps)-len(need)}, to_ask={len(need)}, chars={chars:,}, est_tokens={int(chars/4.2):,}")
    elif args.cmd == "answer":
        answer(args.workers)
    elif args.cmd == "judge":
        judge(args.workers)
    else:
        score()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
