# KRouter

<!-- mcp-name: io.github.398894496-arch/krouter -->

**Your coding agent's subconscious: mention something you settled before, and it comes to mind.**

Local, plain-Markdown memory for Claude Code, Codex, Cursor and any MCP app. Every answer names the page it came from;
when the memory has nothing, it says so. No API key, no server, and it calls no model to write or to look things up.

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

## Measured against the field's leader

Every number below was registered before it was run, on questions never used to tune anything
([`HELDOUT.md`](bench/memory_honesty/HELDOUT.md)), one run each.

| | KRouter 3.0 | Hindsight (its defaults) |
|---|---|---|
| **The subconscious**: 120 spoken-style messages, 48 of them mention a settled rule ([set 57 B](bench/memory_honesty/HELDOUT.md#set-57-semantic-recall-and-passage-reranking-on-held-out-data--longmemevals-held-out-half-against-the-230-engine-and-bm25-at-the-same-page-count-and-set-45s-held-out-half-with-a-host-registered-2026-11-30-before-either-run), [58](bench/memory_honesty/HELDOUT.md#set-58-hindsight-against-krouter-on-the-same-messages-host-and-vaults--pull-the-hook-and-the-host-decide-against-push-memories-injected-with-every-message-registered-2026-11-30-before-any-message-was-sent-to-hindsight)) | right rule **47–48 of 48**; changed rules 24 / 24; a replaced rule stated as current **0** | the same: 48 / 48, 24 / 24, 0 |
| Prompt tokens a message, same host | **3,265 – 4,445** | 13,611 – 14,511 |
| Of 48 messages that have nothing to do with the memory, how many it touched | **13 – 14** | 48 |
| **LongMemEval** (Hindsight's own benchmark), 100 held-out questions, same reader, judged blind by Claude Sonnet 5.5 ([set 59](bench/memory_honesty/HELDOUT.md#set-59-longmemevals-held-out-half-answer-accuracy-krouter-against-hindsight-with-the-same-reader-and-judge-registered-2026-11-30-before-any-question-was-retained-retrieved-or-read-for-it)) | **89 / 100** | 90 / 100 — no difference shown, paired 95% CI [−7, +5] |
| Model tokens spent writing the memory | **0** | about 16,500 a session (99 million for set 59) |

Read with: the host for the first rows is `deepseek-flash`, and so is the model that judged their replies; set 59's
reader is `deepseek-flash`, and its answers were judged twice, by Sonnet and by `deepseek-flash`, which agree on 198
of 200 verdicts (88 vs 89 by the second judge); its accuracy is not comparable with any published chart; set 45's
messages were written by Claude, not by a person; Hindsight ran with its default English embedding model on messages half in
Chinese; on LongMemEval the reader read more tokens from KRouter's pages (15,716 a question) than from Hindsight's
memories (6,744). Retrieval on LongMemEval's held-out half, no model ([set 57 A](bench/memory_honesty/HELDOUT.md#set-57-semantic-recall-and-passage-reranking-on-held-out-data--longmemevals-held-out-half-against-the-230-engine-and-bm25-at-the-same-page-count-and-set-45s-held-out-half-with-a-host-registered-2026-11-30-before-either-run)): the default lookup hands over
every session the answer needs for 218 of 235 questions, plain BM25 given as many sessions 202 (+16, paired 95% CI
[+6, +26]); semantic recall's own gain over the 2.3 engine (212, +6 [−1, +13]) missed its registered line. Answer
accuracy at the same page count was level with BM25 ([set 55](bench/memory_honesty/HELDOUT.md#set-55-the-round-after-the-outside-review-on-the-defaults-that-would-ship-as-23-registered-2026-11-28-before-any-of-its-runs)); following the vault's connections is where KRouter brings more ([set 18](bench/memory_honesty/HELDOUT.md#set-18-does-following-the-vaults-own-connections-bring-the-whole-answer-registered-2026-11-10-before-the-associative-path-was-written-or-any-held-out-question-was-run), below). Help us check all of
this on your own machine: [issue #125](https://github.com/398894496-arch/KRouter/issues/125) (three independent Windows reproductions already match `heldout3` to the exact question, including live `gemini-decision-2`; see [`docs/NUMBERS.md`](docs/NUMBERS.md)).

## Install

```bash
curl -fsSL https://github.com/398894496-arch/KRouter/releases/latest/download/bootstrap.sh -o /tmp/krouter-install.sh && sh /tmp/krouter-install.sh
~/.dsh-krouter/current/scripts/krouter doctor                                  # OK, or what is missing and how to fix it
~/.dsh-krouter/current/scripts/krouter search "what did we decide about X?"    # your first question
```

It asks nothing and connects the AI apps it finds. An existing folder keeps every file, and uninstalling never touches
your memory. Windows, the Claude Code plugin, `--minimal`, every file it changes: [`docs/INSTALL.md`](docs/INSTALL.md).

**New in 3.0, optional: semantic recall.** One command adds a local embedding model and a reranker (about 600 MB),
fetched from whichever of HuggingFace and ModelScope is faster here and checked by sha256:

```bash
python3 ~/.agents/skills/krouter/scripts/semantic.py setup /path/to/your/vault
```

From then on the hooks, lookups and MCP server use them by themselves; a page asked about in other words is found.
`semantic.py setup` runs for real in CI on Linux, macOS and Windows: both models downloaded and checked, then a lookup with them.

**Strongly recommended (upgraded in 3.4): Gemini Decision 2 refusal gate & page filter.** Add a Google AI Studio API key
([get one here](https://aistudio.google.com/api-keys)) to `~/.dsh-krouter-keys.env`:

```bash
install -m 600 /dev/null ~/.dsh-krouter-keys.env && printf 'GEMINI_API_KEY=YOUR_KEY\n' >> ~/.dsh-krouter-keys.env
```

Once present in `~/.dsh-krouter-keys.env`, lookups automatically run a single `gemini-decision-2` pass (0 output tokens,
$0.10 / 1M input tokens) over up to `K = 10` merged direct + associative candidates with page dates while skipping the
slow local CPU reranker ([sets 65–66, 68](bench/memory_honesty/HELDOUT.md)):
- **`heldout3` (200 zh/en short rules, strict Top-1):** wrong citations **26.1% → 1.7%** (English **`0.0%`**, **`100/100`**), answerable hits **102 → 119/120 (99.2%)**, neighbour refusals **47 → 79/80 (98.8%)**.
- **LongMemEval S (500 questions):** with `deepseek-flash` reader & judge, **433 (86.6%) → 455/500 (91.0%)** (held-out **209/235 = 88.9%**, reader input **−65.0%** to `5,412` tok/q; Set 59 **89/100** @ `5,714` tok/q vs Hindsight's `6,744` + 99 M retain tokens). Strong-reader control on the exact frozen Set 66 pages (set 68): **`Gemini 4 Neon`** reaches **467/500 (93.4%)** (`100%` on `_abs` `30/30`, `knowledge-update` `78/78`, `single-session-assistant` `56/56`), **`gemini-3.8-flash`** reaches **463/500 (92.6%)** (Set 59 **90/100** @ `5,915` tok/q).
- **LoCoMo (1,986 held-out questions):** with `deepseek-flash`, **74.7% → 81.5%** (**1,619/1,986**, Cat 1 multi-hop **38.7% → 51.8%**, reader input **−45.2%**); strong-reader control (`Gemini 4 Neon`, set 68): **1,697/1,986 (85.4%)** (Cat 1–4 **82.0%**, Cat 5 adversarial **97.3%**).
- **Opt-in per-message hook (`KROUTER_HOOK_DECISION=1`, set 64):** on `set45held` (120 messages, hook alone), mentions jump **8 → 36/48** (lexical) or **42/48** (with `--embed`, vs 3.1 local reranker 16/48 at 4.6–5.4 s), changed rules **22/24**, **0** wrong, **+0** quiet-loud, median **0.37 s**.
- **Zero-LLM ingestion at 100K–1M scale (sets 69–70, [`supermemoryai/memorybench#128`](https://github.com/supermemoryai/memorybench/pull/128)):** **`0`** ingestion LLM tokens on BEAM-100K (`11.27 s` ingest / `6.5 s` retrieval), BEAM-1M (~36.8 M tokens: `205.45 s` ingest, avg **`5.9 s`** per 1M-token chat / `20.4 s` retrieval), and HaluMem-Medium (3.2 M tokens: `19.23 s` ingest / `51.19 s` causal retrieval).

Without a key, offline, or on any API error, KRouter falls back silently to the local lexical gate (`KROUTER_DECISION_GATE=0` disables it anytime).

**See it in a few seconds, nothing installed, no key:**

```bash
uvx --from git+https://github.com/398894496-arch/KRouter krouter demo      # or, in a clone: PYTHONPATH=sdk python3 -m krouter.cli demo
```

## How it works

- **Each message**, the prompt hook looks the message up on your machine. It hands the agent a page when the message
  names it or clearly matches it, or, with semantic recall installed, when the reranker is confident it is about that
  page even in other words (new in 3.1, [set 60](bench/memory_honesty/HELDOUT.md): twice as many spoken mentions
  brought by the hook itself on held-out messages, no wrong page); otherwise a few page names, and the agent decides whether to look; for an unrelated
  message, nothing. That is why it costs a quarter of the tokens of injecting memories into every message.
- **Each session**, an index of what has been settled goes in front of the agent.
- **Writing down** happens without you: every turn is recorded locally when it ends, with no model. Distilling those
  records into pages runs at night with a model you agree to once, with a source for every line, as `provisional`
  pages you can review and revert. The agent is not left to write into your memory mid-conversation, so a guess
  never becomes a rule.
- **A changed mind replaces the old answer** instead of competing with it; the replaced page stays, marked.
- **You can see all of it**: the memory is a folder of Markdown you open in [Obsidian](https://obsidian.md) or any
  editor; `krouter why` and `krouter view` show what it holds and why it answered.

## With what is connected to it

A lookup brings five pages: three that match, then up to two that your vault itself connects to them: a link, a
replacement, the same session, rare words they share, being cited together. It is a walk over the vault's own graph,
with no model and no graph database to keep. On LongMemEval's held-out half, five pages each, it brings every session
the answer needs for **210 of 235 questions; plain BM25 at the same five pages, 198; on questions that span several
sessions, 40 against 31** ([set 18](bench/memory_honesty/HELDOUT.md#set-18-does-following-the-vaults-own-connections-bring-the-whole-answer-registered-2026-11-10-before-the-associative-path-was-written-or-any-held-out-question-was-run)).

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

## What it does not do

- One maintainer, about 80 stars, three months old: the main risk in adopting it. The team server and the Kubernetes
  and systemd files have not run on a real cluster.
- On LongMemEval, answer accuracy at the same page count is no different from BM25's (set 55); the lead is in which
  sessions are handed over (218 against 202 of 235, set 57 A), most of it from following the vault's connections
  (set 18). Semantic recall's own gain over the 2.3 engine on held-out data (+6 of 235) missed its registered line.
- Semantic recall makes a lookup slower: about 3.8 s in the resident MCP server on an 8 GB M2 (0.2 s without it), and
  each message's hook 4.6–5.4 s instead of 1.2–1.9 s (`KROUTER_HOOK_RERANKED=0` for the old speed); the first
  embedding of a large vault takes an hour or more on a CPU.
- On Cursor there is no per-message layer.
- Most benchmarks are ours, registered before each run and reproducible: three independent Windows runs have
  reproduced the `heldout3` local baselines to the exact question, and one completed all 200 live
  `gemini-decision-2` calls matching `117/120` hits, `78/80` refusals, `2.5%` wrong citations and `84,852/0`
  tokens ([issue #125](https://github.com/398894496-arch/KRouter/issues/125), [`docs/NUMBERS.md`](docs/NUMBERS.md));
  LongMemEval and LoCoMo runs are still open for outside reruns.

## Measured, not claimed

Every benchmark, its registration and its log: [`bench/memory_honesty/HELDOUT.md`](bench/memory_honesty/HELDOUT.md);
the numbers in one place: [`docs/NUMBERS.md`](docs/NUMBERS.md); what is and is not tested now:
[`docs/STATUS.md`](docs/STATUS.md).

## Check it yourself

Each set's script and command are in its registration; [`docs/VERIFY.md`](docs/VERIFY.md) walks through rerunning
them, and [issue #125](https://github.com/398894496-arch/KRouter/issues/125) collects outside results.

## More

[`docs/README-FULL.md`](docs/README-FULL.md) (the full 2.3 front page: every earlier number and caveat) ·
[`docs/DETAILS.md`](docs/DETAILS.md) · [`docs/COMPARE-ALL.md`](docs/COMPARE-ALL.md) ·
[`docs/INSTALL.md`](docs/INSTALL.md) · [`CHANGELOG.md`](CHANGELOG.md) · [`SECURITY.md`](SECURITY.md) ·
[中文](README.zh.md) · MIT
