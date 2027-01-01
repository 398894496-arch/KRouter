#!/usr/bin/env python3
"""Whole-vault semantic recall: the arm that finds a page when the message shares no word with it.

Hindsight (engine/search/retrieval.py) runs a semantic arm beside BM25 and fuses the two by reciprocal rank (k=60);
basic-memory keeps chunk embeddings beside its full-text index the same way. KRouter's lexical recall cannot find a page
asked about in other words ("the field we said we would drop" for a page titled "API deprecation"). This module keeps
an embedding of every page's passages next to the recall index and, for a question, gives the pages whose best passage
is closest to it; recall_index fuses that list with its own ranking.

- The index lives beside the recall index (`semantic-<digest>.sqlite`), one row per passage, keyed by the page's
  mtime and size as the recall index saw them: a changed page is embedded again, a removed one is dropped.
- Embedding is slow on an ordinary laptop (a few passages a second), so it never holds a lookup up: `sync` embeds
  pages until its time budget runs out and the rest wait for the next call; `python3 semantic.py build` embeds the
  whole vault at once (the installer and the nightly job run it). A page not embedded yet is found by its words only.
- Secret pages are not embedded. Nothing leaves the machine: the model runs locally.

Needs the `fastembed` package and the model on this machine (`python3 semantic.py fetch`, or `fetch modelscope`;
`pip install "krouter-memory[semantic]"` brings fastembed). On by default when both are there; `KROUTER_SEMANTIC=0`
turns it off. Any failure: lexical recall alone, as before.
"""

from __future__ import annotations

import hashlib
import json
import os
import sqlite3
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

MODEL_NAME = "jinaai/jina-embeddings-v2-base-zh"  # 中英双语，768 维；fastembed 支持
FILES = ("onnx/model.onnx", "config.json", "tokenizer.json", "tokenizer_config.json", "special_tokens_map.json")
# 权重用官方的半精度版（321 MB）：和全精度（640 MB）同一段的向量余弦 0.9999、第 45 套开发半一样 61/72，载入后内存
# 772 → 591 MB；代价是 CPU 上建索引慢一倍（每段 314 → 651 ms），提问 39 → 76 ms。int8 版（162 MB）掉到 52/72，不用。
REMOTE = {"onnx/model.onnx": "onnx/model_fp16.onnx"}
SHA256 = {"onnx/model.onnx": "e180e57cda672d10f636abd163e76b6bf9a870fe7076500b6578eaadbb7b1b45"}
SIZES = {"config.json": 1441, "tokenizer.json": 2030772, "tokenizer_config.json": 1215, "special_tokens_map.json": 280}
SOURCES = {
    "huggingface": "https://huggingface.co/jinaai/jina-embeddings-v2-base-zh/resolve/main/",
    "modelscope": "https://modelscope.cn/models/jinaai/jina-embeddings-v2-base-zh/resolve/master/",
}
# ModelScope 上的 config.json 与 HuggingFace 不同（多了改动）；小文件一律从 HuggingFace 取，按大小核对
SMALL_FROM = "huggingface"
TOP = 10            # 语义这一路交给融合的页数
SYNC_BUDGET = 2.0   # 一次查询里最多花几秒补算新页（钩子里是 0：只用已经算好的）
PASSAGE = 1000
_STATE: dict = {}
_LIMITS: dict = {}


class limits:
    """Within this block, spend at most `budget` seconds embedding new pages during a lookup (the per-message hook
    passes 0: it uses what is already embedded)."""

    def __init__(self, budget: float | None = None):
        self.new = {"budget": budget}

    def __enter__(self):
        self.old = dict(_LIMITS)
        _LIMITS.update(self.new)
        return self

    def __exit__(self, *exc):
        _LIMITS.clear()
        _LIMITS.update(self.old)
        return False


def model_dir() -> Path:
    env = os.environ.get("KROUTER_SEMANTIC_MODEL")
    if env:
        return Path(env).expanduser()
    base = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache")
    return base / "krouter" / "models" / "jina-embeddings-v2-base-zh-fp16"


def enabled() -> bool:
    return os.environ.get("KROUTER_SEMANTIC", "1").strip().lower() not in ("0", "off", "false", "no")


def available() -> bool:
    if not enabled():
        return False
    if "ok" not in _STATE:
        ok = (model_dir() / "onnx" / "model.onnx").is_file()
        if ok:
            try:
                import fastembed  # noqa: F401
                import numpy  # noqa: F401
            except Exception:
                ok = False
        _STATE["ok"] = ok
    return _STATE["ok"]


def _model():
    if "m" not in _STATE:
        from fastembed import TextEmbedding

        threads = os.environ.get("KROUTER_SEMANTIC_THREADS")
        _STATE["m"] = TextEmbedding(MODEL_NAME, specific_model_path=str(model_dir()),
                                    **({"threads": int(threads)} if threads else {}))
    return _STATE["m"]


def store_path(recall_db: Path) -> Path:
    return recall_db.with_name(recall_db.name.replace("recall-", "semantic-", 1))


def connect(recall_db: Path) -> sqlite3.Connection:
    con = sqlite3.connect(store_path(recall_db), timeout=60)
    con.execute("PRAGMA journal_mode=WAL")
    con.execute("CREATE TABLE IF NOT EXISTS meta(k TEXT PRIMARY KEY, v TEXT)")
    row = con.execute("SELECT v FROM meta WHERE k='model'").fetchone()
    if not row or row[0] != MODEL_NAME:
        con.executescript("DROP TABLE IF EXISTS pages; DROP TABLE IF EXISTS vec;"
                          "CREATE TABLE pages(rel TEXT PRIMARY KEY, mtime_ns INTEGER, size INTEGER);"
                          "CREATE TABLE vec(rel TEXT, i INTEGER, b BLOB, PRIMARY KEY(rel, i));")
        con.execute("INSERT OR REPLACE INTO meta VALUES('model', ?)", (MODEL_NAME,))
        con.commit()
    # 一页算到一半时间到了：已算的段落留着，记下是哪一版的页，下次从这里接着算
    con.execute("CREATE TABLE IF NOT EXISTS partial(rel TEXT PRIMARY KEY, mtime_ns INTEGER, size INTEGER)")
    return con


def chunks(body: str, size: int = PASSAGE) -> list[str]:
    out, cur = [], ""
    for p in (p for p in body.split("\n") if p.strip()):
        if cur and len(cur) + len(p) > size:
            out.append(cur)
            cur = ""
        cur += p[: size * 2] + "\n"
    if cur.strip():
        out.append(cur)
    return out


def page_passages(vault: Path, rel: str) -> list[str] | None:
    """The passages to embed for one page: its title line, then its body in passages; None for a secret page."""
    import krouter_redact
    import recall_index as ri
    import zones

    try:
        text = (vault / rel).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return []
    meta, body = ri.split_frontmatter(text)
    if krouter_redact.is_secret_page(zones.canon(vault, rel), meta):
        return None
    if str(meta.get("type") or "").strip().lower() == "automation-log" or str(meta.get("status") or "").strip().lower() == "generated":
        return None
    title = str(meta.get("title") or Path(rel).stem)
    return [title] + chunks(body)


def sync(vault: Path, recall_con: sqlite3.Connection, recall_db: Path, budget: float | None) -> dict:
    """Embed the pages the recall index knows that are new or changed, until `budget` seconds are used (None: all);
    drop the ones it no longer has. The time is checked between batches of passages, not only between pages, and a
    page stopped half way keeps what was embedded and carries on from there next time. Returns
    {embedded, dropped, waiting}."""
    import numpy as np

    con = connect(recall_db)
    try:
        want = {rel: (m, s) for rel, m, s in recall_con.execute("SELECT rel, mtime_ns, size FROM files")}
        have = {rel: (m, s) for rel, m, s in con.execute("SELECT rel, mtime_ns, size FROM pages")}
        part = {rel: (m, s) for rel, m, s in con.execute("SELECT rel, mtime_ns, size FROM partial")}
        gone = [r for r in have if r not in want] + [r for r in part if r not in want and r not in have]
        for r in gone:
            con.execute("DELETE FROM pages WHERE rel = ?", (r,))
            con.execute("DELETE FROM partial WHERE rel = ?", (r,))
            con.execute("DELETE FROM vec WHERE rel = ?", (r,))
        # Prioritize normal/small newly-changed notes before huge (>32 KB) or automation-log pages so
        # freshly written rules/corrections are never starved behind a large log file under `budget`.
        todo = sorted(
            (r for r in want if have.get(r) != want[r]),
            key=lambda r: (1 if (want[r][1] > 32768 or "/自动化/" in f"/{r}") else 0, -want[r][0]),
        )
        if budget is not None and budget <= 0:
            con.commit()
            return {"embedded": 0, "dropped": len(gone), "waiting": len(todo)}
        start = time.monotonic()
        over = lambda: budget is not None and time.monotonic() - start > budget  # noqa: E731
        batch = 1 if budget is not None else 8  # 热查询里每次只算 1 段，严格守住时间预算不卡顿；离线 build 保持 batch=8 吞吐
        done = 0
        touched = bool(gone)
        for r in todo:
            if over():
                break
            ps = page_passages(vault, r)
            if part.get(r) == want[r]:
                at = con.execute("SELECT COUNT(*) FROM vec WHERE rel = ?", (r,)).fetchone()[0]
            else:
                at = 0
                con.execute("DELETE FROM vec WHERE rel = ?", (r,))
                con.execute("DELETE FROM pages WHERE rel = ?", (r,))
                con.execute("INSERT OR REPLACE INTO partial VALUES (?, ?, ?)", (r, *want[r]))
            ps = ps or []
            while at < len(ps):
                vs = list(_model().embed(ps[at:at + batch], batch_size=batch))
                con.executemany("INSERT OR REPLACE INTO vec VALUES (?, ?, ?)",
                                [(r, at + i, np.asarray(v, dtype=np.float16).tobytes()) for i, v in enumerate(vs)])
                at += len(vs)
                con.commit()
                touched = True
                if at < len(ps) and over():
                    break
            if at < len(ps):
                break
            con.execute("DELETE FROM partial WHERE rel = ?", (r,))
            con.execute("INSERT OR REPLACE INTO pages VALUES (?, ?, ?)", (r, *want[r]))
            con.commit()
            touched = True
            done += 1
        con.commit()
        if touched:
            _STATE.pop("matrix", None)
        return {"embedded": done, "dropped": len(gone), "waiting": len(todo) - done}
    finally:
        con.close()


def _matrix(recall_db: Path):
    """(rels per row, normalised vectors) for every embedded passage; kept while the store is unchanged."""
    import numpy as np

    path = store_path(recall_db)
    try:
        st = path.stat()
        wal = path.with_name(path.name + "-wal")
        key = (str(path), st.st_mtime_ns, st.st_size, wal.stat().st_mtime_ns if wal.exists() else 0)
    except OSError:
        return [], None
    got = _STATE.get("matrix")
    if got and got[0] == key:
        return got[1], got[2]
    con = sqlite3.connect(f"file:{path}?mode=ro", uri=True, timeout=60)
    try:
        rows = con.execute("SELECT rel, b FROM vec").fetchall()
    finally:
        con.close()
    if not rows:
        return [], None
    rels = [r for r, _ in rows]
    m = np.frombuffer(b"".join(b for _, b in rows), dtype=np.float16).reshape(len(rows), -1).astype(np.float32)
    m /= np.linalg.norm(m, axis=1, keepdims=True) + 1e-9
    _STATE["matrix"] = (key, rels, m)
    return rels, m


def search(vault: Path, query: str, recall_con: sqlite3.Connection, recall_db: Path, k: int = TOP,
           budget: float | None = None) -> list[tuple[str, float]] | None:
    """The `k` pages whose best passage is closest to `query`, best first, as (rel, cosine); None when not available
    or on any failure (the caller then ranks by words alone)."""
    if not available() or not query.strip():
        return None
    try:
        import numpy as np

        b = budget if budget is not None else _LIMITS.get("budget")
        if b is None:
            try:
                b = float(os.environ.get("KROUTER_SEMANTIC_SYNC") or SYNC_BUDGET)
            except ValueError:
                b = SYNC_BUDGET
        # Hot-path latency guard: when an embedding matrix already exists on disk/in RAM, throttle incremental
        # synchronous embedding to at most once per `KROUTER_SEMANTIC_SYNC_INTERVAL` seconds (default 60s) so
        # live queries never stall 2-15s re-embedding huge notes and thrashing the cached matrix on every lookup.
        rels, m = _matrix(recall_db)
        try:
            sync_every = float(os.environ.get("KROUTER_SEMANTIC_SYNC_INTERVAL") or 60.0)
        except ValueError:
            sync_every = 60.0
        now_wall = time.time()
        sync_key = str(recall_db)
        ts_file = store_path(recall_db).with_suffix(".sync_ts")
        last_sync = _STATE.get("last_sync", {}).get(sync_key, 0.0)
        if last_sync <= 0.0:
            try:
                last_sync = float(ts_file.read_text(encoding="utf-8").strip())
            except (OSError, ValueError):
                last_sync = 0.0
        need_sync = (m is None) or (b is None) or (sync_every <= 0) or (now_wall - last_sync >= sync_every)
        if need_sync and (b is None or b > 0):
            sync(vault, recall_con, recall_db, b)
            done_wall = time.time()
            _STATE.setdefault("last_sync", {})[sync_key] = done_wall
            try:
                ts_file.write_text(f"{done_wall:.3f}\n", encoding="utf-8")
            except OSError:
                pass
            rels, m = _matrix(recall_db)
        if m is None:
            return None
        q = np.asarray(next(iter(_model().query_embed([query]))), dtype=np.float32)
        q /= np.linalg.norm(q) + 1e-9
        sims = m @ q
        best: dict[str, float] = {}
        n_rows = len(sims)
        top_pool = min(n_rows, max(k * 16, 256))
        if top_pool < n_rows:
            cand_idx = np.argpartition(-sims, top_pool - 1)[:top_pool]
            order = cand_idx[np.argsort(-sims[cand_idx])]
        else:
            order = np.argsort(-sims)
        for i in order:
            r = rels[int(i)]
            if r not in best:
                best[r] = float(sims[int(i)])
                if len(best) >= k:
                    break
        if len(best) < k and top_pool < n_rows:
            for i in np.argsort(-sims):
                r = rels[int(i)]
                if r not in best:
                    best[r] = float(sims[int(i)])
                    if len(best) >= k:
                        break
        return list(best.items())
    except Exception as exc:  # 模型坏了、库被锁、内存不够：只用字面检索
        if os.environ.get("KROUTER_SEMANTIC_DEBUG"):
            print(f"semantic: {exc!r}", file=sys.stderr)
        return None


def _matches(path: Path, sha: str | None, size: int | None) -> bool:
    if not path.is_file():
        return False
    if size is not None:
        return path.stat().st_size == size
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest() == sha


def download(dest: Path, files: list[tuple[str, str, str | None, int | None]]) -> int:
    """Fetch (local name, url, sha256 or None, size or None) into `dest`; keep a file only when it matches. Files
    already there and matching are left alone."""
    import urllib.request

    for name, url, sha, size in files:
        target = dest / name
        if _matches(target, sha, size):
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        tmp = target.with_name(target.name + ".part")
        print(f"fetching {url}", file=sys.stderr)
        with urllib.request.urlopen(url, timeout=60) as r, open(tmp, "wb") as f:
            for b in iter(lambda: r.read(1 << 20), b""):
                f.write(b)
        if not _matches(tmp, sha, size):
            tmp.unlink()
            print(f"{name} from {url} does not match its {'sha256' if sha else 'size'}; not kept", file=sys.stderr)
            return 1
        tmp.replace(target)
    print(f"model in {dest}")
    return 0


def fetch(source: str = "huggingface") -> int:
    """Download the model into `model_dir()`: the weights from `source`, kept only if their sha256 matches; the small
    files from HuggingFace (ModelScope's config.json differs), kept only if their size does."""
    return download(model_dir(), [(n, SOURCES[source] + REMOTE.get(n, n), SHA256[n], None) if n in SHA256 else
                                  (n, SOURCES[SMALL_FROM] + n, None, SIZES[n]) for n in FILES])


def pick_source() -> str:
    """The faster of the two sources here, by the time each takes to send its first megabyte of the weights."""
    import urllib.request

    best, speed = "huggingface", 0.0
    for name, base in SOURCES.items():
        req = urllib.request.Request(base + REMOTE["onnx/model.onnx"], headers={"Range": "bytes=0-1048575"})
        t = time.monotonic()
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                n = len(r.read())
        except Exception:
            continue
        rate = n / max(1e-3, time.monotonic() - t)
        if rate > speed:
            best, speed = name, rate
    return best


def setup(source: str, vault: str) -> int:
    """One command for the optional extras: an environment with fastembed (`krouter_home.extras_venv()`), both models
    (semantic recall and passage reranking), and the vault's semantic index. The hooks, lookups and the MCP server use
    that environment from then on, with nothing to set."""
    import subprocess

    import krouter_home
    import rerank

    env_dir = krouter_home.extras_venv()
    py = next((p for p in (env_dir / "bin" / "python", env_dir / "Scripts" / "python.exe") if p.is_file()), None)
    if py is None:
        print(f"creating {env_dir}", file=sys.stderr)
        subprocess.run([sys.executable, "-m", "venv", str(env_dir)], check=True)
        py = next(p for p in (env_dir / "bin" / "python", env_dir / "Scripts" / "python.exe") if p.is_file())
    subprocess.run([str(py), "-m", "pip", "install", "--quiet", "--upgrade", "fastembed>=0.6,<0.8", "numpy"],
                   check=True)
    src = pick_source() if source == "auto" else source
    print(f"downloading the models from {src}", file=sys.stderr)
    if fetch(src) or rerank.fetch(src):
        return 1
    vault = vault or krouter_home.vault_path()
    if vault and Path(vault).expanduser().is_dir():
        env = {**os.environ, "KROUTER_NO_EXTRAS": "", "KROUTER_SEMANTIC": "1"}
        return subprocess.run([str(py), str(HERE / "semantic.py"), "build", str(Path(vault).expanduser())],
                              env=env).returncode
    print("no vault given or recorded: run `semantic.py build VAULT` when there is one", file=sys.stderr)
    return 0


def build(vault: Path) -> int:
    """Embed every page of the vault now (the recall index is brought up to date first)."""
    import recall_index as ri

    if not available():
        print("semantic: off (no fastembed, no model, or KROUTER_SEMANTIC=0)", file=sys.stderr)
        return 1
    db = ri.cache_path(vault)
    con = ri.connect(db)
    try:
        ri.refresh(vault, con)
        t = time.monotonic()
        got = sync(vault, con, db, None)
    finally:
        con.close()
    print(f"semantic: {got['embedded']} pages embedded, {got['dropped']} dropped in {time.monotonic() - t:.0f}s")
    return 0


NIGHTLY_BUDGET = 1800.0  # 夜间补算最多半小时；第一次整库要一两个小时，分几晚算完（或手动 semantic.py build）


def nightly(vault: Path) -> int:
    """The nightly step: embed what changed since the last lookups, so the hook (which embeds nothing) sees today's
    pages. One JSON line for nightly.py; off, not failed, when semantic recall is not installed."""
    import recall_index as ri

    if not available():
        print(json.dumps({"embed": "off"}))
        return 0
    db = ri.cache_path(vault)
    con = ri.connect(db)
    try:
        ri.refresh(vault, con)
        t = time.monotonic()
        got = sync(vault, con, db, float(os.environ.get("KROUTER_SEMANTIC_NIGHTLY") or NIGHTLY_BUDGET))
    finally:
        con.close()
    print(json.dumps({"embed": "done", **got, "seconds": round(time.monotonic() - t)}))
    return 0


def main(argv: list[str]) -> int:
    if argv[:1] == ["fetch"]:
        src = argv[1] if len(argv) > 1 else os.environ.get("KROUTER_SEMANTIC_SOURCE", "huggingface")
        if src not in SOURCES:
            print(f"usage: semantic.py fetch [{'|'.join(SOURCES)}]", file=sys.stderr)
            return 2
        return fetch(src)
    if argv[:1] == ["setup"]:
        rest = argv[1:]
        src = next((a.split("=", 1)[1] for a in rest if a.startswith("--source=")), "auto")
        vault = next((a for a in rest if not a.startswith("--")), "")
        if src not in ("auto", *SOURCES):
            print(f"usage: semantic.py setup [--source=auto|{'|'.join(SOURCES)}] [VAULT]", file=sys.stderr)
            return 2
        return setup(src, vault)
    if argv[:1] == ["build"]:
        vault = Path(argv[1] if len(argv) > 1 else os.environ.get("OBSIDIAN_VAULT", "")).expanduser()
        if not str(vault) or not vault.is_dir():
            print("usage: semantic.py build VAULT (or OBSIDIAN_VAULT)", file=sys.stderr)
            return 2
        return build(vault)
    if argv[:1] == ["nightly"]:
        rest = [a for a in argv[1:] if a != "--vault"]
        vault = Path(rest[0] if rest else os.environ.get("OBSIDIAN_VAULT", "")).expanduser()
        if not str(vault) or not vault.is_dir():
            print("usage: semantic.py nightly --vault VAULT", file=sys.stderr)
            return 2
        return nightly(vault)
    if argv[:1] == ["status"]:
        print(f"semantic: {'on' if available() else 'off'}; model {model_dir()}")
        return 0
    print("usage: semantic.py setup [--source=auto|huggingface|modelscope] [VAULT] | fetch [huggingface|modelscope]"
          " | build VAULT | nightly --vault VAULT | status", file=sys.stderr)
    return 2


if __name__ == "__main__":
    if sys.argv[1:2] and sys.argv[1] in ("status", "build", "nightly"):  # 和钩子、查询一样：用系统的 python3 运行时切到专用环境，免得 status 说 off
        import krouter_home

        krouter_home.reexec_with_extras(str(Path(__file__).resolve()), sys.argv[1:])
    raise SystemExit(main(sys.argv[1:]))
