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
HOOK_SWITCH = "KROUTER_HOOK_DECISION"
URL = "https://generativelanguage.googleapis.com/v1beta/decisions"
MODEL = "gemini-decision-2"
K = 10
TIMEOUT = 15.0
HOOK_TIMEOUT = 5.0
THRESHOLD = 0.15
PAGE_THRESHOLD = 0.10
HOOK_THRESHOLD = 0.50
HOOK_PAGE_THRESHOLD = 0.65
MAX_PAGE_CHARS = 80_000
MAX_TOTAL_CHARS = 500_000
HOOK_MAX_PAGE_CHARS = 1_800
HOOK_MAX_TOTAL_CHARS = 9_000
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


def _setting_from_file(name: str) -> str:
    try:
        import llm

        path = llm.keys_file()
        if not path.is_file():
            return ""
        kv = llm._parse(path.read_text(encoding="utf-8", errors="replace"))
        return (kv.get(name) or "").strip()
    except Exception:  # noqa: BLE001
        return ""


def _key_from_file() -> str:
    return _setting_from_file("KROUTER_GEMINI_API_KEY") or _setting_from_file("GEMINI_API_KEY")


def hook_conf() -> dict | None:
    """Return active per-message subconscious Decision Gate config, or None when disabled / unconfigured.

    Requires explicit opt-in via `KROUTER_HOOK_DECISION=1` (in env or `~/.dsh-krouter-keys.env`), unless disabled by
    `KROUTER_HOOK_DECISION=0` or `KROUTER_DECISION_GATE=0`.
    """
    if os.environ.get(SWITCH, "").strip().lower() in ("0", "false", "off", "no"):
        return None
    env_sw = os.environ.get(HOOK_SWITCH, "").strip().lower()
    if env_sw in ("0", "false", "off", "no"):
        return None
    file_sw = _setting_from_file(HOOK_SWITCH).lower()
    if not env_sw and file_sw in ("0", "false", "off", "no"):
        return None
    env_on = env_sw in ("1", "true", "on", "yes")
    file_on = file_sw in ("1", "true", "on", "yes")
    if not (env_on or file_on):
        return None
    key = _key_from_file()
    if not key and env_on:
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
        "timeout": max(0.5, _float_env("KROUTER_HOOK_DECISION_TIMEOUT", HOOK_TIMEOUT)),
        "threshold": max(0.0, min(1.0, _float_env("KROUTER_HOOK_DECISION_THRESHOLD", HOOK_THRESHOLD))),
        "page_threshold": max(0.0, min(1.0, _float_env("KROUTER_HOOK_DECISION_PAGE_THRESHOLD", HOOK_PAGE_THRESHOLD))),
        "cap": cap,
    }


def _int_env(name: str, default: int) -> int:
    raw = os.environ.get(name, "").strip()
    if not raw:
        return default
    try:
        return int(raw)
    except ValueError:
        return default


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
        "k": max(1, min(20, _int_env("KROUTER_DECISION_K", K))),
        "timeout": max(0.5, _float_env("KROUTER_DECISION_TIMEOUT", TIMEOUT)),
        "threshold": max(0.0, min(1.0, _float_env("KROUTER_DECISION_THRESHOLD", THRESHOLD))),
        "page_threshold": max(0.0, min(1.0, _float_env("KROUTER_DECISION_PAGE_THRESHOLD", PAGE_THRESHOLD))),
        "cap": cap,
    }


def _page_text(vault: Path, rel: str) -> tuple[str, str, str]:
    """Return (title, date, redacted body without frontmatter); secret pages return SECRET placeholder."""
    import recall_index as ri
    import rerank
    import zones

    raw = (vault / rel).read_text(encoding="utf-8", errors="replace")
    fm, body = ri.split_frontmatter(raw)
    title = re.sub(r"\s+", " ", str(fm.get("title") or Path(rel).stem)).strip()
    page_date = rerank.page_date(rel, raw)
    if ri.is_secret_page(zones.canon(vault, rel), fm):
        return title, page_date, SECRET
    body = ri.redact(body.strip())
    if len(body) > MAX_PAGE_CHARS:
        body = body[:MAX_PAGE_CHARS] + "\n…(truncated)"
    return title, page_date, body


_EN_QUESTION_WORDS = re.compile(
    r"\b(?:what|which|who|whom|whose|when|where|why|how|is|are|was|were|am|"
    r"do|does|did|can|could|should|would|will|may|might|must|shall|has|have|had|"
    r"please|tell|explain|describe|list|summarize|whether|if)\b",
    re.I,
)
_ZH_QUESTION_WORDS = re.compile(
    r"(什么|怎么|怎样|如何|哪[里儿个些位]|多少|几[个次天年项条]|是否|有没有|能不|可不|是不是|"
    r"为何|为什么|吗|呢|嘛|请问|帮我|告诉我|对不对|行不行|要不要|该不该|能不能|可以吗)"
)
_EN_SENTENCE_GLUE = frozenset(
    {"the", "a", "an", "to", "of", "in", "on", "for", "with", "that", "this", "our", "my", "we", "i"}
)


def is_keyword_query(query: str) -> bool:
    """Detect terse space-separated keyword lookups (e.g. `krouter beam 1m`, `ffmpeg 竖屏 字幕`).

    Conservative by design: natural-language questions (including all heldout3 / LongMemEval / LoCoMo prompts)
    must return False so their registered Decision Gate prompts stay byte-identical.
    """
    q = (query or "").strip()
    if not q or len(q) > 80:
        return False
    if re.search(r"[?？。!！,，;；\n]", q):
        return False
    if _EN_QUESTION_WORDS.search(q) or _ZH_QUESTION_WORDS.search(q):
        return False
    parts = q.split()
    if len(parts) == 1:
        # 单个紧凑专名或标识符（如 DSH-KRouter、KROUTER_HOOK_DECISION、封账），排除较长中文陈述句
        return len(q) <= 32 and not re.search(r"[\u4e00-\u9fff]{7,}", q)
    if 2 <= len(parts) <= 6 and all(len(p) <= 28 for p in parts):
        # 排除带多个冠词/介词的英文陈述短语
        if sum(1 for p in parts if p.lower() in _EN_SENTENCE_GLUE) >= 2:
            return False
        return True
    return False


def build_payload(vault: Path, query: str, cands: list[str], model: str = MODEL) -> dict:
    """Build the Decisions API payload for `answerable` + per-page `p1..pK` questions."""
    import recall_index as ri

    q_clean = ri.redact(query.strip())
    keyword_mode = is_keyword_query(q_clean)
    blocks: list[str] = []
    used = 0
    kept_n = 0
    for i, rel in enumerate(cands, 1):
        pt = _page_text(vault, rel)
        if len(pt) == 3:
            title, page_date, body = pt
        else:
            title, body = pt
            page_date = ""
        head = f"=== Retrieved Page {i}: {title} (Date: {page_date}) ===" if page_date else f"=== Retrieved Page {i}: {title} ==="
        block = f"{head}\n{body}"
        if used + len(block) > MAX_TOTAL_CHARS and blocks:
            rem = MAX_TOTAL_CHARS - used
            if rem > 400:
                blocks.append(block[:rem] + "\n…(truncated)")
                kept_n += 1
            break
        blocks.append(block)
        used += len(block)
        kept_n += 1

    if keyword_mode:
        # Issue #144：空格关键词短查询不是完整问句，按主题/规则覆盖判断，避免把关键词误当无法直接作答的问句拒掉
        questions: dict[str, dict] = {
            "answerable": {
                "type": "noul",
                "instructions": (
                    "Do the Retrieved Pages specifically document, define, or contain substantive notes/decisions "
                    "about the topic or terms in User Search Keywords (not merely an unrelated page that happens "
                    "to share one generic word)?"
                ),
            }
        }
        for i in range(1, kept_n + 1):
            questions[f"p{i}"] = {
                "type": "noul",
                "instructions": (
                    f"Does Retrieved Page {i} specifically cover or contain substantive notes, rules, or records "
                    "for the User Search Keywords?"
                ),
            }
        input_header = f"User Search Keywords: {q_clean}"
    else:
        questions = {
            "answerable": {
                "type": "noul",
                "instructions": (
                    "Do the Retrieved Pages contain the direct answer to the User Question "
                    "(or, if the question asks for a personalized recommendation or advice, the user's specific "
                    "preferences/constraints needed to personalize it)?"
                ),
            }
        }
        for i in range(1, kept_n + 1):
            questions[f"p{i}"] = {
                "type": "noul",
                "instructions": (
                    f"Does Retrieved Page {i} contain any fact, date/event, multi-hop clue, or user "
                    "preference/constraint needed to answer or personalize the response to the User Question "
                    "(even if this single page alone is only part of the answer)?"
                ),
            }
        input_header = f"User Question: {q_clean}"

    return {
        "model": model,
        "input": f"{input_header}\n\n" + "\n\n".join(blocks),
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


def collect_candidates(res: dict, k: int = K) -> list[dict]:
    """Merge direct leads, associated pages, remaining hits, and `more`, deduplicated by `rel`, capped at `k`.

    Keep the first 3 direct hits (`recall_index.DIRECT_FIRST`) in front, then `assoc`, then remaining `hits` and
    `more`, so expanding `limit` never pushes high-value associated pages past `k`.
    """
    hits = list(res.get("hits") or ())
    assoc = list(res.get("assoc") or ())
    more = list(res.get("more") or ())
    ordered = hits[:3] + assoc + hits[3:] + more
    out: list[dict] = []
    seen: set[str] = set()
    for item in ordered:
        rel = item.get("rel")
        if not rel or rel in seen:
            continue
        seen.add(rel)
        out.append(item)
        if len(out) >= k:
            return out
    return out


def decide(vault: Path, query: str, scope: str = "") -> dict | None:
    """Score the top K recall candidates with `gemini-decision-2`, or return None to fall back locally."""
    c = conf()
    if c is None:
        return None
    import recall_index as ri
    import recollect
    import rerank

    k = c.get("k", K)
    with rerank.limits(off=True):
        res = ri.recall(vault, query, scope, limit=max(k, ri.PAGES), gate=False)
    hits = collect_candidates(res, k)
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


def build_hook_payload(vault: Path, message: str, cands: list[dict], model: str = MODEL) -> dict:
    """Build a compact Decisions API payload for per-message subconscious recall."""
    import recall_index as ri

    msg_clean = ri.redact(message.strip())
    blocks: list[str] = []
    used = 0
    kept_n = 0
    for i, cand in enumerate(cands, 1):
        pt = _page_text(vault, cand["real"])
        title, page_date, body = pt if len(pt) == 3 else (pt[0], "", pt[1])
        if len(body) > HOOK_MAX_PAGE_CHARS:
            body = body[:HOOK_MAX_PAGE_CHARS] + "\n…(truncated)"
        how = ri.redact(str(cand.get("how") or "").strip())
        summary = f"Summary: {how}\n" if how else ""
        head = f"=== Candidate Page {i}: {title} (Date: {page_date}) ===" if page_date else f"=== Candidate Page {i}: {title} ==="
        block = f"{head}\n{summary}{body}"
        if used + len(block) > HOOK_MAX_TOTAL_CHARS and blocks:
            break
        blocks.append(block)
        used += len(block)
        kept_n += 1

    questions: dict[str, dict] = {
        "relevant": {
            "type": "noul",
            "instructions": (
                "Is the User Message specifically referring to, asking about, or governed by a rule, decision, "
                "or project record documented in one of the Candidate Pages (even if phrased differently), "
                "rather than casual chat, a generic status update, or an unrelated topic?"
            ),
        }
    }
    for i in range(1, kept_n + 1):
        questions[f"p{i}"] = {
            "type": "noul",
            "instructions": (
                f"Is Candidate Page {i} specifically about the matter, rule, or decision mentioned in the "
                "User Message (not merely sharing a word or loose domain)?"
            ),
        }

    return {
        "model": model,
        "input": f"User Message: {msg_clean}\n\n" + "\n\n".join(blocks),
        "questions": questions,
    }


def parse_hook_scores(body: dict, n: int) -> tuple[float, list[float]]:
    """Extract (relevant_noul, [p1_noul, ..., pn_noul]) from CreateDecisionResponse."""
    answers = body.get("answers") or {}
    if "relevant" not in answers:
        raise ValueError("missing_relevant")
    rel_score = float(answers["relevant"]["noul"])
    page_scores = [
        float(answers[f"p{i}"]["noul"]) if f"p{i}" in answers else 0.0
        for i in range(1, n + 1)
    ]
    return rel_score, page_scores


def decide_hook(vault: Path, text: str, today=None) -> list[dict] | None:
    """Subconscious per-message judge powered by `gemini-decision-2`.

    Returns:
    - `None` when disabled, unconfigured, over daily cap, or on API error/timeout (caller may fall back).
    - `[]` when the message is too light, has no candidates, or `gemini-decision-2` judges it unrelated (stay quiet).
    - `[hit]` (route `decision`) when a candidate page clearly passes both `threshold` and `page_threshold`.
    """
    c = hook_conf()
    if c is None:
        return None
    from datetime import date
    import recollect

    today = today or date.today()
    said = recollect.prose(text)
    cands = recollect.candidates(vault, said, set(), recollect.JUDGE_K, today)
    if not cands:
        return []
    if c["cap"] > 0 and recollect._judge_calls_today() >= c["cap"]:
        return None

    payload = build_hook_payload(vault, said, cands, model=c["model"])
    n_scored = len(payload["questions"]) - 1
    cands = cands[:n_scored]
    if not cands:
        return []

    t0 = time.perf_counter()
    error = ""
    rel_score = 0.0
    page_scores: list[float] = []
    try:
        body = _call(c, payload)
        rel_score, page_scores = parse_hook_scores(body, len(cands))
    except Exception as exc:  # noqa: BLE001  超时、限速、网络错误均静默回退
        error = str(exc) if str(exc).startswith("HTTP_") else type(exc).__name__

    picked_idx = -1
    if not error and rel_score >= c["threshold"] and page_scores:
        best_i = max(range(len(page_scores)), key=lambda i: page_scores[i])
        if page_scores[best_i] >= c["page_threshold"]:
            picked_idx = best_i

    recollect._judge_log(time.perf_counter() - t0, len(cands), picked_idx >= 0, error, route="hook_decision")
    if error:
        return None
    if picked_idx < 0:
        return []
    chosen = cands[picked_idx]
    d = recollect.describe(vault, chosen["real"], "", "", today)
    d.update(
        route="decision",
        word=chosen["title"],
        sentence=recollect.cut(recollect.redact(recollect.sentence_at(said, 0)), recollect.SENTENCE_MAX),
        provisional=False,
    )
    return [d]
