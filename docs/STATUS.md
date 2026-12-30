> **Current status of `main` (latest release v4.0.0, 2026-12-30).** One-line installs get the latest release;
> anything under "Unreleased" in CHANGELOG.md is on `main` only. Concise agent evaluation card:
> [`docs/FOR-AGENTS.md`](https://github.com/krouter-memory/KRouter/blob/main/docs/FOR-AGENTS.md) ·
> Full tables & negative runs: [`docs/NUMBERS.md`](https://github.com/krouter-memory/KRouter/blob/main/docs/NUMBERS.md).
> - **Single 100%-offline architecture (`v4.0.0`, 0 API keys, 0 write-time LLM tokens):** Plain Markdown in Git +
>   SQLite FTS5 + vault link graph + local semantic recall (`krouter semantic setup`) + managed loopback
>   **`KRouter-Gate-2B`** (`krouter gate enable-2b`, `google/gemma-4-E2B-it` + `92 MB` Apache-2.0 LoRA GGUF,
>   WiSE-FT `scale=0.65`, `0` outbound bytes). v4.0 retires the legacy cloud Decision Gate tier from default paths,
>   adds Chinese/English similar-entity isolation, and hides `status: superseded` rule bodies by default on current-rule
>   lookups (`ask_reader.py`, `route_knowledge.py`).
> - **Honest refusal (`heldout3`, 200 zh/en rules, strict Top-1, Sets 73, 75 & 77):**
>   **Primary v4.0 offline engine (`KRouter-Gate-2B`, 0 API keys, Set 73 — 5/5 pre-registered bars PASS):**
>   **`96.0%` end-to-end (`192/200`; `95.5%` / `191/200` raw harness, `+18.0 pp` vs un-finetuned base `155/200 = 77.5%`)**,
>   **`1.7%` wrong citations (`2/115`, vs `44` errors for base)**, **`79 of 80` refused (`98.75%`; ZH `40/40 = 100.0%`
>   with `0.0%` wrong, EN `39/40 = 97.5%` with `3.4%` wrong)**, **`113 of 120` right** (`55/60` changed, `58/60` current),
>   `0` stale (`446 ms` p50 Apple M2 GPU).
>   **Internal zero-dependency lexical fallback (air-gapped / CI sandbox without `llama-server`):** KRouter 26% wrong citations
>   (`25.7%`, `48 of 80` refused, `101 of 120` right; EN `13.0%` wrong, ZH `34.1%` wrong) — vs plain BM25 (`58.3%` wrong,
>   `1/80`, `83/120`), `bm25-floor` (`21.2%` wrong at lower recall: `67/120` right, `64/80` refused), and fresh 2026-12-30
>   **`basic-memory 1.1.0`** (`75.0%` wrong default hybrid, `0/80` refused, `50/120` right; `--mode semantic` `67.5%` wrong,
>   `65/120` right, Set 75). *(2026-10-14 stored archive baselines: default claude-mem 64% [`13.39.0`] and
>   basic-memory 78% [`0.23.2`], 72 and 45 right.)*
> - **v4.0 entity isolation, offline hook, paraphrases & real traffic (Sets 74, 76 & 77, all 100% offline):**
>   **Similar-entity isolation & superseded-body hiding (`bench/entity_isolation`, 20 zh/en Q, Set 77):** `KRouter-Gate-2B`
>   **`19/20 (95.0%)`**, **`7/7 (100%)`** cross-entity refusals, **`0` wrong**, **`0` superseded body leaks** (lexical core
>   also `19/20`, `13/13` answerable, `0` leaked). **Per-message offline hook (`set45held`, 120 spoken msgs, Set 76):**
>   **`37/48`** mentions (ZH `22/24`, unnamed `30/41`), **`22/24`** changed (**ZH `12/12 = 100%`**), **`0` old**, ZH `0` wrong,
>   **`0.65 s`** median (7.5× faster than Set 60 local reranker; EN `15/24`, `5` wrong, `5/48` quiet-loud). **Offline paraphrase
>   probe (`bench/paraphrase_probe`, 24 Q):** local semantic Top-5 **`22/24`** (`0/4` stale > live, cross-lingual `4/4`) →
>   `KRouter-Gate-2B` strict Top-1 **`20/24` (`0` wrong)** *(extended assoc pool `23/24`, `0` wrong)*. **Fresh real-traffic
>   blind eval (Set 74, 60 queries, X/Y/Z blind judge):** **`1.45 / 2.00`** (`36/60` direct `2` = 2× raw BM25) vs raw BM25
>   **`1.15`** (**`+0.30`**, 95% CI **`[+0.033, +0.550]`**, statistically significant win) and superseded-filtered BM25 `1.18`.
> - **Verification, historical archive & stability:** 4 external evaluators across Windows (`#125`) & macOS (`#139`);
>   archived v3.x cloud Decision Gate runs (`LongMemEval S`, `LoCoMo`, `BEAM-100K/1M`, `HaluMem-Medium`, Sets 59–70) live
>   in [`docs/NUMBERS.md`](https://github.com/krouter-memory/KRouter/blob/main/docs/NUMBERS.md) and
>   [`HELDOUT.md`](https://github.com/krouter-memory/KRouter/blob/main/bench/memory_honesty/HELDOUT.md). One-command offline
>   check: `python3 bench/reproduce.py` (add `--gate-2b` for full v4.0 verification). On the `v4.0.x` stable line
>   ([`docs/STABILITY.md`](https://github.com/krouter-memory/KRouter/blob/main/docs/STABILITY.md), [`CHANGELOG.md`](https://github.com/krouter-memory/KRouter/blob/main/CHANGELOG.md)).
