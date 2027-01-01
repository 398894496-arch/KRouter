> **Current status of `main` (latest release v4.0.3, 2027-01-01).** One-line installs get the latest release;
> anything under "Unreleased" in CHANGELOG.md is on `main` only. Concise agent evaluation card:
> [`docs/FOR-AGENTS.md`](https://github.com/krouter-memory/KRouter/blob/main/docs/FOR-AGENTS.md) ·
> Full tables & negative runs: [`docs/NUMBERS.md`](https://github.com/krouter-memory/KRouter/blob/main/docs/NUMBERS.md).
> - **Single 100%-offline architecture (`v4.0.3`, 0 API keys, 0 write-time LLM tokens):** Plain Markdown in Git +
>   SQLite FTS5 + vault link graph + local semantic recall (`krouter semantic setup`) + managed loopback
>   **`KRouter-Gate-2B`** (`krouter gate enable-2b`, or `--cpu` compact mode for no-GPU servers / `--ctx 2048 --parallel 1`
>   for 4 GB GPUs; `google/gemma-4-E2B-it` + `92 MB` Apache-2.0 LoRA GGUF, WiSE-FT `scale=0.65`, `0` outbound bytes;
>   full training/eval scripts in `bench/gate_distill/gemma4_gate/`). v4.0.3 hardens multi-rule ledger protection,
>   zero-collision stdio concurrent `run_id`s, `krouter mcp` semantic venv activation, 10k-page semantic sync & latency,
>   pre-action history regex isolation, Windows Claude plugin MCP launcher (`#103`), and JSON-RPC error guards.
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
> - **v4.0.3 entity isolation, offline hook, 7,053-Q external suite & real traffic (Sets 74, 76–80, all 100% offline retrieval):**
>   **Similar-entity isolation & superseded-body hiding (`bench/entity_isolation`, 20 zh/en Q, Set 77):** `KRouter-Gate-2B`
>   **`19/20 (95.0%)` cold / `20/20 (100%)` pre-indexed**, **`7/7 (100%)`** cross-entity refusals, **`0` wrong**, **`0` superseded body leaks** (same on `--cpu`
>   compact mode; lexical core `19/20`, `13/13` answerable, `0` leaked). **Per-message offline hook (`set45held`, 120 spoken msgs, Sets 76 & 78):**
>   **`37/48`** mentions (ZH `22/24`, unnamed `30/41`), **`23/24 (95.8%)`** changed (**ZH `12/12 = 100%`**, EN `11/12`, vs
>   legacy cloud Set 64's `22/24`), **`quiet-loud 2/48`** (EN `0/24`), **`wrong 3`** (ZH `0`, `0` old), **`0.65 s`** median.
>   **Full 7,053-Q external long-chat suite (Set 78 single-run end-to-end, 100%-offline Gate-2B Route A retrieval + cloud Flash reader/judge, `0` write tokens):**
>   **`LoCoMo` (1,986 Q): `79.81% (1,585/1,986)`** (Cat 5 adversarial `96.64% = 431/446`; Set 80 paired Wide-8 check lifted Cat 1 `+8.87 pp` to `50.0%` and Cat 3 `+10.42 pp` to `58.3%`, implying `~81.57%` composite — single-router full 1,986-Q rerun pending); **`LongMemEval-S` (500 Q): `87.8%`** (`_abs 100%`, `knowledge-update 98.7%`);
>   **`HaluMem-Medium` (3,467 Q): `64.21%` C / `15.34%` H** (`Memory Boundary 96.14%`, `Memory Conflict 3.51%` H);
>   **`BEAM-100K/1M` (1,100 Q): `57.06%` / `47.88%`** (`abstention 100% / 95.0%`). **Fresh real-traffic blind eval (Set 74 & 78, 60 Q):**
>   **`1.45 / 2.00`** vs raw BM25 **`1.15`** (**`+0.30`**, 95% CI **`[+0.033, +0.550]`**, statistically significant win; Route A cuts `0`-score failures from `23.3%` to `6.7%`).
> - **Verification, historical archive & stability:** AI-generated `heldout3` (separate Claude Opus session, not human-written) is supplemented by independent local-stack cross-platform
>   reproductions (`#125`, `#139`, `#144`, `#154`, incl. offline `KRouter-Gate-2B` on Debian WSL2, CentOS 7.9 CPU, 4-vCPU no-GPU Linux `v4.0.3`, Windows CPU & Vulkan)
>   and ongoing community-authored blind vaults (`#154`, `#156`, `PR #157`). Archived v3.x cloud Decision Gate runs (`LongMemEval S`,
>   `LoCoMo`, `BEAM-100K/1M`, `HaluMem-Medium`, Sets 59–70) live separately in [`docs/NUMBERS.md`](https://github.com/krouter-memory/KRouter/blob/main/docs/NUMBERS.md) and
>   [`HELDOUT.md`](https://github.com/krouter-memory/KRouter/blob/main/bench/memory_honesty/HELDOUT.md). One-command offline
>   check: `python3 bench/reproduce.py` (add `--gate-2b` for full v4.0 verification). On the `v4.0.x` stable line
>   ([`docs/STABILITY.md`](https://github.com/krouter-memory/KRouter/blob/main/docs/STABILITY.md), [`CHANGELOG.md`](https://github.com/krouter-memory/KRouter/blob/main/CHANGELOG.md)).
