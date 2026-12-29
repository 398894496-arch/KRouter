#!/usr/bin/env python3
"""Strict contamination firewall for `krouter-gate-m3` training data.

Ensures zero overlap between candidate training pairs and ANY KRouter benchmark/eval dataset:
  - bench/memory_honesty/heldout.jsonl, heldout2.jsonl.gz, heldout3.jsonl.gz
  - bench/memory_honesty/questions.jsonl, questions_dev2.jsonl, questions_dev3.jsonl
  - bench/memory_honesty/vault/, vault2/, vault3/
  - bench/paraphrase_probe/run.py
  - bench/gate_distill/blind_eval_60.jsonl (if present)

Drops any pair with:
  1. Exact normalized match on query or passage body; OR
  2. Character 6-gram Jaccard >= THRESH_CHAR (default 0.35) against any protected benchmark text; OR
  3. Duplicate (query, passage) within the training file itself.

Writes a clean JSONL plus a verifiable SHA-256 `leakage_audit.json`.
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import importlib.util
import json
import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
NORM_RE = re.compile(r"[\s\W_]+", re.UNICODE)


def normalize(text: str) -> str:
    return NORM_RE.sub("", (text or "").lower())


def char_ngrams(norm_text: str, n: int = 6) -> set[str]:
    if len(norm_text) < n:
        return {norm_text} if norm_text else set()
    return {norm_text[i:i + n] for i in range(len(norm_text) - n + 1)}


def jaccard(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    inter = len(a & b)
    if inter == 0:
        return 0.0
    return inter / len(a | b)


def _strip_frontmatter(raw: str) -> str:
    if raw.startswith("---"):
        parts = raw.split("---", 2)
        if len(parts) == 3:
            return parts[2]
    return raw


def load_protected_corpus() -> tuple[list[dict], dict[str, int]]:
    """Load all protected benchmark queries and vault notes."""
    items: list[dict] = []
    counts: dict[str, int] = {}

    def add(source: str, text: str) -> None:
        nt = normalize(text)
        if len(nt) < 6:
            return
        items.append({"source": source, "norm": nt, "grams": char_ngrams(nt)})
        counts[source] = counts.get(source, 0) + 1

    mh = REPO / "bench/memory_honesty"
    for fname in ("heldout.jsonl", "heldout2.jsonl.gz", "heldout3.jsonl.gz",
                  "questions.jsonl", "questions_dev2.jsonl", "questions_dev3.jsonl"):
        p = mh / fname
        if not p.is_file():
            continue
        opener = gzip.open if fname.endswith(".gz") else open
        with opener(p, "rt", encoding="utf-8") as fh:
            for line in fh:
                if not line.strip():
                    continue
                row = json.loads(line)
                if row.get("q"):
                    add(f"mh/{fname}", str(row["q"]))
                if row.get("evidence"):
                    add(f"mh/{fname}", str(row["evidence"]))

    for vname in ("vault", "vault2", "vault3"):
        vp = mh / vname
        if not vp.is_dir():
            continue
        for md in sorted(vp.rglob("*.md")):
            body = _strip_frontmatter(md.read_text(encoding="utf-8", errors="replace"))
            add(f"mh/{vname}", md.stem + " " + body[:600])

    pp_path = REPO / "bench/paraphrase_probe/run.py"
    if pp_path.is_file():
        spec = importlib.util.spec_from_file_location("pp_guard", pp_path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        for q in getattr(mod, "QUERIES", []):
            add("paraphrase_probe", q.get("q", ""))
        for rel, content in getattr(mod, "PAGES", {}).items():
            add("paraphrase_probe", rel + " " + _strip_frontmatter(content))

    blind = Path(__file__).resolve().parent / "blind_eval_60.jsonl"
    if blind.is_file():
        for line in blind.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            add("blind_eval_60", row.get("query", ""))
            add("blind_eval_60", row.get("passage", ""))

    return items, counts


def build_inverted_index(protected: list[dict]) -> dict[str, list[int]]:
    inv: dict[str, list[int]] = {}
    for idx, item in enumerate(protected):
        for g in item["grams"]:
            inv.setdefault(g, []).append(idx)
    return inv


def max_overlap(text: str, protected: list[dict], inv: dict[str, list[int]]) -> tuple[float, str]:
    nt = normalize(text)
    if len(nt) < 6:
        return 0.0, ""
    grams = char_ngrams(nt)
    cand_hits: dict[int, int] = {}
    for g in grams:
        for idx in inv.get(g, ()):
            cand_hits[idx] = cand_hits.get(idx, 0) + 1
    best_sim, best_src = 0.0, ""
    for idx, inter in cand_hits.items():
        p = protected[idx]
        if nt == p["norm"] or (len(nt) >= 16 and len(p["norm"]) >= 16 and (nt in p["norm"] or p["norm"] in nt)):
            return 1.0, p["source"]
        sim = inter / max(1, len(grams) + len(p["grams"]) - inter)
        if sim > best_sim:
            best_sim, best_src = sim, p["source"]
    return best_sim, best_src


def run_firewall(in_path: Path, out_path: Path, audit_path: Path, threshold: float = 0.35) -> dict:
    protected, source_counts = load_protected_corpus()
    inv = build_inverted_index(protected)

    total = kept = dropped_leak = dropped_dup = 0
    leak_samples: list[dict] = []
    seen_pairs: set[str] = set()
    clean_lines: list[str] = []

    for line in in_path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        total += 1
        row = json.loads(line)
        q = str(row.get("query", "")).strip()
        p = str(row.get("passage", "")).strip()
        pair_key = normalize(q) + "||" + normalize(p)
        if pair_key in seen_pairs:
            dropped_dup += 1
            continue
        q_sim, q_src = max_overlap(q, protected, inv)
        p_sim, p_src = max_overlap(p, protected, inv)
        worst = max(q_sim, p_sim)
        if worst >= threshold:
            dropped_leak += 1
            if len(leak_samples) < 20:
                leak_samples.append({
                    "id": row.get("id"),
                    "q_sim": round(q_sim, 3),
                    "q_src": q_src,
                    "p_sim": round(p_sim, 3),
                    "p_src": p_src,
                    "query": q[:80],
                })
            continue
        seen_pairs.add(pair_key)
        clean_lines.append(json.dumps(row, ensure_ascii=False))
        kept += 1

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_bytes = ("\n".join(clean_lines) + ("\n" if clean_lines else "")).encode("utf-8")
    out_path.write_bytes(out_bytes)
    sha256 = hashlib.sha256(out_bytes).hexdigest()

    audit = {
        "threshold_char6_jaccard": threshold,
        "protected_sources": source_counts,
        "protected_total_items": len(protected),
        "input_rows": total,
        "kept_rows": kept,
        "dropped_leakage": dropped_leak,
        "dropped_duplicate": dropped_dup,
        "clean_sha256": sha256,
        "leak_samples": leak_samples,
    }
    audit_path.parent.mkdir(parents=True, exist_ok=True)
    audit_path.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    return audit


def main() -> None:
    ap = argparse.ArgumentParser(description="Contamination firewall for krouter-gate-m3 training data")
    ap.add_argument("--in", dest="in_path", required=True, type=Path)
    ap.add_argument("--out", dest="out_path", required=True, type=Path)
    ap.add_argument("--audit", dest="audit_path", required=True, type=Path)
    ap.add_argument("--threshold", type=float, default=0.35)
    args = ap.parse_args()
    audit = run_firewall(args.in_path, args.out_path, args.audit_path, args.threshold)
    print(json.dumps(audit, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
