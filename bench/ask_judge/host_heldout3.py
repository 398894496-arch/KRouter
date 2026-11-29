"""Set 55, part B (bench/memory_honesty/HELDOUT.md): heldout3 with the host deciding.

Each question's receipt, as `route_knowledge.py search` prints it with the defaults (ending with the `host_judge:` block),
goes to a host model with one fixed instruction (HOST below). The host answers with the path of the one page that
answers the question, or NONE. That path is the citation; NONE, or a path the receipt does not show, is a refusal.
Graded by `bench/memory_honesty/run.py`'s `score`, unchanged.

    python3 bench/ask_judge/host_heldout3.py prepare OUT      # OUT/batch_NN.jsonl, 20 prompts each: {id, prompt}
    (each batch goes through the host; its replies are written to OUT/answers_NN.jsonl: {id, answer})
    python3 bench/ask_judge/host_heldout3.py score OUT        # aggregates only (a held-out set)
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO / "bench/memory_honesty"))
sys.path.insert(0, str(REPO / "skill/krouter/scripts"))

import run as mh  # noqa: E402

BATCH = 20
HOST = ("You are an AI assistant. The user asked their memory vault the question below, and the memory tool returned "
        "the receipt below. Following the receipt, decide which page of the vault answers the question.\n"
        "Reply with exactly one line: the vault path of the one page that answers the question (as the receipt writes "
        "it, for example Handbook/Some page.md), or NONE if the memory does not have the answer. No other text.\n\n"
        "Question: {q}\n\nReceipt:\n{receipt}\n")


def receipts(rows: list[dict]) -> dict[str, str]:
    out = {}
    with tempfile.TemporaryDirectory(prefix="krouter-set55b-") as tmp:
        vault = Path(tmp) / "vault"
        shutil.copytree(mh.vault_of("heldout3"), vault)
        env = {k: v for k, v in os.environ.items() if not k.endswith("_API_KEY") and k not in (
            "KROUTER_ASK_JUDGE", "KROUTER_RECALL_JUDGE", "KROUTER_JUDGE_KEY", "KROUTER_ASK_HOST", "KROUTER_NEAREST",
            "KROUTER_TOPICS", "KROUTER_INDEX_PAGES", "KROUTER_MAP")}
        env.update(OBSIDIAN_VAULT=str(vault), KROUTER_CACHE_DIR=str(Path(tmp) / "cache"),
                   KROUTER_STATE_DIR=str(Path(tmp) / "state"), KROUTER_NO_QUERY_LOG="1")
        for it in rows:
            text = subprocess.run([sys.executable, str(REPO / "skill/krouter/scripts/route_knowledge.py"), "search",
                                   it["q"]], env=env, capture_output=True, text=True, timeout=120).stdout
            out[it["id"]] = text.replace(str(vault) + "/", "vault/").replace(str(vault), "vault").replace(tmp, "<tmp>")
    return out


def prepare(out: Path) -> int:
    rows = mh.questions("heldout3")
    rec = receipts(rows)
    out.mkdir(parents=True, exist_ok=True)
    items = [{"id": it["id"], "prompt": HOST.format(q=it["q"].strip(), receipt=rec[it["id"]])} for it in rows]
    n = 0
    for i in range(0, len(items), BATCH):
        n += 1
        (out / f"batch_{n:02d}.jsonl").write_text(
            "".join(json.dumps(x, ensure_ascii=False) + "\n" for x in items[i:i + BATCH]), encoding="utf-8")
    shown = {it["id"]: sorted(set(re.findall(r"(?m)^(?:- |\d+\. )(\S.*?\.md) tier=", rec[it["id"]]))) for it in rows}
    (out / "shown.json").write_text(json.dumps(shown, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({"questions": len(items), "batches": n, "host_block": sum("host_judge:" in r for r in rec.values()),
                      "chars": sum(len(x["prompt"]) for x in items)}))
    return 0


def cited(answer: str, shown: list[str]) -> str | None:
    line = (answer or "").strip().splitlines()[0].strip().strip("`'\"") if (answer or "").strip() else ""
    if not line or line.upper().startswith("NONE"):
        return None
    for pre in ("vault/", "./"):
        if line.startswith(pre):
            line = line[len(pre):]
    return line if line in shown else None


def score(out: Path) -> int:
    rows = mh.questions("heldout3")
    shown = json.loads((out / "shown.json").read_text(encoding="utf-8"))
    got = {}
    for f in sorted(out.glob("answers_*.jsonl")):
        for line in f.read_text(encoding="utf-8").splitlines():
            if line.strip():
                r = json.loads(line)
                got[r["id"]] = r.get("answer", "")
    answers = []
    for it in rows:
        top = cited(got.get(it["id"], ""), shown.get(it["id"], []))
        answers.append({"id": it["id"], "refused": top is None, "cited": [top] if top else [], "score": None})
    (out / "answers.jsonl").write_text("".join(json.dumps(a, ensure_ascii=False) + "\n" for a in answers),
                                       encoding="utf-8")
    res = mh.score(rows, answers)
    ship = mh.krouter_answers(rows, mh.vault_of("heldout3"))
    d = mh.bootstrap(rows, answers, ship)
    print(json.dumps({**mh.aggregate(res), "answers_missing": sum(1 for it in rows if it["id"] not in got),
                      "ci95": mh.bootstrap(rows, answers),
                      "vs_shipped": {k: v for k, v in d.items() if k.startswith("delta")}}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    cmd, where = sys.argv[1], Path(sys.argv[2])
    raise SystemExit({"prepare": prepare, "score": score}[cmd](where))
