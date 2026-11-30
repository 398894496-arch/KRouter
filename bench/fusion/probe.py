"""Development probe (not registered): which way of choosing 5 pages out of KRouter's first 20 brings every answer
session of LongMemEval's dev half most often. Mechanical, from the authors' labels; no model."""
from __future__ import annotations

import collections
import importlib.util
import math
import os
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "skill/krouter/scripts"))
import recall_index as ri  # noqa: E402

spec = importlib.util.spec_from_file_location("lme", REPO / "bench/longmemeval/lme.py")
lme = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lme)


def ranked(v: Path, q: str, n: int = 20) -> list[str]:
    res = ri.recall(v, q, "", gate=False, limit=n)
    out = []
    for h in [*res.get("hits", []), *res.get("more", []), *res.get("assoc", [])]:
        if h["rel"] not in out:
            out.append(h["rel"])
    return out[:n]


def toks(v: Path, rel: str, cache: dict) -> set[str]:
    if rel not in cache:
        cache[rel] = set(ri.tokens((v / rel).read_text(encoding="utf-8", errors="replace")))
    return cache[rel]


def mmr(v: Path, q: str, order: list[str], k: int = 5, lam: float = 0.7) -> list[str]:
    cache: dict = {}
    rel = {r: 1.0 / (i + 1) ** 0.5 for i, r in enumerate(order)}
    chosen: list[str] = []
    while len(chosen) < min(k, len(order)):
        def score(r):
            sim = max((len(toks(v, r, cache) & toks(v, c, cache)) / max(1, len(toks(v, r, cache) | toks(v, c, cache)))
                       for c in chosen), default=0.0)
            return lam * rel[r] - (1 - lam) * sim
        best = max((r for r in order if r not in chosen), key=score)
        chosen.append(best)
    return chosen


def coverage(v: Path, q: str, order: list[str], k: int = 5) -> list[str]:
    """Greedy: each next page is the one that adds the most question words not yet covered, ties by rank."""
    qt = set(ri.tokens(q))
    cache: dict = {}
    covered: set[str] = set()
    chosen: list[str] = []
    for _ in range(min(k, len(order))):
        best = max((r for r in order if r not in chosen),
                   key=lambda r: (len((toks(v, r, cache) & qt) - covered) + 1.0 / (order.index(r) + 2)))
        chosen.append(best)
        covered |= toks(v, best, cache) & qt
    return chosen


def main() -> int:
    rows = lme.load_questions()
    split = lme.split_of(rows)
    which = sys.argv[1] if len(sys.argv) > 1 else "dev"
    rows = [r for r in rows if split[r["id"]] == which]
    methods = {"krouter top5": lambda v, q, o: o[:5], "mmr 0.7": lambda v, q, o: mmr(v, q, o, 5, 0.7),
               "mmr 0.5": lambda v, q, o: mmr(v, q, o, 5, 0.5), "coverage": coverage}
    stat = {m: collections.Counter() for m in methods}
    with tempfile.TemporaryDirectory() as tmp:
        for it in rows:
            os.environ["KROUTER_CACHE_DIR"] = f"{tmp}/{it['id']}"
            v = Path(it["vault"])
            o = ranked(v, it["q"])
            sid = lambda r: it["pages"].get(r, {}).get("sid")
            ans = set(it["answer_sessions"])
            for m, f in methods.items():
                got = {sid(r) for r in f(v, it["q"], o)}
                s = stat[m]
                s["all"] += ans <= got
                s["any"] += bool(ans & got)
                s[f"all:{it['type']}"] += ans <= got
    for m, s in stat.items():
        print(f"{m:14} all {s['all']}/{len(rows)}  any {s['any']}  | " +
              ", ".join(f"{k[4:]} {v}" for k, v in sorted(s.items()) if k.startswith("all:")))
    return 0


if __name__ == "__main__" and (len(sys.argv) < 2 or sys.argv[1] not in ("semantic", "decompose", "hindsight", "ce", "cegrid")):
    raise SystemExit(main())


# ---------- semantic arm (fastembed, local ONNX) ----------
CHUNK = 1000
_EMB = {}


def _model():
    if "m" not in _EMB:
        from fastembed import TextEmbedding

        _EMB["m"] = TextEmbedding(os.environ.get("KROUTER_EMBED_MODEL", "jinaai/jina-embeddings-v2-base-zh"),
                                  cache_dir=os.path.expanduser("~/.cache/krouter-eval/fastembed"),
                                  **({"specific_model_path": os.environ["KROUTER_EMBED_PATH"]}
                                     if os.environ.get("KROUTER_EMBED_PATH") else {}))
        _EMB["cache"] = {}
    return _EMB["m"]


def _disk():
    """sha1(model | text) -> vector, kept across runs (LongMemEval's haystacks share most sessions)."""
    import sqlite3

    if "db" not in _EMB:
        path = Path(os.path.expanduser("~/.cache/krouter-eval/embcache.sqlite"))
        _EMB["db"] = sqlite3.connect(path)
        _EMB["db"].execute("CREATE TABLE IF NOT EXISTS v (k TEXT PRIMARY KEY, b BLOB)")
    return _EMB["db"]


def _vecs(texts: list[str]):
    import hashlib

    import numpy as np

    m = _model()
    tag = os.environ.get("KROUTER_EMBED_PATH") or os.environ.get("KROUTER_EMBED_MODEL", "jina-zh")
    key = lambda t: hashlib.sha1((tag + "|" + t).encode()).hexdigest()
    cache, db = _EMB["cache"], _disk()
    miss = [t for t in dict.fromkeys(texts) if key(t) not in cache]
    for i in range(0, len(miss), 500):
        part = miss[i:i + 500]
        for k, b in db.execute(f"SELECT k, b FROM v WHERE k IN ({','.join('?' * len(part))})", [key(t) for t in part]):
            cache[k] = np.frombuffer(b, dtype=np.float16).astype(np.float32)
    need = [t for t in miss if key(t) not in cache]
    if need:
        rows = []
        for t, vec in zip(need, m.embed(need, batch_size=32)):
            cache[key(t)] = np.asarray(vec, dtype=np.float32)
            rows.append((key(t), np.asarray(vec, dtype=np.float16).tobytes()))
        db.executemany("INSERT OR REPLACE INTO v VALUES (?, ?)", rows)
        db.commit()
    return [cache[key(t)] for t in texts]


def _chunks(text: str) -> list[str]:
    paras, out, cur = [p for p in text.split("\n") if p.strip()], [], ""
    for p in paras:
        if len(cur) + len(p) > CHUNK and cur:
            out.append(cur)
            cur = ""
        cur += p[:CHUNK * 2] + "\n"
    if cur.strip():
        out.append(cur)
    return out or [text[:CHUNK]]


def semantic_scores(v: Path, q: str, order: list[str]) -> dict[str, float]:
    import numpy as np

    qv = next(iter(_model().query_embed([q])))
    out = {}
    for r in order:
        cs = _chunks((v / r).read_text(encoding="utf-8", errors="replace"))
        vs = _vecs(cs)
        out[r] = float(max(np.dot(qv, x) / (np.linalg.norm(qv) * np.linalg.norm(x) + 1e-9) for x in vs))
    return out


def rrf(order: list[str], sem: dict[str, float], k: int = 60, w_sem: float = 1.0) -> list[str]:
    srank = {r: i + 1 for i, r in enumerate(sorted(order, key=lambda r: -sem[r]))}
    return sorted(order, key=lambda r: -(1 / (k + order.index(r) + 1) + w_sem / (k + srank[r])))


def main_semantic() -> int:
    rows = lme.load_questions()
    split = lme.split_of(rows)
    which = sys.argv[2] if len(sys.argv) > 2 else "dev"
    rows = [r for r in rows if split[r["id"]] == which]
    methods = ["krouter top5", "semantic only", "rrf k60", "rrf k10", "rrf k60 w2"]
    stat = {m: collections.Counter() for m in methods}
    with tempfile.TemporaryDirectory() as tmp:
        for n, it in enumerate(rows, 1):
            os.environ["KROUTER_CACHE_DIR"] = f"{tmp}/{it['id']}"
            v = Path(it["vault"])
            o = ranked(v, it["q"])
            sem = semantic_scores(v, it["q"], o) if o else {}
            picks = {"krouter top5": o[:5], "semantic only": sorted(o, key=lambda r: -sem[r])[:5],
                     "rrf k60": rrf(o, sem, 60)[:5], "rrf k10": rrf(o, sem, 10)[:5], "rrf k60 w2": rrf(o, sem, 60, 2.0)[:5]}
            sid = lambda r: it["pages"].get(r, {}).get("sid")
            ans = set(it["answer_sessions"])
            for m in methods:
                got = {sid(r) for r in picks[m]}
                stat[m]["all"] += ans <= got
                stat[m][f"all:{it['type']}"] += ans <= got
            if n % 40 == 0:
                print(f"... {n}/{len(rows)}", flush=True)
    for m, s in stat.items():
        print(f"{m:14} all {s['all']}/{len(rows)} | " + ", ".join(f"{k[4:]} {v}" for k, v in sorted(s.items()) if k.startswith("all:")))
    return 0


if __name__ == "__main__" and len(sys.argv) > 1 and sys.argv[1] == "semantic":
    raise SystemExit(main_semantic())


# ---------- question decomposition (one sub-query per event), interleaved ----------
import re as _re

_SPLIT = _re.compile(r"\s*(?:,|;|:|\band then\b|\bbetween\b|\band\b|\bor\b|\bafter\b|\bbefore\b|\bwhen\b|\bsince\b)\s*", _re.I)


def subqueries(q: str) -> list[str]:
    body = _re.sub(r"^(how many|which|what|when|did|was|were|is|in what)\b[^,:]*?\b(did i|have i|was i|i)\b", "", q, flags=_re.I)
    parts = [p.strip(" ?.") for p in _SPLIT.split(body)]
    parts = [p for p in parts if len(ri.tokens(p)) >= 2]
    return parts if len(parts) >= 2 else []


def decompose(v: Path, q: str, order: list[str], k: int = 5) -> list[str]:
    subs = subqueries(q)
    if not subs:
        return order[:k]
    lists = [ranked(v, s, 10) for s in subs[:4]]
    chosen: list[str] = []
    for depth in range(10):
        for lst in lists:
            if depth < len(lst) and lst[depth] not in chosen:
                chosen.append(lst[depth])
            if len(chosen) >= k:
                return chosen
    for r in order:
        if len(chosen) >= k:
            break
        if r not in chosen:
            chosen.append(r)
    return chosen


def decompose_fill(v: Path, q: str, order: list[str], k: int = 5) -> list[str]:
    """Keep KRouter's top 3, then each sub-query's best page not yet in, then the rest by rank."""
    subs = subqueries(q)
    chosen = order[:3]
    for s in subs[:4]:
        for r in ranked(v, s, 5):
            if r not in chosen:
                chosen.append(r)
                break
    for r in order:
        if r not in chosen:
            chosen.append(r)
    return chosen[:k]


def main_decompose() -> int:
    rows = lme.load_questions()
    split = lme.split_of(rows)
    rows = [r for r in rows if split[r["id"]] == (sys.argv[2] if len(sys.argv) > 2 else "dev")]
    methods = {"krouter top5": lambda v, q, o: o[:5], "decompose": decompose, "decompose_fill": decompose_fill}
    stat = {m: collections.Counter() for m in methods}
    split_n = 0
    with tempfile.TemporaryDirectory() as tmp:
        for it in rows:
            os.environ["KROUTER_CACHE_DIR"] = f"{tmp}/{it['id']}"
            v = Path(it["vault"])
            o = ranked(v, it["q"])
            split_n += bool(subqueries(it["q"]))
            sid = lambda r: it["pages"].get(r, {}).get("sid")
            ans = set(it["answer_sessions"])
            for m, f in methods.items():
                got = {sid(r) for r in f(v, it["q"], o)}
                stat[m]["all"] += ans <= got
                stat[m][f"all:{it['type']}"] += ans <= got
    print("questions split into sub-queries:", split_n, "of", len(rows))
    for m, s in stat.items():
        print(f"{m:15} all {s['all']}/{len(rows)} | " + ", ".join(f"{k[4:]} {v}" for k, v in sorted(s.items()) if k.startswith("all:")))
    return 0


if __name__ == "__main__" and len(sys.argv) > 1 and sys.argv[1] == "decompose":
    raise SystemExit(main_decompose())


# ---------- Hindsight's recall, rebuilt: arms -> RRF -> cross-encoder over dated passages -> recency boost ----------
# hindsight engine/search: retrieval.py (parallel arms), fusion.py (RRF k=60), reranking.py (pairs of
# [query, "[Date: June 5, 2022 (2022-06-05)] text"], sigmoid of logits, combined = CE * recency_boost *
# temporal_boost, each boost 1 + 0.2 * (x - 0.5)), recency linear over 365 days.
import datetime as _dt
import re as _re2

_CE = {}


def _ce():
    if "m" not in _CE:
        from fastembed.rerank.cross_encoder import TextCrossEncoder

        _CE["m"] = TextCrossEncoder("jinaai/jina-reranker-v2-base-multilingual",
                                    cache_dir=os.path.expanduser("~/.cache/krouter-eval/fastembed"),
                                    specific_model_path=os.environ["KROUTER_RERANK_PATH"])
    return _CE["m"]


def _page_date(text: str) -> str | None:
    m = _re2.search(r"(?m)^date:\s*(\d{4}-\d{2}-\d{2})", text[:400])
    return m.group(1) if m else None


def _body(text: str) -> str:
    return _re2.sub(r"(?s)\A---.*?---\s*", "", text)


def semantic_arm(v: Path, q: str, n: int = 20) -> tuple[list[str], dict[str, float]]:
    """Whole-vault semantic arm: each page scored by its best chunk's cosine to the question."""
    import numpy as np

    qv = next(iter(_model().query_embed([q])))
    qv = qv / (np.linalg.norm(qv) + 1e-9)
    sc = {}
    for p in sorted(v.rglob("*.md")):
        rel = p.relative_to(v).as_posix()
        vs = _vecs(_chunks(_body(p.read_text(encoding="utf-8", errors="replace"))))
        sc[rel] = float(max(np.dot(qv, x) / (np.linalg.norm(x) + 1e-9) for x in vs)) if vs else 0.0
    return sorted(sc, key=lambda r: -sc[r])[:n], sc


def rrf_lists(lists: list[list[str]], k: int = 60) -> list[str]:
    s: dict[str, float] = collections.defaultdict(float)
    for lst in lists:
        for i, r in enumerate(lst):
            s[r] += 1.0 / (k + i + 1)
    return sorted(s, key=lambda r: -s[r])


def ce_scores(v: Path, q: str, pool: list[str]) -> dict[str, float]:
    pairs, owner = [], []
    for r in pool:
        text = (v / r).read_text(encoding="utf-8", errors="replace")
        d = _page_date(text)
        head = ""
        if d:
            dd = _dt.date.fromisoformat(d)
            head = f"[Date: {dd.strftime('%B %d, %Y')} ({d})] "
        for c in _chunks(_body(text)):
            pairs.append(head + c)
            owner.append(r)
    out = {r: 0.0 for r in pool}
    if not pairs:
        return out
    for r, s in zip(owner, _ce().rerank(q, pairs, batch_size=16)):
        out[r] = max(out[r], 1.0 / (1.0 + math.exp(-float(s))))
    return out


def recency_boost(v: Path, rel: str, asked: str | None, window: float = 365.0, alpha: float = 0.2) -> float:
    d = _page_date((v / rel).read_text(encoding="utf-8", errors="replace")[:400])
    if not d or not asked:
        return 1.0
    age = (_dt.date.fromisoformat(asked[:10]) - _dt.date.fromisoformat(d)).days
    rec = max(0.1, 1.0 - max(0, age) / window)
    return 1.0 + alpha * (rec - 0.5)


def main_hindsight() -> int:
    import time

    rows = lme.load_questions()
    split = lme.split_of(rows)
    rows = [r for r in rows if split[r["id"]] == (sys.argv[2] if len(sys.argv) > 2 else "dev")]
    if len(sys.argv) > 3:
        rows = rows[: int(sys.argv[3])]
    methods = ["krouter top5", "sem rerank of lex20", "rrf within lex20", "semantic arm top5", "rrf(lex,sem) top5",
               "ce over lex20", "ce over rrf pool", "ce+recency over rrf pool"]
    stat = {m: collections.Counter() for m in methods}
    t0 = time.time()
    with tempfile.TemporaryDirectory() as tmp:
        for n, it in enumerate(rows, 1):
            os.environ["KROUTER_CACHE_DIR"] = f"{tmp}/{it['id']}"
            v = Path(it["vault"])
            lex = ranked(v, it["q"])
            sem, sc = semantic_arm(v, it["q"])
            pool = rrf_lists([lex, sem])[:30]
            ce = ce_scores(v, it["q"], list(dict.fromkeys(pool + lex)))
            ce_lex = sorted(lex, key=lambda r: -ce[r])
            ce_pool = sorted(pool, key=lambda r: -ce[r])
            ce_rec = sorted(pool, key=lambda r: -ce[r] * recency_boost(v, r, it.get("date")))
            picks = {"krouter top5": lex[:5], "sem rerank of lex20": sorted(lex, key=lambda r: -sc.get(r, 0))[:5],
                     "rrf within lex20": rrf(lex, {r: sc.get(r, 0) for r in lex}, 60)[:5], "semantic arm top5": sem[:5], "rrf(lex,sem) top5": pool[:5],
                     "ce over lex20": ce_lex[:5], "ce over rrf pool": ce_pool[:5], "ce+recency over rrf pool": ce_rec[:5]}
            sid = lambda r: it["pages"].get(r, {}).get("sid")
            ans = set(it["answer_sessions"])
            for m in methods:
                got = {sid(r) for r in picks[m]}
                stat[m]["all"] += ans <= got
                stat[m][f"all:{it['type']}"] += ans <= got
            if n % 20 == 0:
                print(f"... {n}/{len(rows)} {time.time() - t0:.0f}s | " +
                      ", ".join(f"{m} {stat[m]['all']}" for m in methods), flush=True)
    for m in methods:
        s = stat[m]
        print(f"{m:26} all {s['all']}/{len(rows)} | " + ", ".join(f"{k[4:]} {v}" for k, v in sorted(s.items()) if k.startswith("all:")))
    return 0


if __name__ == "__main__" and len(sys.argv) > 1 and sys.argv[1] == "hindsight":
    raise SystemExit(main_hindsight())


# ---------- the cheap form: cross-encoder over KRouter's own 20, each page's 3 best passages ----------
def best_chunks(q: str, text: str, k: int = 3) -> list[str]:
    qt = set(ri.tokens(q))
    cs = _chunks(_body(text))
    return sorted(cs, key=lambda c: -(len(qt & set(ri.tokens(c))) + 1e-3 / (1 + cs.index(c))))[:k]


def ce_page_scores(v: Path, q: str, pool: list[str], k: int = 3, dated: bool = True) -> dict[str, float]:
    pairs, owner = [], []
    for r in pool:
        text = (v / r).read_text(encoding="utf-8", errors="replace")
        d = _page_date(text) if dated else None
        head = f"[Date: {_dt.date.fromisoformat(d).strftime('%B %d, %Y')} ({d})] " if d else ""
        for c in best_chunks(q, text, k):
            pairs.append(head + c)
            owner.append(r)
    out = {r: 0.0 for r in pool}
    for r, s in zip(owner, _ce().rerank(q, pairs, batch_size=4) if pairs else []):
        out[r] = max(out[r], 1.0 / (1.0 + math.exp(-float(s))))
    return out


def main_ce() -> int:
    import json
    import time

    rows = lme.load_questions()
    split = lme.split_of(rows)
    rows = [r for r in rows if split[r["id"]] == (sys.argv[2] if len(sys.argv) > 2 else "dev")]
    methods = ["krouter top5", "ce", "ce+recency", "ce top3 + krouter", "rrf(krouter, ce)"]
    stat = {m: collections.Counter() for m in methods}
    keep = []
    t0 = time.time()
    with tempfile.TemporaryDirectory() as tmp:
        for n, it in enumerate(rows, 1):
            os.environ["KROUTER_CACHE_DIR"] = f"{tmp}/{it['id']}"
            v = Path(it["vault"])
            lex = ranked(v, it["q"])
            ce = ce_page_scores(v, it["q"], lex)
            by_ce = sorted(lex, key=lambda r: -ce[r])
            by_rec = sorted(lex, key=lambda r: -ce[r] * recency_boost(v, r, it.get("date")))
            mix = list(dict.fromkeys(by_ce[:3] + lex))
            picks = {"krouter top5": lex[:5], "ce": by_ce[:5], "ce+recency": by_rec[:5], "ce top3 + krouter": mix[:5],
                     "rrf(krouter, ce)": rrf_lists([lex, by_ce])[:5]}
            sid = lambda r: it["pages"].get(r, {}).get("sid")
            ans = set(it["answer_sessions"])
            for m in methods:
                got = {sid(r) for r in picks[m]}
                stat[m]["all"] += ans <= got
                stat[m][f"all:{it['type']}"] += ans <= got
            keep.append({"id": it["id"], "type": it["type"], "lex": lex, "ce": ce})
            if n % 20 == 0:
                print(f"... {n}/{len(rows)} {time.time() - t0:.0f}s | " + ", ".join(f"{m} {stat[m]['all']}" for m in methods),
                      flush=True)
    Path(os.path.expanduser("~/.cache/krouter-eval/ce_dev.json")).write_text(json.dumps(keep))
    for m in methods:
        s = stat[m]
        print(f"{m:20} all {s['all']}/{len(rows)} | " + ", ".join(f"{k[4:]} {v}" for k, v in sorted(s.items()) if k.startswith("all:")))
    return 0


if __name__ == "__main__" and len(sys.argv) > 1 and sys.argv[1] == "ce":
    raise SystemExit(main_ce())


# ---------- per-passage scores, kept, so page counts / passages per page can be compared without re-running ----------
def main_cegrid() -> int:
    import json
    import time

    global CHUNK
    CHUNK = int(sys.argv[3]) if len(sys.argv) > 3 else 1000
    rows = lme.load_questions()
    split = lme.split_of(rows)
    rows = [r for r in rows if split[r["id"]] == sys.argv[2]]
    keep = []
    t0 = time.time()
    with tempfile.TemporaryDirectory() as tmp:
        for n, it in enumerate(rows, 1):
            os.environ["KROUTER_CACHE_DIR"] = f"{tmp}/{it['id']}"
            v = Path(it["vault"])
            lex = ranked(v, it["q"])
            pairs, owner = [], []
            for pi, r in enumerate(lex):
                text = (v / r).read_text(encoding="utf-8", errors="replace")
                d = _page_date(text)
                head = f"[Date: {_dt.date.fromisoformat(d).strftime('%B %d, %Y')} ({d})] " if d else ""
                for ci, c in enumerate(best_chunks(it["q"], text, 3)):
                    pairs.append(head + c)
                    owner.append((pi, ci))
            t = time.time()
            sc = [float(s) for s in _ce().rerank(it["q"], pairs, batch_size=4)] if pairs else []
            keep.append({"id": it["id"], "type": it["type"], "lex": lex, "own": owner, "s": sc,
                         "sec": round(time.time() - t, 2), "chars": sum(map(len, pairs))})
            if n % 40 == 0:
                print(f"... {n}/{len(rows)} {time.time() - t0:.0f}s", flush=True)
    Path(os.path.expanduser(f"~/.cache/krouter-eval/cegrid_{sys.argv[2]}_{CHUNK}.json")).write_text(json.dumps(keep))
    return 0


if __name__ == "__main__" and len(sys.argv) > 1 and sys.argv[1] == "cegrid":
    raise SystemExit(main_cegrid())
