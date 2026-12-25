# KRouter

<!-- mcp-name: io.github.398894496-arch/krouter -->

**Your coding agent's subconscious: mention something you settled before, and it comes to mind.**

Local, plain-Markdown memory for Claude Code, Codex, Cursor and any MCP app. Every answer names the page it came from;
when the memory has nothing, it says so. **Zero LLM tokens at write time**, no server required, works 100% offline out
of the box — and adding an optional Google AI Studio key unlocks the sub-second **v3.4 Decision Gate** (`0` output
tokens, `$0.10 / 1M` input).

> **You:** Going to move the clippings originals into the archive folder this afternoon.
>
> **Agent:** That note says not to move the Clippings originals (from your "User preferences" page under 02 Methods/Agent), so I'd hold off. If you meant a copy, tell me and we can sort out a safe way.
>
> **You:** The coffee machine on our floor is broken again.
>
> **Agent:** Sorry to hear that. I can help you draft a quick message to facilities if you'd like.

You mentioned it in passing; KRouter recognised a rule you had settled and handed the agent that page. The second
remark touches nothing in the memory, so nothing was added. (Real replies, Claude Sonnet 5.5, 2026-11-10;
[what the agent was handed](docs/README-FULL.md#krouter).)

## v3.4 benchmarks (pre-registered, held-out)

Every number below was registered before it was run, on questions never used to tune anything
([`HELDOUT.md`](bench/memory_honesty/HELDOUT.md)), one run each.

| Benchmark / Capability | KRouter v3.4 (with Decision Gate, `$0.10/1M`) | KRouter offline (zero key) / Reference |
|---|---|---|
| **Write-time / ingestion LLM tokens** ([sets 59, 69–70](bench/memory_honesty/HELDOUT.md)) | **`0` tokens** (BEAM-1M ~36.8 M tokens in `205.5 s`, avg **`5.9 s`** / 1M-token chat; BEAM-100K `11.3 s`; HaluMem-Medium 3.2 M tokens `19.2 s`) | **`0` tokens** offline · vs Hindsight ~16,500 tok/session (`99 M` tokens on Set 59 alone) |
| **LongMemEval S (500 questions)** ([sets 66, 68](bench/memory_honesty/HELDOUT.md)) | **`455/500 (91.0%)`** (`deepseek-flash`, held-out `209/235 = 88.9%`, reader input **`−65.0%`** to `5,412` tok/q; Set 59 `89/100` @ `5,714` tok/q) · flagship reader control on exact frozen Set 66 pages: **`Gemini 4 Neon` `467/500 (93.4%)`** (`100%` on `_abs` `30/30`, `knowledge-update` `78/78`, `single-session-assistant` `56/56`), **`gemini-3.8-flash` `463/500 (92.6%)`** (Set 59 **`90/100` @ `5,915` tok/q + `0` write tokens** vs Hindsight `90/100` @ `6,744` + `99 M` write tokens) | Offline v3.0 Set 59: `89/100` @ `15,716` tok/q (vs Hindsight `90/100` @ `6,744` tok/q + `99 M` retain tokens, CI `[−7, +5]`) · Offline retrieval (set 57 A): `218/235` vs BM25 `202/235` (`+16`, CI `[+6, +26]`) |
| **LoCoMo (1,986 held-out questions)** ([sets 66, 68](bench/memory_honesty/HELDOUT.md)) | **`1,619/1,986 (81.5%)`** (`deepseek-flash`, Cat 1 multi-hop `38.7% → 51.8%`, reader input **`−45.2%`**) · flagship reader control (`Gemini 4 Neon`): **`1,697/1,986 (85.4%)`** (Cat 1–4 `82.0%`, Cat 5 adversarial **`97.3%`**) | Offline v3.2 lexical anchor (`deepseek-flash`): `1,484/1,986 (74.7%)` (not compared head-to-head with Hindsight) |
| **Honest refusal (`heldout3`, 200 zh/en rules, strict Top-1)** ([set 66](bench/memory_honesty/HELDOUT.md)) | **`119/120 (99.2%)`** right, **`79/80 (98.8%)`** refused, **`1.7%`** wrong — **EN `100/100` (`0.0%` wrong), ZH `98/100` (`59/60` right, `39/40` refused, wrong `34.5% → 3.3%`)** | Offline zero-key lexical gate: `102/120` right, `47/80` refused, `26.1%` wrong (EN `13.0%` / `34/40` refused; ZH `34.5%` / `13/40` refused) · vs BM25 `58.3%`, claude-mem `64%`, basic-memory `78%` (host-decided offline v2.3: `117/120`, `80/80`, `0%` wrong, set 55) |
| **Subconscious per-message hook (`set45held`, 120 spoken messages)** ([sets 58, 64](bench/memory_honesty/HELDOUT.md)) | Opt-in `KROUTER_HOOK_DECISION=1` (`--embed`): hook alone **`42/48`** mentions (`36/48` lexical), **`22/24`** changed rules, **`0`** wrong, **`+0`** quiet noise, median **`0.37 s`** (skips local CPU reranker) | Offline v3.1 local CPU reranker: `16/48` at `4.6–5.4 s` · Full chain vs Hindsight (set 58): same accuracy (`47–48/48`, `24/24`, `0` stale) at **¼ prompt tokens** (`3,265–4,445` vs `13,611–14,511`) and `13–14/48` quiet touches vs `48/48` |

**Independently reproduced across Windows & macOS (4 evaluators covering all 3 benchmarks, exact match):**
- **macOS (Apple Silicon), v3.4.0 (`050aec3`):** `@chenT-ops` in [#139](https://github.com/398894496-arch/KRouter/issues/139) reproduced **Track A (`heldout3`)** local (`102/120`, `47/80`, `26.1%`, 75/75 tests) + live `gemini-decision-2` (**`198/200 = 99.0%`** strict Top-1), **Track B (LoCoMo 1,986, Set 61 retrieval)** (`1,208 → 1,277/1,540`, `+69`, `137` / `37/446` refused), and **Track C (LongMemEval S 235 held-out, Set 57 A retrieval)** (`218/235` vs BM25 `202/235`, `+16`).
- **Windows (10 & 11), v3.3.0 (`0bf7570`):** `@RN0817`, `@BiaoBB`, and `@lunbinzhang1-lab` in [#125](https://github.com/398894496-arch/KRouter/issues/125) reproduced all local baselines identically; `@lunbinzhang1-lab` also matched all 200 live `gemini-decision-2` calls (`117/120`, `78/80`, `2.5%`, `84,852/0` tokens).
- **Third-party harness & open verification:** MemoryBench adapter PR [`supermemoryai/memorybench#128`](https://github.com/supermemoryai/memorybench/pull/128) passes `verify` & `audit` with CI green. End-to-end (Decision Gate + reader/judge) runs on **LoCoMo** / **LongMemEval S** and **Linux** verification remain open in [#139](https://github.com/398894496-arch/KRouter/issues/139).

> **How to read these numbers (including negative & pending results):** Full methods, confidence intervals, and negative runs live in [`docs/NUMBERS.md`](docs/NUMBERS.md) and [`HELDOUT.md`](bench/memory_honesty/HELDOUT.md). Notably: (1) on our **real-traffic blind test** (set 67, `n = 60` fresh queries), v3.4 Decision Gate (`1.60/2.00`) and superseded-filtered BM25 (`1.65/2.00`) showed **no statistical difference** (CI `[−0.27, +0.17]`, diagnosing over-refusal on keyword-style queries); (2) without Decision Gate, v2.3/3.0 answer accuracy at the same page count is level with BM25 (set 55) — the offline lead is in graph-connected recall (`+16` on set 57 A) and host-side refusal; (3) full QA scores for BEAM-100K, BEAM-1M, and HaluMem-Medium are paused at clean checkpoints pending quota reset (only zero-LLM ingestion & retrieval timings are reported above); (4) `set45held` messages were written by Claude, and Set 58/59 ran Hindsight with its default English embeddings on mixed zh/en vaults.

## Install

```bash
curl -fsSL https://github.com/398894496-arch/KRouter/releases/latest/download/bootstrap.sh -o /tmp/krouter-install.sh && sh /tmp/krouter-install.sh
~/.dsh-krouter/current/scripts/krouter doctor                                  # OK, or what is missing and how to fix it
~/.dsh-krouter/current/scripts/krouter search "what did we decide about X?"    # your first question
```

It asks nothing and connects the AI apps it finds. An existing folder keeps every file, and uninstalling never touches
your memory. Windows, the Claude Code plugin, `--minimal`, every file it changes: [`docs/INSTALL.md`](docs/INSTALL.md).

**Strongly recommended (v3.4): Gemini Decision 2 refusal gate & page filter.** Add a Google AI Studio API key
([get one here](https://aistudio.google.com/api-keys)) to `~/.dsh-krouter-keys.env`:

```bash
install -m 600 /dev/null ~/.dsh-krouter-keys.env && printf 'GEMINI_API_KEY=YOUR_KEY\n' >> ~/.dsh-krouter-keys.env
```

Once present, lookups automatically run one `gemini-decision-2` pass (`0` output tokens, `$0.10 / 1M` input) over up to
`K = 10` merged direct + associative candidates with page dates while skipping the slow local CPU reranker (see the
[v3.4 table above](#v34-benchmarks-pre-registered-held-out)). Set `KROUTER_HOOK_DECISION=1` to enable the same
sub-second (`0.37 s`) gate in the per-message hook. Without a key, offline, or on any API error, KRouter falls back
silently to the local lexical gate (`KROUTER_DECISION_GATE=0` disables it anytime).

**Optional (100% offline semantic recall):** one command adds a local embedding model and reranker (~600 MB, fetched
from HuggingFace or ModelScope and verified by sha256; tested in CI on Linux, macOS and Windows):

```bash
python3 ~/.agents/skills/krouter/scripts/semantic.py setup /path/to/your/vault
```

**See it in a few seconds, nothing installed, no key:**

```bash
uvx --from git+https://github.com/398894496-arch/KRouter krouter demo      # or, in a clone: PYTHONPATH=sdk python3 -m krouter.cli demo
```

## How it works

KRouter separates **zero-LLM local storage/indexing** from **fast read-time decisioning**:

- **Each message (two modes):** the prompt hook looks the message up locally over SQLite FTS5 + the vault's own link
  graph. With `GEMINI_API_KEY` + `KROUTER_HOOK_DECISION=1` (v3.4), a single `0`-output-token Decision Gate pass decides
  in **`0.37 s`** median whether to attach a page while skipping local CPU reranking. Offline (no key), it hands the
  agent a page on direct/alias match (or via the optional local reranker), otherwise a few page names so the agent
  decides whether to look; for unrelated messages, nothing is injected — costing roughly a quarter of the prompt tokens
  of push-every-turn memory systems.
- **Each session**, a compact index of settled rules and experience cards goes in front of the agent.
- **Zero-LLM write path & reviewable distillation:** every turn is captured locally as plain Markdown when it ends with
  **`0` LLM tokens**. Nightly distillation runs with a model lane you approve once, with a source for every line,
  creating `provisional` pages you can review or `git revert`. The agent does not write unchecked guesses mid-chat.
- **A changed mind replaces the old answer** instead of competing with it; the superseded page stays in git/history,
  marked dead so current-rule queries do not serve stale rules.
- **You can see all of it**: the memory is a plain Markdown folder you open in [Obsidian](https://obsidian.md) or any
  editor; `krouter why` and `krouter view` show what it holds and why it answered.

## With what is connected to it

A lookup walks your vault's own graph — links, `supersedes` chains, shared sessions, rare terms, and co-citations —
with no model and no separate graph database to maintain. Offline (5 pages: 3 direct + up to 2 associated), on
LongMemEval's held-out half it delivers every answer session for **210 of 235 questions vs plain BM25's 198 (40 vs 31
on multi-session questions, [set 18](bench/memory_honesty/HELDOUT.md#set-18-does-following-the-vaults-own-connections-bring-the-whole-answer-registered-2026-11-10-before-the-associative-path-was-written-or-any-held-out-question-was-run))**.
In v3.4 with Decision Gate, up to `K = 10` merged direct + associative candidates are scored together and pruned down
to ~`1.8–2.0` pages per question, cutting reader input tokens by `45%–65%`.

## Works with

| App | How it connects |
|---|---|
| Claude Code | plugin (session hooks, the per-message layer included) and MCP |
| Codex | MCP and session hooks, the per-message layer included |
| Cursor | rule, skill, MCP and session hooks; no per-message layer (its hook cannot add context) |
| Claude Desktop | double-click [`KRouter.mcpb`](https://github.com/398894496-arch/KRouter/releases/latest/download/KRouter.mcpb) |
| DeepSeek Harness, Hermes, OpenClaw, VS Code, Copilot CLI, Gemini CLI, Kiro, Zed, Cline CLI | plugin, skill folder or MCP, written by the installer |
| LangGraph, LlamaIndex, LangChain and other frameworks; your own code | [`docs/FRAMEWORKS.md`](docs/FRAMEWORKS.md), a Python package and a JavaScript client |

Any other app that runs a local MCP server:

```json
{ "mcpServers": { "krouter": { "command": "python3",
    "args": ["/Users/you/.agents/skills/krouter/scripts/mcp_server.py"] } } }
```

In the official MCP Registry as `io.github.398894496-arch/krouter`. What each app was tested on:
[`docs/OVERVIEW.md`](docs/OVERVIEW.md#works-with-in-full).

## It is also your knowledge base

Folders you declare in `krouter-kb.txt` (and the clippings it recognises) are reference material: listed apart in the
answer and never counted as what you decided. `krouter kb import` brings in PDF, Word and HTML with tools already on
your machine. [Details](docs/DETAILS.md).

## For a team

An experimental self-hosted server holds several separate memories, each with its own token
([`docs/TEAM.md`](docs/TEAM.md)). Tested on one machine only.

## From your own code

`pip install krouter-memory` gives the `krouter` command and a Python package; a dependency-free JavaScript client is
in `sdk/js`. [`docs/FRAMEWORKS.md`](docs/FRAMEWORKS.md).

## See what it remembers

`krouter view` opens a local, read-only page of what the memory holds and how pages connect; `krouter why "<question>"`
explains one answer. [Details](docs/DETAILS.md#see-what-it-remembers-krouter-why-and-krouter-view).

## What leaves your machine

Out of the box (with no API key), lookups, hooks, semantic recall and the MCP server send nothing anywhere.
If you add `GEMINI_API_KEY` to `~/.dsh-krouter-keys.env`, lookups that do not match an exact alias send the redacted
question and up to 10 non-secret candidate pages to Google's `gemini-decision-2` endpoint (`KROUTER_DECISION_GATE=0`
turns it off; pages marked `secret: true` are never sent). The optional nightly distilling and the optional team server
talk to external services only after you turn them on. [`SECURITY.md`](SECURITY.md).

## What it does not do (known limits, by mode)

- **Maintenance & deployment scope:** Single maintainer (bus-factor mitigation, 90-day handover plan, and co-maintainer
  path: [`MAINTAINERS.md`](MAINTAINERS.md); 3.x compatibility contract & rollback runbook:
  [`docs/STABILITY.md`](docs/STABILITY.md)). The experimental team server, Kubernetes manifest, and systemd unit are
  checked by tests/single-host load runs only and are **not** recommended for multi-node production clusters yet.
- **Offline CPU reranker latency & stale-page ranking (offline mode only):** Turning on the optional local CPU semantic
  reranker *without* Decision Gate slows lookups to ~`3.8 s` in the resident MCP server (`0.2 s` lexical) and hooks to
  `4.6–5.4 s` on an 8 GB M2 (`KROUTER_HOOK_RERANKED=0` restores fast lexical speed; first CPU embedding of a large
  vault takes an hour or more). An independent macOS diagnostic in [#139](https://github.com/398894496-arch/KRouter/issues/139#issuecomment-7992952042)
  also showed the offline local reranker can promote superseded `DEAD_STATUS` pages to rank 1 (`50 → 42/60` on
  `heldout3` corrections). **With v3.4 Decision Gate enabled, the local CPU reranker is skipped automatically** (hook
  median `0.37 s`, lookup `0.45–0.55 s`, `heldout3` corrections `59/60`).
- **Offline-only retrieval vs BM25 (without Decision Gate):** On LongMemEval S without Decision Gate, answer accuracy
  at the same page count is level with BM25 (set 55); offline gains come from graph-connected recall (`218` vs `202/235`,
  set 57 A) and host-side refusal, and local semantic recall alone (`+6/235` over v2.3) missed its registered bar.
- **Real-traffic keyword queries (v3.4 open item):** In our blind test on 60 fresh real queries (set 67), Decision Gate
  (`1.60/2.00`) tied superseded-filtered BM25 (`1.65/2.00`), with 4 over-refusals on space-separated keyword strings
  rather than natural-language questions.
- **Platform & external verification gaps:** Cursor's hook API cannot inject per-message context (session index & MCP
  still work). While 4 independent evaluators across Windows and macOS have reproduced `heldout3` (including live
  v3.3.0 & v3.4.0 `gemini-decision-2`) plus local retrieval on LoCoMo 1,986 and LongMemEval S 235, **end-to-end
  LoCoMo / LongMemEval S** (Decision Gate + reader/judge) and **Linux** reruns remain open in
  [#139](https://github.com/398894496-arch/KRouter/issues/139).

## When to choose KRouter (vs Mem0, Hindsight, MemOS, claude-mem)

| If you want… | Recommended fit |
|---|---|
| Plain-Markdown, Git-versioned memory you can inspect/edit in Obsidian, with **`0` write-time LLM tokens**, explicit page citations, deterministic `supersedes` replacement, and strict refusal across Claude Code / Codex / Cursor / MCP | **KRouter** (offline zero-key, or + `$0.10/1M` v3.4 Decision Gate) |
| A managed cloud memory SaaS with enterprise SLAs, multi-modal image/video extraction, or a dedicated Neo4j / Postgres / Qdrant backend | **Mem0**, **Hindsight**, **MemOS**, or **Supermemory** |
| Zero-Markdown, SQLite-only automatic session observation inside Claude Code with no folder structure | **claude-mem** (note: no built-in refusal gate on `heldout3`: `64%` wrong citations vs KRouter's `1.7%` / `26.1%`) |

Full sourced comparisons (10 open-source memory systems): [`docs/COMPARE.md`](docs/COMPARE.md) · [`docs/COMPARE-ALL.md`](docs/COMPARE-ALL.md) · [`docs/FOR-AGENTS.md`](docs/FOR-AGENTS.md).

## FAQ

- **Does KRouter require an LLM API key or vector database?** No. KRouter runs 100% offline with Python standard library + SQLite FTS5 + your Markdown folder (`0` write-time LLM tokens). Local embeddings (`semantic.py setup`) and the v3.4 `gemini-decision-2` gate (`GEMINI_API_KEY`, `$0.10/1M` input, `0` output) are both optional.
- **How does KRouter handle changed decisions without stale rules leaking back?** Replaced rules are marked `superseded` with a `supersedes` link in frontmatter/git rather than competing in similarity search (`59/60` on `heldout3` changed decisions; `78/78` on LongMemEval `knowledge-update` with `Gemini 4 Neon`).
- **Why does KRouter spend `0` tokens at write time when other memory systems spend millions?** Every session turn is logged as local Markdown with no LLM extraction call (`BEAM-1M` ~36.8M tokens ingests in `205.5 s`, avg `5.9 s`/1M-token chat), and optional nightly distillation runs once on a schedule with reviewable `git revert` commits.
- **How fast is KRouter per message?** Lexical lookup is `83–126 ms` warm median up to 10,000 pages; v3.4 `KROUTER_HOOK_DECISION=1` runs in `0.37 s` median while skipping the slow (`4.6–5.4 s`) offline local CPU reranker.
- **Are the benchmark scores independently verified?** Yes: 4 independent evaluators across Windows (`#125`) and macOS (`#139`) have reproduced `heldout3` (local + live v3.3.0 & v3.4.0 `198/200` Decision Gate), LoCoMo 1,986 Set 61 retrieval (`1,208 → 1,277/1,540`), and LongMemEval S 235 Set 57 A retrieval (`218/235` vs BM25 `202/235`) to the exact question.

## Measured, not claimed

Every benchmark, its registration and its log: [`bench/memory_honesty/HELDOUT.md`](bench/memory_honesty/HELDOUT.md);
the numbers in one place: [`docs/NUMBERS.md`](docs/NUMBERS.md); what is and is not tested now:
[`docs/STATUS.md`](docs/STATUS.md).

## Check it yourself

Reproduce all published offline `heldout3` baselines, status checks, and core tests in one command (isolated temp state,
no API key, ~1–6 s; add `--live-decision` to include live `gemini-decision-2`, or `--markdown` to generate a report
for [#139](https://github.com/398894496-arch/KRouter/issues/139)):

```bash
python3 bench/reproduce.py
```

Each set's full script and command are in its registration; [`docs/VERIFY.md`](docs/VERIFY.md) walks through rerunning
LoCoMo and LongMemEval S, and [#139](https://github.com/398894496-arch/KRouter/issues/139) (continuing
[#125](https://github.com/398894496-arch/KRouter/issues/125)) collects outside results.

## More

[`llms.txt`](llms.txt) (machine-readable summary for AI agents & crawlers) ·
[`docs/FOR-AGENTS.md`](docs/FOR-AGENTS.md) (30-second evaluation card) ·
[`docs/STABILITY.md`](docs/STABILITY.md) (v3.4.x stability, 3.x compatibility & rollback) ·
[`MAINTAINERS.md`](MAINTAINERS.md) (governance & bus-factor plan) ·
[`ROADMAP.md`](ROADMAP.md) · [`CONTRIBUTING.md`](CONTRIBUTING.md) ·
[`docs/DETAILS.md`](docs/DETAILS.md) · [`docs/COMPARE-ALL.md`](docs/COMPARE-ALL.md) ·
[`docs/INSTALL.md`](docs/INSTALL.md) · [`CHANGELOG.md`](CHANGELOG.md) · [`SECURITY.md`](SECURITY.md) ·
[中文](README.zh.md) · MIT
