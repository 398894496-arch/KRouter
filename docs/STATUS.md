> **Current status of `main` (latest release v3.5.0, 2026-12-29).** One-line installs get the latest release;
> anything under "Unreleased" in CHANGELOG.md is on `main` only. Concise agent evaluation card:
> [`docs/FOR-AGENTS.md`](https://github.com/krouter-memory/KRouter/blob/main/docs/FOR-AGENTS.md) ·
> Full tables & negative runs: [`docs/NUMBERS.md`](https://github.com/krouter-memory/KRouter/blob/main/docs/NUMBERS.md).
> - **Architecture & write cost:** Local-first plain Markdown + SQLite FTS5 + vault link graph (`0` write-time LLM tokens;
>   BEAM-1M ~36.8M tokens ingested in `205.5 s`, BEAM-100K `11.3 s`, HaluMem-Medium `19.2 s`; MemoryBench adapter PR
>   [`supermemoryai/memorybench#128`](https://github.com/supermemoryai/memorybench/pull/128) CI green). Zero-setup offline
>   mode is lexical FTS5 + link graph; add 100% offline local semantic recall (`krouter semantic setup`) and the optional
>   100% offline ONNX refusal gate (`krouter gate fetch`, `543 MB` int8 `krouter-gate-m3-v2-wise50`, Apache-2.0, `0` API
>   keys) for strong local refusal and paraphrase recall. Optional `GEMINI_API_KEY` adds sub-second `gemini-decision-2`
>   read-time gating (`0` output tokens, `$0.10/1M` input, `0.37–0.55 s` median, `secret: true` pages never sent, silent
>   local fallback).
> - **Honest refusal (`heldout3`, 200 zh/en rules, strict Top-1, Sets 66 & 72 — 3 clean engine tiers):**
>   **(1) Zero-setup offline lexical (0 LLM, 0 model download):** KRouter 26% wrong citations (`74.5%` total,
>   `47 of 80` refused, `102 of 120` right; EN `13.0%` wrong, ZH `34.5%` wrong) — vs plain BM25 (`58.3%` wrong, `1/80`,
>   `83/120`), `bm25-floor` (`21.2%` wrong at much lower recall: `67/120` right, `64/80` refused). *(Historical 2026-10-14
>   snapshots only — not current upstream releases, which have moved on to v17+ / v1.0+: default claude-mem 64%
>   [`13.39.0`] and basic-memory 78% [`0.23.2`], 72 and 45 right.)*
>   **(2) 100% offline local ONNX gate (`krouter semantic setup` + `krouter gate fetch`, 0 API keys, Set 72):**
>   **`90.5%` total (`181/200` vs stock `bge-reranker-v2-m3` `180/200 = 90.0%`)**, **`8.26%` wrong**, **`70 of 80` refused**
>   (ZH `35/40`), **`111 of 120` right**, `0` stale (`415 ms` p50 on Apple M2 CPU). **Pre-registered Set 72 bars: 3/5 met**
>   (passed total `> 90.0%`, `0` stale, `<= 500 ms`; narrowly missed `<= 8.0%` wrong by `0.26 pp` and `>= 36/40` ZH refusal
>   by 1 Q). Fine-tuning + WiSE-FT (`0.5` base + `0.5` LoRA) mainly improves domain blind spots rather than `heldout3` total:
>   `[superseded]` personal notes (`blind60`: **`73.3% → 88.3%`**, wrong **`29.4% → 10.3%`**), oral paraphrases
>   (`paraphrase`: **`7/24 → 11/24`**), and `heldout3` EN wrong (**`13.11% → 8.47%`**) while avoiding pure-LoRA OOD overfitting.
>   **(3) Optional cloud Decision Gate (`+ GEMINI_API_KEY`, Set 66):** **`99.0%` total**, **`1.7%` wrong**, **`79 of 80` refused**,
>   **`119 of 120` right** (EN `100/100` / `0.0%` wrong; ZH `98/100` / `3.3%` wrong). *(Set 55 end-to-end host-LLM
>   `host_judge:` numbers remain documented separately in `docs/NUMBERS.md` and are excluded from engine tiers.)*
> - **Long-horizon benchmarks & offline paraphrase probe (Sets 57–70):**
>   **LongMemEval S (500 Q):** `455/500 (91.0%)` (`deepseek-flash`, reader input `−65%` to `5,412` tok/q; Set 59 `89/100`
>   vs Hindsight `89/100` same judge) and `463/500 (92.6%)` (`gemini-3.8-flash`, Set 59 `90/100`); offline Set 59 blind
>   judge `89/100` vs Hindsight `90/100` (CI `[−7, +5]`) at `0` vs `99M` write tokens; offline pure retrieval `218/235` vs
>   BM25 `202/235` (`+16`). **LoCoMo (1,986 Q):** `1,619/1,986 (81.5%)` with Decision Gate (`−45%` reader input) and
>   `1,484/1,986 (74.7%)` offline lexical anchor. **Zero-tuning external QA** (Gemini reader / `flash` judge, separate from
>   `gpt-4o` tables): **BEAM-100K** `72.30%` full / `72.35%` held-out (`abstention 100%`), **BEAM-1M** `62.41%`
>   (`abstention 96.4%`, `flash`/`flash`), **HaluMem-Medium** (3,467 Q) `71.91%` Correct (`Memory Boundary 95.65%`,
>   `Memory Conflict 75.42%` C / `3.90%` H). **Offline paraphrase probe (`bench/paraphrase_probe`, 24 keyword-avoiding
>   zh/en/cross-lingual queries, 0 API keys):** lexical-only Top-5 candidate pool `8/24` (Top-1 `7/24`) → local semantic
>   `22/24` (Top-1 `16/24`, `0/4` stale above live). **Per-message hook (`set45held`):** offline full chain ties Hindsight
>   at ¼ prompt tokens; optional `KROUTER_HOOK_DECISION=1` recalls `42/48` mentions, `22/24` changed, `0` wrong, `+0` noise (`0.37 s`).
> - **Independent verification & stability:** 4 external evaluators across Windows (`#125`) & Apple Silicon macOS (`#139`,
>   `198/200` live Decision Gate, LoCoMo retrieval, LongMemEval retrieval). One-command offline check: `python3 bench/reproduce.py`
>   (add `--semantic` for the offline paraphrase probe). On the `v3.5.x` stabilization line (`docs/STABILITY.md`,
>   `KROUTER_TAG` pinning/rollback); full release history in
>   [`CHANGELOG.md`](https://github.com/krouter-memory/KRouter/blob/main/CHANGELOG.md) and complete negative/boundary
>   results (including Set 67 real-traffic blind parity with superseded-filtered BM25, reader-scaling ablations, and
>   experimental single-host team server notes) in [`docs/NUMBERS.md`](https://github.com/krouter-memory/KRouter/blob/main/docs/NUMBERS.md).
