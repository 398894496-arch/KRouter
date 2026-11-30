#!/usr/bin/env python3
"""Set 58 (bench/memory_honesty/HELDOUT.md): Hindsight on the same messages, the same host and the same vault as set 57 B.
Runs in Hindsight's own environment (`pip install hindsight-all`, the embedded server with its own PostgreSQL):

    DEEPSEEK_API_KEY=... python hs_bench.py serve --work DIR          # keeps a server up; writes its URL to DIR/hs_url
    python hs_bench.py load --work DIR                                 # every page of DIR/vault into bank `set58-<DIR name>`

Hindsight as it ships: `HindsightServer` with its default local embedding and reranking models; the LLM it uses to
extract facts is `deepseek-flash`, the same model that plays the host. Each page is retained whole (front matter with
`status`, `supersedes`, `superseded_by` included), with its `date` as the timestamp and its path as `document_id`, so
Hindsight has what KRouter has to tell a page in force from the one it replaced.
"""

from __future__ import annotations

import argparse
import os
import re
import signal
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

BANK = "set58"
SYSTEM_DIR = "90 系统文件/"


def pages(v: Path) -> list[str]:
    return sorted(p.relative_to(v).as_posix() for p in v.rglob("*.md")
                  if not p.relative_to(v).as_posix().startswith(SYSTEM_DIR))


def serve(work: Path) -> int:
    from hindsight import HindsightServer

    server = HindsightServer(llm_provider="deepseek", llm_model="deepseek-flash",
                             llm_api_key=os.environ["DEEPSEEK_API_KEY"], log_level="warning")
    t = time.time()
    server.start(timeout=900)  # 默认只等 30 秒；第一次要建库、载入两个本地模型，这台机器上不够
    try:
        (work / "hs_url").write_text(server.url, encoding="utf-8")
        print(f"hindsight up at {server.url} after {time.time() - t:.0f}s", flush=True)
        stop = {"now": False}
        signal.signal(signal.SIGTERM, lambda *_: stop.update(now=True))
        while not stop["now"]:
            time.sleep(1)
    finally:
        server.stop()
    return 0


def load(work: Path) -> int:
    from hindsight import HindsightClient

    c = HindsightClient(base_url=(work / "hs_url").read_text(encoding="utf-8").strip())
    bank = f"{BANK}-{work.name}"
    (work / "hs_bank").write_text(bank, encoding="utf-8")
    v = work / "vault"
    rels = pages(v)
    done_file = work / "hs_loaded.txt"
    done = set(done_file.read_text(encoding="utf-8").splitlines()) if done_file.exists() else set()
    todo = [r for r in rels if r not in done]
    t0 = time.time()

    import threading

    local = threading.local()
    url = (work / "hs_url").read_text(encoding="utf-8").strip()

    def one(rel: str) -> str:
        if not hasattr(local, "c"):  # 客户端底层是异步的，不能跨线程共用：每个线程一个
            local.c = HindsightClient(base_url=url)
        c = local.c
        text = (v / rel).read_text(encoding="utf-8")
        m = re.search(r"(?m)^(?:date|updated|created)\s*:\s*['\"]?(\d{4}-\d{2}-\d{2})", text[:600])
        for attempt in range(4):
            try:
                c.retain(bank_id=bank, content=text, document_id=rel, context=f"notes/{rel}",
                         timestamp=f"{m.group(1)}T12:00:00Z" if m else None)
                return rel
            except Exception as e:  # noqa: BLE001
                if attempt == 3:
                    print(f"failed {rel}: {type(e).__name__}: {str(e)[:200]}", flush=True)
                    return ""
                time.sleep(5 * (attempt + 1))
        return ""

    n = 0
    with ThreadPoolExecutor(4) as ex, done_file.open("a", encoding="utf-8") as fh:
        for rel in ex.map(one, todo):
            if rel:
                fh.write(rel + "\n")
                fh.flush()
                n += 1
                if n % 20 == 0:
                    print(f"... {n + len(done)}/{len(rels)} pages retained, {time.time() - t0:.0f}s", flush=True)
    print(f"retained {n} pages this run, {len(done) + n}/{len(rels)} in all, {time.time() - t0:.0f}s", flush=True)
    return 0 if len(done) + n == len(rels) else 1


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["serve", "load"])
    ap.add_argument("--work", required=True)
    a = ap.parse_args()
    work = Path(a.work).resolve()
    return serve(work) if a.cmd == "serve" else load(work)


if __name__ == "__main__":
    sys.exit(main())
