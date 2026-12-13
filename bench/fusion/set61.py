#!/usr/bin/env python3
"""Set 61 (bench/memory_honesty/HELDOUT.md): two changes to where semantic recall and the reranker meet the gate.

- anchor K: after semantic fusion and reranking, the first K pages of the lexical order stay among the first three
  places (`recall_index.LEX_ANCHOR`);
- rescue T: when the lexical gate refuses and the reranker's best passage among the first three pages scores at least
  T, answer at confidence `low` instead (`recall_index.RESCUE_RR`).

Mechanical, no model. Each part is captured twice per K, rescue off and rescue forced (T = -inf); since the rescue
decision depends only on the recorded score, every T is simulated from the pair.

    KP="env KROUTER_NO_EXTRAS=1 $HOME/.local/share/krouter/venv/bin/python"
    $KP bench/fusion/set61.py prep --part abl|abs|locomo        # caches (dev's come from heldout57.py --split dev)
    $KP bench/fusion/set61.py capture --part dev|abl|abs|locomo --anchor K --rescue off|force
    python3 bench/fusion/set61.py report --part dev            # the grid, development half (abl and abs with it)
    python3 bench/fusion/set61.py heldout --anchor K --rescue T # LoCoMo, chosen against the shipped defaults

Parts: `dev` LongMemEval S development half (235 answerable); `abl` the same questions with their answer sessions
removed (`lme.make_ablated`: refusing is right); `abs` LongMemEval's 30 unanswerable questions; `locomo` LoCoMo's
1,986 questions (set 10's conversion; category 5 adversarial, refusing is right). Pages handed over are `hits` then
`more` (what set 59's reader got; associated pages are reported apart).
"""

from __future__ import annotations

import argparse
import json
import os
import random
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "skill/krouter/scripts"))
sys.path.insert(0, str(REPO / "bench/longmemeval"))

ROOT = Path(os.path.expanduser("~/.cache/krouter-eval/set61"))
DEV_CACHE = Path(os.path.expanduser("~/.cache/krouter-eval/set61dev/cache"))
HELD_CACHE = Path(os.path.expanduser("~/.cache/krouter-eval/set57a/cache"))  # set 57 A's held-out vectors
LOCOMO_STATE = Path(os.path.expanduser("~/.local/state/krouter-eval/locomo"))
LOCOMO_DATA = Path(os.path.expanduser("~/.cache/krouter-eval/locomo-data/locomo10.json"))
ANCHORS = (0, 1, 2)
THRESHOLDS = (0.05, 0.1, 0.2, 0.3, 0.5, 0.7, 0.9)
ABL_BUDGET = 2   # refusals lost on `abl` (of 235) a configuration may cost on dev
ABS_BUDGET = 1   # and on `abs` (of 30)
SEED = 20261212
RESAMPLES = 10000


def rows(part: str) -> list[dict]:
    """[{id, q, vault, cache, answer: set of session ids or None (refusing is right), sid: rel -> session}]."""
    if part == "locomo":
        out = []
        for it in (json.loads(x) for x in (LOCOMO_STATE / "questions.jsonl").read_text(encoding="utf-8").splitlines()):
            v = Path(it["vault"])
            out.append({"id": it["id"], "q": it["q"], "vault": v, "cache": ROOT / "locomo" / v.name,
                        "answer": None if it["abs"] else set(it["evidence_sessions"]), "category": it["category"],
                        "sid": dict(it["pages"]), "any": True})
        return out
    import lme

    qs = lme.load_questions()
    sp = lme.split_of(qs)
    out = []
    for it in qs:
        if part == "abs" and sp[it["id"]] == "abs":
            out.append({"id": it["id"], "q": it["q"], "vault": Path(it["vault"]), "cache": ROOT / "abs" / it["id"],
                        "answer": None, "sid": {r: m["sid"] for r, m in it["pages"].items()}})
        elif part == "held" and sp[it["id"]] == "heldout":  # the rules' source data: reported, decides nothing
            out.append({"id": it["id"], "q": it["q"], "type": it["type"], "vault": Path(it["vault"]),
                        "cache": HELD_CACHE / it["id"], "answer": set(it["answer_sessions"]),
                        "sid": {r: m["sid"] for r, m in it["pages"].items()}})
        elif part in ("dev", "abl") and sp[it["id"]] == "dev":
            abl = part == "abl"
            out.append({"id": it["id"], "q": it["q"], "type": it["type"],
                        "vault": lme.STATE / "ablated" / it["id"] if abl else Path(it["vault"]),
                        "cache": ROOT / "abl" / it["id"] if abl else DEV_CACHE / it["id"],
                        "answer": None if abl else set(it["answer_sessions"]),
                        "sid": {r: m["sid"] for r, m in it["pages"].items()}})
    return out


def cache_name(vault: Path) -> str:
    import recall_index as ri

    return ri.cache_path(vault).name


def embed(vault: Path, cache: Path) -> None:
    import recall_index as ri
    import semantic

    os.environ["KROUTER_CACHE_DIR"] = str(cache)
    db = ri.cache_path(vault)
    con = ri.connect(db)
    ri.refresh(vault, con)
    os.environ["KROUTER_SEMANTIC"] = "1"
    semantic._STATE.pop("ok", None)
    semantic.sync(vault, con, db, None)
    con.close()


def prep(part: str) -> None:
    if part == "abl":  # the ablated vault is a copy with the same mtimes: dev's vectors serve it, minus the deleted
        import lme

        if not (lme.STATE / "ablated").is_dir():
            lme.make_ablated(lme.load_questions())
        for it in rows("abl"):
            src = DEV_CACHE / it["id"]
            if it["cache"].exists() or not src.exists():
                continue
            it["cache"].parent.mkdir(parents=True, exist_ok=True)
            subprocess.run(["cp", "-c", "-R", str(src), str(it["cache"])], check=True)
            # the cache file is named by the vault's path: give dev's the ablated vault's name or it is never read
            want = cache_name(it["vault"])
            for old in it["cache"].glob("recall-*.sqlite"):
                if old.name != want and not (it["cache"] / want).exists():
                    old.rename(it["cache"] / want)
                    sem = old.with_name(old.name.replace("recall-", "semantic-", 1))
                    if sem.exists():
                        sem.rename(it["cache"] / want.replace("recall-", "semantic-", 1))
            embed(it["vault"], it["cache"])
        return
    if part == "locomo" and not (LOCOMO_STATE / "questions.jsonl").exists():
        env = {**os.environ, "KROUTER_LOCOMO_STATE": str(LOCOMO_STATE)}
        subprocess.run([sys.executable, str(REPO / "bench/locomo/locomo.py"), "convert", "--data", str(LOCOMO_DATA)],
                       env=env, check=True)
    seen = set()
    for it in rows(part):
        if it["cache"] in seen:
            continue
        seen.add(it["cache"])
        embed(it["vault"], it["cache"])
        print(f"embedded {it['cache'].name}", flush=True)


def out_file(part: str, anchor: int, rescue: str) -> Path:
    return ROOT / "out" / f"{part}.a{anchor}.{rescue}.jsonl"


def capture(part: str, anchor: int, rescue: str) -> None:
    import recall_index as ri

    ri.LEX_ANCHOR = anchor
    ri.RESCUE_RR = None if rescue == "off" else float("-inf")
    f = out_file(part, anchor, rescue)
    f.parent.mkdir(parents=True, exist_ok=True)
    done = {json.loads(x)["id"] for x in f.read_text(encoding="utf-8").splitlines()} if f.exists() else set()
    for it in rows(part):
        if it["id"] in done or not it["cache"].exists():
            continue
        os.environ["KROUTER_CACHE_DIR"] = str(it["cache"])
        res = ri.recall(it["vault"], it["q"])
        top3 = [*res.get("hits", []), *res.get("more", [])][:3]
        rr = [h["rr"] for h in top3 if "rr" in h]
        row = {"id": it["id"], "conf": res.get("confidence", "none"), "rescued": bool(res.get("rerank_rescued")),
               "rr_best": max(rr) if rr else None,
               "handed": [h["rel"] for h in [*res.get("hits", []), *res.get("more", [])]],
               "assoc": [h["rel"] for h in res.get("assoc", [])]}
        with f.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")


def load(part: str, anchor: int, rescue: str) -> dict[str, dict]:
    f = out_file(part, anchor, rescue)
    return {r["id"]: r for r in (json.loads(x) for x in f.read_text(encoding="utf-8").splitlines() if x.strip())}


def outcome(it: dict, rec: dict) -> dict:
    refused = rec["conf"] == "none"
    sids = {it["sid"].get(r) for r in rec["handed"]} - {None}
    sids_a = sids | ({it["sid"].get(r) for r in rec["assoc"]} - {None})
    if it["answer"] is None:
        return {"answerable": False, "refused": refused}
    ok = (lambda s: bool(it["answer"] & s)) if it.get("any") else (lambda s: it["answer"] <= s)
    return {"answerable": True, "refused": refused, "complete": not refused and ok(sids),
            "complete_assoc": not refused and ok(sids_a)}


def simulate(part: str, anchor: int, t: float | None) -> dict[str, dict]:
    """Outcome per question for anchor K and rescue threshold t (None: off)."""
    base = load(part, anchor, "off")
    force = load(part, anchor, "force") if t is not None else {}
    out = {}
    for it in rows(part):
        rec = base.get(it["id"])
        if rec is None:
            continue
        f = force.get(it["id"])
        if t is not None and f and f["rescued"] and f["rr_best"] is not None and f["rr_best"] >= t:
            rec = f
        out[it["id"]] = outcome(it, rec)
    return out


def tally(o: dict[str, dict]) -> dict:
    ans = [x for x in o.values() if x["answerable"]]
    un = [x for x in o.values() if not x["answerable"]]
    return {"n": len(ans), "complete": sum(x["complete"] for x in ans),
            "complete_assoc": sum(x["complete_assoc"] for x in ans), "refused": sum(x["refused"] for x in ans),
            "n_un": len(un), "un_refused": sum(x["refused"] for x in un)}


def report(_part: str) -> None:
    grid = []
    for k in ANCHORS:
        for t in (None, *THRESHOLDS):
            d, a, b = (tally(simulate(p, k, t)) for p in ("dev", "abl", "abs"))
            grid.append({"anchor": k, "rescue": t, "dev": d, "abl": a, "abs": b})
    base = grid[0]
    print(f"dev answerable {base['dev']['n']}, abl {base['abl']['n_un']}, abs {base['abs']['n_un']}")
    print("anchor rescue | dev complete (with assoc) refused | abl refused | abs refused")
    for g in grid:
        d, a, b = g["dev"], g["abl"], g["abs"]
        print(f"  {g['anchor']}  {str(g['rescue']):>5} | {d['complete']:3d} ({d['complete_assoc']:3d}) {d['refused']:3d} | "
              f"{a['un_refused']:3d} | {b['un_refused']:2d}")
    ok = [g for g in grid if base["abl"]["un_refused"] - g["abl"]["un_refused"] <= ABL_BUDGET
          and base["abs"]["un_refused"] - g["abs"]["un_refused"] <= ABS_BUDGET]
    best = max(ok, key=lambda g: (g["dev"]["complete"], -g["anchor"], g["rescue"] if g["rescue"] is not None else 9))
    print(f"chosen (most dev complete within budgets {ABL_BUDGET}/{ABS_BUDGET}; ties: smaller K, higher T): "
          f"anchor {best['anchor']}, rescue {best['rescue']}")


def paired(a: list[int], b: list[int]) -> tuple[float, float]:
    rnd = random.Random(SEED)
    d = [x - y for x, y in zip(a, b)]
    n = len(d)
    means = sorted(sum(d[rnd.randrange(n)] for _ in range(n)) for _ in range(RESAMPLES))
    return means[int(0.025 * RESAMPLES)], means[int(0.975 * RESAMPLES) - 1]


def heldout(anchor: int, t: float | None, part: str = "locomo") -> None:
    for name, (k, tt) in {"shipped": (0, None), "chosen": (anchor, t), "anchor only": (anchor, None),
                          "rescue only": (0, t)}.items():
        if name != "shipped" and (k, tt) == (0, None):
            continue
        try:
            o = simulate(part, k, tt)
        except FileNotFoundError:
            continue
        x = tally(o)
        print(f"{name:12s} K={k} T={tt}: evidence handed {x['complete']}/{x['n']} (with assoc {x['complete_assoc']}), "
              f"answerable refused {x['refused']}, adversarial refused {x['un_refused']}/{x['n_un']}")
    s, c = simulate(part, 0, None), simulate(part, anchor, t)
    ids = sorted(s.keys() & c.keys())
    ans = [i for i in ids if s[i]["answerable"]]
    un = [i for i in ids if not s[i]["answerable"]]
    for label, pool, field in (("evidence handed", ans, "complete"), ("answerable refused", ans, "refused"),
                               ("adversarial refused", un, "refused")):
        if not pool:
            continue
        a, b = [int(c[i][field]) for i in pool], [int(s[i][field]) for i in pool]
        lo, hi = paired(a, b)
        print(f"  chosen - shipped, {label}: {sum(a) - sum(b):+d} of {len(pool)}, paired 95% CI [{lo:+d}, {hi:+d}]")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["prep", "capture", "report", "heldout"])
    ap.add_argument("--part", choices=["dev", "abl", "abs", "locomo", "held"], default="dev")
    ap.add_argument("--anchor", type=int, default=0)
    ap.add_argument("--rescue", default="off", help="capture: off|force; heldout: off or a threshold")
    args = ap.parse_args()
    os.environ["KROUTER_NO_QUERY_LOG"] = "1"
    if args.cmd == "prep":
        prep(args.part)
    elif args.cmd == "capture":
        capture(args.part, args.anchor, args.rescue)
    elif args.cmd == "report":
        report(args.part)
    else:
        heldout(args.anchor, None if args.rescue == "off" else float(args.rescue), args.part if args.part != "dev" else "locomo")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
