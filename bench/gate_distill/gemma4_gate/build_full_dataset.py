#!/usr/bin/env python3
"""Build the ~32,000-example multi-source Listwise 5-page + Binary dataset for Gemma 4 E2B gate.

Sources (strictly zero-leakage against all 915 protected KRouter benchmark items):
  - Module A (~8,000): Re-assembled 5-page Listwise groups from existing 13,946 distilled pairs
  - Module B (~15,000): Real human open-source corpora (SQuAD v2, BoolQ, CMRC2018, DuRetrieval)
  - Module C (~6,500): Targeted 3-blind-spot high-difficulty packs (negation, superseded-premise, range, sibling traps)
  - Module D (~2,500): Single-passage Binary alignment subset

Every example uses the exact production prompt format with randomized candidate positions 1..N
and passes mechanical 6-gram Jaccard <= 0.35 firewall via `bench/gate_distill/leakage_guard.py`.
"""

from __future__ import annotations

import hashlib
import json
import random
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer

import os

REPO = Path(__file__).resolve().parents[3]
OUT_DIR = Path(os.environ.get("KROUTER_GATE_2B_DATA_DIR", str(Path(__file__).resolve().parent / "work")))
RAW_OPEN = OUT_DIR / "raw_open"
V2_DISTILLED = Path(
    os.environ.get("KROUTER_GATE_V2_DISTILLED", str(OUT_DIR / "combined_v2_distilled.jsonl"))
)
V3_PACKS = OUT_DIR / "v3_special_packs.jsonl"

sys.path.insert(0, str(REPO / "bench/gate_distill"))
import leakage_guard as lg

RNG = random.Random(20261230)

# Exact production prompt templates (identical at train time and inference time!)
LISTWISE_PROMPT = """You are a strict memory retrieval judge. Given a User Question and numbered candidate memory notes, pick the SINGLE [active] note that answers or resolves the User Question, or output 0 if none does.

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

BINARY_PROMPT = """You are a strict memory verification judge. Decide whether the single Memory Note is [active] and answers or resolves the exact User Question.

Rules:
1. Output 0 if marked [superseded] or if it only covers a nearby topic/wrong entity/missing detail.
2. Output 1 if it directly answers (including "No / Forbidden"), explicitly replaces the asked old rule, or gives a range rule covering the asked case.
3. Reply with ONLY ONE digit (1 or 0).

User Question: {q}

Memory Note:
{note}

Answer:"""


def clip(text: str, n: int = 440) -> str:
    return " ".join(str(text or "").split())[:n]


def fmt_note(title: str, body: str, status: str = "active", date: str = "") -> str:
    t = clip(title, 90)
    b = clip(body, 420)
    if date:
        return f"[{status}] [Date: {date}] {t}: {b}"
    return f"[{status}] {t}: {b}"


def make_listwise_row(
    row_id: str,
    source: str,
    category: str,
    lang: str,
    q: str,
    pos_note: str | None,
    distractors: list[str],
) -> dict:
    """Shuffle pos_note (if any) among distractors to 5 unique candidates; label is 1..N or 0."""
    # Deduplicate distractors while preserving order
    uniq_d = []
    seen = {pos_note} if pos_note else set()
    for d in distractors:
        if d and d not in seen:
            uniq_d.append(d)
            seen.add(d)
        if len(uniq_d) >= (4 if pos_note else 5):
            break

    if pos_note:
        cands = uniq_d[:4] + [pos_note]
        RNG.shuffle(cands)
        label = str(cands.index(pos_note) + 1)
    else:
        cands = uniq_d[:5]
        RNG.shuffle(cands)
        label = "0"

    cand_block = "\n".join(f"[{i}] {c}" for i, c in enumerate(cands, 1))
    prompt = LISTWISE_PROMPT.format(n=len(cands), q=clip(q, 240), cands=cand_block)
    return {
        "id": row_id,
        "source": source,
        "category": category,
        "lang": lang,
        "mode": "listwise",
        "query": clip(q, 240),
        "candidates": cands,
        "prompt": prompt,
        "label": label,
    }


def make_binary_row(
    row_id: str, source: str, category: str, lang: str, q: str, note: str, y: int
) -> dict:
    prompt = BINARY_PROMPT.format(q=clip(q, 240), note=note)
    return {
        "id": row_id,
        "source": source,
        "category": category,
        "lang": lang,
        "mode": "binary",
        "query": clip(q, 240),
        "candidates": [note],
        "prompt": prompt,
        "label": "1" if y else "0",
    }


def tfidf_hard_neighbors(texts: list[str], queries: list[str], k: int = 8, char_wb: bool = False) -> list[list[int]]:
    """Fast local TF-IDF top-k neighbor index for realistic hard distractor mining."""
    if char_wb:
        vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 3), max_features=45000, sublinear_tf=True)
    else:
        vec = TfidfVectorizer(ngram_range=(1, 2), max_features=60000, sublinear_tf=True, stop_words="english")
    X = vec.fit_transform(texts)
    Q = vec.transform(queries)
    out = []
    batch = 512
    for start in range(0, len(queries), batch):
        sims = (Q[start:start + batch] @ X.T).toarray()
        for row in sims:
            top = np.argpartition(-row, min(k, len(row) - 1))[:k]
            top = top[np.argsort(-row[top])]
            out.append([int(i) for i in top])
    return out


# ---------------- Module A: Existing 13,946 distilled pairs -> ~8,000 Listwise ----------------
def build_module_a() -> tuple[list[dict], list[tuple[str, str, int, str]]]:
    print("[Module A] Loading combined_v2_distilled.jsonl...", flush=True)
    rows = [json.loads(l) for l in V2_DISTILLED.read_text(encoding="utf-8").splitlines() if l.strip()]
    by_group: dict[str, list[dict]] = defaultdict(list)
    all_passages_zh: list[str] = []
    all_passages_en: list[str] = []
    seen_p: set[str] = set()

    for r in rows:
        by_group[r["group_id"]].append(r)
        p = r["passage"]
        if p not in seen_p:
            seen_p.add(p)
            if r["lang"] == "zh" or any("\u4e00" <= ch <= "\u9fff" for ch in p[:80]):
                all_passages_zh.append(p)
            else:
                all_passages_en.append(p)

    # Deduplicate (query, group_id) with high-confidence teacher labels
    pos_items = []
    neg_items = []
    binary_pool = []
    seen_q = set()

    for r in rows:
        pt = float(r.get("p_teacher", r["y_hard"]))
        y = int(r["y_hard"])
        if y == 1 and pt < 0.72:
            continue
        if y == 0 and pt > 0.22:
            continue
        binary_pool.append((r["query"], r["passage"], y, r["lang"]))
        key = (r["group_id"], r["query"], y)
        if key in seen_q:
            continue
        seen_q.add(key)
        if y == 1:
            pos_items.append(r)
        else:
            neg_items.append(r)

    RNG.shuffle(pos_items)
    RNG.shuffle(neg_items)
    pos_items = pos_items[:4800]
    neg_items = neg_items[:3400]

    # Mine TF-IDF distractors separately for zh/en
    def mine_for(items: list[dict], is_pos: bool) -> list[dict]:
        zh_sub = [x for x in items if any("\u4e00" <= c <= "\u9fff" for c in x["query"])]
        en_sub = [x for x in items if x not in zh_sub]
        out = []
        for sub, corpus, cwb, lg_tag in (
            (zh_sub, all_passages_zh, True, "zh"),
            (en_sub, all_passages_en, False, "en"),
        ):
            if not sub or not corpus:
                continue
            nbrs = tfidf_hard_neighbors(corpus, [x["query"] for x in sub], k=10, char_wb=cwb)
            for idx, (r, n_ids) in enumerate(zip(sub, nbrs)):
                grp_ps = list({g["passage"] for g in by_group[r["group_id"]] if g["passage"] != r["passage"]})
                # For negative rows, exclude any active positive passage of the same group that might answer r["query"]
                if not is_pos:
                    # Keep r["passage"] itself as the #1 hard trap distractor!
                    grp_active_ans = {
                        g["passage"] for g in by_group[r["group_id"]]
                        if g["query"] == r["query"] and int(g["y_hard"]) == 1
                    }
                    cands_d = [r["passage"]] + [p for p in grp_ps if p not in grp_active_ans]
                else:
                    cands_d = list(grp_ps)
                for ni in n_ids:
                    cand_p = corpus[ni]
                    if cand_p != r["passage"] and cand_p not in cands_d:
                        # Avoid pulling another active note from same group on neg
                        if not is_pos and cand_p in {g["passage"] for g in by_group[r["group_id"]] if int(g["y_hard"]) == 1 and g["query"] == r["query"]}:
                            continue
                        cands_d.append(cand_p)
                    if len(cands_d) >= 6:
                        break
                out.append(make_listwise_row(
                    row_id=f"A-{'pos' if is_pos else 'neg'}-{lg_tag}-{idx:05d}",
                    source="module_a_v2_distilled",
                    category=r.get("category", "v2"),
                    lang=r.get("lang", lg_tag),
                    q=r["query"],
                    pos_note=r["passage"] if is_pos else None,
                    distractors=cands_d,
                ))
        return out

    out_a = mine_for(pos_items, True) + mine_for(neg_items, False)
    print(f"[Module A] built {len(out_a)} listwise rows", flush=True)
    return out_a, binary_pool


# ---------------- Module B: Real human open-source corpora -> ~15,000 Listwise ----------------
def build_module_b() -> tuple[list[dict], list[tuple[str, str, int, str]]]:
    out_b: list[dict] = []
    bin_b: list[tuple[str, str, int, str]] = []

    # B1: SQuAD v2 (English human-authored answerable + adversarial unanswerable traps!)
    sq_path = RAW_OPEN / "squad_v2_train.parquet"
    if sq_path.is_file():
        print("[Module B1] Processing SQuAD v2...", flush=True)
        df = pd.read_parquet(sq_path)
        by_title: dict[str, list[str]] = defaultdict(list)
        all_notes: list[str] = []
        note_seen: set[str] = set()
        for t, c in zip(df["title"], df["context"]):
            note = fmt_note(t, c, status="active")
            if note not in note_seen:
                note_seen.add(note)
                by_title[t].append(note)
                all_notes.append(note)

        pos_rows = []
        neg_rows = []
        for _, r in df.iterrows():
            ans = r["answers"]
            texts = ans["text"] if isinstance(ans, dict) else []
            has_ans = len(texts) > 0
            item = (str(r["title"]), str(r["question"]), fmt_note(r["title"], r["context"], "active"))
            if has_ans:
                pos_rows.append(item)
            else:
                neg_rows.append(item)

        RNG.shuffle(pos_rows)
        RNG.shuffle(neg_rows)
        pos_sel = pos_rows[:3400]
        neg_sel = neg_rows[:3400]

        # Global fallback pool for TF-IDF distractors
        sample_corpus = all_notes[:12000]
        all_sel = pos_sel + neg_sel
        nbrs = tfidf_hard_neighbors(sample_corpus, [x[1] for x in all_sel], k=8, char_wb=False)

        for idx, ((title, q, note), n_ids) in enumerate(zip(pos_sel, nbrs[:len(pos_sel)])):
            sibs = [p for p in by_title[title] if p != note]
            RNG.shuffle(sibs)
            d = sibs[:3] + [sample_corpus[i] for i in n_ids if sample_corpus[i] != note]
            out_b.append(make_listwise_row(f"B1-sq-pos-{idx:05d}", "squad_v2", "open_en_pos", "en", q, note, d))
            if idx < 400:
                bin_b.append((q, note, 1, "en"))

        for idx, ((title, q, trap_note), n_ids) in enumerate(zip(neg_sel, nbrs[len(pos_sel):])):
            # Put the exact adversarial unanswerable paragraph first among distractors!
            sibs = [p for p in by_title[title] if p != trap_note]
            RNG.shuffle(sibs)
            d = [trap_note] + sibs[:2] + [sample_corpus[i] for i in n_ids if sample_corpus[i] != trap_note]
            out_b.append(make_listwise_row(f"B1-sq-neg-{idx:05d}", "squad_v2", "open_en_unanswerable_trap", "en", q, None, d))
            if idx < 400:
                bin_b.append((q, trap_note, 0, "en"))
        print(f"  SQuAD v2 -> {len(pos_sel)} pos + {len(neg_sel)} unanswerable traps", flush=True)

    # B2: BoolQ (English real Yes/No questions — heavy focus on answer=False!)
    bq_path = RAW_OPEN / "boolq_train.parquet"
    if bq_path.is_file():
        print("[Module B2] Processing BoolQ (Yes/No + False-answer positives)...", flush=True)
        df = pd.read_parquet(bq_path)
        notes = [fmt_note("Fact note", p, "active") for p in df["passage"]]
        false_idx = [i for i, a in enumerate(df["answer"]) if not bool(a)]
        true_idx = [i for i, a in enumerate(df["answer"]) if bool(a)]
        RNG.shuffle(false_idx)
        RNG.shuffle(true_idx)
        sel_false = false_idx[:2200]
        sel_true = true_idx[:1000]
        sel_neg = true_idx[1000:1500] + false_idx[2200:2700]

        sel_all = sel_false + sel_true + sel_neg
        qs = [str(df["question"].iloc[i]).strip() + ("?" if not str(df["question"].iloc[i]).strip().endswith("?") else "") for i in sel_all]
        nbrs = tfidf_hard_neighbors(notes, qs, k=8, char_wb=False)

        for k_i, (orig_i, q, n_ids) in enumerate(zip(sel_false, qs[:len(sel_false)], nbrs[:len(sel_false)])):
            pos_n = notes[orig_i]
            d = [notes[j] for j in n_ids if j != orig_i]
            out_b.append(make_listwise_row(f"B2-bq-no-{k_i:05d}", "boolq", "open_en_negation_pos", "en", q, pos_n, d))
            if k_i < 350:
                bin_b.append((q, pos_n, 1, "en"))

        off1 = len(sel_false)
        for k_i, (orig_i, q, n_ids) in enumerate(zip(sel_true, qs[off1:off1 + len(sel_true)], nbrs[off1:off1 + len(sel_true)])):
            pos_n = notes[orig_i]
            d = [notes[j] for j in n_ids if j != orig_i]
            out_b.append(make_listwise_row(f"B2-bq-yes-{k_i:05d}", "boolq", "open_en_yes_pos", "en", q, pos_n, d))

        off2 = off1 + len(sel_true)
        for k_i, (orig_i, q, n_ids) in enumerate(zip(sel_neg, qs[off2:], nbrs[off2:])):
            # Drop the gold passage; keep top-5 hard TF-IDF distractors (or mark gold [superseded] 20% of time)
            if k_i % 5 == 0:
                stale_n = fmt_note("Fact note (old)", df["passage"].iloc[orig_i], "superseded")
                d = [stale_n] + [notes[j] for j in n_ids if j != orig_i]
                cat = "open_en_stale_neg"
            else:
                d = [notes[j] for j in n_ids if j != orig_i]
                cat = "open_en_missing_neg"
            out_b.append(make_listwise_row(f"B2-bq-neg-{k_i:05d}", "boolq", cat, "en", q, None, d))
        print(f"  BoolQ -> {len(sel_false)} NO-pos + {len(sel_true)} YES-pos + {len(sel_neg)} neg", flush=True)

    # B3: CMRC2018 (Chinese real human QA + hard TF-IDF distractors + superseded negatives)
    cm_path = RAW_OPEN / "cmrc2018_train.parquet"
    if cm_path.is_file():
        print("[Module B3] Processing CMRC2018 (Chinese real QA)...", flush=True)
        df = pd.read_parquet(cm_path)
        uniq_ctx = list(dict.fromkeys(str(c) for c in df["context"]))
        ctx_notes = [fmt_note(f"资料摘录", c, "active") for c in uniq_ctx]
        ctx_to_idx = {c: i for i, c in enumerate(uniq_ctx)}

        idxs = list(range(len(df)))
        RNG.shuffle(idxs)
        sel_pos = idxs[:2800]
        sel_neg = idxs[2800:4800]

        sel_all = sel_pos + sel_neg
        qs = [str(df["question"].iloc[i]) for i in sel_all]
        nbrs = tfidf_hard_neighbors(ctx_notes, qs, k=8, char_wb=True)

        for k_i, (orig_i, q, n_ids) in enumerate(zip(sel_pos, qs[:len(sel_pos)], nbrs[:len(sel_pos)])):
            c_idx = ctx_to_idx[str(df["context"].iloc[orig_i])]
            pos_n = ctx_notes[c_idx]
            d = [ctx_notes[j] for j in n_ids if j != c_idx]
            out_b.append(make_listwise_row(f"B3-cm-pos-{k_i:05d}", "cmrc2018", "open_zh_pos", "zh", q, pos_n, d))
            if k_i < 350:
                bin_b.append((q, pos_n, 1, "zh"))

        off = len(sel_pos)
        for k_i, (orig_i, q, n_ids) in enumerate(zip(sel_neg, qs[off:], nbrs[off:])):
            c_idx = ctx_to_idx[str(df["context"].iloc[orig_i])]
            if k_i % 4 == 0:
                stale_n = fmt_note("旧版资料摘录 (old)", str(df["context"].iloc[orig_i]), "superseded")
                d = [stale_n] + [ctx_notes[j] for j in n_ids if j != c_idx]
                cat = "open_zh_stale_neg"
                if k_i < 400:
                    bin_b.append((q, stale_n, 0, "zh"))
            else:
                d = [ctx_notes[j] for j in n_ids if j != c_idx]
                cat = "open_zh_missing_neg"
                if k_i < 400 and d:
                    bin_b.append((q, d[0], 0, "zh"))
            out_b.append(make_listwise_row(f"B3-cm-neg-{k_i:05d}", "cmrc2018", cat, "zh", q, None, d))
        print(f"  CMRC2018 -> {len(sel_pos)} pos + {len(sel_neg)} neg", flush=True)

    # B4: DuRetrieval (Real Chinese Baidu search queries + human relevance qrels)
    dr_q = RAW_OPEN / "duretrieval_queries.parquet"
    dr_c = RAW_OPEN / "duretrieval_corpus.parquet"
    dr_r = RAW_OPEN / "duretrieval_qrels_dev.parquet"
    if dr_q.is_file() and dr_c.is_file() and dr_r.is_file():
        print("[Module B4] Processing DuRetrieval (Chinese real search QA)...", flush=True)
        df_q = pd.read_parquet(dr_q)
        df_r = pd.read_parquet(dr_r)
        df_c = pd.read_parquet(dr_c)

        q_map = dict(zip(df_q["id"].astype(str), df_q["text"].astype(str)))
        q_pos_pids: dict[str, set[str]] = defaultdict(set)
        for qid, pid, sc in zip(df_r["qid"].astype(str), df_r["pid"].astype(str), df_r["score"]):
            if int(sc) > 0:
                q_pos_pids[qid].add(pid)

        # Keep all gold pids + 15,000 sampled background passages for fast hard-negative TF-IDF mining
        needed_pids = {pid for pids in q_pos_pids.values() for pid in pids}
        c_map: dict[str, str] = {}
        bg_ids: list[str] = []
        bg_notes: list[str] = []
        for pid, txt in zip(df_c["id"].astype(str), df_c["text"].astype(str)):
            if pid in needed_pids or len(bg_ids) < 16000:
                note = fmt_note("中文事实记录", txt, "active")
                if pid in needed_pids:
                    c_map[pid] = note
                if len(bg_ids) < 16000:
                    bg_ids.append(pid)
                    bg_notes.append(note)

        qids = [qid for qid in q_pos_pids if qid in q_map and any(p in c_map for p in q_pos_pids[qid])]
        RNG.shuffle(qids)
        pos_qids = qids[:1400]
        neg_qids = qids[1400:2000]  # 600 real queries with all gold docs removed -> hard TF-IDF refusal!

        all_qids = pos_qids + neg_qids
        qs = [q_map[qid] for qid in all_qids]
        nbrs = tfidf_hard_neighbors(bg_notes, qs, k=12, char_wb=True)

        for k_i, (qid, q, n_ids) in enumerate(zip(pos_qids, qs[:len(pos_qids)], nbrs[:len(pos_qids)])):
            golds = [p for p in q_pos_pids[qid] if p in c_map]
            gold_pid = golds[0]
            pos_n = c_map[gold_pid]
            gold_set = q_pos_pids[qid]
            d = [bg_notes[j] for j in n_ids if bg_ids[j] not in gold_set]
            out_b.append(make_listwise_row(f"B4-dr-pos-{k_i:04d}", "duretrieval", "open_zh_search_pos", "zh", q, pos_n, d))

        off = len(pos_qids)
        for k_i, (qid, q, n_ids) in enumerate(zip(neg_qids, qs[off:], nbrs[off:])):
            gold_set = q_pos_pids[qid]
            d = [bg_notes[j] for j in n_ids if bg_ids[j] not in gold_set]
            out_b.append(make_listwise_row(f"B4-dr-neg-{k_i:04d}", "duretrieval", "open_zh_search_neg", "zh", q, None, d))
        print(f"  DuRetrieval -> {len(pos_qids)} pos + {len(neg_qids)} neg", flush=True)

    print(f"[Module B] Total real open-source listwise rows = {len(out_b)}", flush=True)
    return out_b, bin_b


# ---------------- Module C: Targeted 3-blind-spot high-difficulty packs -> ~6,500 Listwise ----------------
def build_module_c() -> tuple[list[dict], list[tuple[str, str, int, str]]]:
    if not V3_PACKS.is_file():
        print("[Module C] WARNING: v3_special_packs.jsonl not found, skipping", flush=True)
        return [], []
    print("[Module C] Expanding v3_special_packs.jsonl...", flush=True)
    packs = [json.loads(l) for l in V3_PACKS.read_text(encoding="utf-8").splitlines() if l.strip()]
    out_c: list[dict] = []
    bin_c: list[tuple[str, str, int, str]] = []

    for pi, p in enumerate(packs):
        lang = p["lang"]
        active_n = fmt_note(p["title"], p["active_body"], "active", p["date"])
        old_n = fmt_note(p["old_title"], p["old_body"], "superseded", p["old_date"])
        sibs = [fmt_note(sn["title"], sn["body"], "active", p["date"]) for sn in p["sibling_notes"][:4]]

        # 1. Negation-answer positive ("Can we X?" -> "Do not X" => HIT!)
        out_c.append(make_listwise_row(f"C-negpos-{pi:04d}", "v3_special", "negation_pos", lang, p["negation_q"], active_n, sibs))
        # 2. Premise-superseded positive (ask old tool -> active replaces old, shown alongside [superseded] old => HIT active!)
        out_c.append(make_listwise_row(f"C-suppos-{pi:04d}", "v3_special", "premise_superseded_pos", lang, p["premise_superseded_q"], active_n, [old_n] + sibs[:3]))
        # 3. Numeric range reasoning positive
        out_c.append(make_listwise_row(f"C-rngpos-{pi:04d}", "v3_special", "range_reasoning_pos", lang, p["range_q"], active_n, sibs))
        # 4. Colloquial / cross-lingual paraphrase positive (with old distractor)
        out_c.append(make_listwise_row(f"C-parpos-{pi:04d}", "v3_special", "paraphrase_pos", lang, p["paraphrase_q"], active_n, [old_n] + sibs[:3]))
        # 5. Sibling-entity hard negative trap #1 (all 5 active, none answers -> 0)
        out_c.append(make_listwise_row(f"C-trap1-{pi:04d}", "v3_special", "sibling_trap_neg", lang, p["trap_q_1"], None, [active_n] + sibs))
        # 6. Sibling-entity hard negative trap #2 (all 5 active, none answers -> 0)
        out_c.append(make_listwise_row(f"C-trap2-{pi:04d}", "v3_special", "sibling_trap_neg", lang, p["trap_q_2"], None, [active_n] + sibs))
        # 7. Stale-only refusal (only [superseded] old page + 4 siblings, no active answer -> 0)
        out_c.append(make_listwise_row(f"C-stale-{pi:04d}", "v3_special", "stale_only_neg", lang, p["premise_superseded_q"], None, [old_n] + sibs))

        if pi < 300:
            bin_c.append((p["negation_q"], active_n, 1, lang))
            bin_c.append((p["premise_superseded_q"], active_n, 1, lang))
            bin_c.append((p["premise_superseded_q"], old_n, 0, lang))
            bin_c.append((p["trap_q_1"], active_n, 0, lang))

    print(f"[Module C] Built {len(out_c)} targeted listwise rows from {len(packs)} packs", flush=True)
    return out_c, bin_c


def run_leakage_firewall(rows: list[dict], thresh: float = 0.35) -> tuple[list[dict], dict]:
    print("[Firewall] Loading all protected KRouter benchmark texts...", flush=True)
    protected, prot_counts = lg.load_protected_corpus()
    prot_norms = {p["norm"] for p in protected}
    # Build inverted index on 6-grams for fast exact Jaccard check over 30k x 6 texts
    gram_index: dict[str, list[int]] = defaultdict(list)
    for idx, p in enumerate(protected):
        for g in p["grams"]:
            gram_index[g].append(idx)

    def is_leaked(text: str) -> bool:
        nt = lg.normalize(text)
        if len(nt) < 6:
            return False
        if nt in prot_norms:
            return True
        grams = lg.char_ngrams(nt)
        if not grams:
            return False
        hit_counts: dict[int, int] = defaultdict(int)
        for g in grams:
            for pid in gram_index.get(g, ()):
                hit_counts[pid] += 1
        len_a = len(grams)
        for pid, inter in hit_counts.items():
            # Jaccard = inter / (len_a + len_b - inter)
            len_b = len(protected[pid]["grams"])
            if inter / (len_a + len_b - inter) >= thresh:
                return True
        return False

    clean = []
    dropped = 0
    seen_prompt = set()
    dups = 0
    t0 = time.time()
    for i, r in enumerate(rows):
        h = hashlib.sha256(r["prompt"].encode("utf-8")).hexdigest()
        if h in seen_prompt:
            dups += 1
            continue
        seen_prompt.add(h)
        if is_leaked(r["query"]) or any(is_leaked(c) for c in r["candidates"]):
            dropped += 1
            continue
        clean.append(r)
        if (i + 1) % 5000 == 0:
            print(f"  [Firewall] scanned {i+1}/{len(rows)} | clean={len(clean)} dropped={dropped} ({time.time()-t0:.1f}s)", flush=True)

    audit = {
        "protected_items": len(protected),
        "protected_sources": prot_counts,
        "threshold_char_6gram_jaccard": thresh,
        "input_rows": len(rows),
        "dedup_dropped": dups,
        "leakage_dropped": dropped,
        "clean_rows": len(clean),
    }
    print(f"[Firewall] DONE clean={len(clean)} dropped_leak={dropped} dropped_dup={dups}", flush=True)
    return clean, audit


def main() -> None:
    t0 = time.time()
    rows_a, bin_a = build_module_a()
    rows_b, bin_b = build_module_b()
    rows_c, bin_c = build_module_c()

    # Module D: Balanced Binary alignment subset (~2,400 rows)
    bin_all = bin_c + bin_b + bin_a
    RNG.shuffle(bin_all)
    bin_pos = [x for x in bin_all if x[2] == 1][:1200]
    bin_neg = [x for x in bin_all if x[2] == 0][:1200]
    rows_d = [
        make_binary_row(f"D-bin-{i:04d}", "module_d_binary", "binary_align", lg_tag, q, note, y)
        for i, (q, note, y, lg_tag) in enumerate(bin_pos + bin_neg)
    ]
    print(f"[Module D] Built {len(rows_d)} binary alignment rows", flush=True)

    all_rows = rows_a + rows_b + rows_c + rows_d
    clean, audit = run_leakage_firewall(all_rows, thresh=0.35)
    RNG.shuffle(clean)

    # Stratified train / val split (val = 1,200 rows)
    val_rows = clean[:1200]
    train_rows = clean[1200:]

    train_path = OUT_DIR / "train.jsonl"
    val_path = OUT_DIR / "val.jsonl"
    for path, subset in ((train_path, train_rows), (val_path, val_rows)):
        with path.open("w", encoding="utf-8") as fh:
            for r in subset:
                fh.write(json.dumps({
                    "id": r["id"],
                    "source": r["source"],
                    "category": r["category"],
                    "lang": r["lang"],
                    "mode": r["mode"],
                    "prompt": r["prompt"],
                    "label": r["label"],
                }, ensure_ascii=False) + "\n")

    summary = {
        "train_count": len(train_rows),
        "val_count": len(val_rows),
        "by_source": dict(Counter(r["source"] for r in clean)),
        "by_mode": dict(Counter(r["mode"] for r in clean)),
        "by_lang": dict(Counter(r["lang"] for r in clean)),
        "by_label": dict(sorted(Counter(r["label"] for r in clean).items())),
        "by_category": dict(Counter(r["category"] for r in clean)),
        "audit": audit,
        "train_sha256": hashlib.sha256(train_path.read_bytes()).hexdigest(),
        "val_sha256": hashlib.sha256(val_path.read_bytes()).hexdigest(),
        "elapsed_sec": round(time.time() - t0, 1),
    }
    (OUT_DIR / "dataset_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
