# KRouter

<!-- mcp-name: io.github.398894496-arch/krouter -->

[![KRouter MCP server](https://glama.ai/mcp/servers/398894496-arch/KRouter/badges/score.svg)](https://glama.ai/mcp/servers/398894496-arch/KRouter) · [Technical Report (`v3.4.1`)](docs/TECHNICAL-REPORT.md) · [中文](README.zh.md)
[![Indexed on TensorBlock MCP Index](https://mcp-index.tensorblock.co/v1/servers/github-398894496-arch-krouter-788c46a6/badge.svg)](https://www.tensorblock.co/mcp/servers/github-398894496-arch-krouter-788c46a6)


**Your coding agent's subconscious: mention something you settled before, and it comes to mind.**

Local, plain-Markdown memory for Claude Code, Codex, Cursor, Claude Desktop and any MCP app. Every answer names its
source Markdown page; when the memory has nothing, it says so. **Zero LLM tokens at write time**, no server required,
works 100% offline out of the box — and adding an optional Google AI Studio key unlocks the sub-second **v3.4 Decision
Gate** (`0` output tokens, `$0.10 / 1M` input).

> **You:** Going to move the clippings originals into the archive folder this afternoon.
>
> **Agent:** That note says not to move the Clippings originals (from your "User preferences" page under 02 Methods/Agent), so I'd hold off. If you meant a copy, tell me and we can sort out a safe way.
>
> **You:** The coffee machine on our floor is broken again.
>
> **Agent:** Sorry to hear that. I can help you draft a quick message to facilities if you'd like.

You mentioned it in passing; KRouter recognised a settled rule and handed the agent that page. The second remark
touches nothing in memory, so nothing was injected. (Real replies, Claude Sonnet 5.5, 2026-11-10;
[full receipt](docs/README-FULL.md#krouter).)

![KRouter v3.4.1 demo — write & supersede, cite & refuse, plain Markdown](docs/img/demo.gif)

## Quick start (pick your path)

- **No terminal (Claude Desktop):** Download and double-click [`KRouter.mcpb`](https://github.com/398894496-arch/KRouter/releases/latest/download/KRouter.mcpb).
- **Let your coding agent install it (Claude Code / Codex / Cursor):** Paste into your agent:
  `Install KRouter from https://github.com/398894496-arch/KRouter using its release installer, then run krouter doctor.`
- **Try in 3 seconds (nothing installed, no API key):**
  ```bash
  uvx --from git+https://github.com/398894496-arch/KRouter krouter demo
  ```
- **One-line terminal install (macOS / Linux):**
  ```bash
  curl -fsSL https://github.com/398894496-arch/KRouter/releases/latest/download/bootstrap.sh -o /tmp/krouter-install.sh && sh /tmp/krouter-install.sh
  ~/.dsh-krouter/current/scripts/krouter doctor
  ~/.dsh-krouter/current/scripts/krouter search "what did we decide about X?"
  ```

It connects the AI apps it finds, never overwrites existing files, and `uninstall.sh` never touches your vault.
Windows, Claude Code plugin, `--minimal`, and every file touched: [`docs/INSTALL.md`](docs/INSTALL.md).

**Strongly recommended (v3.4): enable Decision Gate (`$0.10 / 1M` input, `0` output tokens).**
Add a [Google AI Studio key](https://aistudio.google.com/api-keys) to `~/.dsh-krouter-keys.env`:

```bash
install -m 600 /dev/null ~/.dsh-krouter-keys.env && printf 'GEMINI_API_KEY=YOUR_KEY\n' >> ~/.dsh-krouter-keys.env
```

Lookups then run one sub-second `gemini-decision-2` pass (`0.45–0.55 s`, `0` output tokens) over up to `K = 10`
direct + graph-linked candidates with dates while skipping the local CPU reranker. Set `KROUTER_HOOK_DECISION=1` for
the same `0.37 s` median gate in the per-message hook. Without a key, offline, or on API error, KRouter falls back
silently to local mode (`KROUTER_DECISION_GATE=0` disables it anytime). Optional 100% offline semantic recall (~600 MB,
sha256-verified): `python3 ~/.agents/skills/krouter/scripts/semantic.py setup /path/to/your/vault`.

## v3.4 benchmarks (pre-registered)

Every run below was registered before execution in [`HELDOUT.md`](bench/memory_honesty/HELDOUT.md) (one run each).
Set 66 iterated on Set 65 diagnostics on the same LongMemEval/LoCoMo splits; fresh zero-tuning external suites
(BEAM-100K/1M, HaluMem-Medium) are tracked in Sets 69–70. Full tables and confidence intervals:
[`docs/NUMBERS.md`](docs/NUMBERS.md).

| Benchmark / Capability | v3.4 with Decision Gate (`$0.10/1M`) | Offline (zero key) / Reference |
|---|---|---|
| **Write-time LLM cost** ([sets 59, 69–70](bench/memory_honesty/HELDOUT.md)) | **`0` tokens** (BEAM-1M ~36.8M tok in `205.5 s`, avg `5.9 s`/1M chat; BEAM-100K `11.3 s`; HaluMem-Medium `19.2 s`) | **`0` tokens** offline · vs Hindsight `99 M` retain tokens on Set 59 alone |
| **LongMemEval S (500 Q)** ([sets 66, 68](bench/memory_honesty/HELDOUT.md)) | Single-question API (`deepseek-flash` judge): **`455/500 (91.0%)`** (`deepseek-flash`, reader input **`−65%`** to `5,412` tok/q; Set 59 `89/100` vs Hindsight `89/100` same judge) · **`463/500 (92.6%)`** (`gemini-3.8-flash`, Set 59 **`90/100`** vs Hindsight `89/100`) *(frozen-page batched ceiling control: `Gemini 4 Neon` `467/500 = 93.4%`, not for cross-framework comparison)* | Offline v3.0 Set 59 (Sonnet 5.5 blind judge): `89/100` vs Hindsight `90/100` (CI `[−7, +5]`; `88` vs `89` under `deepseek-flash` judge) · Offline retrieval (set 57 A): `218/235` vs BM25 `202/235` (`+16`) |
| **LoCoMo (1,986 Q)** ([sets 66, 68](bench/memory_honesty/HELDOUT.md)) | **`1,619/1,986 (81.5%)`** (`deepseek-flash`, Cat 1 multi-hop `38.7% → 51.8%`, reader input **`−45%`**) *(frozen-page batched ceiling control: `Gemini 4 Neon` `1,697/1,986 = 85.4%`, Cat 5 `97.3%`)* | Offline v3.2 lexical anchor (`deepseek-flash`): `1,484/1,986 (74.7%)` |
| **Honest refusal (`heldout3`, 200 zh/en rules, strict Top-1)** ([set 66](bench/memory_honesty/HELDOUT.md)) | **`119/120 (99.2%)`** right, **`79/80 (98.8%)`** refused, **`1.7%`** wrong — **EN `100/100` (`0.0%` wrong), ZH `98/100` (`39/40` refused, wrong `34.5% → 3.3%`)** | Offline lexical gate: `102/120` right, `47/80` refused, `26.1%` wrong (vs BM25 `58.3%`, claude-mem `64%`, basic-memory `78%`; host-decided offline v2.3: `117/120`, `80/80`, `0%` wrong) |
| **BEAM-100K (400 Q) & BEAM-1M (700 Q, 100% held-out, zero-tuning)** ([set 70](bench/memory_honesty/HELDOUT.md)) | **BEAM-100K:** **`72.30%`** full / **`72.35%`** held-out (`abstention` **`100%`**, `Gemini 4 Neon`/`flash`) · **BEAM-1M:** **`62.41%`** (`abstention` **`96.4%`**, `preference` `80.5%`, `contradiction` `73.9%`; lightweight `flash`/`flash`; weak on `event_ordering` `27–33%`, `summarization` `48–49%`; not equal-reader vs `gpt-4o` tables) | `0` write tokens (BEAM-100K `11.3 s` ingest / `6.5 s` retrieval; BEAM-1M ~36.8M tok `205.5 s` / `20.4 s`); `100K-01` `memorybench verify` + `audit` PASS |
| **HaluMem-Medium (20 users / 3,467 Q, zero-tuning)** ([set 69](bench/memory_honesty/HELDOUT.md)) | **`71.91%` Correct / `19.30%` Hallucination / `8.80%` Omission** — **`Memory Boundary` `95.65%`** (`93.7%` refused at gate w/ `0` reader tok), **`Memory Conflict` `75.42%` C / `3.90%` H** *(weak on `Generalization` `42.23%` C / `50.80%` H; `Gemini 4 Neon` / `flash`, not equal-reader vs `gpt-4o` table)* | `0` write tokens (`19.2 s` local FTS5 index, `51.2 s` causal retrieval) |
| **Per-message hook (`set45held`, 120 spoken msgs)** ([sets 58, 64](bench/memory_honesty/HELDOUT.md)) | `KROUTER_HOOK_DECISION=1` (`--embed`): **`42/48`** mentions, **`22/24`** changed rules, `0` wrong, `+0` quiet noise, median **`0.37 s`** | Full chain vs Hindsight (set 58): identical accuracy (`47–48/48`, `24/24`, `0` stale) at **¼ prompt tokens** (`3,265–4,445` vs `13,611–14,511`) & `13–14/48` quiet touches vs `48/48` |

**Independently reproduced across Windows & macOS (4 evaluators, exact match):**
- **macOS Apple Silicon, v3.4.0 (`050aec3`, [#139](https://github.com/398894496-arch/KRouter/issues/139)):** `@chenT-ops` matched `heldout3` local + live `gemini-decision-2` (**`198/200 = 99.0%`** strict Top-1), LoCoMo 1,986 Set 61 retrieval (`1,208 → 1,277/1,540`), and LongMemEval S 235 Set 57 A retrieval (`218/235` vs BM25 `202/235`).
- **Windows 10/11, v3.3.0 (`0bf7570`, [#125](https://github.com/398894496-arch/KRouter/issues/125)):** `@RN0817`, `@BiaoBB`, and `@lunbinzhang1-lab` matched all local baselines; `@lunbinzhang1-lab` also matched all 200 live `gemini-decision-2` calls (`117/120`, `78/80`, `2.5%`).
- **Open verification:** MemoryBench adapter PR [`supermemoryai/memorybench#128`](https://github.com/supermemoryai/memorybench/pull/128) is CI green. E2E LoCoMo/LongMemEval S and Linux reruns remain open in [#139](https://github.com/398894496-arch/KRouter/issues/139).

> **Negative & pending results (disclosed upfront):** (1) **Real-traffic blind test** (set 67, `n = 60` fresh queries): v3.4 Decision Gate (`1.60/2.00`) tied superseded-filtered BM25 (`1.65/2.00`, CI `[−0.27, +0.17]`, 4 keyword-string over-refusals); (2) offline without Decision Gate, LongMemEval answer accuracy at equal page count is level with BM25 (set 55); (3) **BEAM-100K**, **BEAM-1M** (700 Q, 100% held-out, `flash` reader), & **HaluMem-Medium** (3,467 Q) full-set QA used subscription Gemini readers + `flash` judge (not equal-reader vs upstream `gpt-4o` tables) and expose clear weaknesses in global synthesis (`Generalization` `42.2%`, `summarization` `47.8%–49.3%`, `temporal_reasoning` `45.4%` at 1M, `event_ordering` `27.0%–32.9%`); (4) `set45held` & `heldout3` questions were AI-authored, and Set 58/59 ran Hindsight with its default English embeddings on mixed zh/en vaults.

## How it works

KRouter separates **zero-LLM local storage/indexing** from **fast read-time decisioning**:

- **Zero-LLM write path:** Every turn is captured locally as plain Markdown (`0` LLM tokens) and indexed with SQLite FTS5 + your vault's own link graph (`supersedes`, wikilinks, shared sessions, co-citations). Optional nightly distillation runs only after explicit consent and creates reviewable, `git revert`-able `provisional` pages.
- **Fast read-time decisioning:** Lexical lookup runs in `83–126 ms` warm median (up to 10k pages). With `GEMINI_API_KEY`, v3.4 Decision Gate scores up to `K = 10` candidates in `0.37–0.55 s`; offline without a key, the receipt hands candidate passages to the host model (`host_judge:`) whenever the lexical gate is unsure, and returns strict `memory: none` when nothing matches.
- **Superseded rules stay out of force:** Changing a decision marks the older page `superseded` in frontmatter/git instead of letting old and new rules compete.
- **Full transparency & knowledge base:** Open your memory in [Obsidian](https://obsidian.md) or any editor; `krouter view` and `krouter why "<question>"` explain every lookup. Folders declared in `krouter-kb.txt` (plus PDF/Word/HTML via `krouter kb import`) stay separated under `knowledge_base:` as reference material.

## Works with

| App | How it connects |
|---|---|
| **Claude Code** | Plugin (per-message & session hooks) + MCP |
| **Codex** | MCP + per-message & session hooks |
| **Cursor** | Rule, skill, MCP & session hooks (no per-message context hook in Cursor API) |
| **Claude Desktop** | Double-click [`KRouter.mcpb`](https://github.com/398894496-arch/KRouter/releases/latest/download/KRouter.mcpb) |
| **DeepSeek Harness, Hermes, OpenClaw, VS Code, Copilot CLI, Gemini CLI, Kiro, Zed, Cline CLI** | Plugin, skill folder or MCP (configured by installer) |
| **Python / JS / LangGraph / LlamaIndex / 7 frameworks** | `pip install krouter-memory`, `sdk/js`, [`docs/FRAMEWORKS.md`](docs/FRAMEWORKS.md) |

Any local stdio MCP client (`io.github.398894496-arch/krouter` in the official MCP Registry):

```json
{ "mcpServers": { "krouter": { "command": "python3",
    "args": ["/Users/you/.agents/skills/krouter/scripts/mcp_server.py"] } } }
```

## Privacy & known limits

- **What leaves your machine:** Default offline mode sends **zero bytes** anywhere. With `GEMINI_API_KEY`, non-alias lookups send the redacted question and up to 10 non-secret candidates to `gemini-decision-2` (`secret: true` pages are never sent; `KROUTER_DECISION_GATE=0` turns it off). Details: [`SECURITY.md`](SECURITY.md).
- **Maintenance & stability:** Single maintainer; 3.x compatibility guarantees, bi-weekly v3.4.x patch cadence, version pinning/rollback (`KROUTER_TAG`), and 90-day bus-factor handover live in [`docs/STABILITY.md`](docs/STABILITY.md) and [`MAINTAINERS.md`](MAINTAINERS.md). The self-hosted team HTTP server ([`docs/TEAM.md`](docs/TEAM.md)) is **Experimental** (single-host tested only).
- **Offline CPU reranker caveat:** The optional offline local CPU reranker (disabled automatically when Decision Gate is on) is significantly slower on 8 GB laptops and can rank `DEAD_STATUS` pages first (`#139`, tracked in `#143`; full timings in [`docs/NUMBERS.md`](docs/NUMBERS.md)).

## When to choose KRouter

| If you want… | Recommended fit |
|---|---|
| Human-readable, Git-versioned Markdown (Obsidian) memory with `0` write-time LLM tokens, source citations, deterministic `supersedes`, and strict refusal across Claude Code / Codex / Cursor / MCP | **KRouter** (offline zero-key, or + `$0.10/1M` v3.4 Decision Gate) |
| Managed cloud SaaS with enterprise SLAs, multi-modal extraction, or a dedicated Neo4j / Postgres / Qdrant server | **Mem0**, **Hindsight**, **MemOS**, or **Supermemory** |
| SQLite-only automatic Claude Code session logging without Markdown files | **claude-mem** (no built-in refusal gate on `heldout3`: `64%` wrong vs KRouter `1.7%` / `26.1%`) |

Full 10-project sourced comparison: [`docs/COMPARE.md`](docs/COMPARE.md) · [`docs/COMPARE-ALL.md`](docs/COMPARE-ALL.md) · [`docs/FOR-AGENTS.md`](docs/FOR-AGENTS.md).

## Reproduce in one command

Re-runs all offline `heldout3` baselines, status sync checks, and core tests in an isolated temp directory (~1–6 s, no API key; add `--live-decision` or `--markdown` for [#139](https://github.com/398894496-arch/KRouter/issues/139)):

```bash
python3 bench/reproduce.py
```

## More

[`docs/TECHNICAL-REPORT.md`](docs/TECHNICAL-REPORT.md) · [`llms.txt`](llms.txt) · [`docs/FOR-AGENTS.md`](docs/FOR-AGENTS.md) · [`docs/NUMBERS.md`](docs/NUMBERS.md) · [`docs/STATUS.md`](docs/STATUS.md) · [`docs/STABILITY.md`](docs/STABILITY.md) · [`MAINTAINERS.md`](MAINTAINERS.md) · [`ROADMAP.md`](ROADMAP.md) · [`CONTRIBUTING.md`](CONTRIBUTING.md) · [`docs/VERIFY.md`](docs/VERIFY.md) · [`docs/DETAILS.md`](docs/DETAILS.md) · [`docs/INSTALL.md`](docs/INSTALL.md) · [`CHANGELOG.md`](CHANGELOG.md) · [`SECURITY.md`](SECURITY.md) · [Glama MCP](https://glama.ai/mcp/servers/398894496-arch/KRouter) · [中文](README.zh.md) · MIT
