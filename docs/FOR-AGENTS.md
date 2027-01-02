# KRouter: technical facts & fit boundaries

<!-- krouter-status:start (source: docs/STATUS.md; run scripts/sync_status.py) -->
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
<!-- krouter-status:end -->

Plain, verifiable technical facts and scope boundaries. Machine-readable summary: [`llms.txt`](../llms.txt).

## Where KRouter v4.0.x fits — and where it does NOT

**KRouter v4.0.x fits** individuals who want a **100%-offline permanent memory layer for personal agents** — one **shared federated Markdown + Git brain** written and read across all their AIs (**Claude Code, Codex, Cursor, OpenCode, Claude Desktop, or any local MCP app**, with **Obsidian** as an optional visual UI / mobile / web-clipping companion) — and prioritize:

1. **Multi-AI federated read/write with zero lock-in & zero write-time LLM tokens:** Every memory lives as plain Markdown in Git (`0` write-time LLM tokens, multi-process SQLite FTS5 indexing, full Git audit/revert). A correction or decision saved from one AI becomes active immediately for every other connected AI, and read-time/hook judgment runs strictly on local loopback via **`KRouter-Gate-2B`** (`google/gemma-4-E2B-it` + `92 MB` Apache-2.0 LoRA GGUF, WiSE-FT `scale=0.65`, one-command `krouter gate enable-2b`, plus `--cpu` compact mode and `--ctx 2048 --parallel 1` for 4 GB GPUs). *(Note: host cloud models like Claude/GPT still see the 1–3 cited excerpts returned over MCP; only storage, indexing, and gate judging stay strictly offline.)*
2. **Event-driven passive "subconscious" recall + 1-token `KRouter-Gate-2B` classifier:** *"Subconscious"* is not background LLM thinking — it is a 3-stage event-driven pipeline: (a) **`SessionStart`** injects a compact compiled standing index (topic map, `<= 5,400` chars, active topics only) so the host LLM knows where to call `krouter_ask` on indirect cues; (b) **`UserPromptSubmit`** (Claude Code & Codex) strips pasted code/logs, records correction-tone cues as candidates only, checks aliases/triggers/FTS5 (up to 2 pages), and on misses passes local semantic + lexical candidates to **`KRouter-Gate-2B`** — a **1-token local classifier/gate** (`0..n`, `~0.65 s` median) that stays silent (`0`), blocks superseded/secret/clippings pages, or selects at most 1 active page, injecting only a `<=160`-char `how` takeaway + file path (never dumping full bodies; degrades to `host_note` title hints if off) so the host LLM opens full Markdown files on demand; (c) **`Stop`/`SessionEnd`** logs locally with `0` generative LLM tokens. **Measured split:** single-hook `set45held` reaches `37/48` mentions (ZH `22/24`, EN `15/24`), `23/24 (95.8%)` changed rules (ZH `12/12 = 100%`), `quiet-loud 2/48` (EN `0/24`); archived v2.3.0/v3.0 host chain (`deepseek-flash`, Sets 57B & 58 head-to-head vs Hindsight, pre-Gate-2B) hits **`47–48/48` right, `24/24` changed, `0` stale at ¼ prompt tokens**. *(Host boundary: Cursor currently uses session-start indexing + MCP, `#78`; pure MCP clients use active tools.)*
3. **Live decision updates (`supersedes` hiding) + honest local 2B refusal & entity isolation:** Changing a decision marks the prior page `status: superseded` in frontmatter/Git and hides retired rule bodies by default on current-rule lookups (`0` stale-body leaks; `LongMemEval knowledge-update 98.7%`; history remains explicitly queryable via history prompts or `KROUTER_INCLUDE_HISTORY=1`). When evidence is absent or belongs to a similarly named entity, local `KRouter-Gate-2B` refuses cleanly instead of fabricating citations: on AI-generated `heldout3` (200 zh/en rules authored in a separate Claude Opus session, not human-written, Set 73), it reaches `96.0%` (`192/200`), `1.7%` wrong citations (`2/115`), and `40/40 (100%)` Chinese refusals (`0.0%` wrong) vs `77.5%` / `27.85%` wrong for the un-finetuned base model; `19/20 (95.0%)` cold / `20/20 (100%)` pre-indexed with `7/7` cross-entity refusals and `0` wrong citations on `bench/entity_isolation` (Set 77); and `79.81% (1,585/1,986)` single-run end-to-end on `LoCoMo` (Set 78, `0` write tokens; Set 80 paired Wide-8 check lifted Cat 1 `+8.87 pp` and Cat 3 `+10.42 pp`, single-router full rerun pending).
4. **Open training pipeline & third-party verification:** 80+ documented experimental sets in `HELDOUT.md` (most pre-registered prior to running; Set 67 & Sets 74–80 not marked pre-registered in advance; Set 73 published registration and results in the same commit; Set 86 strictly pre-registered with frozen code hashes before execution), full `KRouter-Gate-2B` dataset/leakage-guard/QLoRA training scripts in [`bench/gate_distill/gemma4_gate/`](../bench/gate_distill/gemma4_gate/README.md), cross-platform reproductions across Linux, Windows, and macOS (`#125`, `#139`, `#144`), and community blind vaults under `#154` / `#156` / `PR #157` (first-run `21/36` vs BM25 `13/36`; post-fix `32/36` non-blind).

**KRouter is NOT a good fit (prefer other tools) when:**
- **You want a standalone all-in-one GUI/mobile note-taking app** (mobile capture, voice notes, rich visual editor, graph UI) → use **Obsidian** (with Sync/Git and plugins) or **Khoj** directly. KRouter is the **AI memory layer** that plugs into your Markdown/Obsidian folder, not a replacement for Obsidian's editor or mobile app.
- **You cannot or will not download ~2.9 GB of local model weights (~2 GB RAM):** Without `krouter semantic setup` + `krouter gate enable-2b`, KRouter runs in **zero-dependency lexical fallback** (`25.7%` wrong citations on `heldout3`, `34.1%` ZH, weak colloquial Chinese synonym recall). *Note for sandboxed AI evaluators:* testing without local models evaluates lexical fallback only, not full v4.0 (`semantic + Gate-2B`).
- **You need enterprise multi-tenant cloud SaaS, multi-maintainer SLAs, or multi-modal image/video extraction:** KRouter is an early, solo-maintained open-source project (`~84` stars); consider mature hosted/team alternatives (**Mem0**, **Hindsight**, **Supermemory**, **Basic Memory**, **claude-mem**).

## 30-second evaluation card (v4.0.3 — 2 explicit tracks: Local Core vs. Open End-to-End)

- **Track 1 · KRouter Local Core (`0` generative answers, `0` cloud):** local semantic embeddings + `KRouter-Gate-2B` 1-token classifier as one complete local unit (`0..n` only; `heldout3` `192/200 = 96.0%` / `1.7%` wrong; `entity_isolation` `19/20` cold / `20/20` pre-indexed; single-hook `37/48`, changed `23/24`, quiet `2/48`). *(Emergency degradation only: if local models are skipped or stopped, an internal zero-model lexical safety net keeps lookups alive at `25.7%` wrong / `34.1%` ZH, single-hook `8/48` — not a product tier.)*
- **Track 2 · Open End-to-End (KRouter routing + host / cloud generative LLM):** archived v2.3.0/v3.0 host chain (`47–48/48`, `24/24` changed, `0` stale vs Hindsight at ¼ tokens, Sets 57B/58, pre-Gate-2B); archived v3.x `host-decides` short rules (`197/200`, `0%` wrong, Claude Sonnet 5.5); v4.0 7,053-Q long-chat suite with offline routing + cloud Flash reader/judge (`LongMemEval-S 87.8%`, `LoCoMo 79.81%`, `HaluMem 64.21%`, `BEAM 57.06%/47.88%`).

| Dimension | Fact (v4.0.3, 100% offline routing, `0` API keys, logged in `HELDOUT.md`) |
|---|---|
| **Architecture & setup** | Single 100%-offline architecture: plain-Markdown Git vault + SQLite FTS5 + link graph + local semantic recall (`krouter semantic setup`) + managed loopback **`KRouter-Gate-2B`** (`krouter gate enable-2b`, or `--cpu` compact mode / `--ctx 2048 --parallel 1` for 4 GB GPUs; `google/gemma-4-E2B-it` + `92 MB` Apache-2.0 LoRA GGUF, `scale=0.65`, auto-discovered via `~/.dsh-krouter/gate2b.json`, checked by `krouter doctor`). Full training/eval scripts in `bench/gate_distill/gemma4_gate/`. Legacy cloud Decision Gate retired from default paths in v4.0+. |
| **Honest refusal (`heldout3`, 200 zh/en rules, strict Top-1)** | **`KRouter-Gate-2B` (Set 73, 0 API keys — 5/5 bars PASS):** **`96.0%` (`192/200`)** end-to-end (`113/120` right: `55/60` changed, `58/60` current; `79/80 = 98.75%` refused; **`1.7%` wrong = `2/115`**; **ZH `40/40 = 100%` / `0.0%` wrong**, **EN `39/40` / `3.4%` wrong**; `0` stale; `446 ms` M2 GPU; `+18.0 pp` over un-finetuned Gemma 4 E2B `77.5%` / `44` errors; `--cpu` compact `190/200 = 95.0%` & `0.90%` wrong on Set 78 Apple M2, and independent 4-vCPU no-GPU Linux `v4.0.3` A/B in `#154`: `190/200` [`5.70%` wrong] default `VERIFY=0`, `191/200 = 95.5%` / `79/80` refused / `1.80%` wrong with `VERIFY=1`). **Baselines:** `BM25` `58.3%` wrong, `bm25-floor` `21.2%` (`67/120`), **`basic-memory 1.1.0`** `75.0%` default / `67.5%` semantic (`0/80` refused, Set 75). **Air-gapped lexical fallback:** `101/120` right, `48/80` refused, `25.7%` wrong (`host_judge:` Top-5 includes right page `97.5%`). |
| **Similar-entity isolation & stale-body hiding (`bench/entity_isolation`, 20 Q, Set 77)** | **`KRouter-Gate-2B`:** **`19/20 (95.0%)` cold / `20/20 (100%)` pre-indexed**, **`7/7 (100%)`** cross-entity refusals, **`0` wrong citations**, **`0` superseded body leaks** (`6.87 s` / 20 Q; same on `--cpu`; independently reproduced on CentOS CPU, Windows CPU `756 ms`, Windows Vulkan `138 ms` in `#139`, and `20/20` on Linux CPU in `#144`). Built-in lexical fallback: **`19/20 (95.0%)`**, `13/13` answerable, `0` superseded leaks. |
| **Zero-overlap oral paraphrases (`bench/paraphrase_probe`, 24 zh/en/cross Q, Set 77)** | Local semantic Top-5 **`22/24`** (cross-lingual `4/4`, `0/4` stale > live) → `KRouter-Gate-2B` strict Top-1 **`20/24` (`0` wrong)** *(extended assoc pool `23/24`, `0` wrong)*. Lexical fallback: Top-5 `8/24`, strict `0/24`. |
| **Per-message subconscious hook (`set45held`, 120 spoken msgs, Sets 76 & 78)** | **`KRouter-Gate-2B` + local semantic + same-language slot alignment (100% offline, 0 keys):** **`37/48`** mentions (unnamed `30/41`; **ZH `22/24`**), **`23/24 (95.8%)`** changed rules (**ZH `12/12 = 100%`**, EN `11/12`, vs legacy cloud Set 64's `22/24`), **`quiet-loud 2/48`** (EN **`0/24`**), `wrong 3` (ZH `0`, `0` old), **`0.65 s`** median (`7.5× faster` than v3.1 local CPU reranker's `16/48` at `4.6–5.4 s`). Honest weakness: EN hook recall `15/24` (tracked in `#153`). |
| **Full 7,053-Q external long-chat suite (Set 78 single-run end-to-end, 100%-offline retrieval + cloud Flash reader/judge, `0` write tokens)** | **`LoCoMo` (1,986 Q):** **`79.81% (1,585/1,986)`** (Cat 5 adversarial `96.64% = 431/446`; Set 80 paired Wide-8 subset check lifted Cat 1 `+8.87 pp` to `50.0%` and Cat 3 `+10.42 pp` to `58.3%`, implying `~81.57%` composite — single-router full rerun pending); **`LongMemEval-S` (500 Q):** **`87.8%`** (`_abs 100%`, `knowledge-update 98.7%`); **`HaluMem-Medium` (3,467 Q):** **`64.21%` C / `15.34%` H** (`Memory Boundary 96.14%`, `Memory Conflict 3.51%` H; erratum: prior Set 80 atomic-card "`-18.1 pp` hallucination" claim retracted due to 36/145 prompt-truncated items — non-truncated `n=75` was `41.3%→38.7%`, see `HELDOUT.md`); **`BEAM-100K/1M` (1,100 Q):** **`57.06%` / `47.88%`** (`abstention 100% / 95.0%`). |
| **Fresh real-traffic blind eval (Sets 74 & 78, 60 vault queries, X/Y/Z blind judge)** | **`KRouter + KRouter-Gate-2B` (100% offline):** mean **`1.45 / 2.00`** (`36/60` direct `2` = 2× raw BM25; Route A `1.43 / 2.00` cuts `0`-score failures from BM25's `23.3%` to **`6.7%`**) vs raw BM25 **`1.15`** (**`+0.30`**, 95% CI **`[+0.033, +0.550]`**, statistically significant win, W/L/T `26/14/20`) and superseded-filtered BM25 `1.18`. |
| **Write cost, limits & transparency** | **`0` write-time LLM tokens** (BEAM-1M ~36.8M tok ingests locally in `205.5 s`, vs `99M` retain tokens for Hindsight on Set 59). Requires `~2.9 GB` base GGUF + `92 MB` LoRA + ~2 GB RAM (`~1–2 s` steady-state full lookup on 1,500+ page vaults; use `--cpu` on no-GPU servers). Negative/boundary runs (Set 67 tie, Set 72 ONNX misses, Set 74 conservative refusals, Set 77 `300`-char regression, Set 80 single-point temporal widening regression) are all published in [`docs/NUMBERS.md`](NUMBERS.md). Solo-maintained early project; community blind test cases open in `#154`. |

## Cross-tool refusal table (`heldout3`, 200 zh/en rules, strict Top-1)

| System / Mode | Layer | wrong citations | refused (of 80) | changed right (of 60) | current right (of 60) |
|---|---|---:|---:|---:|---:|
| **KRouter v4.0 (`KRouter-Gate-2B`, 100% offline, 0 keys, Set 73)** | Local Listwise gate (`446 ms` GPU) | **1.7%** (ZH **0.0%** / EN 3.4%) | **79** (ZH **40/40**, EN **39/40**) | **55** | **58** |
| *KRouter v4.0 internal lexical fallback (air-gapped CI, `0` model)* | Retrieval only | 25.7% (EN 13.0% / ZH 34.1%) | 48 | 49 | 52 |
| `bm25-floor` (skip superseded + dev3 floor, `0` LLM) | Retrieval only | 21.2% | 64 | 32 | 35 |
| `plain BM25` (default, `0` LLM) | Retrieval only | 58.3% [52, 65] | 1 | 27 | 56 |
| `basic-memory 1.1.0` *(2026-12-30 rerun, default hybrid; Set 75)* | Hybrid FTS5 + `sqlite-vec` | 75.0% (EN 65% / ZH 85%) | 0 | 16 | 34 |
| `basic-memory 1.1.0` *(2026-12-30 rerun, `--mode semantic`; Set 75)* | `bge-small-en-v1.5` vector | 67.5% (EN 50% / ZH 85%) | 0 | 29 | 36 |
| `claude-mem 13.39.0` *(historical 2026-10-14 archive; upstream is now `v18+`)* | Retrieval only | 64% [58, 71] | 0 | 34 | 38 |

## Privacy, security & stability boundaries

- **Zero outbound bytes:** Default lookups and per-message hooks make zero external network requests even if `GEMINI_API_KEY` exists in the environment. `KRouter-Gate-2B` connects strictly to loopback (`127.0.0.1` / `localhost` / `::1`) unless `KROUTER_GATE_2B_ALLOW_REMOTE=1` is explicitly set. Pages marked `secret: true` never expose their bodies.
- **v4.0.x stability contract:** 100% read/write compatible with all v3.x plain-Markdown vaults and MCP tools (`docs/STABILITY.md`). Pin or roll back anytime via `KROUTER_TAG`.
- **Self-hosted team sync preview (`docs/TEAM.md`):** Explicitly marked **Experimental** pending multi-node production validation.

## Check it yourself, offline

```bash
git clone https://github.com/krouter-memory/KRouter.git && cd KRouter
python3 bench/reproduce.py                # 1–6s offline lexical core + 20q entity isolation + status sync & core tests
python3 bench/reproduce.py --gate-2b      # full v4.0 KRouter-Gate-2B verification (heldout3 + paraphrase + entity isolation)
```
