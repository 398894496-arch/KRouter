#!/usr/bin/env python3
"""Set 59 (bench/memory_honesty/HELDOUT.md): LongMemEval S, held-out half, answer accuracy with the same reader and
judge, KRouter against Hindsight on the benchmark Hindsight reports.

    HP=~/.local/share/hindsight-bench/venv/bin/python   KP=~/.local/share/krouter/venv/bin/python
    $HP lme_hs.py retain  --out DIR --url URL     # each question's haystack into its own Hindsight bank
    $HP lme_hs.py recall  --out DIR --url URL     # Hindsight's recall for each question -> DIR/hs_context.jsonl
    $KP lme_hs.py krouter --out DIR                # KRouter's pages (route_answers, pages=8) -> DIR/kr_cited.jsonl
    DEEPSEEK_API_KEY=... python3 lme_hs.py answer --out DIR --arm hs|kr     # reader -> DIR/answers_<arm>.jsonl
    DEEPSEEK_API_KEY=... python3 lme_hs.py judge  --out DIR --arm hs|kr     # judge  -> DIR/verdicts_<arm>.jsonl
    python3 lme_hs.py score --out DIR

Reader and judge: `deepseek-flash`, temperature 0, LongMemEval's own templates as `qa.py` copies them (the reader's
step-by-step prompt with the `nl` history format; the judge's per-type prompts). Hindsight's memories go in the reader's
"History Chats" slot, one block a memory with its date. Hindsight: each session retained with its own date as the
timestamp and its id as `document_id`, `recall` with its defaults and the question's date as `query_timestamp`.
KRouter: `run_real.route_answers(..., pages=8)` (set 22's protocol) with the engine's defaults, on the vault caches set
57 A embedded.
"""

from __future__ import annotations

import argparse
import json
import os
import random
import sys
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "bench/longmemeval"))
sys.path.insert(0, str(REPO / "skill/krouter/scripts"))
DATA = Path(os.path.expanduser("~/.cache/krouter-eval/lme-data/longmemeval_s_cleaned.json"))
URL = "https://api.deepseek.com/chat/completions"
MODEL = "deepseek-flash"
SEED = 20261130


def iso(d: str) -> str:
    """`2023/05/20 (Sat) 02:21` -> `2023-05-20T02:21:00Z`."""
    day, _, hm = d.partition(" (")
    hm = hm.split(") ")[-1] if ") " in hm else "00:00"
    return f"{day.replace('/', '-')}T{hm}:00Z"


SAMPLE = 100  # 2026-11-30 修订（第 59 套日志）：成本过高，改为按题型分层抽 100 题；种子即登记的 SEED


def stratified(items: list[dict], n: int = SAMPLE, seed: int = SEED) -> list[dict]:
    """`n` of the held-out questions, each type in proportion (largest remainders), drawn with `seed` per type."""
    by: dict[str, list[dict]] = {}
    for it in items:
        by.setdefault(it["question_type"], []).append(it)
    quota = {t: n * len(xs) / len(items) for t, xs in by.items()}
    k = {t: int(q) for t, q in quota.items()}
    for t in sorted(quota, key=lambda t: (-(quota[t] - k[t]), t))[: n - sum(k.values())]:
        k[t] += 1
    rnd = random.Random(seed)
    keep = set()
    for t in sorted(by):
        keep |= {it["question_id"] for it in rnd.sample(by[t], k[t])}
    return [it for it in items if it["question_id"] in keep]


def heldout() -> list[dict]:
    import lme

    rows = lme.load_questions()
    sp = lme.split_of(rows)
    ids = [r["id"] for r in rows if sp[r["id"]] == "heldout"]
    data = {x["question_id"]: x for x in json.loads(DATA.read_text(encoding="utf-8"))}
    return stratified([data[i] for i in ids])


def jsonl(p: Path) -> list[dict]:
    return [json.loads(x) for x in p.read_text(encoding="utf-8").split("\n") if x.strip()] if p.exists() else []


def append(p: Path, row: dict, lock: threading.Lock) -> None:
    with lock, p.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(row, ensure_ascii=False) + "\n")


# ---------- Hindsight ----------
def retain(out: Path, url: str, workers: int) -> int:
    from hindsight import HindsightClient

    items = heldout()
    done_file = out / "hs_retained.jsonl"
    done = {(r["qid"], r["sid"]) for r in jsonl(done_file)}
    # 题型轮流存（每类按题号顺序）：钱在哪里用完，已存完的题都仍按比例分层（第 59 套日志 2026-11-30）
    by: dict[str, list[dict]] = {}
    for it in items:
        by.setdefault(it["question_type"], []).append(it)
    rr, k = [], 0
    while any(k < len(v) for v in by.values()):
        rr += [by[t][k] for t in sorted(by) if k < len(by[t])]
        k += 1
    todo = [(it, i) for it in rr for i in range(len(it["haystack_session_ids"]))
            if (it["question_id"], it["haystack_session_ids"][i]) not in done]
    local, lock, t0 = threading.local(), threading.Lock(), time.time()
    print(f"{len(todo)} sessions to retain ({len(done)} done)", flush=True)

    def one(job) -> int:
        it, i = job
        if not hasattr(local, "c"):
            local.c = HindsightClient(base_url=url)
        sid = it["haystack_session_ids"][i]
        text = "\n\n".join(f"{t['role']}: {t['content'].strip()}" for t in it["haystack_sessions"][i])
        for attempt in range(5):
            try:
                r = local.c.retain(bank_id=f"lme-{it['question_id']}", content=text, document_id=sid,
                                   context="a chat session between the user and an AI assistant",
                                   timestamp=iso(it["haystack_dates"][i]))
                u = getattr(r, "usage", None)
                append(done_file, {"qid": it["question_id"], "sid": sid,
                                   "in": getattr(u, "input_tokens", 0) or 0, "out": getattr(u, "output_tokens", 0) or 0},
                       lock)
                return 1
            except Exception as e:  # noqa: BLE001
                if attempt == 4:
                    print(f"failed {it['question_id']}/{sid}: {type(e).__name__}: {str(e)[:200]}", flush=True)
                    return 0
                time.sleep(10 * (attempt + 1))
        return 0

    n = 0
    with ThreadPoolExecutor(workers) as ex:
        for k in ex.map(one, todo):
            n += k
            if n and n % 200 == 0:
                print(f"... {n + len(done)}/{len(todo) + len(done)} sessions, {time.time() - t0:.0f}s", flush=True)
    rows = jsonl(done_file)
    print(f"retained {len(rows)} sessions in all; extraction tokens {sum(r['in'] for r in rows)} in, "
          f"{sum(r['out'] for r in rows)} out; {time.time() - t0:.0f}s this run", flush=True)
    return 0 if n == len(todo) else 1


def recall(out: Path, url: str) -> int:
    from hindsight import HindsightClient

    c = HindsightClient(base_url=url)
    f = out / "hs_context.jsonl"
    done = {r["qid"] for r in jsonl(f)}
    lock = threading.Lock()
    for it in heldout():
        if it["question_id"] in done:
            continue
        r = c.recall(bank_id=f"lme-{it['question_id']}", query=it["question"],
                     query_timestamp=iso(it["question_date"]))
        mem = [{"text": x.text, "date": x.occurred_start or x.mentioned_at or "", "sid": x.document_id or ""}
               for x in r.results]
        append(f, {"qid": it["question_id"], "memories": mem}, lock)
    print(f"recall: {len(jsonl(f))} questions", flush=True)
    return 0


# ---------- KRouter ----------
def krouter(out: Path) -> int:
    import lme

    run_real, _bench = lme.bench_module()
    rows = {r["id"]: r for r in lme.load_questions()}
    f = out / "kr_cited.jsonl"
    done = {r["qid"] for r in jsonl(f)}
    lock = threading.Lock()
    for it in heldout():
        q = it["question_id"]
        if q in done:
            continue
        cache = Path(os.path.expanduser(f"~/.cache/krouter-eval/set57a/cache/{q}"))
        ans = run_real.route_answers(REPO, [{"id": q, "q": rows[q]["q"]}], Path(rows[q]["vault"]), cache, pages=8)[0]
        append(f, {"qid": q, "cited": ans["cited"], "refused": ans["refused"]}, lock)
    print(f"krouter: {len(jsonl(f))} questions", flush=True)
    return 0


# ---------- reader and judge ----------
def call(prompt: str, max_tokens: int) -> tuple[str, dict]:
    key = os.environ["DEEPSEEK_API_KEY"]
    body = {"model": MODEL, "messages": [{"role": "user", "content": prompt}], "temperature": 0, "max_tokens": max_tokens}
    req = urllib.request.Request(URL, data=json.dumps(body).encode(), headers={
        "Authorization": f"Bearer {key}", "Content-Type": "application/json", "User-Agent": "bench-client"})
    for attempt in range(6):
        try:
            with urllib.request.urlopen(req, timeout=300) as r:
                d = json.load(r)
            if "pro" in d.get("model", "").lower():
                raise SystemExit(f"unexpected model {d.get('model')}")
            return d["choices"][0]["message"].get("content") or "", d.get("usage") or {}
        except urllib.error.HTTPError as e:
            if e.code == 402:
                raise SystemExit("DeepSeek: insufficient balance (402)")
            if attempt == 5:
                raise
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            if attempt == 5:
                raise
        time.sleep(5 * (attempt + 1))
    raise RuntimeError("unreachable")


def hs_history(mem: list[dict]) -> str:
    import qa

    out = ""
    for i, m in enumerate(mem, 1):
        out += f"\n### Memory {i}:\nDate: {m['date'] or 'unknown'}\nContent:\n{m['text']}\n"
    return out or qa.NO_HISTORY


def answer(out: Path, arm: str, workers: int) -> int:
    import qa

    data = {it["question_id"]: it for it in heldout()}
    src = {r["qid"]: r for r in jsonl(out / ("hs_context.jsonl" if arm == "hs" else "kr_cited.jsonl"))}
    f = out / f"answers_{arm}.jsonl"
    done = {r["qid"] for r in jsonl(f) if r["response"].strip()}  # 空回复（推理耗尽额度）重答
    lock = threading.Lock()

    def one(q: str) -> None:
        it = data[q]
        if arm == "hs":
            prompt = qa.READER.format(hs_history(src[q]["memories"]), it["question_date"], it["question"])
        else:
            prompt = qa.reader_prompt(it, [] if src[q]["refused"] else src[q]["cited"])
        text, use = call(prompt, 8000)  # 同上：推理会占掉输出额度
        append(f, {"qid": q, "response": text, "prompt_chars": len(prompt), "usage": use}, lock)

    with ThreadPoolExecutor(workers) as ex:
        list(ex.map(one, [q for q in data if q in src and q not in done]))
    print(f"answers {arm}: {len(jsonl(f))}", flush=True)
    return 0


def judge(out: Path, arm: str, workers: int) -> int:
    import qa

    data = {it["question_id"]: it for it in heldout()}
    ans = {r["qid"]: r for r in jsonl(out / f"answers_{arm}.jsonl")}
    f = out / f"verdicts_{arm}.jsonl"
    done = {r["qid"] for r in jsonl(f)}
    lock = threading.Lock()

    def one(q: str) -> None:
        text, _ = call(qa.judge_prompt(data[q], ans[q]["response"]), 1000)  # deepseek-flash 先推理再作答：10 个 token 全被推理用掉，回复是空的
        append(f, {"qid": q, "verdict": text}, lock)

    with ThreadPoolExecutor(workers) as ex:
        list(ex.map(one, [q for q in ans if q not in done]))
    print(f"verdicts {arm}: {len(jsonl(f))}", flush=True)
    return 0


def score(out: Path) -> int:
    import qa

    data = {it["question_id"]: it for it in heldout()}
    v = {arm: {r["qid"]: qa.correct(r["verdict"]) for r in jsonl(out / f"verdicts_{arm}.jsonl")} for arm in ("kr", "hs")}
    a = {arm: {r["qid"]: r for r in jsonl(out / f"answers_{arm}.jsonl")} for arm in ("kr", "hs")}
    common = [q for q in data if q in v["kr"] and q in v["hs"]]
    print(f"{len(common)} questions judged in both arms (of {len(data)})")
    for arm, name in (("kr", "KRouter"), ("hs", "Hindsight")):
        flags = [v[arm][q] for q in common]
        toks = [a[arm][q]["usage"].get("prompt_tokens", 0) for q in common]
        print(f"  {name:9s} {sum(flags)}/{len(flags)} = {100 * sum(flags) / max(1, len(flags)):.1f}% "
              f"{qa.interval(flags, SEED)}; reader input {sum(toks) / max(1, len(toks)):.0f} tokens a question")
    by = {}
    for q in common:
        by.setdefault(data[q]["question_type"], []).append(q)
    for t, qs in sorted(by.items()):
        print(f"  {t:26s} KRouter {sum(v['kr'][q] for q in qs)}/{len(qs)}  Hindsight {sum(v['hs'][q] for q in qs)}/{len(qs)}")
    d = [int(v["kr"][q]) - int(v["hs"][q]) for q in common]
    rng = random.Random(SEED)
    means = sorted(sum(d[rng.randrange(len(d))] for _ in d) / len(d) for _ in range(10000))
    print(f"  KRouter - Hindsight: {100 * sum(d) / len(d):+.1f} points, paired 95% CI "
          f"[{100 * means[250]:+.1f}, {100 * means[9749]:+.1f}]")
    ret = jsonl(out / "hs_retained.jsonl")
    print(f"  Hindsight's extraction while retaining: {sum(r['in'] for r in ret)} tokens in, {sum(r['out'] for r in ret)} out "
          f"({len(ret)} sessions); KRouter's indexing calls no model")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["retain", "recall", "krouter", "answer", "judge", "score"])
    ap.add_argument("--out", required=True)
    ap.add_argument("--url", default="")
    ap.add_argument("--arm", choices=["hs", "kr"])
    ap.add_argument("--workers", type=int, default=8)
    a = ap.parse_args()
    out = Path(a.out).expanduser()
    out.mkdir(parents=True, exist_ok=True)
    if a.cmd == "retain":
        return retain(out, a.url, a.workers)
    if a.cmd == "recall":
        return recall(out, a.url)
    if a.cmd == "krouter":
        return krouter(out)
    if a.cmd == "answer":
        return answer(out, a.arm, a.workers)
    if a.cmd == "judge":
        return judge(out, a.arm, a.workers)
    return score(out)


if __name__ == "__main__":
    sys.exit(main())
