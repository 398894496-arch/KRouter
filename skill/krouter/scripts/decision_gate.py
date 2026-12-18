"""`gemini-decision-2` refusal gate and page filter for `krouter_ask` / `route_knowledge`.

When a Gemini API key is configured in KRouter's keys file (`~/.dsh-krouter-keys.env`, or via env when
`KROUTER_DECISION_GATE=1` is explicitly set), the top K candidates from `recall_index.recall(..., gate=False)` are
scored in a single `POST /v1beta/decisions` pass (`0` output tokens, shared input billed once):

- `answerable`: calibrated probability that the retrieved pages contain enough evidence to answer the question;
  below `THRESHOLD` the lookup refuses honestly (`confidence="none"`, `hits=[]`).
- `p1..pK`: calibrated per-page relevance probability, used to drop unrelated neighbour pages and order useful pages
  first when `answerable >= THRESHOLD`.

Privacy & resilience guarantees:
- Secret pages (`secret: true` / secret filenames) never have their text sent; only a placeholder is shown.
- Both question and page bodies pass through `recall_index.redact()` before leaving the machine.
- Does NOT silently pick up a bare ambient `GEMINI_API_KEY` environment variable unless `KROUTER_DECISION_GATE=1` is
  explicitly set; putting `GEMINI_API_KEY` into KRouter's own keys file (`~/.dsh-krouter-keys.env`) opts in by default,
  and `KROUTER_DECISION_GATE=0` always disables it.
- Shares the daily call cap (`KROUTER_JUDGE_MAX`) and metadata-only log (`judge.jsonl`, route `decision`) with
  `recollect` / `ask_reader`. Any timeout, network failure, HTTP 429/402, or error returns `None` so the lookup falls
  back cleanly to the local lexical gate.
"""

from __future__ import annotations

import json
import os
import re
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

SWITCH = "KROUTER_DECISION_GATE"
URL = "https://generativelanguage.googleapis.com/v1beta/decisions"
MODEL = "gemini-decision-2"
K = 5
TIMEOUT = 15.0
THRESHOLD = 0.10
PAGE_THRESHOLD = 0.10
MAX_PAGE_CHARS = 80_000
MAX_TOTAL_CHARS = 500_000
SECRET = "(a page marked secret: its text is not shown)"

NOTE = {
    "picked": "decision_gate: {model} scored {n} pages (answerable={score:.2f}) and kept {kept} relevant page(s)",
    "none": "decision_gate: {model} scored {n} pages (answerable={score:.2f}) and found none answering the question",
}

_SESSION = None
_SESSION_LOCK = threading.Lock()


def _http_session():
    """Lazy keep-alive session when `requests` is installed; returns None to fall back to urllib."""
    global _SESSION
    if _SESSION is not None:
        return _SESSION or None
    with _SESSION_LOCK:
        if _SESSION is not None:
            return _SESSION or None
        try:
            import requests
            from requests.adapters import HTTPAdapter

            s = requests.Session()
            adapter = HTTPAdapter(pool_connections=8, pool_maxsize=8)
            s.mount("https://", adapter)
            s.mount("http://", adapter)
            _SESSION = s
        except Exception:  # noqa: BLE001
            _SESSION = False
    return _SESSION or None


def _key_from_file() -> str:
    try:
        import llm

        path = llm.keys_file()
        if not path.is_file():
            return ""
        kv = llm._parse(path.read_text(encoding="utf-8", errors="replace"))
        return (kv.get("KROUTER_GEMINI_API_KEY") or kv.get("GEMINI_API_KEY") or "").strip()
    except Exception:  # noqa: BLE001
        return ""


def _float_env(name: str, default: float) -> float:
    raw = os.environ.get(name, "").strip()
    if not raw:
        return default
    try:
        return float(raw)
    except ValueError:
        return default


def conf() -> dict | None:
    """Return active Decision Gate configuration, or None when disabled / unconfigured."""
    sw = os.environ.get(SWITCH, "").strip().lower()
    if sw in ("0", "false", "off", "no"):
        return None
    explicit_on = sw in ("1", "true", "on", "yes")
    key = _key_from_file()
    if not key and explicit_on:
        key = (
            os.environ.get("KROUTER_GEMINI_API_KEY")
            or os.environ.get("GEMINI_API_KEY")
            or os.environ.get("GOOGLE_API_KEY")
            or ""
        ).strip()
    if not key:
        return None

    import recollect

    try:
        cap = int(os.environ.get("KROUTER_JUDGE_MAX", "") or recollect.JUDGE_MAX_DAILY)
    except ValueError:
        cap = recollect.JUDGE_MAX_DAILY
    return {
        "key": key,
        "url": os.environ.get("KROUTER_DECISION_URL", "").strip() or URL,
        "model": os.environ.get("KROUTER_DECISION_MODEL", "").strip() or MODEL,
        "timeout": max(0.5, _float_env("KROUTER_DECISION_TIMEOUT", TIMEOUT)),
        "threshold": max(0.0, min(1.0, _float_env("KROUTER_DECISION_THRESHOLD", THRESHOLD))),
        "page_threshold": max(0.0, min(1.0, _float_env("KROUTER_DECISION_PAGE_THRESHOLD", PAGE_THRESHOLD))),
        "cap": cap,
    }


def _page_text(vault: Path, rel: str) -> tuple[str, str]:
    """Return (title, redacted body without frontmatter); secret pages return SECRET placeholder."""
    import recall_index as ri
    import zones

    raw = (vault / rel).read_text(encoding="utf-8", errors="replace")
    fm, body = ri.split_frontmatter(raw)
    title = re.sub(r"\s+", " ", str(fm.get("title") or Path(rel).stem)).strip()
    if ri.is_secret_page(zones.canon(vault, rel), fm):
        return title, SECRET
    body = ri.redact(body.strip())
    if len(body) > MAX_PAGE_CHARS:
        body = body[:MAX_PAGE_CHARS] + "\n…(truncated)"
    return title, body


def build_payload(vault: Path, query: str, cands: list[str], model: str = MODEL) -> dict:
    """Build the Decisions API payload for `answerable` + per-page `p1..pK` questions."""
    import recall_index as ri

    q_clean = ri.redact(query.strip())
    blocks: list[str] = []
    used = 0
    kept_n = 0
    for i, rel in enumerate(cands, 1):
        title, body = _page_text(vault, rel)
        block = f"=== Retrieved Page {i}: {title} ===\n{body}"
        if used + len(block) > MAX_TOTAL_CHARS and blocks:
            rem = MAX_TOTAL_CHARS - used
            if rem > 400:
                blocks.append(block[:rem] + "\n…(truncated)")
                kept_n += 1
            break
        blocks.append(block)
        used += len(block)
        kept_n += 1

    questions: dict[str, dict] = {
        "answerable": {
            "type": "noul",
            "instructions": "Do the Retrieved Pages contain the answer to the User Question?",
        }
    }
    for i in range(1, kept_n + 1):
        questions[f"p{i}"] = {
            "type": "noul",
            "instructions": f"Does Retrieved Page {i} contain information needed to answer the User Question?",
        }

    return {
        "model": model,
        "input": f"User Question: {q_clean}\n\n" + "\n\n".join(blocks),
        "questions": questions,
    }


def _call(c: dict, payload: dict) -> dict:
    """Execute one POST /v1beta/decisions call and return the parsed JSON body."""
    headers = {
        "Content-Type": "application/json",
        "x-goog-api-key": c["key"],
    }
    sess = _http_session()
    if sess is not None:
        last_exc: Exception | None = None
        for _ in range(2):
            try:
                resp = sess.post(c["url"], headers=headers, json=payload, timeout=c["timeout"])
                if resp.status_code != 200:
                    raise RuntimeError(f"HTTP_{resp.status_code}")
                return resp.json()
            except RuntimeError:
                raise
            except Exception as exc:  # noqa: BLE001  Keep-Alive 连接被远端关闭时自动重连一次
                last_exc = exc
        assert last_exc is not None
        raise last_exc

    raw = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(c["url"], data=raw, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=c["timeout"]) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f"HTTP_{exc.code}") from exc


def parse_scores(body: dict, n: int) -> tuple[float, list[float]]:
    """Extract (answerable_noul, [p1_noul, ..., pn_noul]) from CreateDecisionResponse."""
    answers = body.get("answers") or {}
    if "answerable" not in answers:
        raise ValueError("missing_answerable")
    ans_score = float(answers["answerable"]["noul"])
    page_scores = [
        float(answers[f"p{i}"]["noul"]) if f"p{i}" in answers else 0.0
        for i in range(1, n + 1)
    ]
    return ans_score, page_scores


def select_hits(hits: list[dict], ans_score: float, page_scores: list[float],
                threshold: float = THRESHOLD, page_threshold: float = PAGE_THRESHOLD) -> list[dict]:
    """Return filtered/ordered hits when answerable, or [] to refuse."""
    if ans_score < threshold:
        return []
    if page_threshold <= 0.0 or not page_scores:
        return list(hits)
    scored = list(zip(hits, page_scores))
    kept = [h for h, s in sorted(scored, key=lambda x: -x[1]) if s >= page_threshold]
    if kept:
        return kept
    # answerable 过了门槛但单页分都偏低（例如跨页拼凑）：保留得分最高的一页或原前几页，避免误杀
    best = max(scored, key=lambda x: x[1])[0]
    return [best] + [h for h in hits if h is not best]


def decide(vault: Path, query: str, scope: str = "") -> dict | None:
    """Score the top K recall candidates with `gemini-decision-2`, or return None to fall back locally."""
    c = conf()
    if c is None:
        return None
    import recall_index as ri
    import recollect

    res = ri.recall(vault, query, scope, gate=False)
    hits = (res.get("hits") or [])[:K]
    cands = [h["rel"] for h in hits]
    if not cands or (c["cap"] > 0 and recollect._judge_calls_today() >= c["cap"]):
        return None

    payload = build_payload(vault, query, cands, model=c["model"])
    t0 = time.perf_counter()
    error = ""
    ans_score = 0.0
    page_scores: list[float] = []
    try:
        body = _call(c, payload)
        ans_score, page_scores = parse_scores(body, len(cands))
    except Exception as exc:  # noqa: BLE001  超时、限速、402、网络错误均静默退回本地门控
        error = str(exc) if str(exc).startswith("HTTP_") else type(exc).__name__

    selected = [] if error else select_hits(hits, ans_score, page_scores, c["threshold"], c["page_threshold"])
    recollect._judge_log(time.perf_counter() - t0, len(cands), bool(selected), error, route="decision")
    if error:
        return None
    if not selected:
        return {
            **res,
            "hits": [],
            "more": [],
            "assoc": [],
            "confidence": "none",
            "judged": "none",
            "decision_noul": ans_score,
            "decision_pages": page_scores,
            "judge_note": NOTE["none"].format(model=c["model"], n=len(cands), score=ans_score),
        }
    return {
        **res,
        "hits": selected,
        "more": [],
        "assoc": [],
        "conflict": [],
        "confidence": "high" if ans_score >= 0.7 else "medium",
        "judged": "picked",
        "decision_noul": ans_score,
        "decision_pages": page_scores,
        "judge_note": NOTE["picked"].format(model=c["model"], n=len(cands), score=ans_score, kept=len(selected)),
    }
