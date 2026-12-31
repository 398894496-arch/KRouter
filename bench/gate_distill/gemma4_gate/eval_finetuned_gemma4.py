#!/usr/bin/env python3
"""Exact-template local Metal GPU evaluator for fine-tuned `krouter-gate-gemma4-e2b` GGUF models.

Uses the EXACT same prompt template as `build_full_dataset.py` (single-call 5-page Listwise + Binary).
Supports: `dev3`, `blind60`, `paraphrase`, and `heldout3` (requires explicit `--allow-heldout` flag!).
"""

from __future__ import annotations

import argparse
import gzip
import importlib.util
import json
import os
import re
import statistics
import sys
import time
import urllib.request
from collections import defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
SCRIPTS = REPO / "skill/krouter/scripts"
BENCH_MH = REPO / "bench/memory_honesty"
DISTILL = REPO / "bench/gate_distill"

LISTWISE_PROMPT = """You are a strict memory retrieval judge. Given a User Question and numbered candidate memory notes, pick the SINGLE [active] note that answers or resolves the User Question, or output 0 if none does.

Rules:
1. Ignore notes marked [superseded].
2. A note COUNTS AS AN ANSWER (output its number 1..{n}, NOT 0) if it:
   - Directly states the answer (including a "No / Forbidden / Not allowed" answer to a Yes/No question), OR
   - Explicitly retires/replaces the older tool or rule asked about, OR
   - States a range/threshold rule that determines the answer for the asked number/case.
3. Output 0 if NO [active] note covers the exact entity, scope, environment, or specific detail asked.
4. Reply with ONLY ONE integer (0..{n}).

User Question: {q}

Candidates:
{cands}

Answer:"""

BINARY_PROMPT = """You are a strict memory verification judge. Decide whether the single Memory Note is [active] and answers or resolves the exact User Question.

Rules:
1. Output 0 if marked [superseded] or if it only covers a nearby topic/wrong entity/missing detail.
2. Output 1 if it directly answers (including "No / Forbidden"), explicitly replaces the asked old rule, or gives a range rule covering the asked case.
3. Reply with ONLY ONE digit (1 or 0).

User Question: {q}

Memory Note:
{note}

Answer:"""


def call_llama(base_url: str, prompt: str, max_tokens: int = 4) -> tuple[str, float]:
    payload = {
        "model": "local",
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.0,
        "max_tokens": max_tokens,
        "chat_template_kwargs": {"enable_thinking": False},
    }
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        f"{base_url}/v1/chat/completions",
        data=data,
        headers={"Content-Type": "application/json"},
    )
    t0 = time.perf_counter()
    with urllib.request.urlopen(req, timeout=120) as resp:
        body = json.loads(resp.read().decode("utf-8"))
    dt_ms = (time.perf_counter() - t0) * 1000.0
    content = (((body.get("choices") or [{}])[0].get("message") or {}).get("content") or "").strip()
    return content, dt_ms


def parse_choice(text: str, max_n: int) -> int:
    clean = re.sub(r"<thought>.*?</thought>", "", text, flags=re.S).strip()
    m = re.search(r"\b(\d+)\b", clean)
    if not m:
        return 0
    val = int(m.group(1))
    return val if 0 <= val <= max_n else 0


def _format_vault_passage(vault: Path, rel: str, max_chars: int = 440) -> tuple[str, bool]:
    sys.path.insert(0, str(SCRIPTS))
    import recall_index as ri

    raw = (vault / rel).read_text(encoding="utf-8", errors="replace")
    fm, body = ri.split_frontmatter(raw)
    status = str(fm.get("status") or "active").strip().lower()
    is_dead = status in ("superseded", "dead", "archived", "deprecated")
    date = str(fm.get("date") or fm.get("updated") or "").strip()
    title = str(fm.get("title") or Path(rel).stem).strip()
    head = f"[{status}] [Date: {date}] {title}: " if date else f"[{status}] {title}: "
    return head + " ".join(body.split())[:max_chars], is_dead


def _format_raw_md(rel: str, raw: str, max_chars: int = 360) -> tuple[str, bool]:
    sys.path.insert(0, str(SCRIPTS))
    import recall_index as ri

    fm, body = ri.split_frontmatter(raw)
    status = str(fm.get("status") or "active").strip().lower()
    is_dead = status in ("superseded", "dead", "archived", "deprecated")
    title = str(fm.get("title") or Path(rel).stem).strip()
    return f"[{status}] {title}: " + " ".join(body.split())[:max_chars], is_dead


def eval_vault_suite(base_url: str, suite: str, filter_dead: bool = True) -> dict:
    os.environ["KROUTER_SEMANTIC"] = "1"
    os.environ["KROUTER_RERANK"] = "0"
    sys.path.insert(0, str(SCRIPTS))
    import recall_index as ri

    if suite == "dev3":
        vault = BENCH_MH / "vault2"
        qs = [json.loads(l) for l in (BENCH_MH / "questions_dev3.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    elif suite == "heldout3":
        vault = BENCH_MH / "vault3"
        with gzip.open(BENCH_MH / "heldout3.jsonl.gz", "rt", encoding="utf-8") as fh:
            qs = [json.loads(l) for l in fh if l.strip()]
    else:
        raise ValueError(suite)

    call_llama(base_url, BINARY_PROMPT.format(q="hi", note="[active] Test: hello"))

    by_lang = defaultdict(lambda: {"ans_hit": 0, "ans_tot": 0, "ref_ok": 0, "ref_tot": 0, "wrong": 0, "cited": 0, "stale": 0})
    lat_ms: list[float] = []
    mistakes: list[dict] = []
    first = True

    for row in qs:
        q = str(row["q"])
        lang = str(row.get("lang") or "all")
        gold = row.get("gold") or row.get("expect") or []
        if isinstance(gold, str):
            gold = [gold]
        gold_set = set(gold)
        stale_rel = str(row.get("stale") or "")
        is_ans = bool(gold_set)
        st = by_lang[lang]

        res = ri.recall(vault, q, limit=5, refresh_first=first, gate=False, assoc=True)
        first = False
        hits = res.get("hits", [])[:5]
        raw_cands = [h.get("rel") or h.get("path") for h in hits if h.get("rel") or h.get("path")]

        pairs = []
        for rel in raw_cands:
            txt, is_dead = _format_vault_passage(vault, rel)
            if filter_dead and is_dead:
                continue
            pairs.append((rel, txt, is_dead))
        if not pairs:
            if not is_ans:
                st["ref_ok"] += 1
                st["ref_tot"] += 1
            else:
                st["ans_tot"] += 1
            continue

        cand_block = "\n".join(f"[{i}] {txt}" for i, (_, txt, _) in enumerate(pairs, 1))
        prompt = LISTWISE_PROMPT.format(n=len(pairs), q=q, cands=cand_block)
        raw_out, dt = call_llama(base_url, prompt)
        lat_ms.append(dt)
        choice = parse_choice(raw_out, len(pairs))

        if is_ans:
            st["ans_tot"] += 1
            if choice > 0:
                st["cited"] += 1
                rel, _, is_dead = pairs[choice - 1]
                if rel in gold_set:
                    st["ans_hit"] += 1
                else:
                    st["wrong"] += 1
                    if rel == stale_rel or is_dead:
                        st["stale"] += 1
                    if suite != "heldout3":
                        mistakes.append({"q": q[:50], "lang": lang, "type": "wrong_page", "got": rel})
            else:
                if suite != "heldout3":
                    mistakes.append({"q": q[:50], "lang": lang, "type": "false_refuse"})
        else:
            st["ref_tot"] += 1
            if choice == 0:
                st["ref_ok"] += 1
            else:
                st["cited"] += 1
                st["wrong"] += 1
                if suite != "heldout3":
                    mistakes.append({"q": q[:50], "lang": lang, "type": "false_cite", "got": pairs[choice - 1][0]})

    def sm(d):
        tot = d["ans_tot"] + d["ref_tot"]
        return {
            "answerable": f"{d['ans_hit']}/{d['ans_tot']}",
            "refusal": f"{d['ref_ok']}/{d['ref_tot']}",
            "wrong": d["wrong"],
            "wrong_rate": round(d["wrong"] / max(1, d["cited"]), 4) if d["cited"] else 0.0,
            "stale": d["stale"],
            "total_acc": round((d["ans_hit"] + d["ref_ok"]) / max(1, tot), 4),
        }

    agg = {k: sum(v[k] for v in by_lang.values()) for k in ("ans_hit", "ans_tot", "ref_ok", "ref_tot", "wrong", "cited", "stale")}
    out = {
        "suite": suite,
        **sm(agg),
        "by_lang": {k: sm(v) for k, v in sorted(by_lang.items())},
        "p50_ms": round(statistics.median(lat_ms), 1),
        "p95_ms": round(sorted(lat_ms)[int(0.95 * len(lat_ms))], 1),
    }
    if suite != "heldout3":
        out["mistakes"] = mistakes[:10]
    return out


def eval_blind60(base_url: str) -> dict:
    rows = [json.loads(l) for l in (DISTILL / "blind_eval_60.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    by_cat = defaultdict(lambda: {"ok": 0, "n": 0})
    tp = fp = tn = fn = 0
    lat_ms = []
    mistakes = []
    for r in rows:
        raw_out, dt = call_llama(base_url, BINARY_PROMPT.format(q=r["query"], note=r["passage"]))
        lat_ms.append(dt)
        pred = parse_choice(raw_out, 1)
        y = int(r["y"])
        by_cat[r["category"]]["n"] += 1
        if pred == y:
            by_cat[r["category"]]["ok"] += 1
        else:
            mistakes.append({"id": r["id"], "cat": r["category"], "y": y, "pred": pred, "q": r["query"][:45]})
        if pred == 1 and y == 1: tp += 1
        elif pred == 1 and y == 0: fp += 1
        elif pred == 0 and y == 0: tn += 1
        else: fn += 1
    cited = tp + fp
    return {
        "suite": "blind60",
        "total_acc": round((tp + tn) / len(rows), 4),
        "answerable": f"{tp}/{tp + fn}",
        "refusal": f"{tn}/{tn + fp}",
        "wrong_rate": round(fp / cited, 4) if cited else 0.0,
        "p50_ms": round(statistics.median(lat_ms), 1),
        "by_category": {k: f"{v['ok']}/{v['n']}" for k, v in sorted(by_cat.items())},
        "mistakes": mistakes[:8],
    }


def eval_paraphrase(base_url: str) -> dict:
    pp_path = REPO / "bench/paraphrase_probe/run.py"
    spec = importlib.util.spec_from_file_location("pp_eval", pp_path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    pages = getattr(mod, "PAGES", {})
    queries = getattr(mod, "QUERIES", [])
    live_pairs = [(rel, txt) for rel, raw in pages.items() for txt, is_dead in [_format_raw_md(rel, raw)] if not is_dead]
    cand_block = "\n".join(f"[{i}] {txt}" for i, (_, txt) in enumerate(live_pairs, 1))
    ok = wrong = cited = 0
    lat_ms = []
    for item in queries:
        q = item["q"]
        gold = item.get("gold") or item.get("expect")
        raw_out, dt = call_llama(base_url, LISTWISE_PROMPT.format(n=len(live_pairs), q=q, cands=cand_block))
        lat_ms.append(dt)
        idx = parse_choice(raw_out, len(live_pairs))
        if idx > 0:
            cited += 1
            if live_pairs[idx - 1][0] == gold: ok += 1
            else: wrong += 1
    return {
        "suite": "paraphrase",
        "hits": f"{ok}/{len(queries)}",
        "wrong": wrong,
        "wrong_rate": round(wrong / max(1, cited), 4) if cited else 0.0,
        "p50_ms": round(statistics.median(lat_ms), 1),
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", required=True)
    ap.add_argument("--url", default="http://127.0.0.1:18080")
    ap.add_argument("--suites", nargs="+", default=["dev3", "blind60", "paraphrase"])
    ap.add_argument("--allow-heldout", action="store_true")
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()

    if "heldout3" in args.suites and not args.allow_heldout:
        print("REFUSED: heldout3 requires --allow-heldout", file=sys.stderr)
        sys.exit(2)

    res = {"model": args.name}
    for s in args.suites:
        if s in ("dev3", "heldout3"):
            res[s] = eval_vault_suite(args.url, s, filter_dead=True)
        elif s == "blind60":
            res[s] = eval_blind60(args.url)
        elif s == "paraphrase":
            res[s] = eval_paraphrase(args.url)
    args.out.write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(res, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
