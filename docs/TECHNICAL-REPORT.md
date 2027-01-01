# KRouter v3.4: Zero-LLM-Ingest, File-Native Persistent Memory for Coding Agents

**Technical Report · Version 3.4.1 · December 2026 · DOI:** [10.5281/zenodo.25678474](https://doi.org/10.5281/zenodo.25678474)  
**Repository**: [github.com/krouter-memory/KRouter](https://github.com/krouter-memory/KRouter) · **License**: MIT · **PyPI**: `krouter-memory` · **MCP Registry**: `io.github.krouter-memory/krouter`

> **v4.0.0 Addendum (2026-12-31):** This report preserves the original v3.4.1 Zenodo snapshot (`DOI 10.5281/zenodo.25678474`). Three limitations reported in Section 6 below have since been resolved in **v4.0.0** (100% offline `KRouter-Gate-2B`, `0` API keys; Sets 73–78 in [`HELDOUT.md`](../bench/memory_honesty/HELDOUT.md)):
> 1. **Real-traffic blind eval vs BM25 (Set 67 → Set 74 / Set 78):** After fixing keyword over-refusal (`#144`), a fresh 60-query blind eval (zero overlap with Set 67) showed a **statistically significant win over raw BM25** (`1.45` vs `1.15`, `+0.30`, 95% CI `[+0.033, +0.550]`, W/L/T `26/14/20`), and Route A cut `0`-score complete failures from `23.3%` to `6.7%`.
> 2. **Pure offline Chinese abstention gap (Set 63 → Set 73 / Set 78):** Replaced by 100%-offline `KRouter-Gate-2B` (`google/gemma-4-E2B-it` + `92 MB` Apache-2.0 LoRA), reaching **`192/200 (96.0%)`**, **`1.70%` wrong**, and **Chinese `40/40 = 100%` refusal / `0.0%` wrong** (and `--cpu` compact mode `190/200 = 95.0%`, `0.90%` wrong on Set 78 Apple M2; independent 4-vCPU no-GPU Linux `v4.0.3` A/B in `#154`: `190/200` / `5.70%` wrong default `VERIFY=0`, `191/200` / `79/80` refused / `1.80%` wrong with `VERIFY=1`).
> 3. **Offline `DEAD_STATUS` reranker defect (`#143`):** Fixed and merged via external PR `#152` (`a1ab0dc`).
> 4. **Full 7,053-Q external benchmark re-run under 100%-offline `KRouter-Gate-2B` Route A (Set 78, `0` retrieval API keys, subscription Flash reader/judge):** `LongMemEval-S` **`87.8% (439/500)`** (`_abs 100%`, `knowledge-update 98.7%`); `LoCoMo` **`79.81% (1,585/1,986)`** (Cat 5 adversarial **`96.64%`**); `HaluMem-Medium` **`64.21%` C / `15.34%` H / `20.45%` O** (**`Memory Boundary 96.14%`**, `Memory Conflict 3.51%` H); `BEAM-100K` **`57.06%`** (`abstention 100%`); `BEAM-1M` **`47.88%`** (`abstention 95.0%`).

---

## Abstract

Most persistent memory systems for AI agents perform heavy LLM extraction at **write time**, converting raw conversations into facts, triples, or embeddings stored inside proprietary or opaque databases. While effective on curated narrative benchmarks, write-time extraction incurs substantial token bills before a single question is asked (e.g., ~99M tokens on a 100-question LongMemEval subset in prior evaluations), resists manual editing and Git version control, and often fails to retire superseded decisions or abstain cleanly when a memory store lacks an answer.

We present **KRouter (v3.4.1)**, a local-first, plain-Markdown memory architecture that spends **0 LLM tokens at write time**. Every memory is an inspectable, Obsidian-compatible Markdown file governed by explicit lifecycle states (`active`, `superseded`, `provisional`) in Git and indexed locally via SQLite FTS5 plus a lightweight link/session/rare-term graph. Out of the box, KRouter runs 100% offline; an optional read-time **Decision Gate** (`gemini-decision-2`, `0` output tokens, `$0.10 / 1M` input, `0.37–0.55 s` median) evaluates up to `K = 10` date-stamped candidates and refuses cleanly when no candidate applies.

Across 70 pre-registered experimental sets (`HELDOUT.md`), KRouter v3.4 reaches:
- **LongMemEval S (500 questions)**: `91.0%` (`455/500`, single-question `deepseek-flash` reader & judge, `-65.0%` reader tokens), `92.6%` (`463/500`, single-question `gemini-3.8-flash`), and `93.4%` (`467/500`, batched `Gemini 4 Neon` control, `100%` on `_abs` `30/30` and `knowledge-update` `78/78`); head-to-head against Hindsight on 100 stratified questions (`deepseek-flash` judge): `89/100` vs `89/100` (`89` vs `90` under Sonnet 5.5 blind judge) at `0` vs `99M` ingestion tokens.
- **LoCoMo (1,986 held-out questions)**: `81.5%` (`1,619/1,986`, single-question `deepseek-flash`, `-45.2%` reader tokens) and `85.4%` (`1,697/1,986`, batched `Gemini 4 Neon` control, `97.3%` Cat 5 adversarial).
- **Zero-tuning third-party benchmarks (Sets 69–70, `0` write LLM tokens)**: **BEAM-100K** (400q) `72.30%` Full / `72.35%` Held-out (`100.0%` abstention); **BEAM-1M** (700q across 35× 1M-token chats, ~36.78M tokens) ingested locally in `205.45 s` (`5.9 s`/chat) with `62.41%` unweighted 10-ability mean (`96.43%` abstention, uniform lightweight `flash` reader & judge); **HaluMem-Medium** (EMNLP 2026, all 20 users / 3,467q) `71.91%` Correct / `19.30%` Hallucination / `8.80%` Omission and **`95.65%` Memory Boundary accuracy** (`776/828 = 93.7%` refused at the retrieval gate with `0` reader tokens).
- **Honest refusal (`heldout3`, 200 bilingual questions)**: `1.7%` wrong citations with Decision Gate (`0.0%` EN, `3.3%` ZH) and `26.1%` pure offline (vs `58.3%` BM25, `64%` `claude-mem`, `78%` `basic-memory`), independently reproduced by four external evaluators across Windows and Apple Silicon macOS.

We also report negative and weak results explicitly: on 60 fresh blind queries from the author's real vault (Set 67), KRouter tied plain BM25 (`1.60/2` vs `1.65/2`, 95% CI `[-0.27, +0.17]`); pure offline Chinese abstention lags English (`34.5%` vs `13.0%` wrong citations); and chronological `event_ordering` (`27.0–32.9%` on BEAM) plus cross-fact `Generalization & Application` (`42.2%` on HaluMem) remain open weaknesses.

---

## 1. Motivation: Two Paradigms for Coding Agent Memory

Coding agents (Claude Code, Codex, Cursor, Claude Desktop) routinely lose settled project decisions across sessions and context compactions. Teams have converged on two workarounds, each with structural failure modes:

1. **Static prompt stuffing (`CLAUDE.md` / `AGENTS.md`)**: Injecting every rule into every prompt works at 20 lines but degrades past ~200 lines — wasting thousands of upfront tokens per session while diluting instruction adherence.
2. **Write-time LLM extraction memory**: Systems such as Mem0, Hindsight, and Graphiti run LLM extraction pipelines on every ingested session to populate vector/graph databases. While powerful for hosted multi-tenant assistants, this creates four problems for individual developers and local coding workflows:
   - **High write-time compute**: Extracting 35× 1M-token conversations (BEAM-1M, ~36.8M tokens) requires tens of millions of LLM tokens before a single query arrives.
   - **Opaque storage & vendor lock-in**: Misextracted facts live inside vector/graph stores that cannot be inspected with `git diff` or edited directly in Obsidian/VS Code.
   - **Stale decision resurgence**: Nearest-neighbor retrieval frequently returns Monday's superseded rule alongside (or above) Wednesday's correction because both share the same topic vocabulary.
   - **Nearest-neighbor hallucination**: Vector similarity always returns Top-K items even when a vault contains nothing relevant, pushing host models toward plausible confabulation.

KRouter tests the inverse design: **keep writes completely free (`0` LLM tokens, plain Markdown + Git) and concentrate semantic judgment at read time behind an explicit refusal gate.**

---

## 2. System Architecture (v3.4.1)

```text
Write Path (0 LLM tokens, 100% local)
  Markdown + YAML frontmatter (status: active | superseded | provisional)
        │
        ▼  incremental mtime/hash indexer
  SQLite FTS5 + Vault Graph (wikilinks, supersedes edges, session links, rare terms)

Read Path (Two-tier graceful fallback)
  Query / Per-message Hook
        │
        ▼
  Stage 1: Direct lexical hits + Graph-associated pages (up to K = 10, date-stamped,
           superseded / DEAD_STATUS pages demoted or excluded)
        │
        ├── Mode A (Lexical Fallback, 100% Offline, 0 models):
        │       Lexical/coverage gate → three-state receipt (direct | related | none)
        │       Optional local semantic embeddings (`krouter semantic setup`)
        │
        ├── Mode B (v4.0+ Default Offline Gate, 0 API keys):
        │       Managed local loopback `KRouter-Gate-2B` (Gemma-4-E2B-it + 92 MB LoRA)
        │       → Exact page selection or clean refusal (`memory: none`) with 0 outbound bytes
        │
        └── Legacy Cloud Gate (v3.x archive — retired from v4.0 defaults):
                Opt-in only via `KROUTER_LEGACY_CLOUD_GATE=1` + `GEMINI_API_KEY` (`gemini-decision-2`)
```

### Key Design Contracts
- **Lifecycle Superseding**: `krouter_correct` writes a new active Markdown page linked via `supersedes:` and marks the previous page `status: superseded` (`superseded_by:`). History remains intact in Git while active recall excludes stale rules.
- **Unambiguous Three-State Receipt (`knowledge-route-v2`)**: Every lookup begins with `memory: direct`, `memory: related`, or `memory: none`. In `v3.4.1` (PR #147), an external-evaluator-reported contradiction where offline receipts showed `memory: none` above `host_judge:` passages was eliminated: deferred lexical matches now emit `memory: related`, and `strict` / `kb_only` modes suppress `host_judge:` completely.
- **Privacy & Secret Boundaries**: Zero network egress in default offline mode (including `KRouter-Gate-2B` on loopback `127.0.0.1:18080`). The retired legacy cloud Decision Gate (`KROUTER_LEGACY_CLOUD_GATE=1`, opt-in only) transmits only the current question and up to `K ≤ 10` candidate excerpts; pages tagged `secret: true` or matching exclusion globs are never indexed or transmitted (`SECURITY.md`).
- **Stability Contract (`docs/STABILITY.md`)**: Across 4.x releases (100% read/write compatible with v3.x vaults), vault Markdown format, `status`/`supersedes`/`secret: true` frontmatter, MCP tool schemas (`krouter_ask`, `krouter_correct`, `krouter_learn`, `krouter_note`, `krouter_skill`, `krouter_status`), and `KROUTER_*` environment toggles remain backward-compatible.

---

## 3. Pre-Registered Evaluation Protocol

Every benchmark run from Set 1 through Set 70 was registered in [`bench/memory_honesty/HELDOUT.md`](../bench/memory_honesty/HELDOUT.md) **before** inspecting held-out verdicts. To avoid misleading leaderboard comparisons, we enforce three reporting rules:

1. **Disclose reader & judge models per row**: Subscription `Gemini 4 Neon` / `flash` runs are never merged into upstream `gpt-4o` paper tables.
2. **Disclose dev-iteration scope**: Set 66 iterated on Set 65 error diagnostics on the LongMemEval S / LoCoMo splits; Sets 69–70 (BEAM-100K, BEAM-1M, HaluMem-Medium) were executed strictly **zero-tuning** with zero retrieval heuristic edits.
3. **Publish negative runs with equal prominence**: Failed bars (Set 63 Chinese lexical symmetry, reverted; Set 39 paragraph evidence; Set 67 real-traffic blind test vs BM25) remain permanently in `NUMBERS.md` and `HELDOUT.md`.

---

## 4. Main Empirical Results

### 4.1 Summary Across Five External Benchmarks & Honesty Suite (`0` Write LLM Tokens Throughout)

| Benchmark | Scale / Split | Write LLM Tokens | Ingest Time | Reader / Judge Disclosure | Key Result | Primary Disclosed Weakness |
|---|---|---:|---:|---|---|---|
| **LongMemEval S** (Sets 66, 68) | 500 Q (`235` held-out) | **0** | Local FTS5 | `deepseek-flash` / `deepseek-flash` (single-Q) | **`91.0%`** (`455/500`; held-out `88.9%`; `-65.0%` reader tok) | `single-session-preference` (`80.0%` even w/ Neon) |
| **LongMemEval S** (Set 68 single-Q) | 500 Q | **0** | Local FTS5 | `gemini-3.8-flash` / `deepseek-flash` (single-Q) | **`92.6%`** (`463/500`; Set 59 sample `90/100`) | Single run |
| **LongMemEval S** (Set 68 ceiling) | 500 Q (frozen Set 66 pages) | **0** | Local FTS5 | `Gemini 4 Neon` batch / `deepseek-flash` | **`93.4%`** (`467/500`; `_abs` `30/30`, `update` `78/78`) | Batched ceiling control; not for cross-framework comparison |
| **LoCoMo** (Sets 66, 68) | 1,986 Q held-out | **0** | Local FTS5 | `deepseek-flash` / `deepseek-flash` (single-Q) | **`81.5%`** (`1,619/1,986`; `-45.2%` reader tok) | Cat 1 multi-hop (`51.8%` single-Q) |
| **LoCoMo** (Set 68 ceiling) | 1,986 Q (frozen Set 66 pages) | **0** | Local FTS5 | `Gemini 4 Neon` batch / `deepseek-flash` | **`85.4%`** (`1,697/1,986`; Cat 5 adversarial `97.3%`) | Cat 1 (`58.5%`), Cat 3 (`60.4%`) |
| **BEAM-100K** (Set 70, **zero-tuning**) | 400 Q / 20 chats (~2.70M tok) | **0** | `11.27 s` | `Gemini 4 Neon` / `flash` official rubric | **`72.30%`** Full / **`72.35%`** Held-out (`100%` abstention) | `summarization` `49.3%`, `event_ordering` `32.9%` |
| **BEAM-1M** (Set 70, **zero-tuning**) | 700 Q / 35 chats (~36.78M tok, 100% held-out) | **0** | **`205.45 s`** (`5.9 s`/chat) | Uniform lightweight `flash` / `flash` official rubric | **`62.41%`** 10-ability mean (`96.43%` abstention, `20.4 s` retrieval) | `summarization` `47.8%`, `temporal` `45.4%`, `event_ordering` `27.0%` |
| **HaluMem-Medium** (Set 69, **zero-tuning**) | 3,467 Q / 20 users (~3.20M tok, strict causal) | **0** | `19.23 s` | `Gemini 4 Neon` / `flash` official 3-way rubric | **`71.91%`** C / `19.30%` H / `8.80%` O; **Boundary `95.65%`** | `Generalization & Application` `42.23%` C / `50.80%` H (`56.7%` of all H) |
| **`heldout3`** (Set 66, bilingual rules) | 200 Q (`120` ans / `80` absent) | **0** | Local FTS5 | Decision Gate (`gemini-decision-2`, strict Top-1) | **`99.2%`** ans, **`98.8%`** refused, **`1.7%`** wrong (`0.0%` EN) | Pure offline ZH wrong rate `34.5%` (vs `13.0%` EN) |

### 4.2 Direct Head-to-Head Against Hindsight (Set 59 & Set 66, Identical Reader & Judge)

On the stratified 100-question LongMemEval S held-out sample (Set 59) using identical `deepseek-flash` reader and judge:
- **KRouter v3.4 (Set 66)**: **`89 / 100`** at `5,714` reader tokens/q and **`0` write-time LLM tokens**.
- **Hindsight**: **`89 / 100`** (`deepseek-flash` judge; `90 / 100` vs KRouter `89 / 100` under Set 59's blind Sonnet 5.5 judge, paired 95% CI `[-7, +5]`: no significant difference shown) at `6,744` reader tokens/q plus **`90.1M` input + `8.65M` output retain tokens** (~99M total write tokens).
- With `gemini-3.8-flash` single-question reader (Set 68), KRouter reached **`90 / 100`** at `5,915` reader tokens/q.

### 4.3 Per-Message Subconscious Hook (Set 64, `set45held`, 120 Spoken Messages)

| Mode | Median Latency | Recall (of 48) | Changed Rules (of 24) | Quiet False Injections (of 48) | Wrong / Old |
|---|---:|---:|---:|---:|---:|
| Lexical hook baseline (offline) | ~0.11 s | 8 / 48 | 7 / 24 | 2 / 48 | 0 / 0 |
| Local CPU reranker (v3.1, 8 GB M2) | 4.6–5.4 s | 16 / 48 | 15 / 24 | 3 / 48 | 0 / 0 |
| **Lexical + `KROUTER_HOOK_DECISION=1`** | **0.36 s** | **36 / 48** | **20 / 24** | **2 / 48 (+0)** | **0 / 0** |
| **Semantic (`--embed`) + `KROUTER_HOOK_DECISION=1`** | **0.37 s** | **42 / 48** | **22 / 24** | **2 / 48 (+0)** | **0 / 0** |

### 4.4 Scaling & Multi-Client Team Server (Set 27, Single-Host Apple M2)

Single-process local lookup completes in `0.13 s` at 10,000 pages and `0.35 s` at 50,000 pages. Over a 30-minute single-host team server soak at 10,000 pages (10 concurrent tokened clients), KRouter processed `21,218` calls with `0` errors (`p50 102 ms`, `p95 284 ms`, memory `195 → 205 MB`) and `100%` write attribution accuracy across 25 contested decisions. *(Multi-node / real-cluster deployment remains untested and is explicitly marked Experimental.)*

---

## 5. Independent Third-Party Reproductions

Four independent evaluators across Windows and macOS reproduced KRouter's published baselines to the exact question (`#125`, `#139`, `#141`):

| Evaluator | Platform & Version | Track Verified | Outcome vs Published Numbers |
|---|---|---|---|
| **@chenT-ops** | macOS 27.2.1 (Apple M1), `v3.4.0` | `heldout3` (local + live Decision Gate), LoCoMo 1,986 (Track B local), LongMemEval S 235 (Track C local) | **Exact match**: `heldout3` live Decision Gate **`198/200` (`119/120` right, `79/80` refused, `1.7%` wrong, P50 `454.5 ms`)**; LoCoMo evidence `1,277/1,540`; LongMemEval S `218/235` (`+16` over BM25). Also surfaced offline Jina reranker `DEAD_STATUS` defect (tracked in `#143`). |
| **@lunbinzhang1-lab** | Windows 10, `v3.3.0` | `heldout3` (local + live Decision Gate free tier) | **Exact match**: local baselines identical; live Decision Gate `117/120` right, `78/80` refused, `2.5%` wrong, `84,852 / 0` tokens, P50 `319.7 ms`; confirmed zero `.md` paths leaked in API payload. |
| **@BiaoBB** | Windows 11, `v3.3.0` | `heldout3` local (`bm25`, `bm25-floor`, `krouter`) + `sync_status.py` | **Exact match** on all local baselines and status checks. |
| **@RN0817** | Windows 11, `v3.3.0` | `heldout3` local + unit tests | **Exact match** on local baselines; unit tests passed. |

Open verification tracks (Linux third-party reruns and end-to-end third-party reader/judge runs on LoCoMo / LongMemEval S) remain tracked in [Issue #139](https://github.com/krouter-memory/KRouter/issues/139).

---

## 6. Negative Results, Failure Modes & Honest Boundaries

1. **Real-Traffic Blind Test Tied BM25 (Set 67 — resolved in v3.6/v4.0 Set 74 & Set 78)**: Across 60 redacted fresh queries sampled from the author's own vault (`2026-11-09`–`2026-12-23`, X/Y shuffled blind rubric `0/1/2`), v3.4 KRouter scored **`1.60 / 2.00`** vs plain FTS5 BM25 (with superseded pages skipped) at **`1.65 / 2.00`** (paired diff `-0.05`, 95% CI `[-0.27, +0.17]`, W/L/T `13/14/33`). Four of KRouter's 5 refusals in Set 67 were terse space-separated keyword strings where the strict QA gate over-refused (`#144`). **Update (Set 74 & Set 78):** After adding keyword-query routing and 100%-offline `KRouter-Gate-2B`, a fresh disjoint 60-query 3-arm blind evaluation reached **`1.45 / 2.00`** vs raw BM25 **`1.15 / 2.00`** (**`+0.30`**, 95% CI **`[+0.033, +0.550]`**, statistically significant win, W/L/T `26/14/20`), and Route A cut `0`-score complete failures/false refusals from `23.3% (14/60)` down to `6.7% (4/60)`.
2. **Pure Offline Chinese Abstention Gap (`#138`, Set 63 — resolved in v4.0 `KRouter-Gate-2B`)**: In v3.4 without a local gate, Chinese lexical matching suffered `34.5%` wrong citations (`13/40` refused) vs English `13.0%` (`34/40` refused); the Set 63 lexical patch was reverted. **Update (Set 73 / Set 78):** 100%-offline `KRouter-Gate-2B` cuts Chinese wrong citations to **`0.0%`** (**`40/40 = 100%` refused**, total `192/200 = 96.0%`, `1.70%` wrong) with `0` API keys.
3. **Chronological Event Ordering & Cross-Fact Generalization**: On BEAM-100K/1M, `event_ordering` (`32.86%` / `27.00%`) and global `summarization` (`49.30%` / `47.80%`) expose a structural limit of top-K passage retrieval without a dedicated global timeline index. On HaluMem-Medium, `Generalization & Application` scored `42.23%` C (v3.4) / `35.39%` C (v4.0 raw retrieval without nightly `consolidate_topics` distillation), reflecting the trade-off between `0`-write-token raw retrieval and write-time summarization.
4. **Offline Local Reranker `DEAD_STATUS` Regression (`#143` — fixed in PR `#152`)**: Enabling the optional local Jina reranker *without* Decision Gate could rank superseded `DEAD_STATUS` pages above current corrections (`50 → 42/60` on `heldout3`), flagged during `@chenT-ops`'s reproduction and fixed in PR `#152` (`a1ab0dc`).
5. **Governance & Bus Factor**: KRouter currently has a single primary maintainer (`MAINTAINERS.md`). Architectural zero lock-in (plain Markdown + Git) guarantees zero data loss regardless of project continuity, while co-maintainer recruitment and 90-day handover rules are published in `MAINTAINERS.md`.

---

## 7. Reproducibility & Verification

Anyone can verify KRouter's offline claims in ~1 second without API keys or external servers:

```bash
git clone https://github.com/krouter-memory/KRouter
cd KRouter
python3 bench/reproduce.py
```

Or explore an interactive sandbox with nothing permanently installed:

```bash
uvx --from git+https://github.com/krouter-memory/KRouter krouter demo
```

Upstream MemoryBench adapter PR: [`supermemoryai/memorybench#128`](https://github.com/supermemoryai/memorybench/pull/128).

---

## Citation (BibTeX)

```bibtex
@techreport{zheng2026krouter,
  title       = {KRouter v3.4: Zero-LLM-Ingest, File-Native Persistent Memory for Coding Agents},
  author      = {Zheng, Feihong},
  year        = {2026},
  month       = {December},
  version     = {3.4.1},
  publisher   = {Zenodo},
  doi         = {10.5281/zenodo.25678474},
  url         = {https://doi.org/10.5281/zenodo.25678474},
  note        = {MIT License. Code: https://github.com/krouter-memory/KRouter; Pre-registered benchmark ledger in bench/memory_honesty/HELDOUT.md}
}
```
