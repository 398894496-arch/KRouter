#!/usr/bin/env python3
"""Optional passage reranker: the step the strongest memory systems rank by.

Hindsight (engine/search/reranking.py) gathers candidates from several arms, then lets a cross-encoder decide the
order: the question and each memory, with its date in front (``[Date: June 5, 2022 (2022-06-05)] text``), are read
together by one small model that says how well the memory answers the question. basic-memory and Graphiti offer the
same step. KRouter's lexical recall already gathers the candidates; this module adds the deciding step, in our form:

- the first ``KROUTER_RERANK_PAGES`` pages of the lexical ranking (default 30) are the candidates;
- each page gives its ``KROUTER_RERANK_PASSAGES`` best passages (default 1): the paragraphs, packed to about
  ``PASSAGE`` English characters' worth (``weight``), that hold the most question words; the page's date goes in front of each;
- a page's score is its best passage's; the candidates are put in that order, the rest stay behind them.

Nothing here is required. It runs only when the ``fastembed`` package can be imported and the model is on this
machine (``python3 rerank.py fetch`` puts it there; ``pip install "krouter-memory[semantic]"`` brings fastembed; ``semantic.py setup`` does both).
``KROUTER_RERANK=0`` turns it off. Any failure gives the lexical order back unchanged.

Measured on LongMemEval's dev half (development, not registered; bench/fusion/probe.py): with every answer session
among the pages recall hands over as the line, 215 of 235 questions without it, 228 with it (none lost), 226 under the
hook's limits (one passage a page, 2 lost). Among the lexical ranking's first five pages alone: 186 to 219, none lost.
"""

from __future__ import annotations

import hashlib
import math
import os
import re
import sys
from pathlib import Path

MODEL_NAME = "jinaai/jina-reranker-v2-base-multilingual"  # 多语种（含中文），fastembed 支持的交叉编码器
# 默认用 280 MB 的 int8 量化版（onnx/model_quantized.onnx）；sha256 与 HuggingFace 上的文件一致才用
FILES = {  # 本机文件名 -> 远端文件名
    "onnx/model.onnx": "onnx/model_quantized.onnx",
    "config.json": "config.json",
    "tokenizer.json": "tokenizer.json",
    "tokenizer_config.json": "tokenizer_config.json",
    "special_tokens_map.json": "special_tokens_map.json",
}
SHA256 = {"onnx/model_quantized.onnx": "c5220cf8fe023f8aa0ed2a3eb787d4451a7f17cf53f6b787e35718dd4b8815c3"}
SOURCES = {
    "huggingface": "https://huggingface.co/jinaai/jina-reranker-v2-base-multilingual/resolve/main/",
    "modelscope": "https://modelscope.cn/models/jinaai/jina-reranker-v2-base-multilingual/resolve/master/",
}
PAGES = 30  # 开发半：20 页 224/235，30 页 228（答案页排在 21–32 名的救回 4 题），40 页没有更多
PASSAGES = 1  # 每页读几段：LME 开发半 3 段 228/235、1 段 226；真实中文库常驻服务里 3 段多 7.5 秒、1 段多 3.9 秒（用户 2026-11-29 选 1 段）
PASSAGE = 1000  # 一段多长，按英文字符算（weight：中文一字算 4，约 250 字）；按段落拼，不切断段落
BUDGET = 10.0  # 查询里重排最多花几秒（含载入模型），超时回到原来的排序；KROUTER_RERANK_BUDGET 改
_STATE: dict = {}
_SCORES: dict[str, float] = {}  # 常驻进程里同一问题、同一段不再算第二遍
_SCORES_MAX = 20000
DATE_RE = re.compile(r"(?m)^(?:date|created|updated)\s*:\s*['\"]?(\d{4}-\d{2}-\d{2})")
NAME_DATE_RE = re.compile(r"(\d{4}-\d{2}-\d{2})")


def model_dir() -> Path:
    env = os.environ.get("KROUTER_RERANK_MODEL")
    if env:
        return Path(env).expanduser()
    base = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache")
    return base / "krouter" / "models" / "jina-reranker-v2-base-multilingual-q"


def _int(name: str, default: int) -> int:
    try:
        return max(1, int(os.environ.get(name, "") or default))
    except ValueError:
        return default


def available() -> bool:
    if os.environ.get("KROUTER_RERANK", "1").strip().lower() in ("0", "off", "false", "no"):
        return False
    if "ok" not in _STATE:
        ok = (model_dir() / "onnx" / "model.onnx").is_file()
        if ok:
            try:
                import fastembed.rerank.cross_encoder  # noqa: F401
            except Exception:
                ok = False
        _STATE["ok"] = ok
    return _STATE["ok"]


_LIMITS: dict = {}


class limits:
    """Within this block, read `passages` per page and give up after `budget` seconds (model loading included):
    the per-message hook runs under a fixed timeout. Giving up means the lexical order, as Hindsight keeps its
    fusion order when its reranker runs out of time."""

    def __init__(self, passages: int | None = None, budget: float | None = None, off: bool = False):
        self.new = {"passages": passages, "budget": budget, "off": off}

    def __enter__(self):
        self.old = dict(_LIMITS)
        _LIMITS.update(self.new)
        return self

    def __exit__(self, *exc):
        _LIMITS.clear()
        _LIMITS.update(self.old)
        return False


class OutOfTime(Exception):
    pass


def _model():
    if "m" not in _STATE:
        from fastembed.rerank.cross_encoder import TextCrossEncoder

        threads = os.environ.get("KROUTER_RERANK_THREADS")
        _STATE["m"] = TextCrossEncoder(MODEL_NAME, specific_model_path=str(model_dir()),
                                       **({"threads": int(threads)} if threads else {}))
    return _STATE["m"]


def _body(text: str) -> str:
    return re.sub(r"(?s)\A---\n.*?\n---\s*", "", text)


WIDE_RE = re.compile(r"[\u3040-\u30ff\u3400-\u4dbf\u4e00-\u9fff\uac00-\ud7af\uf900-\ufaff\uff00-\uffef]")


def weight(s: str) -> int:
    """How long `s` is for the model, in English characters: a CJK character is about one token, four English
    characters are about one. 1000 Chinese characters cost the reranker 270 ms a pair on an M2, 1000 English ones 63."""
    return len(s) + 3 * len(WIDE_RE.findall(s))


def _cut(p: str, limit: int) -> str:
    if weight(p) <= limit:
        return p
    n = 0
    for i, ch in enumerate(p):
        n += 4 if WIDE_RE.match(ch) else 1
        if n > limit:
            return p[:i]
    return p


def chunks(text: str, size: int = PASSAGE) -> list[str]:
    """The page's paragraphs packed into passages of about `size` English characters' worth (`weight`: about 250
    Chinese characters); a very long paragraph is cut."""
    out, cur, w = [], "", 0
    for p in (p for p in _body(text).split("\n") if p.strip()):
        pw = weight(p)
        if cur and w + pw > size:
            out.append(cur)
            cur, w = "", 0
        p = _cut(p, size * 2)
        cur += p + "\n"
        w += min(pw, size * 2) + 1
    if cur.strip():
        out.append(cur)
    return out


def passages(text: str, qtok: set[str], tokens, k: int) -> list[str]:
    """The `k` passages holding the most question words (ties: the earlier one)."""
    cs = chunks(text)
    scored = sorted(range(len(cs)), key=lambda i: (-len(qtok & set(tokens(cs[i]))), i))
    return [cs[i] for i in scored[:k]]


def page_date(rel: str, text: str) -> str | None:
    m = DATE_RE.search(text[:600])
    if m:
        return m.group(1)
    m = NAME_DATE_RE.search(Path(rel).name)
    return m.group(1) if m else None


def dated(d: str | None, passage: str) -> str:
    if not d:
        return passage
    try:
        import datetime

        human = datetime.date.fromisoformat(d).strftime("%B %d, %Y")
    except ValueError:
        return passage
    return f"[Date: {human} ({d})] {passage}"


def score(query: str, docs: list[str], deadline: float | None = None) -> list[float]:
    import time

    keys = [hashlib.sha1((query + "\0" + d).encode("utf-8", "replace")).hexdigest() for d in docs]
    need = [i for i, k in enumerate(keys) if k not in _SCORES]
    if need:
        m = _model()
        if len(_SCORES) > _SCORES_MAX:
            _SCORES.clear()
        for j in range(0, len(need), 4):
            if deadline is not None and time.monotonic() > deadline:
                raise OutOfTime()
            part = need[j:j + 4]
            for i, s in zip(part, m.rerank(query, [docs[i] for i in part], batch_size=4)):
                s = float(s)
                _SCORES[keys[i]] = 1.0 / (1.0 + math.exp(-s)) if not math.isnan(s) else 0.0
    return [_SCORES[k] for k in keys]


def order(vault: Path, query: str, hits: list[dict], tokens) -> list[dict] | None:
    """`hits` with its first pages in the reranker's order (each gets `rr`, its best passage's score), or None when
    the reranker is not available or fails: then the caller keeps its own order."""
    if not hits or _LIMITS.get("off") or not available():
        return None
    import time

    n = _int("KROUTER_RERANK_PAGES", PAGES)
    k = _LIMITS.get("passages") or _int("KROUTER_RERANK_PASSAGES", PASSAGES)
    budget = _LIMITS.get("budget")
    if budget is None:
        try:
            budget = float(os.environ.get("KROUTER_RERANK_BUDGET", BUDGET))
        except ValueError:
            budget = BUDGET
    deadline = time.monotonic() + budget if budget and budget > 0 else None
    head = hits[:n]
    qtok = set(tokens(query))
    try:
        docs, owner = [], []
        for i, h in enumerate(head):
            try:
                text = (vault / h["rel"]).read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            d = page_date(h["rel"], text)
            for p in passages(text, qtok, tokens, k):
                docs.append(dated(d, p))
                owner.append(i)
        if not docs:
            return None
        best = [0.0] * len(head)
        for i, s in zip(owner, score(query, docs, deadline)):
            best[i] = max(best[i], s)
    except Exception as exc:  # 超时、模型坏了、内存不够：回到关键词排序，不让查询失败
        if os.environ.get("KROUTER_RERANK_DEBUG"):
            print(f"rerank: {exc!r}", file=sys.stderr)
        return None
    for h, s in zip(head, best):
        h["rr"] = round(s, 4)
    ranked = [head[i] for i in sorted(range(len(head)), key=lambda i: (-best[i], i))]
    return ranked + list(hits[n:])


SIZES = {"config.json": 1102, "tokenizer.json": 17082734, "tokenizer_config.json": 1148, "special_tokens_map.json": 964}


def fetch(source: str = "huggingface") -> int:
    """Download the model into `model_dir()`: the weights from `source`, kept only if their sha256 matches; the small
    files from HuggingFace, kept only if their size does. A file already there and matching is not fetched again."""
    import semantic

    return semantic.download(model_dir(), [(local, SOURCES[source] + remote, SHA256.get(remote), None)
                                           if remote in SHA256 else
                                           (local, SOURCES["huggingface"] + remote, None, SIZES[remote])
                                           for local, remote in FILES.items()])


def main(argv: list[str]) -> int:
    if argv[:1] == ["fetch"]:
        src = argv[1] if len(argv) > 1 else os.environ.get("KROUTER_RERANK_SOURCE", "huggingface")
        if src not in SOURCES:
            print(f"usage: rerank.py fetch [{'|'.join(SOURCES)}]", file=sys.stderr)
            return 2
        return fetch(src)
    if argv[:1] == ["status"]:
        print(f"rerank: {'on' if available() else 'off'}; model {model_dir()}")
        return 0
    print("usage: rerank.py fetch [huggingface|modelscope] | status", file=sys.stderr)
    return 2


if __name__ == "__main__":
    if sys.argv[1:2] and sys.argv[1] in ("status",):  # 和钩子、查询一样：用系统的 python3 运行时切到专用环境，免得 status 说 off
        import krouter_home

        krouter_home.reexec_with_extras(str(Path(__file__).resolve()), sys.argv[1:])
    raise SystemExit(main(sys.argv[1:]))
