# KRouter Memory

<!-- mcp-name: io.github.krouter-memory/krouter -->

<p>
  <img src="docs/img/logo.svg" alt="KRouter Memory logo" width="44" align="left" style="margin-right: 12px;" />
  <strong>Your coding agent's subconscious: mention something you settled before, and it comes to mind.</strong><br/>
  <sub>by 菲戈传输 · Local-first, plain-Markdown memory &amp; MCP server (<code>krouter-memory</code>)</sub>
</p>

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25678474.svg)](https://doi.org/10.5281/zenodo.25678474) [![KRouter Memory MCP server](https://glama.ai/mcp/servers/krouter-memory/KRouter/badges/score.svg)](https://glama.ai/mcp/servers/krouter-memory/KRouter) · [Technical Report (`v3.4.1`)](docs/TECHNICAL-REPORT.md) · [中文](README.zh.md)

Local-first, plain-Markdown persistent memory and MCP server for **Claude Code, Codex, Cursor, Claude Desktop, and any MCP app**. Every answer cites its source Markdown page; when your vault has nothing, it refuses instead of guessing.

- **Zero LLM tokens at write time:** Stores turns as plain Markdown + SQLite FTS5 + vault link graph (`0` ingestion LLM tokens — BEAM-1M's 36.8M tokens ingest locally in `205.5 s`, vs `99M` retain tokens for LLM-extracting baselines on 100 questions).
- **100% offline storage & 3 clean engine tiers:** Works immediately with no API key and no server; every memory is plain Markdown you can edit in Obsidian or version with Git. **(1) Zero-setup lexical FTS5** (`74.5%`, `26.1%` wrong on `heldout3`) → **(2) 100% offline `KRouter-Gate-2B`** (`google/gemma-4-E2B-it` + `92 MB` Apache-2.0 LoRA GGUF, still `0` API keys: **`95.5%`**, **`1.75%` wrong**, ZH refusal **`40/40` / `0.0%` wrong**, **`+18.0 pp`** over un-finetuned base, Set 73 — 5/5 bars passed) → **(3) Optional cloud Decision Gate** (`+ GEMINI_API_KEY`, `$0.10/1M` input: **`99.0%`**, **`1.7%` wrong**, Set 66).
- **Deterministic `supersedes` lifecycle:** When you change a decision, KRouter retires the old page in frontmatter/Git so outdated rules never compete with current ones.
- **Pre-registered & independently reproduced:** 75 pre-registered benchmark sets (`HELDOUT.md`), reproduced across Windows and macOS by 4 independent evaluators, with one-command local verification (`python3 bench/reproduce.py`).

> **You:** Going to move the clippings originals into the archive folder this afternoon.
>
> **Agent:** That note says not to move the Clippings originals (from your "User preferences" page under 02 Methods/Agent), so I'd hold off. If you meant a copy, tell me and we can sort out a safe way.
>
> **You:** The coffee machine on our floor is broken again.
>
> **Agent:** Sorry to hear that. I can help you draft a quick message to facilities if you'd like.

You mentioned it in passing; KRouter recognised a settled rule and handed the agent that page. The second remark touches nothing in memory, so nothing was injected. (Real replies, Claude Sonnet 5.5, 2026-11-10; [full receipt](docs/README-FULL.md#krouter).)

![KRouter v3.4.1 demo — write & supersede, cite & refuse, plain Markdown](docs/img/demo.gif)

## Quick start (pick your path)

- **No terminal (Claude Desktop):** Download and double-click [`KRouter.mcpb`](https://github.com/krouter-memory/KRouter/releases/latest/download/KRouter.mcpb).
- **Let your coding agent install it (Claude Code / Codex / Cursor):** Paste into your agent:
  `Install KRouter from https://github.com/krouter-memory/KRouter using its release installer, then run krouter doctor.`
- **Try in 3 seconds (nothing installed, no API key):**
  ```bash
  uvx --from git+https://github.com/krouter-memory/KRouter krouter demo
  ```
- **One-line terminal install (macOS / Linux):**
  ```bash
  curl -fsSL https://github.com/krouter-memory/KRouter/releases/latest/download/bootstrap.sh -o /tmp/krouter-install.sh && sh /tmp/krouter-install.sh
  ~/.dsh-krouter/current/scripts/krouter doctor
  ~/.dsh-krouter/current/scripts/krouter search "what did we decide about X?"
  ```

It connects the AI apps it finds, never overwrites existing files, and `uninstall.sh` never touches your vault. Windows, Claude Code plugin, `--minimal`, and every file touched: [`docs/INSTALL.md`](docs/INSTALL.md).

**Recommended offline upgrade — 100% offline `KRouter-Gate-2B` (`0` API keys, matches cloud wrong-citation rate):**
Zero-setup offline mode uses lexical FTS5 only (`74.5%` / `26.1%` wrong on `heldout3`; `8/24` Top-5 on `bench/paraphrase_probe`). Add local semantic recall (`krouter semantic setup`) and **`KRouter-Gate-2B`** — our `92 MB` Apache-2.0 LoRA GGUF fine-tuned from `google/gemma-4-E2B-it` on `35,118` zero-leakage listwise/binary examples (WiSE-FT scale `0.65`, loopback-only `llama-server`). On `heldout3` (Set 73, 200 zh/en rules, Apple M2 GPU, `0` API keys), `KRouter-Gate-2B` reaches **`95.5%` (`191/200`, `+18.0 pp` vs un-finetuned `gemma-4-E2B-it` `155/200 = 77.5%`)**, **`1.75%` wrong citations (`2` errors vs `44` for base, matching cloud `gemini-decision-2` `1.7%`)**, **`40/40 (100%)` Chinese refusal with `0.0%` Chinese wrong citations**, **`39/40` English refusal**, `0` stale, and **`23/24` (`0` wrong)** on zero-overlap oral paraphrases — passing **5/5** pre-registered bars (`446 ms` p50). *(CPU-only machines without a GGUF server can still use the legacy `543 MB` int8 ONNX gate `krouter gate fetch`: `90.5%` / `8.26%` wrong, Set 72.)*

```bash
~/.dsh-krouter/current/scripts/krouter semantic setup
~/.dsh-krouter/current/scripts/krouter gate fetch-2b
~/.dsh-krouter/current/scripts/krouter gate serve-2b --base /path/to/gemma-4-E2B-it-Q4_K_M.gguf
export KROUTER_GATE_2B_URL=http://127.0.0.1:18080
```

**Optional cloud upgrade — sub-second Decision Gate (`0` output tokens, `$0.10 / 1M` input):**
If you also want sub-second per-message hook gating (`0.37 s` median), 45%–65% lower reader token usage, and consistent Chinese/English refusal across weaker host models, add a [Google AI Studio key](https://aistudio.google.com/api-keys) to `~/.dsh-krouter-keys.env`:

```bash
(umask 077 && touch ~/.dsh-krouter-keys.env) && chmod 600 ~/.dsh-krouter-keys.env && printf 'GEMINI_API_KEY=YOUR_KEY\n' >> ~/.dsh-krouter-keys.env
```

Lookups then run one sub-second `gemini-decision-2` pass (`0.45–0.55 s`) over up to `K = 10` date-stamped candidates (set `KROUTER_HOOK_DECISION=1` for the per-message hook). Without a key, offline, or on API error, KRouter falls back silently to local mode (`KROUTER_DECISION_GATE=0` disables it anytime).

## v3.6 benchmarks (pre-registered)

Every run below was registered before execution in [`HELDOUT.md`](bench/memory_honesty/HELDOUT.md) (**3 clean engine tiers reported separately: zero-setup lexical, 100%-offline `KRouter-Gate-2B`, and optional cloud Decision Gate** — host-model end-to-end `host_judge:` Set 55, legacy CPU ONNX Set 72, confidence intervals, and full negative/boundary results live in [`docs/NUMBERS.md`](docs/NUMBERS.md) and [`docs/TECHNICAL-REPORT.md`](docs/TECHNICAL-REPORT.md)).

| Benchmark / Capability | Pure local offline (zero LLM, zero key) | Optional cloud Decision Gate (`+ GEMINI_API_KEY`, `$0.10/1M`) |
|---|---|---|
| **Write-time LLM cost** ([sets 59, 69–70](bench/memory_honesty/HELDOUT.md)) | **`0` tokens** (BEAM-1M ~36.8M tok in `205.5 s`, avg `5.9 s`/1M chat; BEAM-100K `11.3 s`; HaluMem-Medium `19.2 s`) vs Hindsight `99M` retain tokens on Set 59 alone | **`0` tokens** (Decision Gate runs only at read time) |
| **Honest refusal (`heldout3`, 200 zh/en rules, strict Top-1)** ([sets 66, 73, 75](bench/memory_honesty/HELDOUT.md)) | **Tier 1 · Zero-setup lexical:** `102/120` right, `47/80` refused, `26.1%` wrong (`74.5%` total; ZH `13/40` / `34.5%`) · **Tier 2 · Offline `KRouter-Gate-2B` (`google/gemma-4-E2B-it` + `92 MB` LoRA `scale=0.65`, 0 keys, Set 73 — 5/5 bars PASS):** **`112/120`** right, **`79/80 (98.75%)`** refused (**ZH `40/40 = 100%` / `0.0%` wrong**, **EN `39/40` / `3.51%` wrong**), **`1.75%`** wrong (`2` errors), `0` stale, **`95.5%` (`191/200`, `+18.0 pp` vs un-finetuned base `77.5%` / `44` errors)** (`446 ms` M2 GPU; `dev3 98.0%`, `blind60 100.0%`, `paraphrase 23/24`) · **Baselines:** `BM25` `58.3%`, `bm25-floor` `21.2%` (`67/120`), **`basic-memory 1.1.0`** `75.0%` default / `67.5%` semantic (`0/80` refused, Set 75) | **Tier 3 · Cloud Decision Gate (Set 66):** **`119/120 (99.2%)`** right, **`79/80 (98.8%)`** refused, **`1.7%`** wrong (**EN `100/100` / `0.0%`**, **ZH `98/100` / `3.3%`**) |
| **Fresh real-traffic blind evaluation (Layer 4, 60 queries)** ([set 74](bench/memory_honesty/HELDOUT.md), non-Set-67 sample, X/Y/Z shuffled blind judge) | **100% offline `KRouter + KRouter-Gate-2B`:** mean **`1.45 / 2.00`** (**`36/60` direct `2`** = 2× raw BM25; NL `1.64`, keyword `1.39`) vs raw BM25 **`1.15`** (**`+0.30`**, 95% CI **`[+0.033, +0.550]`**, W/L/T `26/14/20`) and superseded-filtered BM25 **`1.18`** (`+0.27`, CI `[0.000, +0.533]`) | Prior Set 67 (before keyword-query prompt routing): `1.60` vs superseded-filtered BM25 `1.65` (tie, CI `[−0.27, +0.17]`) |
| **Offline paraphrase probe** ([`bench/paraphrase_probe`](bench/paraphrase_probe/run.py), 24 keyword-avoiding zh/en/cross-lingual Q, 0 API keys) | **Lexical (`0` setup):** Top-5 `8/24` (`1/4` stale > live) · **+ Local semantic:** Top-5 **`22/24`** (`0/4` stale > live) · **+ `KRouter-Gate-2B`:** **`23/24`** (**`0` wrong**) | Candidates feed directly into Decision Gate (`python3 bench/reproduce.py --semantic --gate-2b`) |
| **LongMemEval S (500 Q)** ([sets 57, 59, 66, 68](bench/memory_honesty/HELDOUT.md)) | Pure retrieval (Set 57 A, local semantic + rerank): **`218/235`** vs BM25 `202/235` (`+16`) · **Head-to-head Set 59** (same reader & blind Sonnet 5.5 judge): **`89/100`** vs Hindsight `90/100` (CI `[−7, +5]`) at `0` vs `99M` write tokens | Decision Gate + single-question API (`deepseek-flash` judge): **`455/500 (91.0%)`** (`deepseek-flash`, reader input **`−65%`** to `5,412/q`; Set 59 `89/100` vs Hindsight `89/100`) · **`463/500 (92.6%)`** (`gemini-3.8-flash`, Set 59 **`90/100`**)** |
| **LoCoMo (1,986 Q)** ([sets 61, 66](bench/memory_honesty/HELDOUT.md)) | Offline lexical anchor retrieval + `deepseek-flash` reader: **`1,484/1,986 (74.7%)`** | Decision Gate + `deepseek-flash`: **`1,619/1,986 (81.5%)`** (Cat 1 multi-hop `38.7% → 51.8%`, reader input **`−45%`**) |
| **Zero-tuning external suites: BEAM-100K/1M & HaluMem-Medium** ([sets 69–70](bench/memory_honesty/HELDOUT.md)) | `0` write tokens across 400 Q BEAM-100K, 700 Q BEAM-1M (100% held-out), and 3,467 Q HaluMem-Medium; MemoryBench adapter PR [`supermemoryai/memorybench#128`](https://github.com/supermemoryai/memorybench/pull/128) CI green | **BEAM-100K:** **`72.30%`** full / **`72.35%`** held-out (`abstention 100%`) · **BEAM-1M:** **`62.41%`** (`abstention 96.4%`, `flash`/`flash`) · **HaluMem-Medium:** **`71.91%`** Correct (`Memory Boundary 95.65%`, `Memory Conflict 75.42%` C / `3.90%` H)* |
| **Per-message subconscious hook (`set45held`, 120 msgs)** ([sets 58, 64](bench/memory_honesty/HELDOUT.md)) | Lexical hook alone: `8/48` mentions (with local reranker: `16/48`). Full chain with host `standing_index` vs Hindsight (Set 58): identical accuracy (`47–48/48`, `24/24`, `0` stale) at **¼ prompt tokens** (`3,265–4,445` vs `13,611–14,511`) & `13–14/48` quiet touches vs `48/48` | `KROUTER_HOOK_DECISION=1` (`--embed`): **`42/48`** mentions, **`22/24`** changed rules, **`0` wrong**, `+0` quiet noise at **`0.37 s`** median |

*\*BEAM-100K/1M and HaluMem-Medium QA runs use Gemini readers + `flash` judge (separate protocol from upstream `gpt-4o` tables). **Cross-project LongMemEval totals (e.g. Mem0 / Hindsight blog numbers) use different readers and judges and are not directly comparable; only Set 59's same-reader/same-judge 100-question head-to-head (`89–90/100` vs Hindsight `89–90/100`) is a direct comparison.*

**Independently reproduced across Windows & macOS (4 evaluators, exact match):**
- **macOS Apple Silicon, v3.4.0 (`050aec3`, [#139](https://github.com/krouter-memory/KRouter/issues/139)):** `@chenT-ops` matched `heldout3` local + live `gemini-decision-2` (**`198/200 = 99.0%`** strict Top-1), LoCoMo 1,986 Set 61 retrieval (`1,208 → 1,277/1,540`), and LongMemEval S 235 Set 57 A retrieval (`218/235` vs BM25 `202/235`).
- **Windows 10/11, v3.3.0 (`0bf7570`, [#125](https://github.com/krouter-memory/KRouter/issues/125)):** `@RN0817`, `@BiaoBB`, and `@lunbinzhang1-lab` matched all local baselines; `@lunbinzhang1-lab` also matched all 200 live `gemini-decision-2` calls (`117/120`, `78/80`, `2.5%`).

**Scope & evaluation transparency:** KRouter is built for local fact recall, rule supersession, and honest refusal in personal coding agents — not managed cloud SaaS, multi-modal extraction, or global long-document summarization. All 75 pre-registered sets — including negative/tie results (Set 67 pre-keyword-routing tie vs BM25; Set 72 legacy ONNX `3/5` bars and pure-LoRA OOD overfitting; Set 74's `7/16` false refusals on broad real keyword queries), weak categories (`event_ordering`, `Generalization`), and hardware latency timings — are published openly in [`docs/NUMBERS.md`](docs/NUMBERS.md) and [`docs/TECHNICAL-REPORT.md`](docs/TECHNICAL-REPORT.md).

## How it works

KRouter separates **zero-LLM local storage/indexing** from **fast read-time judgment**:

- **Zero-LLM write path:** Every turn is captured locally as plain Markdown (`0` LLM tokens) and indexed with SQLite FTS5 + your vault's own link graph (`supersedes`, wikilinks, shared sessions, co-citations). Optional nightly distillation runs only after explicit consent and creates reviewable, `git revert`-able `provisional` pages.
- **Three-tier read path:** Zero-setup lexical lookup runs in `83–126 ms` warm median (up to 10k pages). Add local semantic + **`KRouter-Gate-2B`** (`krouter gate fetch-2b`, loopback `llama-server`) to judge Top-5 active candidates locally in ~`446 ms` with `0` API keys and cloud-grade `1.75%` wrong citations (or legacy `543 MB` CPU ONNX `krouter gate fetch` at `415 ms`). With optional `GEMINI_API_KEY`, Decision Gate resolves up to `K = 10` candidates in `0.37–0.55 s` before the host sees them.
- **Superseded rules stay out of force:** Changing a decision marks the older page `superseded` in frontmatter/Git instead of letting old and new rules compete.
- **Full transparency & separated reference KB:** Open your memory in [Obsidian](https://obsidian.md) or any editor; `krouter view` and `krouter why "<question>"` explain every lookup. Reference folders declared in `krouter-kb.txt` (including imported PDF/Word/HTML) stay isolated under `knowledge_base:`.

## Works with

| App | How it connects |
|---|---|
| **Claude Code** | Plugin (per-message & session hooks) + MCP |
| **Codex** | MCP + per-message & session hooks |
| **Cursor** | Rule, skill, MCP & session hooks |
| **Claude Desktop** | Double-click [`KRouter.mcpb`](https://github.com/krouter-memory/KRouter/releases/latest/download/KRouter.mcpb) |
| **Any local MCP client** | Official MCP Registry `io.github.krouter-memory/krouter` (VS Code, Copilot CLI, Gemini CLI, Zed, Kiro, Cline CLI, DeepSeek Harness, Hermes, OpenClaw) |

```json
{ "mcpServers": { "krouter": { "command": "python3",
    "args": ["/Users/you/.agents/skills/krouter/scripts/mcp_server.py"] } } }
```

*Advanced & extensions:* Python (`pip install krouter-memory`), JS/TS SDK & 7 agent frameworks ([`docs/FRAMEWORKS.md`](docs/FRAMEWORKS.md)) · Self-hosted team sync preview ([`docs/TEAM.md`](docs/TEAM.md), Experimental).

## Privacy, stability & zero lock-in

- **Zero bytes leave your machine by default:** Out-of-the-box offline mode makes zero external network calls. Enabling the optional Decision Gate sends only the redacted question and up to 10 non-secret candidates (`secret: true` pages are never sent; disable anytime with `KROUTER_DECISION_GATE=0`). Details: [`SECURITY.md`](SECURITY.md).
- **3.x stability contract & zero lock-in:** KRouter runs on the `v3.6.x` stabilization line with bi-weekly/on-demand patches, Linux/macOS/Windows CI, version pinning/rollback via `KROUTER_TAG`, and a 90-day handover policy ([`docs/STABILITY.md`](docs/STABILITY.md), [`MAINTAINERS.md`](MAINTAINERS.md)). Because every memory is plain Markdown in your own Git folder, you retain 100% of your data permanently with zero proprietary database lock-in.

## When to choose KRouter

| If you want… | Recommended fit |
|---|---|
| Human-readable, Git-versioned Markdown (Obsidian) memory with `0` write-time LLM tokens, source citations, deterministic `supersedes`, and honest refusal across Claude Code / Codex / Cursor / MCP | **KRouter** (100% offline zero-key, or + optional `$0.10/1M` Decision Gate) |
| Managed cloud SaaS with enterprise SLAs, multi-modal extraction, or a dedicated Neo4j / Postgres / Qdrant cluster | **Mem0**, **Hindsight**, **MemOS**, or **Supermemory** |
| SQLite-only automatic session observer without Markdown files, backed by a large community | **claude-mem** (mature community & zero-config session observer; check its latest `v17+` release for current capabilities — our older 2026-10-14 `v13.39` snapshot in `docs/NUMBERS.md` is kept strictly as historical archive) |

Full 10-project sourced comparison (historical 2026-11-11 snapshots for external projects): [`docs/COMPARE.md`](docs/COMPARE.md) · [`docs/COMPARE-ALL.md`](docs/COMPARE-ALL.md) · [`docs/FOR-AGENTS.md`](docs/FOR-AGENTS.md).

## Reproduce in one command

Re-runs all offline `heldout3` baselines (`bm25`, `bm25-floor`, `krouter`), status sync checks, and core tests in an isolated temp directory (~1–6 s, no API key; add `--semantic` for the offline paraphrase probe, `--live-decision`, or `--markdown` for [#139](https://github.com/krouter-memory/KRouter/issues/139)):

```bash
python3 bench/reproduce.py
python3 bench/reproduce.py --semantic   # compare lexical vs 100% offline local embeddings on paraphrases
```

## More

[`docs/TECHNICAL-REPORT.md`](docs/TECHNICAL-REPORT.md) · [`llms.txt`](llms.txt) · [`docs/FOR-AGENTS.md`](docs/FOR-AGENTS.md) · [`docs/NUMBERS.md`](docs/NUMBERS.md) · [`docs/STATUS.md`](docs/STATUS.md) · [`docs/STABILITY.md`](docs/STABILITY.md) · [`MAINTAINERS.md`](MAINTAINERS.md) · [`ROADMAP.md`](ROADMAP.md) · [`CONTRIBUTING.md`](CONTRIBUTING.md) · [`docs/VERIFY.md`](docs/VERIFY.md) · [`docs/DETAILS.md`](docs/DETAILS.md) · [`docs/INSTALL.md`](docs/INSTALL.md) · [`CHANGELOG.md`](CHANGELOG.md) · [`SECURITY.md`](SECURITY.md) · [Glama MCP](https://glama.ai/mcp/servers/krouter-memory/KRouter) · [中文](README.zh.md) · MIT
