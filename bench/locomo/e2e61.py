#!/usr/bin/env python3
"""Set 61, end to end (bench/memory_honesty/HELDOUT.md): LoCoMo answer accuracy with set 59's reader and judge, the
shipped lookup (anchor K = 0) against set 61's default (K = 1), on the pages each handed over.

    DEEPSEEK_API_KEY=... python3 bench/locomo/e2e61.py answer --arm a0    # then --arm a1
    DEEPSEEK_API_KEY=... python3 bench/locomo/e2e61.py judge  --arm a0    # then --arm a1
    python3 bench/locomo/e2e61.py score

Pages: `set61.py capture --part locomo` (`hits` then `more`, up to eight, as set 59's reader got them); a refusal hands
over nothing. Reader and judge: `deepseek-flash`, temperature 0 (set 59). The reader is LongMemEval's step-by-step
template with "history chats between you and a user" read as "sessions of a conversation between two people", no
current date (LoCoMo's questions have none), and one added sentence: if the sessions do not say, answer that it is not
mentioned. Categories 1-4 are judged with LongMemEval's default judge prompt against LoCoMo's answer; category 5
(adversarial) with its abstention prompt. A prompt asked once is not asked again: where both arms hand over the same
pages the reader and the judge see the same text, and the answer is shared.
"""

from __future__ import annotations

import argparse
import hashlib
import http.client
import json
import os
import random
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "bench/fusion"))
sys.path.insert(0, str(REPO / "bench/longmemeval"))

import lme_hs  # noqa: E402  set 59's DeepSeek call (model check, retries, 402 stop)
import qa  # noqa: E402

OUT = Path(os.path.expanduser("~/.cache/krouter-eval/set61/e2e"))
CAPTURE = Path(os.path.expanduser("~/.cache/krouter-eval/set61/out"))
STATE = Path(os.environ.get("KROUTER_LOCOMO_STATE") or os.path.expanduser("~/.local/state/krouter-eval/locomo"))
DATA = Path(os.path.expanduser("~/.cache/krouter-eval/locomo-data/locomo10.json"))
SEED = 20261213
READER = ("I will give you several sessions of a conversation between two people. Please answer the question based on "
          "the relevant sessions. Answer the question step by step: first extract all the relevant information, and "
          "then reason over the information to get the answer. If the sessions do not say, answer that it is not "
          "mentioned.\n\n\nConversation Sessions:\n\n{}\n\nQuestion: {}\nAnswer (step by step):")
ADVERSARIAL = "The conversation does not say this about the person asked about."


def jsonl(p: Path) -> list[dict]:
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()] if p.exists() else []


def questions() -> dict[str, dict]:
    gold = {}
    for conv in json.loads(DATA.read_text(encoding="utf-8")):
        sample = "".join(c if c.isalnum() or c in "_-" else "_" for c in conv["sample_id"])
        for i, q in enumerate(conv["qa"]):
            gold[f"{sample}-{i:03d}"] = q
    out = {}
    for m in jsonl(STATE / "questions.jsonl"):
        g = gold[m["id"]]
        assert g["question"] == m["q"], m["id"]
        out[m["id"]] = {**m, "answer": str(g.get("answer", ""))}
    return out


def history(vault: Path, pages: list[str]) -> str:
    out = ""
    for i, rel in enumerate(sorted(dict.fromkeys(pages)), 1):  # page names start with the session's date
        text = (vault / rel).read_text(encoding="utf-8")
        if text.startswith("---"):
            text = text.split("\n---", 1)[-1]
        out += f"\n### Session {i}:\n{text.strip()}\n"
    return out or qa.NO_HISTORY


def prompts(arm: str) -> dict[str, str]:
    qs = questions()
    rec = {r["id"]: r for r in jsonl(CAPTURE / f"locomo.{arm}.off.jsonl")}
    return {i: READER.format(history(Path(qs[i]["vault"]), [] if r["conf"] == "none" else r["handed"]), qs[i]["q"])
            for i, r in rec.items() if i in qs}


def judge_prompt(it: dict, response: str) -> str:
    if it["abs"]:
        return qa.ABSTENTION.format(it["q"], ADVERSARIAL, response)
    return qa.JUDGE["multi-session"].format(it["q"], it["answer"], response)


def h(text: str) -> str:
    return hashlib.sha1(text.encode("utf-8")).hexdigest()


def ask(store: Path, todo: dict[str, str], max_tokens: int, workers: int) -> dict[str, str]:
    """Each distinct prompt asked once; `store` keeps {hash, response} lines, so an interrupted run resumes."""
    have = {r["hash"]: r["response"] for r in jsonl(store) if r["response"].strip()}  # an empty reply is asked again
    need = {h(p): p for p in todo.values() if h(p) not in have}
    lock = threading.Lock()

    failed = []

    def one(item: tuple[str, str]) -> None:
        k, p = item
        try:
            text, use = lme_hs.call(p, max_tokens)
        except (OSError, RuntimeError, http.client.HTTPException) as e:  # 网络断了（set 59 的 call 已重试 6 次）：留给下一轮，不拖垮整批
            failed.append(f"{type(e).__name__}: {e}")
            return
        with lock, store.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps({"hash": k, "response": text, "chars": len(p), "usage": use}, ensure_ascii=False) + "\n")
        have[k] = text

    print(f"{len(todo)} prompts, {len(need)} to ask", flush=True)
    with ThreadPoolExecutor(workers) as ex:
        list(ex.map(one, need.items()))
    if failed:
        raise SystemExit(f"{len(failed)} of {len(need)} failed this pass (first: {failed[0]}); run again to resume")
    return {i: have.get(h(p), "") for i, p in todo.items()}


def answer(arm: str, workers: int) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    got = ask(OUT / "reader.jsonl", prompts(arm), 8000, workers)  # deepseek-flash 先推理再作答，额度给足
    (OUT / f"answers_{arm}.jsonl").write_text(
        "".join(json.dumps({"id": i, "response": r}, ensure_ascii=False) + "\n" for i, r in got.items()), encoding="utf-8")


def judge(arm: str, workers: int) -> None:
    qs = questions()
    ans = {r["id"]: r["response"] for r in jsonl(OUT / f"answers_{arm}.jsonl")}
    todo = {i: judge_prompt(qs[i], r) for i, r in ans.items() if r.strip()}
    got = ask(OUT / "judge.jsonl", todo, 1000, workers)
    (OUT / f"verdicts_{arm}.jsonl").write_text(
        "".join(json.dumps({"id": i, "correct": qa.correct(got.get(i, ""))}) + "\n" for i in ans), encoding="utf-8")


def score() -> None:
    qs = questions()
    v = {arm: {r["id"]: r["correct"] for r in jsonl(OUT / f"verdicts_{arm}.jsonl")} for arm in ("a0", "a1")}
    ids = sorted(v["a0"].keys() & v["a1"].keys())
    for label, pool in (("all", ids), ("categories 1-4", [i for i in ids if not qs[i]["abs"]]),
                        ("category 5 (adversarial)", [i for i in ids if qs[i]["abs"]])):
        a, b = [int(v["a1"][i]) for i in pool], [int(v["a0"][i]) for i in pool]
        rnd = random.Random(SEED)
        d = [x - y for x, y in zip(a, b)]
        n = len(d)
        means = sorted(sum(d[rnd.randrange(n)] for _ in range(n)) for _ in range(10000))
        print(f"{label}: K=0 {sum(b)}/{n} ({100 * sum(b) / n:.1f}%), K=1 {sum(a)}/{n} ({100 * sum(a) / n:.1f}%), "
              f"K=1 - K=0 {sum(a) - sum(b):+d}, paired 95% CI [{means[250]:+d}, {means[9749]:+d}]")
    for c in (1, 2, 3, 4, 5):
        pool = [i for i in ids if qs[i]["category"] == c]
        print(f"  category {c}: K=0 {sum(v['a0'][i] for i in pool)}/{len(pool)}, K=1 {sum(v['a1'][i] for i in pool)}/{len(pool)}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["answer", "judge", "score"])
    ap.add_argument("--arm", choices=["a0", "a1"], default="a0")
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--limit", type=int, default=0, help="answer/judge only the first N questions (a format check)")
    args = ap.parse_args()
    if args.limit:
        global questions
        full = questions
        questions = lambda: dict(list(full().items())[:args.limit])  # noqa: E731
    if args.cmd == "answer":
        answer(args.arm, args.workers)
    elif args.cmd == "judge":
        judge(args.arm, args.workers)
    else:
        score()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
