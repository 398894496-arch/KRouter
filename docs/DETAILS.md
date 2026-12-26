# KRouter in detail

<!-- krouter-status:start (source: docs/STATUS.md; run scripts/sync_status.py) -->
> **Current status of `main` (latest release v3.4.1, 2026-12-26). Measured, and what is not.** One-line installs get
> the latest release; anything under "Unreleased" in CHANGELOG.md is on `main` only. Every fact an evaluating agent
> needs, with sources: [`docs/FOR-AGENTS.md`](https://github.com/398894496-arch/KRouter/blob/main/docs/FOR-AGENTS.md).
> - **v3.4.1 headline (2026-12-26; sets 64–70, pre-registered):** Zero-LLM ingestion (`0` write-time tokens; BEAM-1M
>   ~36.8 M tokens ingested in `205.5 s`, avg `5.9 s`/1M-token chat; BEAM-100K `11.3 s`; HaluMem-Medium 3.2 M tokens
>   `19.2 s`; MemoryBench adapter PR [`supermemoryai/memorybench#128`](https://github.com/supermemoryai/memorybench/pull/128)
>   green). **Zero-tuning third-party full-set QA** (`Gemini 4 Neon` reader + subscription `flash` judge, disclosed
>   separately from upstream `gpt-4o` tables): **BEAM-100K (400 Q)** `72.30%` full / `72.35%` held-out 380 (`abstention`
>   `100.0%`; weak on `summarization` `49.30%`, `event_ordering` `32.86%`); **HaluMem-Medium (all 20 users / 3,467 Q)**
>   **`71.91%` Correct / `19.30%` Hallucination / `8.80%` Omission** (`Memory Boundary` **`95.65%`** C / `4.35%` H / `0.00%` O
>   with `93.7%` refused at gate at `0` reader tokens; `Memory Conflict` `75.42%` C / `3.90%` H; weak on `Generalization & Application`
>   `42.23%` C / `50.80%` H); **BEAM-1M (700 Q, 100% held-out, uniform lightweight `flash` reader / `flash` judge)**
>   **`62.41%`** (`abstention` **`96.43%`**, `preference_following` `80.48%`, `contradiction_resolution` `73.93%`; weak on
>   `summarization` `47.80%`, `temporal_reasoning` `45.36%`, `event_ordering` `27.00%`). With optional `GEMINI_API_KEY` (`gemini-decision-2`, `0` output tokens, `$0.10/1M` input, `K = 10` merged
>   direct + associative candidates with page dates, skipping the slow local CPU reranker): **`heldout3`** strict Top-1
>   `119/120 (99.2%)` right, `79/80 (98.8%)` refused, **`1.7%`** wrong (EN **`100/100`**, `0.0%` wrong; **ZH `98/100`**, `39/40` refused, wrong **`34.5% → 3.3%`**);
>   **LongMemEval S (500)** single-question API (`deepseek-flash` judge): `455/500 (91.0%)` with `deepseek-flash`
>   (held-out `209/235 = 88.9%`, reader tokens `−65.0%` to `5,412/q`, Set 59 `89/100` vs Hindsight `89/100` same judge)
>   and **`gemini-3.8-flash` `463/500 (92.6%)`** (Set 59 `90/100`); frozen-page batched ceiling control **`Gemini 4 Neon`
>   `467/500 (93.4%)`** (`100%` on `_abs` `30/30`, `knowledge-update` `78/78`, `single-session-assistant` `56/56`, not for
>   cross-framework comparison); **LoCoMo (1,986)** `1,619/1,986 (81.5%)` with `deepseek-flash` (`−45.2%` reader tokens)
>   and batched ceiling control **`1,697/1,986 (85.4%)`** with `Gemini 4 Neon` (Cat 5 adversarial `97.3%`); opt-in
>   per-message `KROUTER_HOOK_DECISION=1` (`--embed`, set 64) brings **`42/48`** mentions, `22/24` changed, `0` wrong,
>   `+0` quiet noise at **`0.37 s`** median (skipping the slower offline local CPU reranker). **Third-party verification (4 independent evaluators across Windows & macOS,
>   covering all three benchmarks):** `#125` (three Windows runs on v3.3.0 `heldout3`, incl. live `gemini-decision-2`) +
>   `#139` (`@chenT-ops` on Apple Silicon macOS v3.4.0: exact Track A `heldout3` local + `198/200 = 99.0%` live Decision
>   Gate, exact Track B LoCoMo 1,986 local retrieval `1,208 → 1,277/1,540` [+69], and exact Track C LongMemEval S 235
>   held-out retrieval `218/235` vs BM25 `202/235` [+16]). End-to-end (Decision Gate + reader/judge) LoCoMo/LongMemEval S
>   and Linux reruns remain open in `#139`.
> - **Offline subconscious baseline (3.0/3.1, 2026-11-30; held-out data, registered before each run):** Optional local semantic recall and passage
>   reranking (`semantic.py setup`, about 600 MB of models). Set 45's held-out half (set 57 B, host `deepseek-flash`): the right
>   page among the host's candidates 51 → 65 of 72, the host's answers unchanged (mentions 47–48 of 48, changed rules 24 of 24,
>   no replaced rule stated as current); every registered line met. The same messages and host against Hindsight (set 58):
>   the same answers at about a quarter of the prompt tokens a message (3,265 vs 13,611; 4,445 vs 14,511), and 13–14 of 48
>   quiet messages touched against 48. LongMemEval's held-out half, 100 questions, the same reader, judged blind by Sonnet 5.5
>   (set 59): KRouter 89, Hindsight 90, paired 95% CI [−7, +5], no difference shown (88 vs 89 under the `deepseek-flash`
>   second judge); Hindsight spent 99 million tokens
>   extracting while retaining, KRouter called no model; the reader read 15,716 tokens a question from KRouter and 6,744 from
>   Hindsight (v3.4 Decision Gate cuts KRouter's Set 59 reader input to `5,714` tok/q at `89/100` vs Hindsight `89/100` under
>   the same `deepseek-flash` judge, or `90/100` @ `5,915` with `gemini-3.8-flash`).
>   Retrieval on LongMemEval's held-out half, no model (set 57 A): the default lookup hands over every answer session for
>   218 of 235 questions, plain BM25 given as many sessions 202 (+16, paired 95% CI [+6, +26]); semantic recall's own
>   gain over the 2.3.0 engine (212, +6 [−1, +13]) missed its registered line. Optional offline-only local CPU reranker
>   adds laptop latency (skipped automatically when v3.4 Decision Gate is active; full timings in `docs/NUMBERS.md`).
> - **Held-out bench** (200 questions on a synthetic 110-page vault, never tuned on; *not* real traffic). **With 2.3.0's
>   defaults**, where the host model decides from the receipt's passages: 0 wrong citations, 80 of 80 unanswerable
>   refused, 117 of 120 answerable right (sets 55 and 56; Claude Sonnet 5.5 as the host; the same 200 answers in two
>   orders; short pages, median 173 characters). The receipt's own gate without a host deciding (2.2.1's default):
>   KRouter 26% wrong citations, 47 of 80 refused, 102 of 120 right. At their defaults claude-mem
>   64% and basic-memory 78%, 72 and 45 right; neither can refuse. BM25 given KRouter's two rules (skip replaced
>   pages, refuse a weak match) is level with the gate, and BM25's five pages before a deciding reader did as well as
>   KRouter's (set 53): the lead is the rules and the decision, not the ranker.
> - **Answer accuracy** (LongMemEval S, the number other projects publish; measured on 1.3.0, which gave three pages):
>   400 of 500 right, 80.0% [76.4, 83.4], with KRouter's top three pages as the only context; reader and judge Claude Sonnet 5.5 with the benchmark's own
>   prompts, not the GPT-4o most projects use. Weakest on questions that add up several sessions (69 of 121).
>   The same reader given plain BM25's top three sessions gets 405 right (81.0%): no difference shown (paired −1.0
>   points [−2.8, +0.8]); given nothing it gets 0 of the 470 answerable. On this benchmark the lookup is level with
>   BM25, not ahead. Given the benchmark's own answer sessions (perfect retrieval) the reader gets 492 (98.4%), so
>   the missing 18 points [15.0, 21.8] are lost in retrieval, not by the reader. 2.0 gives five pages, two of them
>   ones the vault connects to the hits: every answer session among them for 210 of 235 held-out questions (BM25's
>   top five 198), multi-session 40 of 47 (31) ([set 18](https://github.com/398894496-arch/KRouter/blob/main/bench/memory_honesty/HELDOUT.md)).
>   **Answer accuracy at 2.1.1's default pages** (about 5.6 a question; set 22, 2026-11-13, same reader and judge): **449 of
>   500, 89.8% [87.2, 92.4]**, held-out half 201 of 235 (85.5%); multi-session 100 of 121 (69), temporal 111 of 127 (97). Plain
>   BM25 given the same number of sessions (set 55, same reader and judge): 440 of 500, 88.0%; paired +1.8 points
>   [−0.6, +4.2], **no difference shown** (held-out half 201 against 202). The lookup still finds what BM25 finds;
>   the measured gains are in what the host does with it (set 55: 0 wrong citations on heldout3, 47 of 48 mentions).
> - **Someone else's benchmarks** (scored from the authors' labels, no model judge): LongMemEval S, an answer session
>   cited for 439 of 470 answerable questions (1.x, three pages); 9 of 30 unanswerable refused by the gate (set 14; the
>   "3 of 30" quoted before was 1.1.1; with a reader model on top, 29 of 30 are answered "not mentioned", but the same
>   reader given nothing says so for all 30, so that layer is mostly the model's: [`NUMBERS.md`](https://github.com/398894496-arch/KRouter/blob/main/docs/NUMBERS.md)); LoCoMo, evidence first for 991 of 1,540,
>   37 of 446 adversarial refused. Page found, not answer accuracy; plain BM25 finds about as many.
> - **Real-traffic blind test on fresh queries** ([VERIFY.md](https://github.com/398894496-arch/KRouter/blob/main/docs/VERIFY.md)
>   layer 4, set 67): run on 60 unique queries sampled from 157 logged since 2026-11-09, redacted and X/Y shuffled:
>   KRouter (Set 66 Decision Gate) mean 1.60/2.00 (41/60 direct) vs plain BM25 skipping superseded 1.65/2.00 (43/60),
>   paired diff −0.05 [−0.27, +0.17] (**no difference shown**); 4 of KRouter's 5 refusals were keyword-style queries
>   over-refused by the question-answer prompt (1 correctly refused a safety trap, 2 vs 0).
> - **Who wrote the held-out questions:** Claude Opus in separate claude.ai sessions, not a person. A person-written
>   set is planned.
> - **Lessons across tasks** (held-out; the host model judges from a digest of the cards): the right lesson offered on
>   14 / 14 (Sonnet 5.5) and 11 / 14 (Haiku 5.5) Chinese tasks with a new subject, 14 / 14 and 13 / 14 in English,
>   none of the 14 quiet tasks disturbed; cards the agent writes itself passed on set 23 (13 / 16, faithful 92%).
> - **Releases:** 3.4.1 (2026-12-26): stabilization patch fixing the offline `memory: none` vs `host_judge:` receipt contradiction and `KROUTER_STRICT=1` passage leak (#147), minimal-container scheduler test (#147), adding `docs/STABILITY.md` and `python3 bench/reproduce.py` (#146), and publishing completed zero-tuning full-set results on BEAM-100K (`72.30%` / `72.35%`, `abstention 100%`), BEAM-1M (700 Q 100% held-out, `flash` reader: `62.41%`, `abstention 96.43%`), and HaluMem-Medium (3,467 Q: `71.91%` C / `19.30%` H / `8.80%` O, `Memory Boundary 95.65%`). 3.4.0 (2026-12-23, sets 64–70): `decision_gate.py` expands candidates to `K = 10` (`hits[:3] + assoc + hits[3:] + more`), skips the slow local CPU reranker, passes page dates, and decouples `answerable` vs per-page prompts (`T = 0.15, PT = 0.10`: `heldout3` 119/120 right, 79/80 refused, 1.7% wrong [en 100/100]; LongMemEval S 500 E2E 455/500 = 91.0% with `deepseek-flash`, held-out 209/235 = 88.9%, −65.0% reader tokens, 89/100 at 5,714 tok/q vs Hindsight's 6,744; LoCoMo 1,986 E2E 1,619/1,986 = 81.5% [1,621 in set 65], Cat 1 multi-hop 38.7% → 51.8%); strong-reader control on the exact frozen Set 66 pages (set 68, `0` new retrieval/Decision calls, same `deepseek-flash` judge): **`Gemini 4 Neon`** (Antigravity subscription workflow, `$0` reader API cost) reaches **467/500 (93.4%)** on LongMemEval S (held-out 210/235 = 89.4%, 100% on `_abs` 30/30, `knowledge-update` 78/78, and `single-session-assistant` 56/56; `gemini-3.8-flash` API 463/500 = 92.6% and Set 59 **90/100** @ 5,915 tok/q) and **1,697/1,986 (85.4%)** on LoCoMo (Cat 1–4 82.0%, Cat 5 adversarial **97.3%**); opt-in per-message `KROUTER_HOOK_DECISION` (`T = 0.50, PT = 0.65`, set 64: `set45held` 8 → 36/48 lexical or 42/48 with `--embed`, 0 wrong, 0 old, +0 quiet-loud, median 0.37 s); Antigravity session import (`import_sessions.py`) & `agy` CLI support (`llm.py`); third-party zero-LLM ingestion & retrieval measured (sets 69–70, MemoryBench adapter PR [`supermemoryai/memorybench#128`](https://github.com/supermemoryai/memorybench/pull/128) open with CI green and `verify`/`audit` PASS on `100K-01`): BEAM-100K `11.27 s` ingest / `6.5 s` retrieval, BEAM-1M (~36.8 M tokens) `205.45 s` ingest (avg `5.9 s`/1M-token chat) / `20.4 s` retrieval, HaluMem-Medium (3.2 M tokens) `19.23 s` ingest / `51.19 s` causal retrieval — all with **`0` ingestion LLM tokens** (full BEAM/HaluMem QA paused at clean checkpoints awaiting quota reset). 3.3.0 (2026-12-18): strongly recommended Gemini Decision 2 refusal gate & per-page filter (`decision_gate.py`, set 62, active once `GEMINI_API_KEY` is in `~/.dsh-krouter-keys.env`, silent local fallback otherwise; `heldout3` strict Top-1 wrong citations 26.1% → 2.5%, LoCoMo adversarial refusals 8.3% → 68.6%, pages handed over 4.14 → 1.62, end-to-end LoCoMo 74.7% → 78.5% with −63.7% reader input tokens). 3.2.0 (2026-12-14): semantic recall no longer pushes the best full-text page out of the first three (set 61, LoCoMo held-out: answers right 71.9% → 74.7%, refusals unchanged); resident lookup workers close when idle and are capped across all vaults; the optional Cursor exec-gate hook resolves paths before it decides (#126). 3.1.0 (2026-11-30): the per-message hook brings a page on the reranker's word (set 60: hook alone 8 → 16 of 48 on set 45's held-out half, no wrong page); a lookup no longer stalls on long changed pages; nightly `embed`. 3.0.0 (2026-11-30): optional semantic recall and passage reranking, on once set up; the front page on one screen. 2.3.0 (2026-11-28): the host model decides what a lookup and a mention bring, with no key and
>   nothing sent anywhere (on by default: `KROUTER_ASK_HOST`, `KROUTER_HOOK_HOST`, `KROUTER_INDEX_PAGES`; set 55: on
>   heldout3 0 wrong citations and 80 of 80 refused, on set 45's held-out half 47 of 48 mentions); no daily cap on
>   model calls unless you set one. 2.2.1 (2026-11-27): on PyPI as `krouter-memory` (`pip install krouter-memory`; the command is
>   still `krouter`; the name `krouter` was taken); no engine change. 2.2.0 (2026-11-27): on Windows the Claude Code plugin's hooks run (they called the Store alias,
>   #103); the claude-mem import keeps its pages when the database reads empty (#105); a short reply no longer brings
>   a page (set 50); session import leaves the nightly steps a share of the day's CLI calls; two readers, both off by
>   default: the per-message hook asks a model when it is unsure (`KROUTER_RECALL_JUDGE`, set 51) and a lookup lets a
>   model decide which pages answer (`KROUTER_ASK_JUDGE`, sets 53–54: on short rule pages wrong citations 26% → 5.9%,
>   right 102 → 111 of 120; on LongMemEval's held-out half 213 → 218 of 235 cited). 2.1.2 (2026-11-13): no engine change; the set 22 answer-accuracy run and its docs (449 of 500, held-out half 201 of 235).
>   2.1.1 (2026-11-12): reference material is recognised on positive evidence (a source address, an
>   author or byline; on one real vault the owner's pages taken for reference fell from 30 to 3 of 692, set 42), and
>   experience cards and the hook's trigger phrases unused for 60 days step back (`hot_days`; rules are never weighed
>   down). 2.1.0 (2026-11-11, the bullet after this one); 2.0.0 (2026-11-10): mention something and the agent recalls what was settled about it; lessons carry
>   over between tasks and grow into skills; five pages with the ones the vault connects; a change of mind holds
>   with no key; a lighter install that is English end to end; the router moved to `skill/krouter` (an older
>   install's path is left as a link on upgrade). A release every Friday when `main` has changed since the last one, a patch in between only for a fix that cannot wait;
>   `KROUTER_TAG` pins one.
> - **New in 2.1.0 (2026-11-11):** a knowledge-base layer: folders declared in `krouter-kb.txt` (and clippings,
>   as before) are reference material, listed apart under `knowledge_base:` and never setting the confidence; when only
>   they match, the receipt starts `memory: none` (tests, and set 37's synthetic set). `krouter kb add / suggest /
>   import` (PDF, Word, HTML with a converter already on the machine). A rule to refuse more near misses was studied
>   on development data (set 37) and **not shipped**: none of 216 candidates refused 10 more within a 1-point loss
>   (the best: 3), so the refusal numbers above are unchanged. Instead the receipt's first line says `memory: direct`,
>   `related` (only related pages) or `none` (LongMemEval's 30: 0 / 21 / 9); an optional strict mode treats `related`
>   as `none` and on session-only memories answers almost nothing (set 38). Also: the README's team section and two-layer refusal
>   numbers, and a `recall_note:` naming question words the top page never uses (its effect **not measured**).
> - **Team server** (self-hosted; no KRouter cloud): several isolated memories per server, a token each, Prometheus
>   `/metrics`; Docker, Compose, Kubernetes and systemd files. Over HTTP on one M2 laptop: 10,000 pages 13 ms a lookup
>   and 301 answers/s with 32 callers, 50,000 pages 54 ms and 75/s (synthetic vaults, `bench/scale/serve_load.py`).
>   The Kubernetes manifest and systemd unit are checked by tests, not yet run on a cluster or host.
> - **Install and capture:** the one-line install asks nothing, connects every app it finds (Claude Code with its
>   plugin, Codex, Cursor, Claude Desktop, VS Code, Copilot CLI, Gemini CLI, Kiro, Zed, Cline CLI), lists every settings
>   file it changed (a copy of each kept), and imports nothing from the past (`--all` imports the last 7 days, locally,
>   no model call; `--minimal` is lookup only and connects only the apps you name). From then on, Claude Code, Codex and Cursor each
>   record every turn as it ends through their session hooks (local, no model call; Codex runs them once you trust them
>   in `/hooks`; Cursor's run in its agent CLI, where a typed correction is not noted). Distilling with a model and the nightly job
>   ask first (`--ask`). The manual `install.sh` installs the job (`KROUTER_NO_TIMER=1` skips). Queries never leave the machine.
> - **Nightly writer lanes:** an API key runs nothing locally; grok (kernel sandbox) and claude (tool allow-list) are
>   limited to the vault; Codex can read the whole account and writes only the vault, so it is used only when you name
>   it or set `KROUTER_ALLOW_CODEX=1`; other CLIs are unconfined and are never picked unless you set
>   `KROUTER_ALLOW_UNCONFINED=1`.
>   [SECURITY.md](https://github.com/398894496-arch/KRouter/blob/main/SECURITY.md) has the table.
<!-- krouter-status:end -->

Ten projects side by side, every cell sourced: [`COMPARE-ALL.md`](COMPARE-ALL.md).

Everything the front page leaves out: install options, what leaves the machine, the evidence, versions, how the nightly writer works, the four mounts, and the comparison with typical agent memory. Back to the [front page](../README.md).

## Importing what you already have

- **Agent sessions** (`import_sessions.py`): Claude Code, Codex and Cursor agent transcripts become one page per session and day
  under `05 时间日志/会话摘录/`. Each page keeps your questions and each turn's closing answer, redacted. Tool output,
  thinking, injected context, subagents and headless runs are left out. `--distill` adds "what was decided, what
  changed" from the model lane. `--consent` lets the nightly job import yesterday; `--file PATH` imports one
  transcript (the plugin's session-end hook). A session that grew since its last digest sends only its new turns;
  one import runs at a time, and the hook uses the model lane named at consent (`--cli`), not whatever key the
  session's shell happens to hold. Next to another collector: a session a `type: daily-log` page already lists
  (by `` `agent:id` `` or an 8+ hex prefix, on that log's own day), or a day such a log's collector covered, is
  linked to the log (`covered_by`, `--overlap link`, the default) or skipped (`--overlap skip`). A fork or resume that
  copied another session's turns (same time, same question) is matched by content: the longer session keeps the
  shared turns, the other keeps its own (`forked_from`), one wholly inside another gets no page. Design and costs:
  [`docs/AUTO_CAPTURE.md`](AUTO_CAPTURE.md).
- **claude-mem** (`import_claude_mem.py`, run end to end against claude-mem 13.35.0): `~/.claude-mem/claude-mem.db`, opened read-only. Projects are split by the session's repository path (claude-mem's `cwd`); sessions from versions without it are imported but never injected. Session summaries and
  observations become pages under `05 时间日志/claude-mem/`, and each project's `decision` observations become one
  page under `02 经验与方法/从 claude-mem 导入/` (`status: candidate`). `--distill` sorts them into still in force
  and replaced.
- **Session hooks** (`session_hook.py`; Claude Code through its plugin, Codex through `~/.codex/hooks.json`, Cursor
  through `~/.cursor/hooks.json`, the last two merged in by the installer once you said yes to importing): the turn-end
  hook (`Stop`, Cursor's `stop`) writes the session so far to its page, locally with no model call;
  `SessionEnd` imports the session that ended, in the
  background, and distills it if you said yes to that; `SessionStart` adds up to 8 recent decisions for this repository (matched by its git top level, never by folder
  name), each naming its page, corrections first: every distilled line, with no confirmation gate (what distilling
  wrote is in `90 系统文件/自动化/记忆变更记录.md`, and `import_sessions.py --undo <run>` takes a run back).
  `UserPromptSubmit` (`session_hook.py prompt`) writes a typed correction down at once as a candidate, settled by the
  next distill of its session. `PreCompact` imports the session before a long conversation is compacted, so a window
  left open for days is still recorded. All four ship with the plugin. Nothing happens before consent; `KROUTER_INJECT=confirmed` brings only confirmed pages
  plus corrections (the pre-1.3 default), `KROUTER_INJECT=0` nothing.

## Install — one line, nothing to know

```bash
curl -fsSL https://github.com/398894496-arch/KRouter/releases/latest/download/bootstrap.sh -o /tmp/krouter-install.sh && sh /tmp/krouter-install.sh
```

Windows (PowerShell, no admin):

```powershell
irm https://github.com/398894496-arch/KRouter/releases/latest/download/bootstrap.ps1 | iex
```

It fetches the latest release (a tag, never `main`) and checks its SHA-256 against the release's `SHA256SUMS`, makes a vault in `Documents/Second Brain` with English folder and file names (`Documents/第二大脑` with the Chinese template when the language is Chinese: `--lang` first, then `LC_ALL` / `LC_MESSAGES` / `LANG`, then the system's), installs the router and the agent rules, connects every app it finds (the table in the README: each app's own MCP settings file, plus the Claude Code plugin from the same release), lists every settings file it changed (a copy of each kept as `*.krouter-bak`), records sessions from then on and imports nothing from the past (`--all`, or the one command its last lines give, imports the last 7 days as pages: locally, redacted, no model call, listed in the change ledger), and, when run from a terminal, opens the vault in Obsidian (`--open` always, `--no-open` never; run by an agent, it does not). That is all by default: no questions, nothing leaves the machine; `--no-import` leaves out the import; `--minimal` installs lookup only (no import, plugin, hooks or Cursor rules) and connects only the apps named with `--apps`. `--ask` asks before importing, whether to distill with your model and whether to install the nightly job, saying in one sentence which CLI will run, with what permissions, and how many pages (and tokens) it will send — the numbers come from a dry run on your new vault. No terminal to ask on means no; `--timer` and `--import` say yes up front. An upgrade keeps whatever you said yes to before. `KROUTER_TAG=v3.0.0` (before `sh`, or `$env:KROUTER_TAG` on Windows) stays on one release. An existing vault (`sh /tmp/krouter-install.sh --vault ~/MyVault`) keeps every file; only missing skeleton files are added. Run the same line again to upgrade. Python 3 is the only requirement (the Windows script installs it with winget when missing). The last thing it prints is the one step left, if any: log in to an AI coding CLI, or paste an API key. After that nothing needs maintaining — a lock noun is an optional shortcut, not a prerequisite; recall answers from page titles and text on its own, and refuses rather than guesses. If a night's work did not happen, a desktop notification says why. Where data goes and what a CLI writer can see: [`SECURITY.md`](../SECURITY.md).

### The Claude Code plugin

The one-line install adds the plugin from the same checksummed release. To add it by hand,
`/plugin install krouter --marketplace 398894496-arch/KRouter` needs Claude Code 2.1.275 or later; from a shell,
`claude plugin install krouter --marketplace 398894496-arch/KRouter` needs 2.1.292. Third-party marketplaces do not
auto-update: run `claude plugin update krouter@krouter`, or turn it on in `/plugin` → Marketplaces → krouter → Enable
auto-update.

**On Windows**, the plugin's hooks run through Git Bash (Claude Code's default shell for hooks there) and a small
launcher, `skill/krouter/scripts/session_hook`, which skips the Microsoft Store alias that `python3` often is and uses
`python` or `py -3` instead ([#103](https://github.com/398894496-arch/KRouter/issues/103)). Claude Code with no Git
Bash runs hooks in PowerShell, where the launcher's `sh` is not found: install Git for Windows. The plugin's MCP server
is a different case: Claude Code starts it without a shell, and the plugin file can name one command for every
platform, `python3`, which on Windows is that same alias. The one-line install registers the MCP server with the
Python it ran under, so it works there; with the plugin alone, add it yourself:
`claude mcp add krouter -- py -3 "<plugin folder>\skill\krouter\scripts\mcp_server.py"`. Until then the session's
standing index says how to look things up from the terminal (`sh …/route_knowledge.sh search '<name>'`), which goes
through the same launcher. The hooks and the router were run through Git Bash on a Windows 11 machine whose `python3`
and `python` are both Store aliases (2026-11-27); the MCP command above was not.

## What leaves your machine, and what it costs

- **Queries never leave.** Lookup is local: a SQLite full-text cache and Python's standard library; 83–87 ms warm median on the 110-page test vault, 116–126 ms at 10,000 pages (whole hook process, p95 up to 144 ms; set 34, before 2.1.0; the 2.1.0 prompt hook's warm p95 at 10,000 pages is 129–131 ms, set 39).
- **The nightly run sends vault text to one model** — the AI coding CLI you are logged into (your subscription) or the API key you gave it. It sends yesterday's logs (to distill them), the rule and topic pages (to precompute answers), excerpts about listed topics, and questions the router could not answer. `extras/host-daily-evolution/run.sh --dry-run` lists exactly what, and how many tokens, before anything is sent. `KROUTER_NIGHTLY=0` turns the nightly steps off.
- **The nightly writer runs confined, and the API-key lane runs nothing locally.** grok runs in a kernel sandbox (the vault and the router only), claude with tools allow-listed to the vault and the router; Codex can read your account, other CLIs everything — the install prompt says which. Details: [`SECURITY.md`](../SECURITY.md).
- **Keys never live in the vault, and are never sent or printed.** A key pasted on the key page moves into `~/.dsh-krouter-keys.env` (chmod 600) on the next run. Pages named or marked as secret (凭据 / 密钥 / credential / secret / password, or `secret: true`) are never sent and never quoted; key-shaped text anywhere else prints as `<redacted>`.
- **Cost**: the first night on the bundled template is about 4,000 tokens; on a vault with ~100 rule and topic pages, about 160,000. Later nights redo only pages that changed. With a CLI subscription this is quota, not money.

## Backing up your vault

The vault's git history (if it has one) undoes a bad edit. It does not survive a dead disk, a stolen laptop or ransomware
that encrypts the folder. For that you need a copy somewhere else, and one you have actually restored from.
`backup.py` makes that copy; it is off until you give it a folder.

```bash
python3 ~/.agents/skills/krouter/scripts/backup.py init --dir "<a folder that syncs elsewhere>"
# copy KROUTER_BACKUP_PASSPHRASE from ~/.dsh-krouter-keys.env into your password manager, then:
python3 ~/.agents/skills/krouter/scripts/backup.py saved
```

From then on the nightly job writes one archive a night and opens it again before counting it as good; `status` (and
so your agent) says so when no backup has restored cleanly for three days, or while the passphrase exists only on this
machine. What makes it reliable, and why each choice:

- **A folder, not a cloud API.** Point it at iCloud Drive (`~/Library/Mobile Documents/com~apple~CloudDocs/…`),
  OneDrive, Dropbox, a Google or Baidu Netdisk sync folder, a USB disk or a NAS. Their clients already handle accounts,
  retries and versioning; KRouter talks to none of them. Each archive is written whole, then renamed into place, and
  never edited, so a sync client never uploads half a file or merges two.
- **Two places beat one.** `KROUTER_BACKUP_DIR` takes several folders separated by `|` (a cloud folder and a USB disk,
  say). Each gets its own archive and its own check; one failing does not stop the other.
- **Do not sync the live vault folder itself** with a cloud drive while git is in it, and do not push it to a public or
  even private git host in the clear. Sync clients corrupt `.git` when two machines write at once, and vaults hold
  plugin settings with tokens (KRouter's own scan of one vault found four such files in its history). The archive is
  the whole folder, `.git` included, encrypted.
- **Encrypted, always, and checked.** AES-256 via `openssl` (PBKDF2, 600 000 rounds), an HMAC over the file so damage
  or tampering is caught before it is opened, then a full test restore: page count against the manifest and `git
  fsck` on the history. There is no unencrypted mode.
- **The passphrase is the single point of failure.** It lives in the keys file, outside the vault, so it is never
  inside an archive. Lose both the machine and the passphrase and the backups are noise: keep it in a password manager.
- **Kept on a schedule:** the newest 7, the newest of each of the last 4 weeks and 6 months.
- **Links stay links.** Empty folders come back; a symbolic link comes back pointing where it pointed. What it points
  to outside the vault is not in the archive: each run reports `links_outside`, and those folders need their own
  backup (or `KROUTER_BACKUP_DIR` on a machine where they live inside the vault).
- **Restoring needs no KRouter.** `backup.py restore <archive> --into <new folder>` (it never writes over a folder), or by
  hand on any machine with openssl and tar:
  `openssl enc -d -aes-256-cbc -pbkdf2 -iter 600000 -md sha256 -in <archive> -out vault.tar.gz && tar -xzf vault.tar.gz`.
- **Test it once yourself.** `backup.py verify --latest` opens the newest archive in a temporary folder and changes
  nothing; do a real `restore` into a new folder once, and open it in Obsidian.

## See what it remembers: `krouter why` and `krouter view`

Both only read. Neither writes a page, a log line or a setting; the only thing either touches is the recall cache
(`~/.cache/krouter/`, rebuildable, outside your memory folder), which `ask` refreshes the same way. They need the memory
folder like every other command: `--vault`, `KROUTER_VAULT`, or the folder the install recorded.

### `krouter why "<a sentence>"`

Explains how a lookup came out, in seven short sections. It asks the same code `krouter ask` asks, then says:

1. **The alias lock.** The alias that matched and how (the question is the alias, contains it, or is most of it), the
   page the alias table gives and its one-line answer; or why there was no lock: nothing close, a tie between two pages
   (a lock never guesses), or an alias that matches whose page is replaced or gone. A lock answers at once, so when it
   did, the ranked search is shown "for reference" and did not decide anything.
2. **The words.** The words recall ranks with, and which of them no page contains.
3. **The pages, in order.** For each: the question's words it holds and where (title, aliases or triggers, text), and
   the score as *text relevance × tier weight* (× the boost for a topic page the question names, or for a question that
   is the page's name). It prints that product only when it reproduces recall's own number. A replaced page is listed
   with who replaced it and is never the answer; a page that replaced another says so.
4. **Why this confidence.** `high` needs the top page at least 1.5× the second and a rule or topic page; `medium` is a
   clear lead without that; `low` is two pages close together, only one matching word, or nothing but clipped web
   pages. `none` lists the checks that refused: the question names something no page mentions, its central word never
   appears, most of its real words are outside the memory, the best page matched no real word, or the score is under
   the bar. These are recomputed from recall's own helpers, and a test keeps them in step with `recall`.
5. **Pages that came along a connection.** Each with its edges and the page each came from: a link, a replace, the
   same session, cited together before, or shared rare words (which words).
6. **Old and new.** When two top pages say the same thing at different dates and the newer one says it changed: which
   replaced which, and that the newer is listed first.
7. **Experience cards.** Cards are not matched to a question (the agent gets the whole digest at session start and
   judges the situation), so this says how many there are and names the ones whose situation shares words with the
   question, or that were taken from one of the pages shown; a cold card (below) is marked so.

**Hot and cold (2.1.1, `hot.py`).** An experience card not adopted or seen again for `hot_days` days (60 by default;
being offered does not count; a card never used counts from its own date), and a trigger phrase of the prompt hook
(the generated and the learned `下意识触发词*.psv` lines) that has not brought a page for as long (counted from the
first night the nightly step saw it, since the lines carry no date), sort after the others of their kind: cards in the
session-start digest and among suggestions, trigger phrases among the prompt hook's two pages a message. Nothing is
deleted, no page is changed, nothing needs approval, and a lookup by name still finds it; one use makes it hot again at
once. Rule pages, correction pages, the alias table and its pages, and recall itself are never affected: knowledge is
not weighed down for being old. `hot_days|N` / `hot_days|off` in `krouter-settings.psv` (or `KROUTER_HOT_DAYS`); the
nightly report lists how many went cold and came back. On the registered benches nothing changes (no use records 60
days old; the cards of sets 15 and 16 are all equally cold, so their digest is identical).

### Three states, and strict mode

The receipt's first line says what the memory has on the question: `memory: direct` (an alias lock, or confidence
`high`: answer from the page and cite it), `memory: related` (`medium` or `low`: no direct answer, only related pages;
answer only if one of them has a sentence that answers the question outright, quoting it and its page, else tell the
user the memory does not have it; the `recall_note:` naming words the top page does not mention says where to look),
or `memory: none`. Nothing else changes: the same pages, the same confidence. The Python `Answer` has it as `.state`.

**Strict mode** hands `related` to the host as `memory: none`, the pages named on one `related_pages:` line instead of
listed as evidence, and keeps the prompt hook to `high` pages. Switch it on with `KROUTER_STRICT=1` (`0` turns it off
and wins over the file), or with a line `strict|on` in `krouter-settings.psv` at the memory folder's root. It is **off
by default**, and it suits a memory you have organised, with rule pages and aliases: `high` needs a rule or topic page
leading the next by 1.5×, so on a folder of session records almost nothing is `direct` and strict mode answers almost
nothing (set 38: 0 of 235 LongMemEval and 0 of 768 LoCoMo answers handed over; on a synthetic memory with rule pages
39 of 51).

### Clipped pages and other people's writing

The memory folder's pages are of two kinds: your memory (what you decided, rules, corrections, distilled sessions) and
the **knowledge base**, reference material someone else wrote. A page is in the knowledge base when a folder on its path
is listed in `krouter-kb.txt` at the memory folder's root (one folder per line, relative to the memory folder; `krouter
kb add FOLDER` writes it, `krouter kb remove` takes a line out, or edit it by hand), when a folder on its path has
`剪藏`, `Clippings` or `Web clips` in its name, or when its frontmatter has a `source:` URL, a `clippings` tag or
`type: clipping` (the last two rules are 2.0's clipping rules and need no declaration; a folder named exactly
`Clippings` is not indexed at all).

A lookup ranks and gates the two kinds separately. Your memory's pages give the answer and the confidence, exactly as
before; the memory's lead over the next page is still measured against the best knowledge-base page, so taking
reference pages out never makes the memory look surer, and when the top three pages of all are reference pages the
memory is at most `low` (`none` when the question has a word the vault never contains in any form). Knowledge-base
pages that pass the same gate on their own are listed after the memory's, under `knowledge_base:`, at most three, each
with `kb=declared` or `kb=clippings`, its title, its source (`source:`, `url:` or an imported file's `source_file:`)
and its best line. When the memory refuses and the knowledge base has pages, the receipt's first line is
`memory: none`. Associated pages never come from the knowledge base, the literal-search fallback does not print its
lines, and the prompt hook and the session-start index never bring its pages.

**Recognised without declaring (2.1.0, [set 40](../bench/memory_honesty/HELDOUT.md)).** Every page not in a declared folder is sorted by where it came from first: KRouter's own folders and frontmatter (session excerpts, the time log, experience cards, skills, rule folders, topic files, `status:` / `how:` / `type: session-excerpt`), pages the alias table points to, and pages or folders marked with `krouter kb mine PATH` (an `!PATH` line in `krouter-kb.txt`) are your memory, whatever they look like. Every other page is scored on what can be checked in it: a source address or a `Source:` / `来源：` line near the top or bottom (+3.5), an `author:` that is not you (+2), a byline, translator or copyright line (+2), a title that reads like an article's (+1), long (+1), narrative without lists (+1), few first-person words (+1), another language than the vault's (+1.5), most pages in its folder scoring the same way (+1); decision structure (`决定：`, `- [ ]`, `we decided`) counts −2, your own annotations (`我的批注`, `my take`) −3, many first-person words −1.5. At 3.0 or more the page is reference material, `kb=auto`, and the receipt lists the signals (`krouter why`, `krouter view`). On set 40's labelled synthetic vaults (Chinese and English, own pages and outside material mixed in the same folders, own long essays and annotated excerpts among them), held out and run once: 30 of 32 outside pages recognised, 0 of 43 own pages taken for reference. `KROUTER_KB_AUTO=0` or `kb_auto|off` in `krouter-settings.psv` turns it off; a declared folder and a `krouter kb mine` mark both win over the score (a declared folder wins over a mark inside it). The nightly report counts the pages recognised and lists the new ones. **Positive evidence first (2.1.1, [set 42](../bench/memory_honesty/HELDOUT.md)):** a source counts only with an address (a `来源：` field naming your own record does not), and a page with no source address, author or byline that is not narrative prose is never reference material, whatever its score; long, impersonal pages with lists — the records, reports and hand-over notes your own pipelines write — stay yours. On one real vault (tuned on half of it, held-out half scored once): own pages misjudged 30 of 692 → 3 of 692, outside pages recognised 43 of 46 before and after; set 40's synthetic held-out half unchanged.

`krouter kb suggest` (and a note in `krouter doctor`) names folders that look like reference material and are not
declared: at least three pages, few with KRouter's own markers (`status`, `how`, a decision or session type), and most
with a source address near the top, or most long (4,000+ characters) and titled like articles. Nothing is declared for
you. `krouter kb import FILE [--to FOLDER]` converts a PDF, Word, HTML (and EPUB, ODT, RTF, …) file to a page in the
knowledge base (the declared folder, or a new `Knowledge base` / `知识库` folder it declares) with `markitdown`,
`pandoc` or, for PDF, `pdftotext` when one is installed, and a plain converter for HTML when none is; the page's
frontmatter records the source file, the time of the import and the tool. KRouter installs nothing for this.

Output is in the memory's language (English for a memory whose `krouter-zones.psv` says `@lang|en`, else Chinese);
`--lang en|zh` overrides it, `--json` prints the structure instead. A `why` is not logged: the nightly job learns
from your real questions and must not learn from these.

### `krouter view`

```bash
krouter view                  # prints http://127.0.0.1:<free port>/ and waits; Ctrl-C stops it
krouter view --port 8765      # a fixed port (still 127.0.0.1)
krouter view --open           # also open it in your default browser; nothing opens without this
krouter view --demo [--lang zh]   # a throwaway sample memory (made up, deleted on exit) instead of yours
```

| Tab | What it shows |
|---|---|
| Memory | every page, paged 40 at a time, filter by tier and status, sort by path or by last change, search by path, title or words; a page shows its text (secret pages show their path only, keys are masked as everywhere else), what replaced it or it replaced, and what it connects to |
| Connections | the pages around one page, each edge with its kind, direction and strength: the number recall's associative path would add from that page, before its hub split and the question's weight. Same-day pages are listed but do not count in ranking |
| Experience | the cards in the order the session-start digest gives them, with times offered, adopted and met again, and the recent use records; skill drafts and skills are listed if the memory has pages with `type: skill…` frontmatter, and the block is simply empty when it has none |
| Last night | the latest nightly report (each step: ran, skipped, off, with the reason), the steps that are not switched on and why, earlier nights from the folder's git history, what each run added and replaced (from the change ledger), corrections made to hold, learned triggers |
| Try a sentence | the explanation `krouter why` prints, for the sentence you type |

What it guarantees, each checked by `tests/test_view.py` without a browser:

- It listens on `127.0.0.1` only; there is no option for another address, and it answers a request only when the `Host`
  header is that address, so a web page on another site cannot read it through your browser.
- GET and HEAD only. Every other method gets `405`; the server has no endpoint that writes.
- Nothing is loaded from outside: no script, font, style or image from another address, no request to any other, and a
  `Content-Security-Policy` that allows none (no inline script or style either). The page is three hand-written files
  in `sdk/krouter/view_ui/`; the server is Python's standard library. No new dependency.
- A list is always one screen of it: 40 rows a request (200 at most), however large the memory.

Measured on one M2 laptop with a synthetic memory of 10,000 pages (`krouter.sample.build_big`): the first start
indexes it in 6–7 s, a later start in 0.06 s; from loading the page to the first 40 rows on screen 0.05–0.3 s (three loads in a
browser pane: 52, 109 and 311 ms; 79 ms on the 35-page sample); one `why` about 0.1 s. Pages edited while it runs show up within about 20 s.

What it does not do: edit, delete or move a page, send anything anywhere, or call a model. The nightly report and the
change ledger are written in Chinese by the job; with the page in English the fixed phrases are put into English and
page names, quoted sentences and commands stay as they are.

## Evidence at a glance

| What | Result | Read it as |
|---|---|---|
| The lock does what the protocol says | 25/25 topics, 39/39 aliases, 0 conflicts on the template | Exhaustive, reproducible from a clone (CI) |
| Lock vs nearest-neighbor retrieval | Lock refuses where TF-IDF, MiniLM and BGE-M3 cite a neighbor | Frozen replay, reproducible (CI) |
| Recall refuses instead of guessing | English template: off-topic and half-off-topic refused 12/12. Chinese template: 6/6 and 5/6; gold page first 9/12 — the same with the alias table emptied | Public bench, reproducible (CI) |
| Real traffic, author's vault | 92 real router queries, blind-judged: 0.62 → 1.47 of 2 (≤ 0.5.1 → 0.9.0) | **Development set** — failures were studied on these queries. On the held-out synthetic set the gain since 0.6 is flat (88% / 75% → 88% / 71%). A blind judge on fresh queries runs once 50 are logged (not before 2026-10-20) |
| Answer cards | Ablation on the same 92: no measurable effect (±0.05) | Kept on pending the fresh test; may become opt-in |

Details, methods and what still fails: [`docs/VERIFY.md`](VERIFY.md).

## Stability and versions

**Release pace.** 1.1.x was held to fixes from 2026-10-15; 1.2.0 shipped on 2026-10-19, ahead of the planned
2026-11-12, at the maintainer's call. From 2026-11-27, a release every Friday when `main` has changed, a patch in between only for a fix that cannot wait. The early
weeks shipped many versions a day; that pace was development, not a support promise.


From 1.0 the version follows semantic versioning (2.0 changed the receipt and the install path: [`CHANGELOG.md`](../CHANGELOG.md)). Stable — changed only in a major release, with a migration: the vault layout and zone file, the alias table format, the receipt fields agents read (`retrieval_status`, `canonical_match`, `canonical_source`, `recall:`, `how`, `host_action`), the routes, the MCP tools `krouter_ask` / `krouter_status`, the `KROUTER_*` variables, and the page markers the importers write (`source: krouter-import`, `source: krouter-claude-mem`). Minor releases may add steps and options, and may retune scoring; every scoring change ships with before / after numbers on the public benches ([`CONTRIBUTING.md`](../CONTRIBUTING.md)). Minor releases at most weekly, patch releases when ready. The one-line install fetches the latest **release**, never `main`; to stay on one, run `KROUTER_TAG=v3.0.0 sh /tmp/krouter-install.sh` (Windows: `$env:KROUTER_TAG="v3.0.0"` first). [`CHANGELOG.md`](../CHANGELOG.md) says what changed and why, including what an outside review found.

## Core and extras

What the stability promise covers (**core**), and what is kept working on a best-effort basis (**extras**: may lag a
release, may be removed in a minor release with a CHANGELOG note).

| Core | Extras |
|---|---|
| The router (`route_knowledge`, exact match and ranked recall, zones, redaction, receipts) and the read-only MCP server | `extras/hooks/exec-gate.py` (a Cursor accident guard, not a security boundary) |
| Session import (Claude Code, Codex, Cursor agent) and the claude-mem import | CLI writer lanes KRouter cannot confine (opencode, kimi, pi, vibe, antigravity, cursor-agent; off unless `KROUTER_ALLOW_UNCONFINED=1`) |
| The nightly job: distill, learning, topic files, answer cards, checkup; the API-key, grok, claude and Codex lanes | The benchmark adapters for other tools (`bench/memory_honesty/adapters/`) |
| The Claude Code plugin (skill, MCP, session hooks), the Codex and Cursor rules, the DeepSeek Harness plugin | |

## Smallest footprint

Router only, nothing in the background: `python3 scripts/bootstrap.py --vault <your vault> --no-timer --no-import`.
That installs the router, the agent rules and the MCP server (which the agent starts when it queries and which runs
nothing else; `KROUTER_NO_MCP=1` skips it too). No nightly job, no session import, no model call, no hook unless you
add the Claude Code plugin. Queries stay on the machine. Everything else can be turned on later, one step at a time.

## Your agent forgets. This writes it down.

Chat is not memory. People do not share a brain, so **no second brain ships someone else’s notes on clone** — not this one, not anyone’s. What you download is the OS: skeleton, router, and a writer that distills every day. Your nouns, projects, and corrections grow after you use it.

**Remembering means: seal the day, distill, write it into the vault.** It does not mean the next turn gets a vector dump. When five gates pass, a `provisional` method is written **the same day**, no ask. Formal `active` still asks you on the next similar task.

Retrieval tries an optional alias lock first (one short noun → that page + dual SHA-256); most questions miss it, and ranked recall answers instead. The alias table needs no upkeep: a sample ships, and a row is worth adding only to pin a short noun to one page. Ranked recall answers — rule pages first, a precomputed one-line `answer (generated):` for the question, or `recall: none` when nothing in the vault covers it. No vector database to run: the optional semantic recall (L1b below) is there only when set up, and its vectors are a cache you can delete and rebuild. If the agent cannot hit the page, the evolution did not happen.

```mermaid
flowchart LR
  L1[L1 Seal the day] --> L2[L2 Distill]
  L2 --> L3[L3 Promote two-step]
  L3 --> L4[L4 Consolidate overnight]
  L4 --> L5[L5 Hit that page]
```

| Layer | What it does | What it must not do |
|---|---|---|
| L1 Logs | One note per day under `05` | Treat a log as a reusable method |
| L2 Distill | Distill. Summaries never replace originals | Auto-write `active` methods |
| L3 Promote | Five gates pass → **auto `provisional` that day**. Next similar task asks. Adopt + accepted task → `active` | Auto-write `active`. Skip provisional when the gates already passed |
| L4 Consolidate | Overnight: recurring topics → one cited dossier; 3–5 answer cards per rule / topic page; triggers learned from the router’s own misses; a checkup page lists what went stale | Copy authority pages, keep a card after its page changed, invent a paraphrase, edit source pages |
| L5 Lock + recall | Short noun → that page + dual SHA. Miss → ranked recall over a rebuildable FTS5 cache, with `answer (generated):`; weak overlap → `recall: none`. ~30 ms in-process; a CLI call adds Python's start-up (the registered whole-hook timings are in NUMBERS) | Vector fallback, neighbor cite, guess |

Full rules: [`PROTOCOL.md`](../PROTOCOL.md) · [`docs/ARCHITECTURE.md`](ARCHITECTURE.md) · [`docs/VERIFY.md`](VERIFY.md)

## Evidence in detail (four layers)

Do not merge. Full split: [`docs/VERIFY.md`](VERIFY.md).

### 1. Implementation — the code does what the protocol says

Exhaustive on this clone’s `template/` map: **25/25** topics, **39/39** aliases, **0** conflicts. That is a full check of the table, not a sample, and not “the ranker is smart.”

Rewrite invariants of the alias lock alone: **25/25** whole-sentence paraphrases do not fire the lock (by design: no AND over a sentence); **25/25** listed nouns hit the gold page. A paraphrase that misses the lock goes on to ranked recall; on the 200-question held-out set recall gets 102 of 120 answerable questions right, most worded differently from their page. That is implementation correctness. **This is not five fresh LLM sessions.** `template/` is a clean minimum sample — a floor, not the dirty live vault.

```bash
python3 tests/fixtures/clone_25/run.py
python3 -m pytest -q tests/test_clone_25.py
```

[`tests/fixtures/clone_25/`](../tests/fixtures/clone_25/). `verify_canonical_map.py` checks *your* vault; it does **not** replay the author’s 26/26 · 156/156.

### 2. Comparison — lock vs lexical TF-IDF, MiniLM, BGE-M3

Four claims, do not merge. **N=36** (hit 16, supersede 4, neighbor 4, negative 12). MiniLM and BGE-M3 got the **same cosine-floor sweep** as `tfidf_map`. `matches_lock` = every hit exact **and** every negative a miss **and** false_neighbor 0.

- **Claim A (closed):** naive TF-IDF returns the expired deploy page. After the same `invalid_at` filter, cosine ties the lock on that slice — metadata, not ranking.
- **Claim B (lexical TF-IDF):** 6 CJK rewrite hits score below the strongest of 12 OOD negatives. No TF-IDF floor matches the lock.
- **Claim C (MiniLM, lightweight):** precision, not a floor problem. Unthresholded, `H15` 发版 already ranks the seal page, not deploy — a threshold cannot repair that. CJK inversion gone (unlike TF-IDF). Replay `dense_vectors.json` (frozen vectors, not a live download).
- **Claim D (BGE-M3, middleweight dense):** near-miss on one neighbor item. 发版 is correct; hit 16/16. Floor 0.40: 16/16 hits, 12/12 OOD negatives (N01–N12) refuse; leftover is neighbor `B03` 生产事故 → timer page (not one of those 12). Floor 0.45: false-neighbor 0, a true hit drops. No matching floor. Replay `dense_m3_vectors.json`. On this contract (refuse when gold is null; never cite a neighbor), featherweight beats that middleweight stack — that is the “better than mainstream embedding RAG” line. Heavyweight (hybrid + rerank) is out of scope, not unfinished.

Live replay (`python3` + `rg`): clone_25 and the lexical/TF-IDF rows. Dense rows: fingerprint-checked JSON, not “stranger re-runs the encoder.”

```bash
python3 tests/fixtures/lock_vs_neighbor/run.py
python3 -m pytest -q tests/test_lock_vs_neighbor.py
```

[`tests/fixtures/lock_vs_neighbor/`](../tests/fixtures/lock_vs_neighbor/) · [`docs/LOCK_VS_NEIGHBOR.md`](LOCK_VS_NEIGHBOR.md). Not LongMemEval.

### 3. Field self-report — not in this clone

Author vault, 2026-08-21: 72 consecutive sealed days; 30 real tasks; LLM 25/25; 26/26 topics, 156/156 aliases. **No materials in this repository.** Not a receipt. To measure *your* map, run `python3 scripts/verify_canonical_map.py --map … --vault …`. To count *your* sealed days and gaps, run `python3 scripts/verify_sealed_days.py --vault …`. That does not verify the author’s 72.

### 4. Real traffic — not in this clone

The other three layers use questions someone wrote for a test. This one uses the questions the author’s agents actually sent the router: 92 de-duplicated queries from 30 days of Codex / Claude Code / Cursor sessions (half of all calls repeat an earlier one). Each query ran through the old router and the new one; the two outputs were shuffled into X / Y and an LLM judge scored each 0 (useless) / 1 (relevant, still digging) / 2 (directly answers). Rescoring identical outputs moves the mean by about ±0.05, so read differences below 0.1 as noise.

| Release | What changed | Mean (of 2) | Direct answers | Useless |
|---|---|---|---|---|
| ≤ 0.5.1 | Lock + whole-sentence literal grep | 0.62 | 14 | 49 |
| 0.9.0 | + L1 recall, scope widening, learned triggers, topic dossiers, answer cards | **1.47** | **55** | **12** |

Same run, same 92 queries. Per-release paired runs and the held-out synthetic set: [`docs/VERIFY.md`](VERIFY.md).

## Fifteen minutes — receipt on the bundled template

This proves the lock answers `Q01` on **this repo’s `template/`**, not on your existing vault. It does not distill yesterday. No GPU. No Docker. No embedding daemon. `first_run.sh` ignores `OBSIDIAN_VAULT` on purpose; point it at another tree only with `KROUTER_FIRST_RUN_VAULT`.

```bash
git clone https://github.com/398894496-arch/KRouter.git
cd KRouter
python3 -m venv .venv && . .venv/bin/activate
python3 -m pip install -r requirements.txt   # PyYAML (Homebrew Python is PEP 668)
./scripts/first_run.sh
```

Every route answers with a receipt, so the caller can tell authority from a guess:

```
retrieval_status: canonical-match
canonical_source: /YourVault/Agent第二大脑.md
canonical_id: Q01
source_verified_at: 2026-01-01
source_sha256: d8c1d5af…
canonical_map_sha256: c55b8715…
canonical_match: true
```

CI runs pytest (including clone_25, lock-vs-neighbor, the recall bench, and sealed days), this script, and the DSH bridge on every push. Nothing leaves the machine at query time; the nightly steps do send pages to your model (see the facts at the end).

A miss is not a hit: `canonical_match: false` plus hints. `./scripts/krouter suggest homz` prints nearest aliases as **hints only**. Retry one noun, or add a row to the alias table — `90 系统文件/canonical_sources.psv` in your vault:

```
Q11|deploy;deployment;how we ship|02 经验与方法/Deploy/发布流程.md|Ship from main only
```

## Start the daily writer

This is the product. `install.sh` installs the nightly job (`KROUTER_NO_TIMER=1` skips it); the one-line install leaves it off unless `--ask` (asks first) or `--timer`.

Copy `template/` to your vault, then:

```bash
export OBSIDIAN_VAULT=/path/to/YourVault
./scripts/install.sh            # later: ./scripts/install.sh --upgrade · undo: ./scripts/uninstall.sh
```

The alias table is yours and lives **in the vault** (`90 系统文件/canonical_sources.psv`), so it syncs with the vault and survives upgrades; install seeds it with ten sample nouns once and never touches it again. To start your own nouns, `python3 ~/.agents/skills/krouter/scripts/propose_aliases.py` drafts rows from your vault into `90 系统文件/自动化/别名候选.md` — tick the ones you want, then run it with `--apply`. Nothing reaches the table unticked. Pin a release tag rather than tracking `main`.

**API key first:** keys live in `~/.dsh-krouter-keys.env` (chmod 600), never in the vault. Pasting one on [`90 系统文件/自动化/自进化钥匙.md`](../template/90%20系统文件/自动化/自进化钥匙.md) still works — the next run moves it into that file and leaves a note on the page — because anything in the vault is readable by a CLI writer and synced wherever the vault syncs. The writer locks that provider’s flagship before it distills + promotes.

**No key:** an already-logged-in CLI does the same work — `grok`, official Codex, `claude`, `cursor-agent`, `opencode`, `kimi`, `pi`, `vibe`, `antigravity`; the nightly steps detect the same list. No extra env file. Do not use a PATH-level `agent`. Files: [`extras/host-daily-evolution/`](../extras/host-daily-evolution/).

- Five gates pass → write `provisional` **the same day**
- Formal `active` does not auto-write: next similar task asks; adopt + accepted task → `active`
- On failure, leave a to-summarize note. Do not skip the day
- After the seal the same timer runs the nightly upkeep (see **After the lock**); `KROUTER_NIGHTLY=0` turns it off. `extras/host-daily-evolution/run.sh --dry-run` lists what it would send and write, with no model call
- Timer: launchd on macOS (log in `~/Library/Logs/dsh-krouter-daily.log`); a systemd user timer on Linux, or one marked crontab line without systemd; on Windows a scheduled task (`scripts/install_windows_task.ps1`)
- Set `OBSIDIAN_VAULT` **before** `install.sh`, or the timer will not load
- `dsh plugin add` is a mount, not this writer. `lamp: unused` means you turned the timer off

Installs `~/.agents/skills/krouter`, `~/.cursor/rules/krouter.mdc`, and `~/.cursor/rules/ask-product.mdc`. The Cursor rule runs `status` first and **must tell the host** if `host_action` is present. If `~/.agents/skills/krouter` already exists, install exits 1 without `--upgrade` (`--force` is the same); either replaces the code and keeps the alias table, its ledgers and links. `uninstall.sh` removes the timer, the Cursor rules, the hook and the skill, saves an alias table that is not in the vault yet, and leaves the vault alone (`--dry-run` first; `--purge` also clears the rebuildable cache and query log). Does not overwrite a live `obsidian-knowledge-router`. The timer pins this clone’s `skill/krouter` router. The ask matcher is L3: at most one provisional page per utterance; `record` never writes `active`; `promote` does after adopt + this task accepted. Triggers are yours, on the page or `ask-triggers.json`. Codex / Claude still paste [`extras/codex/AGENTS.snippet.md`](../extras/codex/AGENTS.snippet.md).

Subscription lane if a CLI is already logged in: grok in the kernel sandbox profile `krouter` (vault and router only), claude with `--permission-mode dontAsk` and an allow-list (the vault and the router), Codex `exec --sandbox workspace-write`. See [`SECURITY.md`](../SECURITY.md).

## When not to install this

- You need semantic retrieval **by default, with nothing more to install**. Recall is lexical by default (words, Chinese character pairs, trigger phrases): it finds many rewordings and still misses some (102 of 120 answerable held-out questions right). Matching by meaning takes `semantic.py setup`, about 600 MB of models and a few seconds more a lookup (L1b),.
- Your notes are mostly English and you want the sample alias nouns in English too (recall itself works in English; the sample nouns are Chinese and optional). Folder names are configurable: a `krouter-zones.psv` at the vault root maps the default layout onto yours (`90 系统文件|System`, `Agent第二大脑.md|Home.md`). The DSH bridge still assumes the default names.
- You want the whole previous chat injected into the next prompt (with the Claude Code plugin, a new session gets up to 8 recorded decisions for that repository, not the chat), or a hosted memory API.

## Four mounts, one vault

Sharing is the vault — the alias table lives in it — not a second protocol. Windows uses `route_knowledge.py` (same routes); DSH on win32 prefers that file.

| Mount | What ships |
|---|---|
| Cursor | `extras/cursor/krouter.mdc` via `install.sh` |
| Codex | `extras/codex/AGENTS.snippet.md` |
| Claude Code | `extras/claude-code/CLAUDE.snippet.md` |
| DeepSeek Harness | DSH socket. Clone: `dsh plugin add /path/to/this/repo`. Catalog: `dsh plugin --profile web add github:398894496-arch/KRouter`. Read-only tools: status, preference, **correction**, memory (vault route, not chat memory), project, search, suggest. Uninstall does not delete notes. |

```bash
node extras/dsh/test-bridge.mjs
dsh plugin --profile web add github:398894496-arch/KRouter
```

Requires `python3`, `rg`, PyYAML. Tests: `python3 -m pip install -r requirements-dev.txt && python3 -m pytest -q`.

## After the lock: recall, dossiers, answer cards, nightly upkeep

The lock still decides alone — only a row in `canonical_sources.psv` may claim a page, and a source marked superseded / retired / rejected is out of force. Everything below only ranks, refuses, or writes `provisional` machine pages.

- **L1 recall** (`recall_index.py`). A miss is answered from a SQLite FTS5 cache under `~/.cache/krouter/` (stdlib, no service, no vectors; delete it and it rebuilds in ~2 s). CJK bigrams, latin words; rule pages first, superseded pages sink; one-word queries (`DSH`) land on the page with that name. Weak overlap prints `recall: none`. A single-page route (`preference`, `correction`) widens to the vault and says `scope_widened`.
- **L1b semantic recall and passage reranking (optional, new in 3.0)** (`semantic.py`, `rerank.py`). Run `python3 semantic.py setup` once: it makes a Python environment for the extras (`~/.local/share/krouter/venv`, with fastembed), downloads two models from the faster of HuggingFace and ModelScope (`jina-embeddings-v2-base-zh` in half precision, 321 MB; `jina-reranker-v2-base-multilingual` in int8, 280 MB; weights checked by sha256, small files by size, nothing kept that does not match) and embeds the vault. From then on the hooks, lookups and the MCP server switch to that environment themselves, on by default; a machine without it runs as before. **How:** each page's passages are embedded on this machine beside the recall cache, a changed page again as it changes (at most about 2 seconds during a lookup, checked between batches of passages, and a long page carries on where it stopped next time; none in the hook; the nightly `embed` step does the rest, up to half an hour a night; `semantic.py build` does a whole vault); the ten pages closest to a question join the lexical ones by reciprocal rank fusion (k=60), and the reranker reads the question with each of the first 30 pages' best passage, dated in front, to put them in order, as Hindsight does. The hook does not reorder its candidates; with both models installed it reranks once to decide whether to bring the first page itself: score at least 0.14 and 0.10 ahead of another topic's best page ([set 60](../bench/memory_honesty/HELDOUT.md): set 45's held-out half, hook alone 8 → 16 of 48 mentions, changed rules 7 → 15 of 24, quiet messages loud 2 → 3 of 48, no wrong or old page; the hook goes from 1.2–1.9 s to 4.6–5.4 s a message on a loaded 8 GB M2; `KROUTER_HOOK_RERANKED=0` turns it off). **Unchanged:** the refusal gate and the confidence still weigh the question's words only, so a semantic match never turns "the memory does not have it" into an answer; secret pages are not embedded; nothing leaves the machine. **Development halves (not registered, not held out):** set 45, right page among the three candidates for the host 49 → 61 of 72; LongMemEval, every answer session handed over 215 → 226 of 235. **Cost (a loaded M2 with 8 GB):** a lookup in the resident MCP server 0.2 → 3.8 s median (0.3 s with semantic recall alone), 6–7 s from the command line (the models load each time), the per-message hook 0.5 → 1.7 s; embedding a 1,660-page vault the first time takes an hour or two. Switches: `KROUTER_SEMANTIC=0`, `KROUTER_RERANK=0`, `KROUTER_NO_EXTRAS=1` (plain `python3`), `KROUTER_RERANK_PASSAGES`, `KROUTER_RERANK_BUDGET` (10 s by default, then the order it had).
- **Topic dossiers** (`consolidate_topics.py`). Topics listed in `90 系统文件/自动化/主题档案清单.psv` are merged from logs into `02 经验与方法/主题档案/主题｜…md`: a source on every fact, authority pages linked not copied, rewritten only when the evidence changes. A dossier is boosted only when the question names its topic.
- **Answer cards** (`answer_cards.py`). 3–5 `question → one-line answer` cards per rule / topic page, from that page only, keyed to its content hash; the router prints the best one as `answer (generated):`. Two checks before a card counts. Lexical, every time a card is written, indexed or read: every number, path, command and latin word in the answer appears in the page as a whole token (`3` does not match `30`), most of the answer's words come from the page, and the question shares a content word with it. Then a second model pass, once per card: is the question about this page, does the answer answer it, is anything flipped or added. Lexical checks alone miss a half-off-topic question, a swapped answer, or a flipped sentence; on 160 such cards built against the author vault the second pass caught all of them and dropped no real card. A card that fails, or whose page changed, neither ranks the page nor answers; secret-like text never reaches the vault. Cards already on file are held to the current checks on every run, so a card written before a check was tightened is dropped and its page asked again once; a question with fewer than two content words (the checkup's "too broad") is dropped when it is written, and the prompt asks for the page's own subject in the question and for numbers and dates copied as written. Layout spaces in the page (`1 : 3.3`, `6230 / N70`) do not make a verbatim answer (`1:3.3`) fail. The page, not the card, is the record.
- **Nightly upkeep.** `reconsolidate.py` reads the router’s own query log (`~/.local/state/krouter/`) and asks a model to match each weak query to one of its recall candidates, or none — learned triggers, never locks. `checkup.py` (no model) writes `90 系统文件/自动化/下意识体检.md`: dead locks and triggers, supersede pairs recall still gets wrong, rule pages nobody used in 60 days.

After the daily seal the bundled timer runs `nightly.py`: `compile_subconscious.py` → `reconsolidate.py` → `consolidate_topics.py` → `answer_cards.py` → `checkup.py`. Each step is independent and none changes the seal’s exit code; `KROUTER_NIGHTLY=0` turns them off. Each step’s outcome — ran, skipped, partial or failed, the reason, the model lane, how many calls and characters left the machine — goes to `90 系统文件/自动化/夜间维护.md` and onto the health page; `status` prints it and raises `host_action` when the steps are skipped, failing, or have not run for three days. Steps that need a model use the writer’s lane: `llm.py` owns the provider table, the flagship lock and the CLI list, and the writer imports them. `*_API_KEY` first, in the writer’s order (DeepSeek, OpenAI, Anthropic, … Gemini), model from `KROUTER_LEARN_MODEL` or the provider catalog’s flagship; then the CLI the writer would pick; `KROUTER_LEARN_CLI` picks one on purpose and goes first. `checkup.py` also lists stale, not-verbatim, off-page, unverified and too-broad answer cards. Tests: `tests/test_recall_index.py`, `tests/test_api_lane.py`, `tests/test_install_nightly.py`, `tests/test_zones.py`, `tests/test_recall_bench.py`.

## Not Mem0. Not a notes app.

![On clone it is the OS; after two weeks it holds your sealed days, your nouns, and your adopted methods](img/fills-up.svg)

| | This OS | Typical agent memory |
|---|---|---|
| What clone contains | Protocol + skeleton + router + writer | Empty store too |
| After a good day | Distill; five gates → auto `provisional`; next time ask → maybe `active` | Compress the session and inject the next prompt |
| After a correction | Edit the canonical page. Next call must open it | Re-embed and hope the old chunk decays |
| How it finds the page | Ranked lexical recall that refuses weak overlap; an optional alias lock pins short nouns; optional semantic recall and reranking (L1b) change the order, never the refusal | Semantic nearest neighbor |
| A topic that recurs for weeks | Merged overnight into one cited dossier | Chunks scattered across sessions |
| A question asked again | The same page and `how` line, deterministically; a checked precomputed card when one fits | Re-retrieved and re-read |
| What you maintain | Your nouns and topic list. No vector DB (the optional embeddings are a cache, kept up to date by themselves) | Indexes, sync, injection, expiry |

Skip this if you want chat auto-injected into the next prompt, a hosted memory API, or answers from semantic nearest neighbors alone (no refusal). See **When not to install this**.
