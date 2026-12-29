#!/usr/bin/env python3
"""100% offline ONNX refusal & paraphrase gate (`krouter-gate-m3-v2-wise50`).

Closes the gap between pure lexical recall (`74.5%` / `26.1%` wrong on `heldout3`) and the optional
cloud `gemini-decision-2` Decision Gate (`99.0%` / `1.7%` wrong) with **zero API keys**, **zero new
inference engines** (reuses `onnxruntime` + `tokenizers` from `pip install "krouter-memory[semantic]"`),
and **zero bytes leaving the machine**.

Measured on `heldout3` (Set 72, 200 Q, 100 zh + 100 en, Apple M2 CPU, frozen `T = 0.15`):
- `90.5%` total accuracy (`+16.0 pp` over pure lexical), `8.26%` wrong-citation rate (`-17.84 pp`),
  `0` stale citations, `70/80` refused (`35/40` ZH), `415 ms` p50;
- Strictly Pareto-dominates base `BAAI/bge-reranker-v2-m3` across all four suites (`heldout3` `90.5%` vs `90.0%`,
  `blind60` `88.3%` vs `73.3%`, `paraphrase` `11/24` vs `7/24`, `dev3` `94.0%` vs `94.0%`).

Activation & safety guarantees:
- Runs ONLY after `ask_reader` and cloud `decision_gate` return `None` (cloud Decision Gate still wins when configured).
- Activates automatically when the local ONNX model is present on disk (`python3 local_gate.py fetch`) and
  `onnxruntime` + `tokenizers` + `numpy` are importable; never downloads during a lookup.
- `KROUTER_LOCAL_GATE=0` disables it immediately; any load/inference failure returns `None` to fall back cleanly.
- Secret pages never expose their text (`SECRET` placeholder) and bodies pass through `recall_index.redact()`.
"""

from __future__ import annotations

import argparse
import hashlib
import math
import os
import re
import shutil
import sys
import tarfile
import tempfile
import threading
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

SWITCH = "KROUTER_LOCAL_GATE"
MODEL_ID = "krouter-gate-m3-v2-wise50"
DEFAULT_ARCHIVE_URL = (
    "https://github.com/krouter-memory/KRouter/releases/download/v3.5.0/"
    "krouter-gate-m3-v2-wise50-onnx.tar.gz"
)
ARCHIVE_SHA256 = "d57ee0b4670726fd4597d3c7ab84711f2a55132b53b7b601b9f5005a3684a5c6"
MODEL_SHA256 = "adf5520471121e38d9944d4e9a8a85468bd410e2765dcc48cd92b300cffa9599"

K = 5
THRESHOLD = 0.15
PAGE_THRESHOLD = 0.15
MAX_BODY_CHARS = 420
MAX_LENGTH = 512
SECRET = "(a page marked secret: its text is not shown)"

NOTE = {
    "picked": "local_gate: {model} scored {n} pages (best={score:.2f}) and kept {kept} relevant page(s)",
    "none": "local_gate: {model} scored {n} pages (best={score:.2f}) and found none answering the question",
}

_STATE: dict = {}
_LOCK = threading.Lock()
_SCORES: dict[str, float] = {}
_SCORES_MAX = 20_000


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


def available() -> bool:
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


def reset_cache() -> None:
    """Clear lazy session/availability cache (used in tests or after `fetch`)."""
    with _LOCK:
        _STATE.clear()
        _SCORES.clear()


def _int_env(name: str, default: int) -> int:
    raw = os.environ.get(name, "").strip()
    if not raw:
        return default
    try:
        return max(1, int(raw))
    except ValueError:
        return default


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
    """Return calibrated probabilities in [0, 1] for each (query, passage) pair."""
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


def format_passage(vault: Path, rel: str, max_chars: int = MAX_BODY_CHARS) -> tuple[str, bool]:
    """Format one vault page as `[status] [Date: YYYY-MM-DD] <title>: <body>` (redacted, secret-safe)."""
    import recall_index as ri
    import rerank
    import zones

    raw = (vault / rel).read_text(encoding="utf-8", errors="replace")
    fm, body = ri.split_frontmatter(raw)
    status = str(fm.get("status") or "active").strip().lower()
    is_stale = status in ("superseded", "dead", "archived", "deprecated")
    title = re.sub(r"\s+", " ", str(fm.get("title") or Path(rel).stem)).strip()
    page_date = rerank.page_date(rel, raw) or ""
    if ri.is_secret_page(zones.canon(vault, rel), fm):
        text = SECRET
    else:
        text = " ".join(ri.redact(body.strip()).split())[:max_chars]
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


def decide(vault: Path, query: str, scope: str = "") -> dict | None:
    """Score the top-K recall candidates with local ONNX `krouter-gate-m3`, or return None to fall back."""
    if not available():
        return None
    import decision_gate as dg
    import recall_index as ri
    import rerank

    k = min(10, _int_env("KROUTER_LOCAL_GATE_K", K))
    threshold = _float_env("KROUTER_LOCAL_GATE_THRESHOLD", THRESHOLD)
    page_threshold = _float_env("KROUTER_LOCAL_GATE_PAGE_THRESHOLD", PAGE_THRESHOLD)

    with rerank.limits(off=True):
        res = ri.recall(vault, query, scope, limit=max(k, ri.PAGES), gate=False, assoc=True)
    hits = dg.collect_candidates(res, k)
    if not hits:
        return None

    formatted: list[tuple[dict, str, bool]] = []
    for h in hits:
        rel = h.get("rel")
        if not rel or not (vault / rel).is_file():
            continue
        passage, is_stale = format_passage(vault, rel)
        formatted.append((h, passage, is_stale))
    if not formatted:
        return None

    # Rank active/live pages ahead of superseded/dead pages (Set 71 & 72 protocol)
    formatted.sort(key=lambda item: 1 if item[2] else 0)
    ordered_hits = [item[0] for item in formatted]
    q_clean = ri.redact(query.strip())
    pairs = [(q_clean, item[1]) for item in formatted]

    try:
        scores = score_pairs(pairs)
    except Exception:  # noqa: BLE001  任何推理异常均静默回退本地词法门控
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
    """Download and SHA-256-verify the offline int8 ONNX gate archive into local cache."""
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


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="krouter gate", description="Manage KRouter offline ONNX refusal gate (krouter-gate-m3)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p_fetch = sub.add_parser("fetch", help="Download and SHA-256 verify the int8 ONNX model (~390 MB archive)")
    p_fetch.add_argument("--url", default=None, help="Override download URL (or set KROUTER_LOCAL_GATE_URL)")
    p_fetch.add_argument("--dir", type=Path, default=None, help="Override cache directory")
    p_fetch.add_argument("--no-verify", action="store_true", help="Skip SHA-256 verification for custom URLs")
    sub.add_parser("status", help="Show local gate availability, path, and settings")
    args = ap.parse_args(argv)

    if args.cmd == "fetch":
        fetch(url=args.url, dest=args.dir, verify_sha=not args.no_verify)
        return 0
    if args.cmd == "status":
        root = model_dir()
        onnx_f, tok_f = _model_files(root)
        print(f"model_id: {MODEL_ID}")
        print(f"enabled: {enabled()}")
        print(f"available: {available()}")
        print(f"model_dir: {root}")
        print(f"onnx_present: {onnx_f is not None}")
        print(f"tokenizer_present: {tok_f is not None}")
        print(f"threshold: {_float_env('KROUTER_LOCAL_GATE_THRESHOLD', THRESHOLD)}")
        return 0
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
