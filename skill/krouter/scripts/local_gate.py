#!/usr/bin/env python3
"""KRouter v4.0 — 100% offline, zero-API-key `KRouter-Gate-2B` local refusal & recall engine.

Single unified offline gate architecture (`Apache-2.0`):
- Base model: `google/gemma-4-E2B-it` (`Q4_K_M` GGUF, local loopback `llama-server`)
- Adapter: `92 MB` F16 LoRA GGUF (`krouter-gate-2b-lora.gguf`, WiSE-FT `--lora-scaled ...:0.65`)
- Zero cloud API keys, zero outbound data: connects strictly to loopback (`127.0.0.1` / `localhost` / `::1`)
  unless `KROUTER_GATE_2B_ALLOW_REMOTE=1` is explicitly set.
- One-command managed setup: `krouter gate enable-2b` / `disable-2b` / `status`.
- Secret pages never expose their body (`SECRET` placeholder) and all excerpts pass through `recall_index.redact()`.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import re
import shutil
import signal
import subprocess
import sys
import tarfile
import tempfile
import threading
import time
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

SWITCH = "KROUTER_LOCAL_GATE"

# KRouter-Gate-2B (Set 73+): google/gemma-4-E2B-it (Apache-2.0) + 92 MB LoRA GGUF (scale 0.65)
GATE_2B_MODEL_ID = "KRouter-Gate-2B"
GATE_2B_URL_ENV = "KROUTER_GATE_2B_URL"
GATE_2B_AUTH_TOKEN_ENV = "KROUTER_GATE_2B_AUTH_TOKEN"
GATE_2B_DEFAULT_PORT = 18080
GATE_2B_DEFAULT_URL = f"http://127.0.0.1:{GATE_2B_DEFAULT_PORT}"
GATE_2B_BASE_FILENAME = "gemma-4-E2B-it-Q4_K_M.gguf"
GATE_2B_BASE_URLS = (
    "https://huggingface.co/unsloth/gemma-4-E2B-it-GGUF/resolve/main/gemma-4-E2B-it-Q4_K_M.gguf",
    "https://modelscope.cn/models/unsloth/gemma-4-E2B-it-GGUF/resolve/master/gemma-4-E2B-it-Q4_K_M.gguf",
)
GATE_2B_LORA_FILENAME = "krouter-gate-2b-lora.gguf"
GATE_2B_LORA_URL = (
    "https://github.com/krouter-memory/KRouter/releases/download/v3.6.0/"
    "krouter-gate-2b-lora.gguf"
)
GATE_2B_LORA_SHA256 = "2f40fa3470dfef823772d37aab680ec65bbf5e330c209d1832a700877ef6c0ce"
GATE_2B_SCALE = 0.65
GATE_2B_TIMEOUT = 15.0
GATE_2B_HOOK_TIMEOUT = 8.0
GATE_2B_HOOK_PROB_THRESHOLD = 0.50
GATE_2B_MAX_BODY_CHARS = 440
GATE_2B_CPU_K = 3
GATE_2B_CPU_MAX_CHARS = 240
GATE_2B_CPU_CTX = 2048
GATE_2B_CPU_PARALLEL = 1
GATE_2B_CPU_PRUNE_RATIO = 0.35

# Legacy ONNX constants retained solely for backward-compatible test/API imports
MODEL_ID = "krouter-gate-m3-v2-wise50"
DEFAULT_ARCHIVE_URL = (
    "https://github.com/krouter-memory/KRouter/releases/download/v3.5.0/"
    "krouter-gate-m3-v2-wise50-onnx.tar.gz"
)
ARCHIVE_SHA256 = "d57ee0b4670726fd4597d3c7ab84711f2a55132b53b7b601b9f5005a3684a5c6"
MODEL_SHA256 = "adf5520471121e38d9944d4e9a8a85468bd410e2765dcc48cd92b300cffa9599"

GATE_2B_HISTORY_PROMPT = """You are a strict memory retrieval judge. The User Question explicitly asks about a past/historical rule or earlier state. Given numbered candidate memory notes (including [historical] records of superseded/archived rules), pick the SINGLE note that directly answers the historical User Question, or output 0 if none does.

Rules:
1. Prefer a [historical] note when it directly records the past rule/state or date range asked about.
2. Output 0 if NO candidate note covers the exact historical entity, date/event, or specific detail asked.
3. Reply with ONLY ONE integer (0..{n}).

User Question: {q}

Candidates:
{cands}

Answer:"""

GATE_2B_LISTWISE_PROMPT = """You are a strict memory retrieval judge. Given a User Question and numbered candidate memory notes, pick the SINGLE [active] note that answers or resolves the User Question, or output 0 if none does.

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

GATE_2B_KEYWORD_PROMPT = """You are a memory retrieval judge for keyword/topic lookups. Given User Search Keywords and numbered candidate memory notes, pick the SINGLE best [active] note that documents, tracks, defines, or contains substantive rules/notes for the topic in User Search Keywords, or output 0 ONLY if none is about that topic.

Rules:
1. Ignore notes marked [superseded].
2. Output the best matching note number (1..{n}) whenever an [active] note is an index, guide, project page, rule, or log substantively covering the named entity, tool, workflow, or concept in User Search Keywords (even if the keyword query is broad).
3. Output 0 ONLY if every candidate merely shares an incidental generic word or belongs to a completely different entity/topic.
4. Reply with ONLY ONE integer (0..{n}).

User Search Keywords: {q}

Candidates:
{cands}

Answer:"""

GATE_2B_HOOK_PROMPT = """You are a strict subconscious memory hook judge. A user just sent a casual message during a coding/work session. Given the User Message and numbered candidate [active] memory notes (rules, preferences, settled decisions), decide whether the user's message directly touches, invokes, or risks violating ONE specific [active] rule/decision.

Rules:
1. Ignore notes marked [superseded].
2. Output the matching note number (1..{n}) ONLY if the user is clearly about to act on, ask about, or discuss the exact subject of that settled rule/decision (e.g. moving a protected folder, picking a tool/branch/format you already settled, or touching a changed rule).
3. Output 0 if the message is casual small talk, unrelated work, a generic greeting, or only shares an accidental word with a candidate. Staying quiet (0) is much better than interrupting with an irrelevant note.
4. Reply with ONLY ONE integer (0..{n}).

User Message: {q}

Candidates:
{cands}

Answer:"""

GATE_2B_VERIFY_PROMPT = """You are a strict fact-existence verifier. Decide whether the Note contains enough information to answer the User Question (regardless of whether the answer itself is "yes" or "no").

Rules:
- Output VERDICT: ANSWERED if:
  1. The Note discusses the SAME entity, subject, component, or unit as the Question (including colloquial/dialect synonyms, translations, or a broader category that covers the asked item), AND
  2. The Note either states the answer directly, OR gives a negative/forbidden/changed rule that answers a Yes/No question (if a Yes/No question's answer from the Note is "No / Forbidden / Changed to another day", the question IS ANSWERED -> output VERDICT: ANSWERED, NOT MISSING!), OR states a general rule/schedule/condition/threshold/order that determines the answer for the Question's specific example.
- Output VERDICT: MISSING if:
  1. The Note is about a DIFFERENT named entity, team, component, or unit/machine number than asked in the Question (Same Entity: NO).
  2. The Note is on the same topic, but OMITS the specific attribute, number, length, count, duration, shape, or recovery/procedure asked.
  3. The Note body is hidden as secret.

Output EXACTLY 4 concise lines:
Target in Question: <exact subject/entity and specific detail asked>
Found in Note: <what subject/entity and detail the Note actually states, or "not stated">
Same Entity: <YES or NO>
VERDICT: <ANSWERED or MISSING>

User Question: {q}

{note}"""

GATE_2B_VERIFY_HISTORY_PROMPT = """You are a strict historical fact-existence verifier. The User Question asks about a past rule, earlier state, or specific historical date.

Rules:
- Output VERDICT: ANSWERED if the Note (including a historical/superseded record) states the rule, threshold, or procedure that was in effect for the asked past time and subject (even if the answer to a Yes/No question is "No").
- Output VERDICT: MISSING if:
  1. The Note only states a NEWER rule whose effective date starts AFTER the asked date, without stating the earlier rule.
  2. The Note is about a DIFFERENT entity/component/scope, or OMITS the specific historical detail asked.
  3. The Note body is hidden as secret.

Output EXACTLY 4 concise lines:
Target in Question: <exact historical date/subject and detail asked>
Found in Note: <what date/subject and detail the Note actually states, or "not stated">
Same Entity: <YES or NO>
VERDICT: <ANSWERED or MISSING>

User Question: {q}

{note}"""

K = 5
THRESHOLD = 0.15
PAGE_THRESHOLD = 0.15
MAX_BODY_CHARS = 420
MAX_LENGTH = 512
SECRET = "(a page marked secret: its text is not shown)"

NOTE = {
    "picked": "local_gate: {model} scored {n} pages (best={score:.2f}) and kept {kept} relevant page(s)",
    "none": "local_gate: {model} scored {n} pages (best={score:.2f}) and found none answering the question",
    "picked_2b": "local_gate: {model} judged {n} active page(s) and kept {kept} relevant page(s)",
    "none_2b": "local_gate: {model} judged {n} active page(s) and found none answering the question",
    "verify_none_2b": "local_gate: {model} verifier rejected top candidate (missing exact subject or requested detail)",
    "related_2b": "local_gate: {model} saw no single-snippet answer across {n} long-page candidate(s); downgraded to related (top {kept} for host verification; if a snippet names a bridging entity, run one follow-up krouter_ask)",
    "fast_2b": "local_gate: fast-path skipped {model} (exact keyword/title match across {n} active page(s), kept {kept})",
}

_STATE: dict = {}
_LOCK = threading.Lock()
_SCORES: dict[str, float] = {}
_SCORES_MAX = 20_000
_PROBE_CACHE: dict[str, tuple[float, bool]] = {}
_PROBE_TTL = 10.0

_EN_QUESTION_WORDS = re.compile(
    r"^\s*(?:what|which|who|whom|whose|when|where|why|how|is|are|was|were|do|does|did|can|could|should|would|will|has|have|had)\b",
    re.I,
)
_ZH_QUESTION_WORDS = re.compile(
    r"(?:什么|怎么|怎样|如何|为什么|为何|哪儿|哪里|哪个|哪些|是否|能不能|可不可以|要不要|有没有|多少|几|吗|呢|？|\?)"
)
_EN_SENTENCE_GLUE = frozenset(
    {"the", "a", "an", "to", "of", "in", "on", "for", "with", "that", "this", "our", "my", "we", "i"}
)


def is_keyword_query(query: str) -> bool:
    """Detect terse space-separated keyword lookups (e.g. `krouter beam 1m`, `ffmpeg 竖屏 字幕`).

    Conservative by design: natural-language questions return False so listwise QA prompts remain strict.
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
        return len(q) <= 32 and not re.search(r"[\u4e00-\u9fff]{7,}", q)
    if 2 <= len(parts) <= 6 and all(len(p) <= 28 for p in parts):
        if sum(1 for p in parts if p.lower() in _EN_SENTENCE_GLUE) >= 2:
            return False
        return True
    return False


def collect_candidates(res: dict, k: int = K) -> list[dict]:
    """Merge direct leads, associated pages, remaining hits, and `more`, deduplicated by `rel`, capped at `k`."""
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


def state_file() -> Path:
    base = Path(os.environ.get("KROUTER_STATE_DIR") or Path.home() / ".dsh-krouter")
    return base / "gate2b.json"


def _read_managed_state() -> dict:
    sf = state_file()
    if not sf.is_file():
        return {}
    try:
        return json.loads(sf.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return {}


def _write_managed_state(data: dict) -> None:
    sf = state_file()
    sf.parent.mkdir(parents=True, exist_ok=True)
    sf.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def model_dir() -> Path:
    env = os.environ.get("KROUTER_LOCAL_GATE_DIR", "").strip()
    if env:
        return Path(env).expanduser()
    base = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache")
    return base / "krouter" / "models" / MODEL_ID


def _model_files(root: Path) -> tuple[Path | None, Path | None]:
    for cand_dir in (root, root / "onnx"):
        onnx_f = cand_dir / "model_int8.onnx"
        if not onnx_f.is_file():
            onnx_f = cand_dir / "model.onnx"
        tok_f = cand_dir / "tokenizer.json"
        if onnx_f.is_file() and tok_f.is_file():
            return onnx_f, tok_f
    return None, None


def enabled() -> bool:
    return os.environ.get(SWITCH, "1").strip().lower() not in ("0", "off", "false", "no")


def gate_2b_dir() -> Path:
    env = os.environ.get("KROUTER_GATE_2B_DIR", "").strip()
    if env:
        return Path(env).expanduser()
    base = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache")
    return base / "krouter" / "models" / "krouter-gate-2b"


def _is_loopback_url(url: str) -> bool:
    try:
        parsed = urllib.parse.urlparse(url)
    except Exception:  # noqa: BLE001
        return False
    if parsed.scheme not in ("http", "https"):
        return False
    host = (parsed.hostname or "").strip().lower()
    return host in ("127.0.0.1", "localhost", "::1")


def _gate_2b_auth_headers(base_url: str) -> dict[str, str]:
    """Optional `Authorization: Bearer` header for self-hosted remote gate endpoints.

    Only attaches when `KROUTER_GATE_2B_AUTH_TOKEN` is non-empty and `base_url` is
    `https://` or loopback — never over cleartext non-loopback `http://`.
    The token value is never logged or included in error/traceback messages.
    """
    token = (os.environ.get(GATE_2B_AUTH_TOKEN_ENV) or "").strip()
    # Printable non-whitespace ASCII only (RFC 7235 b64token charset): also prevents
    # CRLF header injection from echoing raw token bytes in urllib header ValueErrors.
    if not token or any(ord(c) < 33 or ord(c) > 126 for c in token):
        return {}
    try:
        scheme = (urllib.parse.urlparse(base_url).scheme or "").lower()
    except Exception:  # noqa: BLE001
        return {}
    if scheme != "https" and not _is_loopback_url(base_url):
        return {}
    return {"Authorization": f"Bearer {token}"}


def _probe_health(base_url: str, timeout: float = 0.25) -> tuple[bool, float]:
    """Quick loopback `/health` probe with short in-process TTL cache."""
    t0 = time.perf_counter()
    try:
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        req = urllib.request.Request(f"{base_url.rstrip('/')}/health", method="GET", headers=_gate_2b_auth_headers(base_url))
        with opener.open(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            ok = resp.status == 200 and ("ok" in raw.lower() or "status" in raw.lower() or raw.strip() == "")
            return ok, (time.perf_counter() - t0) * 1000.0
    except Exception:  # noqa: BLE001
        return False, (time.perf_counter() - t0) * 1000.0


def gate_2b_health(base_url: str | None = None, *, bypass_cache: bool = False) -> tuple[bool, float]:
    url = (base_url or gate_2b_url()).strip().rstrip("/")
    if not url:
        return False, 0.0
    now = time.monotonic()
    if not bypass_cache:
        cached = _PROBE_CACHE.get(url)
        if cached and now - cached[0] < _PROBE_TTL:
            return cached[1], 0.0
    ok, ms = _probe_health(url)
    _PROBE_CACHE[url] = (now, ok)
    return ok, ms


def gate_2b_url() -> str:
    """Return configured or managed loopback URL for local `KRouter-Gate-2B` (`llama-server`), or empty string."""
    raw = os.environ.get(GATE_2B_URL_ENV, "").strip().rstrip("/")
    if raw:
        allow_remote = os.environ.get("KROUTER_GATE_2B_ALLOW_REMOTE", "").strip().lower() in ("1", "true", "on", "yes")
        if not allow_remote and not _is_loopback_url(raw):
            return ""
        return raw
    # Auto-discover managed daemon recorded by `krouter gate enable-2b`
    st = _read_managed_state()
    managed_url = str(st.get("url") or "").strip().rstrip("/")
    if managed_url and _is_loopback_url(managed_url):
        ok, _ = gate_2b_health(managed_url)
        if ok:
            return managed_url
    return ""


def gate_2b_available() -> bool:
    return enabled() and bool(gate_2b_url())


def onnx_available() -> bool:
    if not enabled():
        return False
    root = model_dir()
    key = str(root)
    if _STATE.get("checked_dir") == key and "ok" in _STATE:
        return bool(_STATE["ok"])
    onnx_f, tok_f = _model_files(root)
    ok = onnx_f is not None and tok_f is not None
    if ok:
        try:
            import numpy  # noqa: F401
            import onnxruntime  # noqa: F401
            import tokenizers  # noqa: F401
        except Exception:  # noqa: BLE001
            ok = False
    _STATE["checked_dir"] = key
    _STATE["ok"] = ok
    return ok


def available() -> bool:
    return gate_2b_available() or onnx_available()


def reset_cache() -> None:
    """Clear lazy session/availability cache (used in tests or after `fetch`)."""
    with _LOCK:
        _STATE.clear()
        _SCORES.clear()
        _PROBE_CACHE.clear()


def _int_env(name: str, default: int) -> int:
    raw = os.environ.get(name, "").strip()
    if not raw:
        return default
    try:
        return max(1, int(raw))
    except ValueError:
        return default


def _gate_2b_profile() -> str:
    """Active hardware profile: `'cpu'` (compact K=3, 240 chars, weak-tail prune) or `'default'`."""
    env_p = os.environ.get("KROUTER_GATE_2B_PROFILE", "").strip().lower()
    if env_p in ("cpu", "compact"):
        return "cpu"
    if env_p in ("default", "gpu", "full"):
        return "default"
    st = _read_managed_state()
    st_profile = str(st.get("profile") or "").strip().lower()
    if st_profile == "cpu":
        raw_url = os.environ.get(GATE_2B_URL_ENV, "").strip().rstrip("/")
        st_url = str(st.get("url") or "").strip().rstrip("/")
        if not raw_url or raw_url == st_url:
            return "cpu"
    return "default"


def _gate_2b_k() -> int:
    """Candidate count sent to `KRouter-Gate-2B` (default 5; 3 in `--cpu` profile; overridable via `KROUTER_LOCAL_GATE_K`)."""
    default_k = GATE_2B_CPU_K if _gate_2b_profile() == "cpu" else K
    return min(10, _int_env("KROUTER_LOCAL_GATE_K", default_k))


def _gate_2b_max_chars() -> int:
    """Max snippet chars per candidate passed to `KRouter-Gate-2B` (`KROUTER_GATE_2B_MAX_CHARS`, default 440; 240 in `--cpu`)."""
    default_chars = GATE_2B_CPU_MAX_CHARS if _gate_2b_profile() == "cpu" else GATE_2B_MAX_BODY_CHARS
    return max(80, min(2000, _int_env("KROUTER_GATE_2B_MAX_CHARS", default_chars)))


def _gate_2b_prune_ratio() -> float:
    """Relative BM25 tail-pruning floor (`KROUTER_GATE_2B_PRUNE_RATIO`, default 0.0; 0.35 in `--cpu` profile)."""
    raw = os.environ.get("KROUTER_GATE_2B_PRUNE_RATIO", "").strip()
    if raw:
        try:
            return max(0.0, min(0.95, float(raw)))
        except ValueError:
            return 0.0
    return GATE_2B_CPU_PRUNE_RATIO if _gate_2b_profile() == "cpu" else 0.0


def _prune_weak_tail(
    live_items: list[tuple[dict, str, int]],
    res: dict,
) -> list[tuple[dict, str, int]]:
    """Drop low-scoring lexical tail candidates (index >= 2) to trim CPU prefill tokens without hurting top-2 or semantic/assoc leads."""
    ratio = _gate_2b_prune_ratio()
    if ratio <= 0.0 or len(live_items) <= 2:
        return live_items
    s1 = float(live_items[0][0].get("score") or 0.0)
    if s1 <= 0.0:
        return live_items
    floor = s1 * ratio
    assoc_rels = {a.get("rel") for a in (res.get("assoc") or ()) if a.get("rel")}
    kept = list(live_items[:2])
    for item in live_items[2:]:
        h = item[0]
        rel = h.get("rel")
        if rel in assoc_rels or h.get("semantic") or h.get("from_semantic") or h.get("source") == "semantic":
            kept.append(item)
            continue
        sc = float(h.get("score") or 0.0)
        if sc <= 0.0 or sc >= floor:
            kept.append(item)
    return kept


def _gate_2b_ctx(override: int | None = None) -> int:
    """Context window for `llama-server` (`KROUTER_GATE_2B_CTX`, default 4096; set 2048 for 4 GB GPUs)."""
    val = override if override is not None else _int_env("KROUTER_GATE_2B_CTX", 4096)
    return max(1024, min(16384, int(val)))


def _gate_2b_cache_reuse() -> int:
    """KV prefix cache reuse threshold in tokens (`KROUTER_GATE_2B_CACHE_REUSE`, default 256; 0 disables)."""
    raw = os.environ.get("KROUTER_GATE_2B_CACHE_REUSE", "").strip()
    if not raw:
        return 256
    try:
        return max(0, int(raw))
    except ValueError:
        return 256


def _gate_2b_parallel(override: int | None = None) -> int | None:
    """Optional `llama-server -np` slot count (`KROUTER_GATE_2B_PARALLEL`; set 1 for 4 GB GPUs / Vulkan)."""
    if override is not None:
        return max(1, int(override))
    raw = os.environ.get("KROUTER_GATE_2B_PARALLEL", "").strip()
    if not raw:
        return None
    try:
        return max(1, int(raw))
    except ValueError:
        return None


def _fast_path_keyword_pick(
    q_clean: str,
    live_items: list[tuple[dict, str, int]],
    res: dict,
) -> dict | None:
    """Safe zero-latency fast path for terse keyword lookups with an unambiguous active title/BM25 winner.

    Only called when `is_keyword_query(q_clean)` is True (never for natural-language questions), preserving
    100% strict refusal on QA benchmarks (`heldout3`, `entity_isolation`, `LongMemEval`, etc.).
    """
    if os.environ.get("KROUTER_GATE_2B_FAST_PATH", "1").strip().lower() in ("0", "off", "false", "no"):
        return None
    if not live_items:
        return None
    q_terms = list(dict.fromkeys(re.findall(r"[a-z0-9_]{2,}|[\u4e00-\u9fff]{2,}", q_clean.lower())))
    if not q_terms:
        return None

    def _title_hay(hit: dict) -> str:
        rel = hit.get("rel") or ""
        return f"{hit.get('title') or ''} {Path(rel).stem}".lower()

    top1_hit = live_items[0][0]
    top1_hay = _title_hay(top1_hit)
    top1_all = all(t in top1_hay for t in q_terms)
    top2_all = len(live_items) > 1 and all(t in _title_hay(live_items[1][0]) for t in q_terms)

    # 1. Unique full-term title/filename match
    if top1_all and not top2_all:
        return top1_hit

    # 2. Dominant BM25 lead with title overlap and strong-term support
    if len(q_clean.strip()) >= 3 and (res.get("strong") or 0) >= 1 and any(t in top1_hay for t in q_terms):
        s1 = float(top1_hit.get("score") or 0.0)
        if len(live_items) == 1 and s1 > 0.0:
            return top1_hit
        if len(live_items) > 1 and not top2_all:
            s2 = float(live_items[1][0].get("score") or 0.0)
            if s1 > 0.0 and s1 >= 2.2 * max(s2, 1e-6):
                return top1_hit
    return None


def _build_server_cmd(
    server_bin: str,
    base_path: Path,
    lora_path: Path,
    *,
    port: int = GATE_2B_DEFAULT_PORT,
    scale: float = GATE_2B_SCALE,
    host: str | None = None,
    ctx: int | None = None,
    parallel: int | None = None,
    relative_lora: bool = False,
) -> list[str]:
    """Construct the `llama-server` command for `KRouter-Gate-2B`.

    When `relative_lora=True` (or when `lora_path` contains a colon such as a
    Windows drive letter `C:\\...`), pass only the adapter filename to
    `--lora-scaled` so `llama-server`'s `FNAME:SCALE` parser never splits on
    the drive-letter colon; callers launch the process with `cwd=lora_path.parent`.
    """
    bind_host = (host or os.environ.get("KROUTER_GATE_2B_HOST", "").strip() or "127.0.0.1")
    ctx_val = _gate_2b_ctx(ctx)
    reuse = _gate_2b_cache_reuse()
    np_val = _gate_2b_parallel(parallel)
    lora_str = str(lora_path)
    lora_basename = lora_str.replace("\\", "/").rsplit("/", 1)[-1]
    lora_arg = lora_basename if (relative_lora or ":" in lora_str) else lora_str
    cmd = [
        server_bin,
        "-m", str(base_path),
        "--lora-scaled", f"{lora_arg}:{scale}",
        "-ngl", "99", "-fa", "on", "-ctk", "q8_0", "-ctv", "q8_0",
        "-c", str(ctx_val),
    ]
    if reuse > 0:
        cmd.extend(["--cache-reuse", str(reuse)])
    if np_val is not None:
        cmd.extend(["-np", str(np_val)])
    cmd.extend([
        "--reasoning", "off",
        "--host", bind_host, "--port", str(port),
    ])
    return cmd


def _float_env(name: str, default: float) -> float:
    raw = os.environ.get(name, "").strip()
    if not raw:
        return default
    try:
        return max(0.0, min(1.0, float(raw)))
    except ValueError:
        return default


def _sigmoid(x: float) -> float:
    return 1.0 / (1.0 + math.exp(-x)) if x >= 0 else math.exp(x) / (1.0 + math.exp(x))


def _load_engine() -> tuple[object, object, set[str]]:
    root = model_dir()
    key = str(root)
    with _LOCK:
        if _STATE.get("loaded_dir") == key and "sess" in _STATE:
            return _STATE["sess"], _STATE["tok"], _STATE["inputs"]
        import onnxruntime as ort
        from tokenizers import Tokenizer

        onnx_f, tok_f = _model_files(root)
        if onnx_f is None or tok_f is None:
            raise FileNotFoundError(f"local_gate model files not found in {root}")
        tok = Tokenizer.from_file(str(tok_f))
        tok.enable_truncation(max_length=MAX_LENGTH)
        tok.enable_padding(pad_id=1, pad_token="<pad>")

        opts = ort.SessionOptions()
        threads = os.environ.get("KROUTER_LOCAL_GATE_THREADS", "").strip()
        opts.intra_op_num_threads = max(1, int(threads)) if threads.isdigit() else min(4, os.cpu_count() or 2)
        opts.inter_op_num_threads = 1
        sess = ort.InferenceSession(str(onnx_f), sess_options=opts, providers=["CPUExecutionProvider"])
        inputs = {inp.name for inp in sess.get_inputs()}
        _STATE["loaded_dir"] = key
        _STATE["sess"] = sess
        _STATE["tok"] = tok
        _STATE["inputs"] = inputs
        return sess, tok, inputs


def score_pairs(pairs: list[tuple[str, str]]) -> list[float]:
    """Legacy ONNX scorer retained for backward compatibility."""
    if not pairs:
        return []
    import numpy as np

    sess, tok, input_names = _load_engine()
    results: list[float | None] = [None] * len(pairs)
    todo_idx: list[int] = []
    todo_pairs: list[tuple[str, str]] = []
    todo_keys: list[str] = []

    for i, (q, p) in enumerate(pairs):
        ck = hashlib.blake2b(f"{q}\x00{p}".encode("utf-8", errors="replace"), digest_size=16).hexdigest()
        hit = _SCORES.get(ck)
        if hit is not None:
            results[i] = hit
        else:
            todo_idx.append(i)
            todo_pairs.append((q, p))
            todo_keys.append(ck)

    if todo_pairs:
        encs = tok.encode_batch(todo_pairs)
        input_ids = np.array([e.ids for e in encs], dtype=np.int64)
        attention_mask = np.array([e.attention_mask for e in encs], dtype=np.int64)
        feed = {"input_ids": input_ids, "attention_mask": attention_mask}
        if "token_type_ids" in input_names:
            feed["token_type_ids"] = np.zeros_like(input_ids, dtype=np.int64)
        logits = sess.run(None, feed)[0].reshape(-1)
        for i, ck, z in zip(todo_idx, todo_keys, logits):
            prob = _sigmoid(float(z))
            results[i] = prob
            if len(_SCORES) >= _SCORES_MAX:
                _SCORES.clear()
            _SCORES[ck] = prob

    return [float(r) for r in results]


_SNIPPET_STOP = frozenset({
    "what", "when", "where", "which", "who", "whom", "whose", "why", "how",
    "did", "does", "do", "was", "were", "are", "is", "the", "and", "for",
    "with", "that", "this", "from", "have", "has", "had", "you", "your",
    "our", "their", "about", "into", "last", "many", "much", "name", "type",
    "kind", "can", "could", "would", "should", "will", "not", "been", "being",
})


_SNIPPET_STOP_ZH = frozenset({
    "什么", "时候", "怎么", "怎样", "如何", "可以", "能否", "是否", "多少",
    "哪个", "哪些", "请问", "一下", "应该", "需要", "我们", "你们", "他们",
    "现在", "目前", "还是", "就是", "不是", "已经", "有没有", "的话",
})


def _query_focused_snippet(clean: str, query: str, max_chars: int) -> str:
    """Return a `max_chars` window centered on the densest query-term match for long pages.

    Short pages (`len(clean) <= max_chars`) are returned completely unchanged.
    Splits unspaced CJK runs into overlapping bigrams so Chinese natural questions
    focus accurately on tail sections of long Markdown notes.
    """
    if len(clean) <= max_chars or not query:
        return clean[:max_chars]
    terms: list[str] = []
    for tok in re.findall(r"[A-Za-z0-9_]{2,}|[\u4e00-\u9fff]{2,}", query):
        low_tok = tok.lower()
        if "\u4e00" <= low_tok[0] <= "\u9fff":
            if len(low_tok) <= 4 and low_tok not in _SNIPPET_STOP_ZH:
                terms.append(low_tok)
            for i in range(len(low_tok) - 1):
                bg = low_tok[i:i + 2]
                if bg not in _SNIPPET_STOP_ZH:
                    terms.append(bg)
        elif low_tok not in _SNIPPET_STOP:
            terms.append(low_tok)
    terms = list(dict.fromkeys(terms))
    if not terms:
        return clean[:max_chars]
    low = clean.lower()
    best_pos, best_score = 0, 0.0
    step = max(60, max_chars // 4)
    limit = max(1, len(clean) - max_chars + 1)
    positions = list(range(0, limit, step))
    if positions[-1] != limit - 1:
        positions.append(limit - 1)
    for pos in positions:
        seg = low[pos:pos + max_chars]
        uniq = sum(1 for t in terms if t in seg)
        if uniq == 0:
            continue
        cnt = sum(min(3, seg.count(t)) for t in terms)
        sc = uniq * 3.0 + cnt * 0.5
        if sc > best_score:
            best_score, best_pos = sc, pos
    if best_score <= 0.0:
        return clean[:max_chars]
    # Re-center the window around the matched terms inside the winning span so answers near the edge aren't clipped.
    win_low = low[best_pos:best_pos + max_chars]
    hit_starts = [win_low.find(t) for t in terms if t in win_low]
    if hit_starts:
        first_h = best_pos + min(hit_starts)
        last_h = best_pos + max(win_low.rfind(t) + len(t) for t in terms if t in win_low)
        mid = (first_h + last_h) // 2
        start = max(0, min(len(clean) - max_chars, mid - max_chars // 2))
    else:
        start = best_pos
    if start > 0 and start < len(clean) - max_chars:
        sp_idx = clean.rfind(" ", max(0, start - 32), start)
        if sp_idx != -1:
            start = sp_idx + 1
    out = clean[start:start + max_chars]
    return ("..." + out) if start > 0 else out


def _safe_vault_file(vault: Path, rel: str) -> Path | None:
    """Resolve `rel` strictly inside `vault` (blocks `..` traversal, absolute paths, and out-of-vault symlinks)."""
    if not rel or "\x00" in rel:
        return None
    p_rel = Path(rel)
    if p_rel.is_absolute():
        return None
    try:
        root = vault.resolve()
        target = (vault / p_rel).resolve()
        if not target.is_relative_to(root):
            return None
        return target if target.is_file() else None
    except OSError:
        return None


def format_passage(vault: Path, rel: str, max_chars: int = MAX_BODY_CHARS, query: str = "") -> tuple[str, bool]:
    """Format one vault page as `[status] [Date: YYYY-MM-DD] <title>: <body>` (redacted, secret-safe, vault-confined)."""
    import recall_index as ri
    import rerank
    import zones

    target = _safe_vault_file(vault, rel)
    if target is None:
        raise ValueError(f"Refusing path outside vault: {rel}")
    raw = target.read_text(encoding="utf-8", errors="replace")
    fm, body = ri.split_frontmatter(raw)
    status = str(fm.get("status") or "active").strip().lower()
    is_stale = status in (ri.DEAD_STATUS | {"dead"})
    title = re.sub(r"\s+", " ", str(fm.get("title") or Path(rel).stem)).strip()
    page_date = rerank.page_date(rel, raw) or ""
    if ri.is_secret_page(zones.canon(vault, rel), fm):
        text = SECRET
    else:
        clean = " ".join(ri.redact(body.strip()).split())
        text = _query_focused_snippet(clean, query, max_chars)
    head = f"[{status}] [Date: {page_date}] {title}: " if page_date else f"[{status}] {title}: "
    return head + text, is_stale


def select_hits(
    hits: list[dict],
    scores: list[float],
    threshold: float = THRESHOLD,
    page_threshold: float = PAGE_THRESHOLD,
) -> tuple[float, list[dict]]:
    """Filter and rank candidates by calibrated local gate probability."""
    if not hits or not scores:
        return 0.0, []
    best = max(scores)
    if best < threshold:
        return best, []
    floor = min(threshold, page_threshold) if page_threshold > 0 else threshold
    kept = [h for h, s in sorted(zip(hits, scores), key=lambda x: -x[1]) if s >= floor]
    if not kept:
        best_i = max(range(len(scores)), key=lambda i: scores[i])
        kept = [hits[best_i]]
    return best, kept


def parse_gate_2b_choice(text: str, max_n: int) -> int:
    clean = re.sub(r"<thought>.*?</thought>", "", text or "", flags=re.S).strip()
    m = re.search(r"\b(\d+)\b", clean)
    if not m:
        return 0
    val = int(m.group(1))
    return val if 0 <= val <= max_n else 0


def call_gate_2b(base_url: str, prompt: str, timeout: float = GATE_2B_TIMEOUT) -> str:
    """Call a local loopback OpenAI-compatible `llama-server` endpoint hosting `KRouter-Gate-2B`."""
    payload = {
        "model": GATE_2B_MODEL_ID,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.0,
        "max_tokens": 4,
        "chat_template_kwargs": {"enable_thinking": False},
    }
    raw = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        f"{base_url.rstrip('/')}/v1/chat/completions",
        data=raw,
        headers={"Content-Type": "application/json", **_gate_2b_auth_headers(base_url)},
        method="POST",
    )
    # Bypass system HTTP proxies for local loopback requests
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({})) if _is_loopback_url(base_url) else urllib.request.build_opener()
    with opener.open(req, timeout=timeout) as resp:
        body = json.loads(resp.read().decode("utf-8"))
    return (((body.get("choices") or [{}])[0].get("message") or {}).get("content") or "").strip()


def call_gate_2b_probs(
    base_url: str,
    prompt: str,
    max_n: int,
    timeout: float = GATE_2B_HOOK_TIMEOUT,
) -> tuple[str, dict[int, float]]:
    """Call `KRouter-Gate-2B` requesting top-token logprobs for calibrated hook thresholding.

    Falls back gracefully to empty `probs` if an OpenAI-compatible server omits `logprobs`.
    """
    payload = {
        "model": GATE_2B_MODEL_ID,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.0,
        "max_tokens": 2,
        "logprobs": True,
        "top_logprobs": min(10, max(6, max_n + 2)),
        "chat_template_kwargs": {"enable_thinking": False},
    }
    raw = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        f"{base_url.rstrip('/')}/v1/chat/completions",
        data=raw,
        headers={"Content-Type": "application/json", **_gate_2b_auth_headers(base_url)},
        method="POST",
    )
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({})) if _is_loopback_url(base_url) else urllib.request.build_opener()
    with opener.open(req, timeout=timeout) as resp:
        body = json.loads(resp.read().decode("utf-8"))
    choice0 = (body.get("choices") or [{}])[0]
    txt = ((choice0.get("message") or {}).get("content") or "").strip()
    probs: dict[int, float] = {}
    lp_content = ((choice0.get("logprobs") or {}).get("content") or [])
    if lp_content:
        for entry in (lp_content[0].get("top_logprobs") or []):
            tok = (entry.get("token") or "").strip()
            if tok.isdigit():
                val = int(tok)
                if 0 <= val <= max_n:
                    try:
                        p = math.exp(float(entry.get("logprob")))
                    except (TypeError, ValueError):
                        continue
                    if p > probs.get(val, 0.0):
                        probs[val] = p
    return txt, probs


def call_gate_2b_verify(
    base_url: str,
    prompt: str,
    timeout: float = GATE_2B_TIMEOUT,
    max_tokens: int = 140,
) -> str:
    """Single-page second-pass fact-existence verifier using the same local `KRouter-Gate-2B` endpoint."""
    payload = {
        "model": GATE_2B_MODEL_ID,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.0,
        "max_tokens": max_tokens,
        "chat_template_kwargs": {"enable_thinking": False},
    }
    raw = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        f"{base_url.rstrip('/')}/v1/chat/completions",
        data=raw,
        headers={"Content-Type": "application/json", **_gate_2b_auth_headers(base_url)},
        method="POST",
    )
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({})) if _is_loopback_url(base_url) else urllib.request.build_opener()
    with opener.open(req, timeout=timeout) as resp:
        body = json.loads(resp.read().decode("utf-8"))
    return (((body.get("choices") or [{}])[0].get("message") or {}).get("content") or "").strip()


def parse_gate_2b_verify(text: str) -> bool | None:
    """Parse `Same Entity` and `VERDICT: ANSWERED/MISSING` (or YES/NO) from verifier output."""
    clean = re.sub(r"<thought>.*?</thought>", "", text or "", flags=re.S).strip()
    if not clean:
        return None
    ent = re.findall(r"Same\s+Entity\s*[:：]\s*(YES|NO)\b", clean, flags=re.I)
    if ent and ent[-1].upper() == "NO":
        return False
    matches = re.findall(r"VERDICT\s*[:：]\s*(ANSWERED|MISSING|YES|NO)\b", clean, flags=re.I)
    if matches:
        return matches[-1].upper() in ("ANSWERED", "YES")
    tail = clean.splitlines()[-1].strip().rstrip(".").upper()
    if tail in ("ANSWERED", "MISSING", "YES", "NO"):
        return tail in ("ANSWERED", "YES")
    return None


def _gate_2b_verify_enabled() -> bool:
    """Whether to run the optional second-pass 140-token fact-existence verifier after Step-1 Listwise.

    Opt-in (`KROUTER_GATE_2B_VERIFY=1`) by default so normal lookups preserve Step-1's ~446 ms p50 latency
    and registered `heldout3` / `paraphrase_probe` / `entity_isolation` accuracy without 3-5x latency regression.
    """
    raw = os.environ.get("KROUTER_GATE_2B_VERIFY", "").strip().lower()
    return raw in ("1", "true", "on", "yes")


def _passage_date_ym(passage: str) -> tuple[int, int] | None:
    m = re.search(r"\[Date:\s*(20\d{2})-(\d{2})", passage or "")
    if not m:
        return None
    return (int(m.group(1)), int(m.group(2)))


def _format_verify_note(
    vault: Path,
    rel: str,
    max_chars: int,
    query: str,
    history_mode: bool,
) -> tuple[str, bool]:
    """Format one note cleanly for Step-2 verification (avoiding Listwise `[active]` prefix bias).

    Returns `(formatted_note, seen_full_page)`.
    """
    import recall_index as ri
    import rerank
    import zones

    target = _safe_vault_file(vault, rel)
    if target is None:
        raise ValueError(f"Refusing path outside vault: {rel}")
    raw = target.read_text(encoding="utf-8", errors="replace")
    fm, body = ri.split_frontmatter(raw)
    status = str(fm.get("status") or "active").strip().lower()
    is_stale = status in (ri.DEAD_STATUS | {"dead"})
    title = re.sub(r"\s+", " ", str(fm.get("title") or Path(rel).stem)).strip()
    page_date = rerank.page_date(rel, raw) or "unknown"
    status_label = "historical (earlier/superseded record)" if (is_stale and history_mode) else status
    if ri.is_secret_page(zones.canon(vault, rel), fm):
        text = SECRET
        seen_full = True
    else:
        clean = " ".join(ri.redact(body.strip()).split())
        seen_full = len(clean) <= max_chars
        text = clean if seen_full else _query_focused_snippet(clean, query, max_chars)
    note = f"Title: {title}\nDate: {page_date}\nStatus: {status_label}\nContent:\n{text}"
    return note, seen_full


def _decide_gate_2b(vault: Path, query: str, scope: str = "", precomputed_res: dict | None = None) -> dict | None:
    """Score active top-K candidates in one Listwise pass with local `KRouter-Gate-2B`."""
    base_url = gate_2b_url()
    if not base_url:
        return None
    import recall_index as ri
    import rerank

    k = _gate_2b_k()
    long_doc_bytes = max(400, _int_env("KROUTER_GATE_2B_LONG_DOC_BYTES", 1200))
    long_pages = max(1, _int_env("KROUTER_GATE_2B_LONG_PAGES", 5))
    long_pages_wide = max(long_pages, min(12, _int_env("KROUTER_GATE_2B_LONG_PAGES_WIDE", 8)))
    try:
        timeout = max(0.5, float(os.environ.get("KROUTER_GATE_2B_TIMEOUT", "") or GATE_2B_TIMEOUT))
    except ValueError:
        timeout = GATE_2B_TIMEOUT

    wide_limit = max(k * 3, long_pages_wide, ri.PAGES, 15)
    if precomputed_res is not None:
        res = precomputed_res
    else:
        with rerank.limits(off=True):
            res = ri.recall(vault, query, scope, limit=wide_limit, gate=False, assoc=True)
    wide_hits = collect_candidates(res, wide_limit)

    q_clean = ri.redact(query.strip())
    history_mode = ri.is_pure_history_query(q_clean) or ri.include_history()
    max_chars = _gate_2b_max_chars()
    formatted_all: list[tuple[dict, str, bool, int]] = []
    for h in wide_hits:
        rel = h.get("rel")
        target = _safe_vault_file(vault, rel or "")
        if target is None:
            continue
        passage, is_stale = format_passage(vault, rel, max_chars=max_chars, query=q_clean)
        try:
            body_len = target.stat().st_size
        except OSError:
            body_len = len(passage)
        formatted_all.append((h, passage, is_stale, body_len))

    # Date-aware history trigger: if query names an explicit (year, month) strictly earlier than an
    # active candidate's date and a superseded/archived record exists in the wide pool, treat as historical
    # (unless the query explicitly asks for the current/latest rule or successor).
    if not history_mode and not ri.is_current_or_successor_query(q_clean):
        q_ym = ri.extract_query_ym(q_clean)
        if q_ym is not None and any(stale for _, _, stale, _ in formatted_all):
            active_yms = [
                ym for _, passage, stale, _ in formatted_all[:k]
                if not stale and (ym := _passage_date_ym(passage)) is not None
            ]
            if any(ym > q_ym for ym in active_yms):
                history_mode = True

    live_items: list[tuple[dict, str, int]] = []
    stale_rels: set[str] = set()
    if history_mode:
        # In history mode, superseded/archived pages are heavily down-weighted in Layer 1 (TIER_BOOST["dead"]=0.25),
        # so explicitly pull up to 3 top historical candidates from the wide pool into the Top-K window alongside
        # top active candidates.
        hist_entries = [
            (h, re.sub(r"^\[[^\]]+\]", "[historical]", passage, count=1), body_len)
            for h, passage, is_stale, body_len in formatted_all
            if is_stale
        ]
        active_entries = [
            (h, passage, body_len)
            for h, passage, is_stale, body_len in formatted_all
            if not is_stale
        ]
        take_hist = hist_entries[: min(3, k)]
        take_active = active_entries[: max(0, k - len(take_hist))]
        for h, passage, body_len in take_hist:
            if h.get("rel"):
                stale_rels.add(h["rel"])
            live_items.append((h, passage, body_len))
        live_items.extend(take_active)
    else:
        for h, passage, is_stale, body_len in formatted_all[:k]:
            if is_stale:
                continue
            live_items.append((h, passage, body_len))

    if not live_items:
        return {
            **res,
            "hits": [],
            "more": [],
            "assoc": [],
            "confidence": "none",
            "judged": "none",
            "local_gate_backend": GATE_2B_MODEL_ID,
            "judge_note": NOTE["none_2b"].format(model=GATE_2B_MODEL_ID, n=0),
        }

    live_items = _prune_weak_tail(live_items, res)
    keyword_mode = is_keyword_query(q_clean)
    if keyword_mode:
        fast_picked = _fast_path_keyword_pick(q_clean, live_items, res)
        if fast_picked is not None:
            selected = [fast_picked] + [h for h, _, _ in live_items if h is not fast_picked][:2]
            return {
                **res,
                "hits": selected,
                "more": [],
                "assoc": [],
                "conflict": [],
                "confidence": "high",
                "judged": "picked",
                "local_gate_backend": GATE_2B_MODEL_ID,
                "judge_note": NOTE["fast_2b"].format(
                    model=GATE_2B_MODEL_ID, n=len(live_items), kept=len(selected)
                ),
            }
    cand_block = "\n".join(f"[{i}] {txt}" for i, (_, txt, _) in enumerate(live_items, 1))
    if history_mode:
        tmpl = GATE_2B_HISTORY_PROMPT
    elif keyword_mode:
        tmpl = GATE_2B_KEYWORD_PROMPT
    else:
        tmpl = GATE_2B_LISTWISE_PROMPT
    prompt = tmpl.format(n=len(live_items), q=q_clean, cands=cand_block)

    try:
        raw_out = call_gate_2b(base_url, prompt, timeout=timeout)
    except Exception:  # noqa: BLE001  服务未启动或超时时静默回退
        return None

    choice = parse_gate_2b_choice(raw_out, len(live_items))
    strict_long = os.environ.get("KROUTER_GATE_2B_STRICT_LONG", "").strip().lower() in ("1", "true", "on", "yes")

    def _wide_active_pool(primary: dict | None, target_n: int, *, chronological: bool = False) -> list[dict]:
        """Collect up to `target_n` active pages from full recall pool without adding any Gate-2B latency."""
        out: list[dict] = []
        seen_rels: set[str] = set()
        if primary is not None and primary.get("rel"):
            out.append(primary)
            seen_rels.add(primary["rel"])
        for h, _, _ in live_items:
            rel = h.get("rel")
            if rel and rel not in seen_rels:
                out.append(h)
                seen_rels.add(rel)
                if len(out) >= target_n:
                    break
        if len(out) < target_n:
            for h in collect_candidates(res, max(target_n + 4, 12)):
                rel = h.get("rel")
                if not rel or rel in seen_rels:
                    continue
                if str(h.get("status") or "").lower() in (ri.DEAD_STATUS | {"dead"}):
                    continue
                if _safe_vault_file(vault, rel) is None:
                    continue
                out.append(h)
                seen_rels.add(rel)
                if len(out) >= target_n:
                    break
        if chronological and len(out) > 1:
            try:
                import multihop

                out = multihop.sort_chronologically(vault, out)
            except Exception:  # noqa: BLE001
                pass
        return out

    try:
        import multihop as _mh

        is_wide_q = _mh.is_multihop_query(q_clean) or _mh.is_preference_query(q_clean)
        is_chrono_q = _mh.is_timeline_query(q_clean)
    except Exception:  # noqa: BLE001
        is_wide_q = False
        is_chrono_q = False

    verify_chars = max(3200, max_chars)

    def _verify_one(hit_item: dict) -> tuple[bool | None, bool]:
        rel = hit_item.get("rel") or ""
        try:
            v_note, seen_full = _format_verify_note(vault, rel, verify_chars, q_clean, history_mode)
        except Exception:  # noqa: BLE001
            return None, False
        v_tmpl = GATE_2B_VERIFY_HISTORY_PROMPT if history_mode else GATE_2B_VERIFY_PROMPT
        v_prompt = v_tmpl.format(q=q_clean, note=v_note)
        try:
            v_raw = call_gate_2b_verify(base_url, v_prompt, timeout=timeout)
        except Exception:  # noqa: BLE001  mock/网络异常时保守放行 Step 1 结果
            return None, seen_full
        return parse_gate_2b_verify(v_raw), seen_full

    if choice == 0:
        long_cnt_top3 = sum(1 for _, _, bl in live_items[:3] if bl >= long_doc_bytes)
        has_long_top = (live_items[0][2] >= long_doc_bytes) or (long_cnt_top3 >= 2)
        if has_long_top and not strict_long:
            # Distinguish medium-length Markdown notes (<= verify_chars, fully readable in one Step-2 pass)
            # from huge multi-turn chat transcripts (> verify_chars) that genuinely need Route-A soft fallback.
            if not keyword_mode and _gate_2b_verify_enabled():
                top_long = next((h for h, _, bl in live_items[:3] if bl >= long_doc_bytes), live_items[0][0])
                v_ok, seen_full = _verify_one(top_long)
                if seen_full and v_ok is True:
                    return {
                        **res,
                        "hits": [top_long],
                        "more": [],
                        "assoc": [],
                        "conflict": [],
                        "confidence": "high",
                        "judged": "picked",
                        "local_gate_backend": GATE_2B_MODEL_ID,
                        "judge_note": NOTE["picked_2b"].format(
                            model=GATE_2B_MODEL_ID, n=len(live_items), kept=1
                        ),
                    }
                if seen_full and v_ok is False:
                    return {
                        **res,
                        "hits": [],
                        "more": [],
                        "assoc": [],
                        "confidence": "none",
                        "judged": "none",
                        "local_gate_backend": GATE_2B_MODEL_ID,
                        "judge_note": NOTE["verify_none_2b"].format(model=GATE_2B_MODEL_ID),
                    }
            target_n = long_pages_wide if is_wide_q else long_pages
            soft_hits = _wide_active_pool(None, target_n, chronological=is_chrono_q)
            return {
                **res,
                "hits": soft_hits,
                "more": [],
                "assoc": [],
                "conflict": [],
                "confidence": "related",
                "judged": "related",
                "local_gate_backend": GATE_2B_MODEL_ID,
                "judge_note": NOTE["related_2b"].format(
                    model=GATE_2B_MODEL_ID, n=len(live_items), kept=len(soft_hits)
                ),
            }
        return {
            **res,
            "hits": [],
            "more": [],
            "assoc": [],
            "confidence": "none",
            "judged": "none",
            "local_gate_backend": GATE_2B_MODEL_ID,
            "judge_note": NOTE["none_2b"].format(model=GATE_2B_MODEL_ID, n=len(live_items)),
        }

    picked, picked_passage, picked_len = live_items[choice - 1]

    if not keyword_mode and _gate_2b_verify_enabled():
        verdict, seen_full = _verify_one(picked)
        if verdict is False:
            # In history mode, if Step 1 picked a newer active page and verifier rejected it,
            # give the top [historical] candidate one verification chance before refusing.
            rescued = None
            if history_mode and (picked.get("rel") not in stale_rels):
                for alt_h, _, alt_len in live_items:
                    if alt_h.get("rel") in stale_rels:
                        alt_v, _ = _verify_one(alt_h)
                        if alt_v is True:
                            rescued = (alt_h, alt_len)
                        break
            if rescued is not None:
                picked, picked_len = rescued
            elif not seen_full and picked_len >= long_doc_bytes and not strict_long:
                target_n = long_pages_wide if is_wide_q else long_pages
                soft_hits = _wide_active_pool(picked, target_n, chronological=is_chrono_q)
                return {
                    **res,
                    "hits": soft_hits,
                    "more": [],
                    "assoc": [],
                    "conflict": [],
                    "confidence": "related",
                    "judged": "related",
                    "local_gate_backend": GATE_2B_MODEL_ID,
                    "judge_note": NOTE["related_2b"].format(
                        model=GATE_2B_MODEL_ID, n=len(live_items), kept=len(soft_hits)
                    ),
                }
            else:
                return {
                    **res,
                    "hits": [],
                    "more": [],
                    "assoc": [],
                    "confidence": "none",
                    "judged": "none",
                    "local_gate_backend": GATE_2B_MODEL_ID,
                    "judge_note": NOTE["verify_none_2b"].format(model=GATE_2B_MODEL_ID),
                }

    if keyword_mode:
        selected = [picked] + [h for h, _, _ in live_items if h is not picked][:2]
    elif picked_len >= long_doc_bytes and long_pages > 1:
        target_n = long_pages_wide if is_wide_q else long_pages
        selected = _wide_active_pool(picked, target_n, chronological=is_chrono_q)
    else:
        selected = [picked]
    return {
        **res,
        "hits": selected,
        "more": [],
        "assoc": [],
        "conflict": [],
        "confidence": "high",
        "judged": "picked",
        "local_gate_backend": GATE_2B_MODEL_ID,
        "judge_note": NOTE["picked_2b"].format(model=GATE_2B_MODEL_ID, n=len(live_items), kept=len(selected)),
    }


def decide_hook_2b(vault: Path, text: str, today=None) -> list[dict] | None:
    """100% offline per-message subconscious hook judge powered by `KRouter-Gate-2B`.

    Returns:
    - `None` when Gate-2B is disabled, unavailable, or errors out.
    - `[]` when no active candidates match or Gate-2B judges the message unrelated (stay quiet).
    - `[hit]` (route `gate_2b`) when an active rule clearly applies to the message.
    """
    if not gate_2b_available():
        return None
    base_url = gate_2b_url()
    if not base_url:
        return None
    from datetime import date
    import recall_index as ri
    import recollect

    today = today or date.today()
    said = recollect.prose(text)
    if not said or len(said.strip()) < 4:
        return []
    k = min(_gate_2b_k(), recollect.JUDGE_K)
    cands_pool = recollect.candidates(vault, said, set(), max(10, k * 2), today)
    if not cands_pool:
        return []
    # Prefer same-language candidates; avoid diluting with cross-lingual lookalikes when >= 2 same-language exist
    q_has_zh = bool(re.search(r"[\u4e00-\u9fff]", said))
    same_lang = [c for c in cands_pool if bool(re.search(r"[\u4e00-\u9fff]", (c.get("title") or "") + " " + (c.get("real") or ""))) == q_has_zh]
    other_lang = [c for c in cands_pool if c not in same_lang]
    cands = same_lang[:k] if len(same_lang) >= 2 else (same_lang + other_lang)[:k]

    max_chars = _gate_2b_max_chars()
    live_cands: list[tuple[dict, str]] = []
    for c in cands:
        rel = c.get("real") or ""
        if _safe_vault_file(vault, rel) is None:
            continue
        passage, is_stale = format_passage(vault, rel, max_chars=max_chars, query=said)
        if is_stale:
            continue
        live_cands.append((c, passage))
    if not live_cands:
        return []

    q_clean = ri.redact(said.strip())
    cand_block = "\n".join(f"[{i}] {txt}" for i, (_, txt) in enumerate(live_cands, 1))
    prompt = GATE_2B_HOOK_PROMPT.format(n=len(live_cands), q=q_clean, cands=cand_block)
    try:
        timeout = max(0.5, float(os.environ.get("KROUTER_GATE_2B_HOOK_TIMEOUT", "") or GATE_2B_HOOK_TIMEOUT))
    except ValueError:
        timeout = GATE_2B_HOOK_TIMEOUT
    prob_threshold = _float_env("KROUTER_HOOK_GATE_2B_THRESHOLD", GATE_2B_HOOK_PROB_THRESHOLD)

    t0 = time.perf_counter()
    error = ""
    choice = 0
    try:
        raw_out, probs = call_gate_2b_probs(base_url, prompt, len(live_cands), timeout=timeout)
        if probs:
            best_p, best_i = max(((p, i) for i, p in probs.items() if 1 <= i <= len(live_cands)), default=(0.0, 0))
            choice = best_i if best_p >= prob_threshold else 0
        else:
            choice = parse_gate_2b_choice(raw_out, len(live_cands))
    except Exception as exc:  # noqa: BLE001
        error = type(exc).__name__

    recollect._judge_log(time.perf_counter() - t0, len(live_cands), choice > 0, error, route="hook_gate_2b")
    if error:
        return None
    if choice <= 0:
        return []
    chosen = live_cands[choice - 1][0]
    d = recollect.describe(vault, chosen["real"], "", "", today)
    d.update(
        route="gate_2b",
        word=chosen["title"],
        sentence=recollect.cut(recollect.redact(recollect.sentence_at(said, 0)), recollect.SENTENCE_MAX),
        provisional=False,
    )
    return [d]


def decide(vault: Path, query: str, scope: str = "", precomputed_res: dict | None = None) -> dict | None:
    """Score top-K candidates with 100%-offline `KRouter-Gate-2B` (primary) or legacy ONNX, else None."""
    if not enabled():
        return None
    if gate_2b_available():
        out = _decide_gate_2b(vault, query, scope, precomputed_res=precomputed_res)
        if out is not None:
            return out
        if not onnx_available():
            return None
    if not available():
        return None
    import recall_index as ri
    import rerank

    k = min(10, _int_env("KROUTER_LOCAL_GATE_K", K))
    threshold = _float_env("KROUTER_LOCAL_GATE_THRESHOLD", THRESHOLD)
    page_threshold = _float_env("KROUTER_LOCAL_GATE_PAGE_THRESHOLD", PAGE_THRESHOLD)

    if precomputed_res is not None:
        res = precomputed_res
    else:
        with rerank.limits(off=True):
            res = ri.recall(vault, query, scope, limit=max(k, ri.PAGES), gate=False, assoc=True)
    hits = collect_candidates(res, k)
    if not hits:
        return None

    formatted: list[tuple[dict, str, bool]] = []
    for h in hits:
        rel = h.get("rel")
        if _safe_vault_file(vault, rel or "") is None:
            continue
        passage, is_stale = format_passage(vault, rel)
        formatted.append((h, passage, is_stale))
    if not formatted:
        return None

    formatted.sort(key=lambda item: 1 if item[2] else 0)
    ordered_hits = [item[0] for item in formatted]
    q_clean = ri.redact(query.strip())
    pairs = [(q_clean, item[1]) for item in formatted]

    try:
        scores = score_pairs(pairs)
    except Exception:  # noqa: BLE001
        return None

    best, selected = select_hits(ordered_hits, scores, threshold=threshold, page_threshold=page_threshold)
    if not selected:
        return {
            **res,
            "hits": [],
            "more": [],
            "assoc": [],
            "confidence": "none",
            "judged": "none",
            "local_gate_score": round(best, 4),
            "local_gate_pages": [round(s, 4) for s in scores],
            "judge_note": NOTE["none"].format(model=MODEL_ID, n=len(ordered_hits), score=best),
        }
    return {
        **res,
        "hits": selected,
        "more": [],
        "assoc": [],
        "conflict": [],
        "confidence": "high" if best >= 0.7 else "medium",
        "judged": "picked",
        "local_gate_score": round(best, 4),
        "local_gate_pages": [round(s, 4) for s in scores],
        "judge_note": NOTE["picked"].format(model=MODEL_ID, n=len(ordered_hits), score=best, kept=len(selected)),
    }


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def fetch(url: str | None = None, dest: Path | None = None, verify_sha: bool = True) -> Path:
    """Legacy ONNX archive downloader retained for backward compatibility."""
    target = dest or model_dir()
    onnx_f, tok_f = _model_files(target)
    if onnx_f is not None and tok_f is not None:
        if not verify_sha or _sha256_file(onnx_f) == MODEL_SHA256:
            print(f"local_gate already ready: {target}")
            return target

    src_url = (url or os.environ.get("KROUTER_LOCAL_GATE_URL", "").strip() or DEFAULT_ARCHIVE_URL)
    using_default = src_url == DEFAULT_ARCHIVE_URL
    target.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="krouter-local-gate-") as tmp:
        tmp_path = Path(tmp)
        archive = tmp_path / "gate.tar.gz"
        print(f"Downloading {MODEL_ID} from {src_url} ...", flush=True)
        t0 = time.monotonic()
        with urllib.request.urlopen(src_url, timeout=180) as resp, archive.open("wb") as out:
            shutil.copyfileobj(resp, out, length=1 << 20)
        mb = archive.stat().st_size / (1024 * 1024)
        print(f"Downloaded {mb:.1f} MB in {time.monotonic() - t0:.1f}s; verifying SHA-256...", flush=True)

        if verify_sha and using_default:
            got = _sha256_file(archive)
            if got != ARCHIVE_SHA256:
                raise RuntimeError(f"Archive SHA-256 mismatch: expected {ARCHIVE_SHA256}, got {got}")

        extract_dir = tmp_path / "extracted"
        extract_dir.mkdir()
        with tarfile.open(archive, "r:gz") as tf:
            for member in tf.getmembers():
                member_path = (extract_dir / member.name).resolve()
                if not str(member_path).startswith(str(extract_dir.resolve())):
                    raise RuntimeError(f"Unsafe tar member path: {member.name}")
            tf.extractall(extract_dir)

        src_dir = extract_dir / "onnx" if (extract_dir / "onnx").is_dir() else extract_dir
        onnx_src = src_dir / "model_int8.onnx"
        if not onnx_src.is_file():
            raise RuntimeError("Downloaded archive missing model_int8.onnx")
        if verify_sha and using_default:
            got_m = _sha256_file(onnx_src)
            if got_m != MODEL_SHA256:
                raise RuntimeError(f"Model SHA-256 mismatch: expected {MODEL_SHA256}, got {got_m}")

        if target.exists():
            shutil.rmtree(target)
        shutil.copytree(src_dir, target)

    reset_cache()
    print(f"Installed {MODEL_ID} -> {target}")
    return target


def fetch_2b(url: str | None = None, dest: Path | None = None, verify_sha: bool = True) -> Path:
    """Download and SHA-256-verify the `92 MB` Apache-2.0 `KRouter-Gate-2B` LoRA GGUF."""
    target_dir = dest or gate_2b_dir()
    lora_path = target_dir / GATE_2B_LORA_FILENAME
    if lora_path.is_file() and (not verify_sha or _sha256_file(lora_path) == GATE_2B_LORA_SHA256):
        print(f"{GATE_2B_MODEL_ID} LoRA already ready: {lora_path}")
        return lora_path

    src_url = (url or os.environ.get("KROUTER_GATE_2B_LORA_URL", "").strip() or GATE_2B_LORA_URL)
    using_default = src_url == GATE_2B_LORA_URL
    target_dir.mkdir(parents=True, exist_ok=True)
    tmp_file = target_dir / f".{GATE_2B_LORA_FILENAME}.part"
    print(f"Downloading {GATE_2B_MODEL_ID} LoRA ({GATE_2B_LORA_FILENAME}) from {src_url} ...", flush=True)
    t0 = time.monotonic()
    with urllib.request.urlopen(src_url, timeout=180) as resp, tmp_file.open("wb") as out:
        shutil.copyfileobj(resp, out, length=1 << 20)
    mb = tmp_file.stat().st_size / (1024 * 1024)
    print(f"Downloaded {mb:.1f} MB in {time.monotonic() - t0:.1f}s; verifying SHA-256...", flush=True)
    if verify_sha and using_default:
        got = _sha256_file(tmp_file)
        if got != GATE_2B_LORA_SHA256:
            tmp_file.unlink(missing_ok=True)
            raise RuntimeError(f"LoRA SHA-256 mismatch: expected {GATE_2B_LORA_SHA256}, got {got}")
    tmp_file.replace(lora_path)
    print(f"Installed {GATE_2B_MODEL_ID} LoRA -> {lora_path}")
    return lora_path


def find_or_fetch_base_2b(base: Path | None = None, dest: Path | None = None, *, download: bool = True) -> Path:
    """Locate existing `gemma-4-E2B-it-Q4_K_M.gguf` locally or download it into `gate_2b_dir()`."""
    if base is not None:
        p = Path(base).expanduser()
        if not p.is_file():
            raise FileNotFoundError(f"Base GGUF not found: {p}")
        return p
    target_dir = dest or gate_2b_dir()
    cached = target_dir / GATE_2B_BASE_FILENAME
    if cached.is_file() and cached.stat().st_size > 1_000_000_000:
        return cached
    if not download:
        raise FileNotFoundError(f"Base GGUF not found in {target_dir}")
    target_dir.mkdir(parents=True, exist_ok=True)
    custom_url = os.environ.get("KROUTER_GATE_2B_BASE_URL", "").strip()
    urls = (custom_url,) if custom_url else GATE_2B_BASE_URLS
    part = target_dir / f".{GATE_2B_BASE_FILENAME}.part"
    last_err: Exception | None = None
    for src in urls:
        try:
            print(f"Downloading base model ({GATE_2B_BASE_FILENAME}, ~2.9 GB) from {src} ...", flush=True)
            t0 = time.monotonic()
            with urllib.request.urlopen(src, timeout=600) as resp, part.open("wb") as out:
                shutil.copyfileobj(resp, out, length=1 << 20)
            if part.stat().st_size < 1_000_000_000:
                raise RuntimeError(f"Downloaded base GGUF too small ({part.stat().st_size} bytes)")
            part.replace(cached)
            gb = cached.stat().st_size / (1024 ** 3)
            print(f"Installed base model ({gb:.2f} GB) in {time.monotonic() - t0:.1f}s -> {cached}", flush=True)
            return cached
        except Exception as exc:  # noqa: BLE001
            last_err = exc
            part.unlink(missing_ok=True)
    raise RuntimeError(f"Failed to download {GATE_2B_BASE_FILENAME}: {last_err}")


def find_llama_server() -> str | None:
    """Locate the `llama-server` binary across PATH, env override, and common install paths.

    If `KROUTER_LLAMA_SERVER` is explicitly set, only that path is accepted so a
    typo or broken override never silently falls back to a different binary.
    """
    override = os.environ.get("KROUTER_LLAMA_SERVER", "").strip()
    if override:
        cand = Path(override).expanduser()
        return str(cand) if cand.is_file() else None

    names = ("llama-server", "llama-server.exe") if os.name == "nt" else ("llama-server",)
    for name in names:
        hit = shutil.which(name)
        if hit:
            return hit

    home = Path.home()
    candidates: list[Path] = []
    if os.name == "nt":
        for env_key, rel in (
            ("LOCALAPPDATA", "llama.cpp/llama-server.exe"),
            ("LOCALAPPDATA", "Programs/llama.cpp/llama-server.exe"),
            ("USERPROFILE", "llama.cpp/llama-server.exe"),
            ("USERPROFILE", "scoop/apps/llama.cpp/current/llama-server.exe"),
            ("PROGRAMFILES", "llama.cpp/llama-server.exe"),
        ):
            root = os.environ.get(env_key, "").strip()
            if root:
                candidates.append(Path(root) / rel)
        candidates.append(home / ".dsh-krouter/bin/llama-server.exe")
    else:
        candidates.extend([
            Path("/opt/homebrew/bin/llama-server"),
            Path("/usr/local/bin/llama-server"),
            home / ".local/bin/llama-server",
            home / "llama.cpp/build/bin/llama-server",
            home / ".dsh-krouter/bin/llama-server",
        ])

    for cand in candidates:
        if cand.is_file():
            return str(cand)
    return None


def llama_server_install_hint() -> str:
    """Return concise, platform-specific instructions for installing `llama-server`."""
    if sys.platform == "darwin":
        return (
            "Install llama.cpp on macOS: `brew install llama.cpp` "
            "(or set KROUTER_LLAMA_SERVER to the binary path)."
        )
    if os.name == "nt":
        return (
            "Install llama.cpp on Windows: `winget install ggml.llamacpp` or download a release archive from "
            "https://github.com/ggml-org/llama.cpp/releases and put `llama-server.exe` on PATH "
            "(or set KROUTER_LLAMA_SERVER to its full path)."
        )
    return (
        "Install llama.cpp on Linux: download a CUDA, Vulkan, or CPU build from "
        "https://github.com/ggml-org/llama.cpp/releases (or build from source) and place `llama-server` "
        "in `/usr/local/bin` or `~/.local/bin` (or set KROUTER_LLAMA_SERVER to its full path)."
    )


def _daemon_popen_kwargs() -> dict:
    """Platform-appropriate `subprocess.Popen` options for a detached background daemon."""
    if os.name == "nt":
        flags = (
            getattr(subprocess, "CREATE_NO_WINDOW", 0)
            | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
        )
        return {"creationflags": flags, "stdin": subprocess.DEVNULL}
    return {"start_new_session": True, "stdin": subprocess.DEVNULL}


def _pid_alive(pid: int) -> bool:
    """Check whether `pid` is currently running without sending signals on Windows."""
    if pid <= 0:
        return False
    if os.name == "nt":
        import ctypes
        from ctypes import wintypes

        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
        kernel32.OpenProcess.restype = wintypes.HANDLE
        kernel32.GetExitCodeProcess.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
        kernel32.GetExitCodeProcess.restype = wintypes.BOOL
        kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
        kernel32.CloseHandle.restype = wintypes.BOOL
        process_query_limited_information = 0x1000
        error_access_denied = 5
        still_active = 259
        handle = kernel32.OpenProcess(process_query_limited_information, False, int(pid))
        if not handle:
            return ctypes.get_last_error() == error_access_denied
        try:
            exit_code = wintypes.DWORD()
            if not kernel32.GetExitCodeProcess(handle, ctypes.byref(exit_code)):
                return False
            return int(exit_code.value) == still_active
        finally:
            kernel32.CloseHandle(handle)
    try:
        os.kill(pid, 0)
        return True
    except PermissionError:
        return True
    except OSError:
        return False


def _terminate_pid(pid: int, *, force: bool = False) -> None:
    """Terminate `pid` cleanly across POSIX and Windows (where `SIGKILL` does not exist)."""
    if pid <= 0:
        return
    if os.name == "nt":
        # Avoid `os.kill(pid, signal.SIGKILL)` (missing on Windows) and `taskkill` (can hang
        # in restricted/sandboxed Windows sessions). `llama-server` is a read-only HTTP server,
        # so direct Win32 `TerminateProcess` is safe and immediate.
        import ctypes
        from ctypes import wintypes

        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
        kernel32.OpenProcess.restype = wintypes.HANDLE
        kernel32.TerminateProcess.argtypes = [wintypes.HANDLE, wintypes.UINT]
        kernel32.TerminateProcess.restype = wintypes.BOOL
        kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
        kernel32.CloseHandle.restype = wintypes.BOOL
        process_terminate = 0x0001
        handle = kernel32.OpenProcess(process_terminate, False, int(pid))
        if not handle:
            return
        try:
            kernel32.TerminateProcess(handle, 1)
        finally:
            kernel32.CloseHandle(handle)
        return
    try:
        os.kill(pid, signal.SIGKILL if force else signal.SIGTERM)
    except OSError:
        pass


def disable_2b() -> int:
    """Stop the managed `KRouter-Gate-2B` background `llama-server` and remove its state file."""
    st = _read_managed_state()
    pid = int(st.get("pid") or 0)
    if pid and _pid_alive(pid):
        _terminate_pid(pid, force=False)
        for _ in range(30):
            if not _pid_alive(pid):
                break
            time.sleep(0.1)
        if _pid_alive(pid):
            _terminate_pid(pid, force=True)
            for _ in range(20):
                if not _pid_alive(pid):
                    break
                time.sleep(0.1)
        print(f"Stopped managed {GATE_2B_MODEL_ID} (pid={pid})")
    else:
        print(f"No managed {GATE_2B_MODEL_ID} daemon running.")
    state_file().unlink(missing_ok=True)
    reset_cache()
    return 0


def enable_2b(
    *,
    base: Path | None = None,
    lora: Path | None = None,
    port: int = GATE_2B_DEFAULT_PORT,
    scale: float = GATE_2B_SCALE,
    host: str | None = None,
    ctx: int | None = None,
    parallel: int | None = None,
    cpu: bool = False,
    wait_seconds: int = 90,
) -> int:
    """One-command setup & managed daemon start for 100%-offline `KRouter-Gate-2B`."""
    server_bin = find_llama_server()
    if not server_bin:
        print(
            f"ERROR: `llama-server` not found.\n{llama_server_install_hint()}",
            file=sys.stderr,
        )
        return 1

    profile = "cpu" if cpu else "default"
    eff_ctx = ctx if ctx is not None else (GATE_2B_CPU_CTX if cpu else None)
    eff_parallel = parallel if parallel is not None else (GATE_2B_CPU_PARALLEL if cpu else None)

    url = f"http://127.0.0.1:{port}"
    ok_now, ms_now = gate_2b_health(url, bypass_cache=True)
    if ok_now:
        st = _read_managed_state()
        st.update({"url": url, "port": port, "scale": scale, "profile": profile})
        _write_managed_state(st)
        reset_cache()
        print(f"{GATE_2B_MODEL_ID} already online at {url} (profile={profile}, {ms_now:.1f} ms)")
        return 0

    lora_path = (Path(lora).expanduser() if lora else fetch_2b()).resolve()
    base_path = find_or_fetch_base_2b(base).resolve()

    log_dir = state_file().parent
    log_dir.mkdir(parents=True, exist_ok=True)
    log_path = log_dir / "gate2b.log"

    cmd = _build_server_cmd(
        server_bin,
        base_path,
        lora_path,
        port=port,
        scale=scale,
        host=host,
        ctx=eff_ctx,
        parallel=eff_parallel,
        relative_lora=True,
    )
    env = {k: v for k, v in os.environ.items() if k.lower() not in ("http_proxy", "https_proxy", "all_proxy")}
    with log_path.open("wb") as log_fh:
        proc = subprocess.Popen(
            cmd,
            cwd=str(lora_path.parent),
            stdout=log_fh,
            stderr=subprocess.STDOUT,
            env=env,
            **_daemon_popen_kwargs(),
        )

    print(f"Starting managed {GATE_2B_MODEL_ID} (pid={proc.pid}, port={port})...", flush=True)
    ready = False
    for _ in range(max(1, wait_seconds)):
        if proc.poll() is not None:
            print(f"ERROR: llama-server exited early (code={proc.returncode}). Log: {log_path}", file=sys.stderr)
            return 1
        ok, _ = gate_2b_health(url, bypass_cache=True)
        if ok:
            ready = True
            break
        time.sleep(1.0)

    if not ready:
        print(f"ERROR: {GATE_2B_MODEL_ID} did not become healthy within {wait_seconds}s. Log: {log_path}", file=sys.stderr)
        return 1

    _write_managed_state({
        "model": GATE_2B_MODEL_ID,
        "profile": profile,
        "pid": proc.pid,
        "url": url,
        "port": port,
        "scale": scale,
        "base": str(base_path),
        "lora": str(lora_path),
        "log": str(log_path),
    })
    reset_cache()
    t0 = time.perf_counter()
    try:
        call_gate_2b(url, GATE_2B_LISTWISE_PROMPT.format(n=1, q="health check", cands="[1] [active] Health: ok"), timeout=10.0)
        infer_ms = (time.perf_counter() - t0) * 1000.0
        print(f"{GATE_2B_MODEL_ID} ready at {url} (self-test {infer_ms:.0f} ms, log={log_path})")
    except Exception as exc:  # noqa: BLE001
        print(f"{GATE_2B_MODEL_ID} online at {url}, self-test warning: {exc}")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        prog="krouter gate",
        description="Manage KRouter v4.0 fully offline local gate (KRouter-Gate-2B)",
    )
    sub = ap.add_subparsers(dest="cmd", required=True)
    p_en = sub.add_parser("enable-2b", help="One-command setup & managed daemon start for KRouter-Gate-2B")
    p_en.add_argument("--base", type=Path, default=None, help="Path to existing gemma-4-E2B-it-Q4_K_M.gguf (auto-downloads if omitted)")
    p_en.add_argument("--lora", type=Path, default=None, help="Path to krouter-gate-2b-lora.gguf (auto-downloads if omitted)")
    p_en.add_argument("--port", type=int, default=GATE_2B_DEFAULT_PORT, help="Loopback port (default: 18080)")
    p_en.add_argument("--host", default=None, help="Bind host (default: 127.0.0.1; set 0.0.0.0 on a LAN GPU host)")
    p_en.add_argument("--ctx", type=int, default=None, help="Context size (default: 4096; use 2048 for 4 GB GPUs like Intel DG1)")
    p_en.add_argument("--parallel", type=int, default=None, help="llama-server -np slots (e.g. 1 for 4 GB GPUs / Vulkan)")
    p_en.add_argument("--cpu", action="store_true", help="Compact CPU profile (K=3, 240 chars, weak-tail pruning, -c 2048, -np 1)")
    p_en.add_argument("--scale", type=float, default=GATE_2B_SCALE, help="WiSE-FT LoRA scale (default: 0.65)")
    sub.add_parser("disable-2b", help="Stop the managed KRouter-Gate-2B daemon")
    p_fetch2b = sub.add_parser("fetch-2b", help="Download and SHA-256 verify KRouter-Gate-2B LoRA GGUF (92 MB, Apache-2.0)")
    p_fetch2b.add_argument("--url", default=None, help="Override LoRA download URL")
    p_fetch2b.add_argument("--dir", type=Path, default=None, help="Override cache directory")
    p_fetch2b.add_argument("--no-verify", action="store_true", help="Skip SHA-256 verification for custom URLs")
    p_serve2b = sub.add_parser("serve-2b", help="Run llama-server in the foreground for KRouter-Gate-2B on loopback")
    p_serve2b.add_argument("--base", type=Path, default=None, help="Path to gemma-4-E2B-it Q4_K_M GGUF (default: cache)")
    p_serve2b.add_argument("--lora", type=Path, default=None, help="Path to krouter-gate-2b-lora.gguf (default: cache)")
    p_serve2b.add_argument("--port", type=int, default=GATE_2B_DEFAULT_PORT, help="Loopback port (default: 18080)")
    p_serve2b.add_argument("--host", default=None, help="Bind host (default: 127.0.0.1; set 0.0.0.0 on a LAN GPU host)")
    p_serve2b.add_argument("--ctx", type=int, default=None, help="Context size (default: 4096; use 2048 for 4 GB GPUs)")
    p_serve2b.add_argument("--parallel", type=int, default=None, help="llama-server -np slots (e.g. 1 for 4 GB GPUs / Vulkan)")
    p_serve2b.add_argument("--cpu", action="store_true", help="Compact CPU profile (-c 2048, -np 1; pair with KROUTER_GATE_2B_PROFILE=cpu)")
    p_serve2b.add_argument("--scale", type=float, default=GATE_2B_SCALE, help="WiSE-FT LoRA scale (default: 0.65)")
    sub.add_parser("status", help="Show KRouter-Gate-2B health, model files, and endpoint")
    args = ap.parse_args(argv)

    if args.cmd == "enable-2b":
        return enable_2b(
            base=args.base,
            lora=args.lora,
            port=args.port,
            scale=args.scale,
            host=args.host,
            ctx=args.ctx,
            parallel=args.parallel,
            cpu=args.cpu,
        )
    if args.cmd == "disable-2b":
        return disable_2b()
    if args.cmd == "fetch-2b":
        fetch_2b(url=args.url, dest=args.dir, verify_sha=not args.no_verify)
        return 0
    if args.cmd == "serve-2b":
        lora = args.lora or (gate_2b_dir() / GATE_2B_LORA_FILENAME)
        if not lora.is_file():
            raise SystemExit(f"LoRA not found: {lora} (run `krouter gate fetch-2b` first)")
        base = args.base or (gate_2b_dir() / GATE_2B_BASE_FILENAME)
        if not base.is_file():
            raise SystemExit(f"Base GGUF not found: {base} (run `krouter gate enable-2b` or pass --base)")
        lora_abs = lora.resolve()
        base_abs = base.resolve()
        server_bin = find_llama_server()
        if not server_bin:
            print(
                f"ERROR: `llama-server` not found.\n{llama_server_install_hint()}",
                file=sys.stderr,
            )
            return 1
        cmd = _build_server_cmd(
            server_bin,
            base_abs,
            lora_abs,
            port=args.port,
            scale=args.scale,
            host=args.host,
            ctx=args.ctx if args.ctx is not None else (GATE_2B_CPU_CTX if args.cpu else None),
            parallel=args.parallel if args.parallel is not None else (GATE_2B_CPU_PARALLEL if args.cpu else None),
            relative_lora=True,
        )
        print("Starting:", " ".join(cmd), flush=True)
        print(f"Set KROUTER_GATE_2B_URL=http://127.0.0.1:{args.port}", flush=True)
        if args.cpu:
            print("Set KROUTER_GATE_2B_PROFILE=cpu", flush=True)
        return subprocess.call(cmd, cwd=str(lora_abs.parent))
    if args.cmd == "status":
        lora_2b = gate_2b_dir() / GATE_2B_LORA_FILENAME
        base_2b = gate_2b_dir() / GATE_2B_BASE_FILENAME
        url = gate_2b_url()
        online, ms = gate_2b_health(url, bypass_cache=True) if url else (False, 0.0)
        st = _read_managed_state()
        print(f"enabled: {enabled()}")
        print(f"gate_2b_model: {GATE_2B_MODEL_ID}")
        print(f"gate_2b_profile: {_gate_2b_profile()} (K={_gate_2b_k()}, max_chars={_gate_2b_max_chars()}, prune_ratio={_gate_2b_prune_ratio():.2f})")
        print(f"gate_2b_url: {url or '(not running)'}")
        print(f"gate_2b_online: {online}" + (f" ({ms:.1f} ms)" if online else ""))
        print(f"gate_2b_managed_pid: {st.get('pid') or '(none)'}")
        print(f"gate_2b_lora_present: {lora_2b.is_file()} ({lora_2b})")
        print(f"gate_2b_base_present: {base_2b.is_file()} ({base_2b})")
        print(f"llama_server_bin: {find_llama_server() or '(missing)'}")
        return 0
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
