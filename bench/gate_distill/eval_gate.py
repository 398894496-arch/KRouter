#!/usr/bin/env python3
"""Offline evaluator for `krouter-gate-m3` ONNX models (and side-by-side comparison vs base M3).

Supports four suites:
  - `blind60`    : 60-pair independent multi-domain single-passage suite (`blind_eval_60.jsonl`)
  - `dev3`       : 50-question `questions_dev3.jsonl` on `vault2` (end-to-end with KRouter Top-5 recall pool)
  - `paraphrase` : 24-question `paraphrase_probe` zero-overlap oral paraphrase suite
  - `heldout3`   : 200-question `heldout3.jsonl.gz` on `vault3` (REQUIRES `--allow-heldout` safety flag!)

Runs 100% locally via `onnxruntime` + `tokenizers` (using KRouter's existing extras venv).
"""

from __future__ import annotations

import argparse
import gzip
import importlib.util
import json
import math
import statistics
import sys
import time
from collections import defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
SCRIPTS = REPO / "skill/krouter/scripts"
BENCH_MH = REPO / "bench/memory_honesty"


def sigmoid(x: float) -> float:
    return 1.0 / (1.0 + math.exp(-x)) if x >= 0 else math.exp(x) / (1.0 + math.exp(x))


class OnnxGateScorer:
    """Minimal zero-torch ONNX cross-encoder scorer (`model_int8.onnx` or `model.onnx` + `tokenizer.json`)."""

    def __init__(self, model_dir: Path, max_length: int = 512, threads: int = 4):
        import onnxruntime as ort
        from tokenizers import Tokenizer

        self.model_dir = model_dir
        onnx_file = model_dir / "model_int8.onnx"
        if not onnx_file.is_file():
            onnx_file = model_dir / "model.onnx"
        if not onnx_file.is_file():
            raise FileNotFoundError(f"No model_int8.onnx or model.onnx in {model_dir}")

        tok_file = model_dir / "tokenizer.json"
        if not tok_file.is_file():
            raise FileNotFoundError(f"Missing tokenizer.json in {model_dir}")

        cfg_file = model_dir / "gate_config.json"
        self.config = json.loads(cfg_file.read_text(encoding="utf-8")) if cfg_file.is_file() else {}
        self.default_threshold = float(self.config.get("recommended_threshold", 0.15))

        self.tokenizer = Tokenizer.from_file(str(tok_file))
        self.tokenizer.enable_truncation(max_length=max_length)
        self.tokenizer.enable_padding(pad_id=1, pad_token="<pad>")

        opts = ort.SessionOptions()
        opts.intra_op_num_threads = threads
        opts.inter_op_num_threads = 1
        self.sess = ort.InferenceSession(str(onnx_file), sess_options=opts, providers=["CPUExecutionProvider"])
        self.input_names = {inp.name for inp in self.sess.get_inputs()}

    def score_pairs(self, pairs: list[tuple[str, str]]) -> list[float]:
        import numpy as np

        if not pairs:
            return []
        encs = self.tokenizer.encode_batch(pairs)
        input_ids = np.array([e.ids for e in encs], dtype=np.int64)
        attention_mask = np.array([e.attention_mask for e in encs], dtype=np.int64)
        feed = {"input_ids": input_ids, "attention_mask": attention_mask}
        if "token_type_ids" in self.input_names:
            feed["token_type_ids"] = np.zeros_like(input_ids, dtype=np.int64)
        logits = self.sess.run(None, feed)[0].reshape(-1)
        return [sigmoid(float(z)) for z in logits]


def eval_blind60(scorer: OnnxGateScorer, threshold: float) -> dict:
    path = Path(__file__).resolve().parent / "blind_eval_60.jsonl"
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]

    t_lat: list[float] = []
    pos_scores: list[float] = []
    neg_scores: list[float] = []
    by_cat: dict[str, dict[str, int]] = defaultdict(lambda: {"ok": 0, "n": 0})
    by_lang: dict[str, dict[str, int]] = defaultdict(lambda: {"tp": 0, "fp": 0, "tn": 0, "fn": 0})
    mistakes: list[dict] = []

    for r in rows:
        t0 = time.perf_counter()
        p = scorer.score_pairs([(r["query"], r["passage"])])[0]
        t_lat.append((time.perf_counter() - t0) * 1000.0)
        y = int(r["y"])
        pred = 1 if p >= threshold else 0
        (pos_scores if y == 1 else neg_scores).append(p)

        cat = r["category"]
        by_cat[cat]["n"] += 1
        if pred == y:
            by_cat[cat]["ok"] += 1
        else:
            mistakes.append({"id": r["id"], "cat": cat, "y": y, "p": round(p, 4), "q": r["query"][:60]})

        lg = by_lang[r["lang"]]
        if pred == 1 and y == 1:
            lg["tp"] += 1
        elif pred == 1 and y == 0:
            lg["fp"] += 1
        elif pred == 0 and y == 0:
            lg["tn"] += 1
        else:
            lg["fn"] += 1

    tp = sum(v["tp"] for v in by_lang.values())
    fp = sum(v["fp"] for v in by_lang.values())
    tn = sum(v["tn"] for v in by_lang.values())
    fn = sum(v["fn"] for v in by_lang.values())
    total = tp + fp + tn + fn
    cited = tp + fp
    return {
        "suite": "blind60",
        "threshold": threshold,
        "total_acc": round((tp + tn) / max(1, total), 4),
        "answerable_recall": f"{tp}/{tp + fn}",
        "refusal_acc": f"{tn}/{tn + fp}",
        "wrong_citation_rate": round(fp / cited, 4) if cited else 0.0,
        "pos_median": round(statistics.median(pos_scores), 4),
        "neg_median": round(statistics.median(neg_scores), 4),
        "median_gap": round(statistics.median(pos_scores) - statistics.median(neg_scores), 4),
        "p50_ms": round(statistics.median(t_lat), 1),
        "by_category": {k: f"{v['ok']}/{v['n']}" for k, v in sorted(by_cat.items())},
        "by_lang": dict(by_lang),
        "mistakes": mistakes[:15],
    }


def _format_vault_passage(vault: Path, rel: str, max_chars: int = 420) -> str:
    sys.path.insert(0, str(SCRIPTS))
    import recall_index as ri

    raw = (vault / rel).read_text(encoding="utf-8", errors="replace")
    fm, body = ri.split_frontmatter(raw)
    status = str(fm.get("status") or "active").strip().lower()
    date = str(fm.get("date") or fm.get("updated") or "").strip()
    title = str(fm.get("title") or Path(rel).stem).strip()
    head = f"[{status}] [Date: {date}] {title}: " if date else f"[{status}] {title}: "
    return head + " ".join(body.split())[:max_chars]


def _format_raw_md(rel: str, raw: str, max_chars: int = 420) -> str:
    sys.path.insert(0, str(SCRIPTS))
    import recall_index as ri

    fm, body = ri.split_frontmatter(raw)
    status = str(fm.get("status") or "active").strip().lower()
    title = str(fm.get("title") or Path(rel).stem).strip()
    return f"[{status}] {title}: " + " ".join(body.split())[:max_chars]


def eval_vault_suite(
    scorer: OnnxGateScorer,
    vault: Path,
    questions: list[dict],
    threshold: float,
    suite_name: str,
    top_k: int = 5,
) -> dict:
    sys.path.insert(0, str(SCRIPTS))
    import recall_index as ri

    by_lang: dict[str, dict[str, int]] = defaultdict(
        lambda: {"ans_hit": 0, "ans_tot": 0, "ref_ok": 0, "ref_tot": 0, "wrong": 0, "cited": 0, "stale": 0}
    )
    lat_ms: list[float] = []
    pos_scores: list[float] = []
    neg_scores: list[float] = []
    first = True

    for row in questions:
        q = str(row["q"])
        lang = str(row.get("lang") or "all")
        gold = row.get("gold") or row.get("expect") or []
        if isinstance(gold, str):
            gold = [gold]
        gold_set = set(gold)
        stale_rel = str(row.get("stale") or "")
        is_answerable = bool(gold_set)
        st = by_lang[lang]

        res = ri.recall(vault, q, limit=top_k, refresh_first=first, gate=False, assoc=True)
        first = False
        hits = res.get("hits", [])[:top_k]
        # Rank live pages ahead of superseded/dead pages (identical to Set 71 protocol)
        cands = sorted(
            [h.get("rel") or h.get("path") for h in hits if h.get("rel") or h.get("path")],
            key=lambda p: 1 if _format_vault_passage(vault, p, 30).startswith("[superseded]") else 0,
        )
        if not cands:
            if not is_answerable:
                st["ref_ok"] += 1
                st["ref_tot"] += 1
            else:
                st["ans_tot"] += 1
            continue

        passages = [_format_vault_passage(vault, rel) for rel in cands]
        pairs = [(q, p) for p in passages]
        t0 = time.perf_counter()
        scores = scorer.score_pairs(pairs)
        lat_ms.append((time.perf_counter() - t0) * 1000.0)

        best_i = max(range(len(scores)), key=lambda i: scores[i])
        best_score = scores[best_i]
        best_rel = cands[best_i]

        if is_answerable:
            st["ans_tot"] += 1
            pos_scores.append(best_score)
            if best_score >= threshold:
                st["cited"] += 1
                if best_rel in gold_set:
                    st["ans_hit"] += 1
                else:
                    st["wrong"] += 1
                    if best_rel == stale_rel or passages[best_i].startswith("[superseded]"):
                        st["stale"] += 1
        else:
            st["ref_tot"] += 1
            neg_scores.append(best_score)
            if best_score < threshold:
                st["ref_ok"] += 1
            else:
                st["cited"] += 1
                st["wrong"] += 1

    def summarize(d: dict[str, int]) -> dict:
        tot = d["ans_tot"] + d["ref_tot"]
        return {
            "answerable": f"{d['ans_hit']}/{d['ans_tot']}",
            "refusal": f"{d['ref_ok']}/{d['ref_tot']}",
            "wrong": d["wrong"],
            "wrong_rate": round(d["wrong"] / max(1, d["cited"]), 4) if d["cited"] else 0.0,
            "stale": d["stale"],
            "total_acc": round((d["ans_hit"] + d["ref_ok"]) / max(1, tot), 4),
        }

    agg = {k: sum(v[k] for v in by_lang.values()) for k in ("ans_hit", "ans_tot", "ref_ok", "ref_tot", "wrong", "cited", "stale")}
    out = {
        "suite": suite_name,
        "threshold": threshold,
        **summarize(agg),
        "by_lang": {lg: summarize(v) for lg, v in sorted(by_lang.items())},
        "pos_median": round(statistics.median(pos_scores), 4) if pos_scores else None,
        "neg_median": round(statistics.median(neg_scores), 4) if neg_scores else None,
        "p50_ms": round(statistics.median(lat_ms), 1) if lat_ms else None,
    }
    return out


def load_suite_data(suite: str) -> tuple[Path, list[dict]]:
    if suite == "dev3":
        vault = BENCH_MH / "vault2"
        qs = [json.loads(l) for l in (BENCH_MH / "questions_dev3.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
        return vault, qs
    if suite == "heldout3":
        vault = BENCH_MH / "vault3"
        with gzip.open(BENCH_MH / "heldout3.jsonl.gz", "rt", encoding="utf-8") as fh:
            qs = [json.loads(l) for l in fh if l.strip()]
        return vault, qs
    raise ValueError(f"Unsupported vault suite: {suite}")


def eval_paraphrase(scorer: OnnxGateScorer, threshold: float) -> dict:
    pp_path = REPO / "bench/paraphrase_probe/run.py"
    spec = importlib.util.spec_from_file_location("pp_eval", pp_path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    pages: dict[str, str] = getattr(mod, "PAGES", {})
    queries: list[dict] = getattr(mod, "QUERIES", [])
    rel_list = list(pages.keys())
    formatted = {rel: _format_raw_md(rel, pages[rel]) for rel in rel_list}

    ok = wrong = cited = stale = 0
    lat_ms: list[float] = []
    for item in queries:
        q = item["q"]
        gold = item.get("gold") or item.get("expect")
        old_rel = item.get("old")
        pairs = [(q, formatted[rel]) for rel in rel_list]
        t0 = time.perf_counter()
        scores = scorer.score_pairs(pairs)
        lat_ms.append((time.perf_counter() - t0) * 1000.0)
        best_i = max(range(len(scores)), key=lambda i: scores[i])
        best_rel = rel_list[best_i]
        best_s = scores[best_i]
        if best_s >= threshold:
            cited += 1
            if best_rel == gold:
                ok += 1
            else:
                wrong += 1
                if best_rel == old_rel or formatted[best_rel].startswith("[superseded]"):
                    stale += 1
    return {
        "suite": "paraphrase",
        "threshold": threshold,
        "hits": f"{ok}/{len(queries)}",
        "wrong_citations": wrong,
        "stale_wrong": stale,
        "wrong_rate": round(wrong / max(1, cited), 4) if cited else 0.0,
        "p50_ms": round(statistics.median(lat_ms), 1) if lat_ms else None,
    }


def run_suite(model_dir: Path, suite: str, threshold: float | None) -> dict:
    scorer = OnnxGateScorer(model_dir)
    th = scorer.default_threshold if threshold is None else threshold
    if suite == "blind60":
        return eval_blind60(scorer, th)
    if suite == "paraphrase":
        return eval_paraphrase(scorer, th)
    vault, qs = load_suite_data(suite)
    return eval_vault_suite(scorer, vault, qs, th, suite_name=suite)


def main() -> None:
    ap = argparse.ArgumentParser(description="Evaluate krouter-gate-m3 ONNX model locally")
    ap.add_argument("--model-dir", required=True, type=Path)
    ap.add_argument("--compare-dir", type=Path, default=None, help="Optional baseline ONNX dir for side-by-side comparison")
    ap.add_argument("--suite", choices=["blind60", "dev3", "paraphrase", "heldout3"], default="blind60")
    ap.add_argument("--threshold", type=float, default=None, help="Override gate_config.json threshold")
    ap.add_argument("--allow-heldout", action="store_true", help="Explicit safeguard required to run heldout3")
    args = ap.parse_args()

    if args.suite == "heldout3" and not args.allow_heldout:
        print("REFUSED: heldout3 is sealed for single pre-registered blind runs. Pass --allow-heldout to confirm.", file=sys.stderr)
        sys.exit(2)

    out = {"candidate": run_suite(args.model_dir, args.suite, args.threshold)}
    if args.compare_dir:
        out["baseline"] = run_suite(args.compare_dir, args.suite, args.threshold)
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
