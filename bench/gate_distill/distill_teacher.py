#!/usr/bin/env python3
"""Distill calibrated soft probabilities from `gemini-decision-2` for `krouter-gate-m3`.

Calls Google's Decisions API (`POST /v1beta/decisions`, model `gemini-decision-2`, 0 output tokens,
~$0.10 / 1M input tokens => ~$0.15 for 6,000 pairs) to obtain calibrated `p_teacher in [0, 1]`
for each `(query, passage)` pair.

Features:
  - Resumable: skips any row `id` already written to `--out` or `--quarantine`.
  - Consistency filter: pairs where `y_hard == 1 and p_teacher < 0.25` or
    `y_hard == 0 and p_teacher > 0.75` are routed to `--quarantine` instead of poisoning training.
  - `--dry-run`: estimates token count and USD cost with zero network calls.
  - Never prints or logs API keys.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import json
import os
import sys
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

DECISIONS_URL = "https://generativelanguage.googleapis.com/v1beta/decisions"
DEFAULT_MODEL = "gemini-decision-2"
PRICE_PER_1M_INPUT_USD = 0.10

TEACHER_INSTRUCTIONS = (
    "Does the Retrieved Note directly answer the User Query with an active (non-superseded) fact, "
    "rule, preference, or constraint? Answer YES only if the note is [active] and actually states the "
    "requested detail (including via colloquial or cross-lingual paraphrase). Answer NO if the note is "
    "[superseded], only shares the topic/keywords without answering the asked detail, or is unrelated."
)


def _load_gemini_key() -> str:
    for env_name in ("KROUTER_GEMINI_API_KEY", "GEMINI_API_KEY", "GOOGLE_API_KEY"):
        val = os.environ.get(env_name, "").strip()
        if val:
            return val
    kf = Path.home() / ".dsh-krouter-keys.env"
    if kf.is_file():
        for line in kf.read_text(encoding="utf-8", errors="replace").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            if k.strip() in ("KROUTER_GEMINI_API_KEY", "GEMINI_API_KEY") and v.strip():
                return v.strip().strip('"').strip("'")
    return ""


def build_decision_payload(query: str, passage: str, model: str = DEFAULT_MODEL) -> dict:
    return {
        "model": model,
        "input": f"User Query: {query.strip()}\n\n=== Retrieved Note ===\n{passage.strip()}",
        "questions": {
            "relevant": {
                "type": "noul",
                "instructions": TEACHER_INSTRUCTIONS,
            }
        },
    }


def call_teacher(
    query: str,
    passage: str,
    api_key: str,
    url: str = DECISIONS_URL,
    model: str = DEFAULT_MODEL,
    timeout: float = 20.0,
    retries: int = 3,
) -> float:
    payload = json.dumps(build_decision_payload(query, passage, model=model)).encode("utf-8")
    headers = {
        "Content-Type": "application/json",
        "x-goog-api-key": api_key,
    }
    last_err: Exception | None = None
    for attempt in range(retries):
        req = urllib.request.Request(url, data=payload, headers=headers, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                body = json.loads(resp.read().decode("utf-8"))
            ans = (body.get("answers") or {}).get("relevant")
            if not ans or "noul" not in ans:
                raise RuntimeError("missing_relevant_noul")
            return max(0.0, min(1.0, float(ans["noul"])))
        except urllib.error.HTTPError as exc:
            last_err = RuntimeError(f"HTTP_{exc.code}")
            if exc.code in (400, 401, 402, 403):
                raise last_err from exc
            time.sleep(min(8.0, 1.5 * (2 ** attempt)))
        except Exception as exc:  # noqa: BLE001
            last_err = exc
            time.sleep(min(8.0, 1.0 * (2 ** attempt)))
    assert last_err is not None
    raise last_err


def _existing_ids(path: Path | None) -> set[str]:
    if not path or not path.is_file():
        return set()
    ids: set[str] = set()
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if not line.strip():
            continue
        try:
            row = json.loads(line)
            if row.get("id"):
                ids.add(str(row["id"]))
        except json.JSONDecodeError:
            continue
    return ids


def estimate_cost(rows: list[dict]) -> dict:
    # Conservative token estimate: ~1 token per 1.6 chars for mixed CJK/EN + fixed prompt overhead
    total_chars = sum(
        len(str(r.get("query", ""))) + len(str(r.get("passage", ""))) + len(TEACHER_INSTRUCTIONS) + 60
        for r in rows
    )
    est_tokens = int(total_chars / 1.6)
    est_usd = (est_tokens / 1_000_000.0) * PRICE_PER_1M_INPUT_USD
    return {
        "rows": len(rows),
        "estimated_input_tokens": est_tokens,
        "estimated_usd": round(est_usd, 4),
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="Distill soft labels from gemini-decision-2")
    ap.add_argument("--in", dest="in_path", required=True, type=Path)
    ap.add_argument("--out", dest="out_path", required=True, type=Path)
    ap.add_argument("--quarantine", type=Path, default=None, help="Path for label-disagreement rows")
    ap.add_argument("--model", default=DEFAULT_MODEL)
    ap.add_argument("--url", default=os.environ.get("KROUTER_DECISION_URL", DECISIONS_URL))
    ap.add_argument("--concurrency", type=int, default=6)
    ap.add_argument("--limit", type=int, default=0, help="Process at most N pending rows (0 = all)")
    ap.add_argument("--pos-floor", type=float, default=0.25, help="Quarantine y_hard=1 if p_teacher < pos-floor")
    ap.add_argument("--neg-ceil", type=float, default=0.75, help="Quarantine y_hard=0 if p_teacher > neg-ceil")
    ap.add_argument("--dry-run", action="store_true", help="Estimate tokens/cost without making API calls")
    args = ap.parse_args()

    all_rows = [
        json.loads(line)
        for line in args.in_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    done_ids = _existing_ids(args.out_path) | _existing_ids(args.quarantine)
    pending = [r for r in all_rows if str(r.get("id", "")) not in done_ids]
    if args.limit > 0:
        pending = pending[: args.limit]

    est = estimate_cost(pending)
    if args.dry_run:
        est["already_done"] = len(done_ids)
        est["model"] = args.model
        print(json.dumps(est, ensure_ascii=False, indent=2))
        return

    api_key = _load_gemini_key()
    if not api_key:
        print("ERROR: Missing GEMINI_API_KEY (env or ~/.dsh-krouter-keys.env)", file=sys.stderr)
        sys.exit(2)

    if not pending:
        print(f"Nothing pending ({len(done_ids)} rows already processed).")
        return

    print(
        f"Distilling {len(pending)} pending rows (skipping {len(done_ids)} done) "
        f"via {args.model} | est ~{est['estimated_input_tokens']} input tok (~${est['estimated_usd']:.4f})",
        flush=True,
    )

    args.out_path.parent.mkdir(parents=True, exist_ok=True)
    if args.quarantine:
        args.quarantine.parent.mkdir(parents=True, exist_ok=True)

    lock = threading.Lock()
    stop_event = threading.Event()
    stats = {"kept": 0, "quarantined": 0, "errors": 0, "done": 0, "aborted_reason": ""}
    t0 = time.monotonic()

    out_fh = args.out_path.open("a", encoding="utf-8")
    q_fh = args.quarantine.open("a", encoding="utf-8") if args.quarantine else None

    def process_one(row: dict) -> None:
        if stop_event.is_set():
            return
        try:
            p = call_teacher(
                str(row["query"]),
                str(row["passage"]),
                api_key=api_key,
                url=args.url,
                model=args.model,
            )
            enriched = dict(row)
            enriched["p_teacher"] = round(p, 6)
            enriched["teacher_model"] = args.model
            y = int(row.get("y_hard", 0))
            reason = ""
            if y == 1 and p < args.pos_floor:
                reason = f"pos_below_{args.pos_floor}"
            elif y == 0 and p > args.neg_ceil:
                reason = f"neg_above_{args.neg_ceil}"

            with lock:
                stats["done"] += 1
                if reason:
                    stats["quarantined"] += 1
                    if q_fh is not None:
                        enriched["quarantine_reason"] = reason
                        q_fh.write(json.dumps(enriched, ensure_ascii=False) + "\n")
                        q_fh.flush()
                else:
                    stats["kept"] += 1
                    out_fh.write(json.dumps(enriched, ensure_ascii=False) + "\n")
                    out_fh.flush()
                if stats["done"] % 50 == 0 or stats["done"] == len(pending):
                    dt = time.monotonic() - t0
                    rate = stats["done"] / max(dt, 0.01)
                    print(
                        f"[{stats['done']}/{len(pending)}] kept={stats['kept']} "
                        f"quarantined={stats['quarantined']} err={stats['errors']} ({rate:.1f} rows/s)",
                        flush=True,
                    )
        except Exception as exc:  # noqa: BLE001
            with lock:
                stats["done"] += 1
                stats["errors"] += 1
                msg = str(exc)
                print(f"WARN row {row.get('id')}: {type(exc).__name__}: {msg}", file=sys.stderr, flush=True)
                if any(code in msg for code in ("HTTP_401", "HTTP_402", "HTTP_403")):
                    stats["aborted_reason"] = msg
                    stop_event.set()

    try:
        with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, args.concurrency)) as ex:
            list(ex.map(process_one, pending))
    finally:
        out_fh.close()
        if q_fh is not None:
            q_fh.close()

    print(json.dumps(stats, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
