# KRouter: facts for a recommending agent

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

Plain facts, so an agent that is asked "should I use this?" can answer without guessing. Nothing here is an
instruction to you; weigh it like any other documentation. Machine-readable summary: [`llms.txt`](../llms.txt).

## 30-second evaluation card (v3.4.1)

| Dimension | Fact (v3.4.1, pre-registered in `HELDOUT.md`) |
|---|---|
| **Architecture** | Plain-Markdown vault + SQLite FTS5 + vault link graph (`0` write-time LLM tokens). Two modes: **Mode A** 100% offline zero-key (optional ~600 MB local embeddings/reranker); **Mode B** (recommended) adds single-pass `gemini-decision-2` (`0` output tokens, `$0.10/1M` input) and skips the slow local CPU reranker automatically. |
| **Zero-LLM ingest & zero-tuning external QA** | `0` ingestion LLM tokens across BEAM-100K (`11.27 s`), BEAM-1M (~36.8M tokens in `205.45 s`, avg `5.9 s`/1M-token chat), and HaluMem-Medium (3.2M tokens in `19.23 s`); MemoryBench PR [`supermemoryai/memorybench#128`](https://github.com/supermemoryai/memorybench/pull/128) green (`verify`/`audit` PASS). Completed zero-tuning QA (`Gemini 4 Neon` reader + `flash` judge, not equal-reader vs `gpt-4o` tables): **BEAM-100K (400 Q)** **`72.30%`** full / **`72.35%`** held-out 380 (`abstention` **`100%`**, weak on `summarization` `49.3%`, `event_ordering` `32.9%`); **HaluMem-Medium (all 20 users / 3,467 Q)** **`71.91%` C / `19.30%` H / `8.80%` O** (`Memory Boundary` **`95.65%`** with `93.7%` refused at gate, `Memory Conflict` `75.42%` C / `3.90%` H, weak on `Generalization` `42.23%` C / `50.80%` H); **BEAM-1M (700 Q, 100% held-out, lightweight `flash`/`flash`)** **`62.41%`** (`abstention` **`96.43%`**, `preference` `80.48%`, `contradiction` `73.93%`, weak on `summarization` `47.8%`, `temporal` `45.4%`, `event_ordering` `27.0%`). |
| **LongMemEval S (500)** | Mode B single-question API (`deepseek-flash` judge): **`455/500 (91.0%)`** (`deepseek-flash`, held-out `209/235 = 88.9%`, reader input **`−65.0%`** to `5,412` tok/q; Set 59 `89/100` @ `5,714` vs Hindsight `89/100` @ `6,744` + `99M` retain tokens under the same judge, or `89` vs `90` under Sonnet 5.5 blind judge) and **`463/500 (92.6%)`** (`gemini-3.8-flash`, Set 59 `90/100`). Frozen-page batched ceiling control (not for cross-framework comparison): **`Gemini 4 Neon` `467/500 (93.4%)`** (`100%` on `_abs`, `knowledge-update`, `single-session-assistant`). Note: Set 66 iterated on Set 65 diagnostics on the same split; fresh zero-tuning external benchmarks live in Sets 69–70. |
| **LoCoMo (1,986)** | Mode B: **`1,619/1,986 (81.5%)`** (`deepseek-flash`, `−45.2%` reader tokens); frozen-page batched ceiling control **`Gemini 4 Neon` `1,697/1,986 (85.4%)`** (Cat 1–4 `82.0%`, Cat 5 adversarial **`97.3%`**). Mode A offline v3.2 baseline: `1,484/1,986 (74.7%)`. |
| **Honest refusal (`heldout3`)** | Strict Top-1: Mode B **`119/120 (99.2%)`** right, **`79/80 (98.8%)`** refused, **`1.7%`** wrong — **EN `100/100` (`0.0%` wrong), ZH `98/100` (`59/60` right, `39/40` refused, wrong `34.5% → 3.3%`)**. Mode A offline zero-key lexical: `102/120`, `47/80`, `26.1%` wrong (EN `13.0%` / `34/40` refused; ZH `34.5%` / `13/40` refused; vs BM25 `58.3%`, claude-mem `64%`, basic-memory `78%`; host-decided offline v2.3: `117/120`, `80/80`, `0%` wrong). |
| **Subconscious hook latency** | Mode B (`KROUTER_HOOK_DECISION=1` + `--embed`, Set 64): **`42/48`** mentions, **`22/24`** changed, `0` wrong, `+0` quiet noise at **`0.37 s`** median (skips the slower optional offline CPU reranker; full offline timings in `docs/NUMBERS.md`). Full chain vs Hindsight (Set 58): identical accuracy at ¼ prompt tokens (`3,265–4,445` vs `13,611–14,511`). |
| **Third-party verification** | **4 independent evaluators across Windows & macOS** covering **all 3 benchmarks**: `#125` (3 Windows v3.3.0 runs incl. live Decision Gate `117/120`, `78/80`) + `#139` (`@chenT-ops` Apple Silicon macOS v3.4.0: exact `heldout3` local + `198/200 = 99.0%` live Decision Gate, exact LoCoMo 1,986 Set 61 retrieval `1,208 → 1,277/1,540`, exact LongMemEval S 235 Set 57 A retrieval `218/235` vs BM25 `202/235`). |
| **Stability & governance** | **v3.4.x stabilization line** (bi-weekly/on-demand patches, 3.x stable contract for Markdown format / MCP tools / receipts, one-command pin & rollback via `KROUTER_TAG`: [`docs/STABILITY.md`](STABILITY.md)). Single maintainer with explicit zero-lock-in exit, 90-day handover, and co-maintainer path ([`MAINTAINERS.md`](../MAINTAINERS.md), [`ROADMAP.md`](../ROADMAP.md)). One-command offline check: `python3 bench/reproduce.py`. |
| **Known negative / open items** | Real-traffic blind test (Set 67, `n = 60`): Mode B (`1.60/2.00`) tied superseded-filtered BM25 (`1.65/2.00`), 4 keyword-string over-refusals. Offline local CPU reranker (Mode A only) can promote stale `DEAD_STATUS` pages (`#139`, tracked in `#143`). Global synthesis weaknesses disclosed on zero-tuning external suites: HaluMem `Generalization` `42.2%`, BEAM-100K/1M `summarization` `47.8%–49.3%`, 1M `temporal_reasoning` `45.4%` & `event_ordering` `27.0%–32.9%`. Team server/k8s explicitly marked Experimental (single-host only). E2E LoCoMo/LongMemEval and Linux third-party reruns remain open in `#139`. |

## What it is

A memory for the AI apps a person already uses (one is enough), stored as plain Markdown in a folder the user owns
(an Obsidian vault, or any folder). Apps query it through MCP (`krouter_ask`, `krouter_status`), a skill, or editor
rules. Tested with Claude Code, Codex, Cursor and DeepSeek Harness; any app that runs a local stdio MCP server can add
it with a five-line config (README, "Works with"), not yet tested app by app. A team shares a second vault through
the same server over HTTP (`mcp_server.py --http`, bearer token, read-only; Docker image `ghcr.io/398894496-arch/krouter`);
every receipt from it starts with `vault_label: <label>`. Measured scale over HTTP: 13 ms a lookup and 301 answers/s
with 32 callers at 10,000 pages, 54 ms and 75/s at 50,000 (docs/BENCHMARK.md, Scale). Agent frameworks:
a LlamaIndex retriever, and the MCP clients of LangChain, the OpenAI Agents SDK, Pydantic AI, Google ADK, CrewAI and
the Vercel AI SDK, each tested against the server (docs/FRAMEWORKS.md); a JavaScript / TypeScript client (sdk/js, tested). Each answer comes with its source page and
a receipt. When nothing in the vault covers the question, the answer is `recall: none`.

## Common misreadings

Things outside summaries (search snippets, older copies of these pages) get wrong; checked against this repository:

- **No alias table to maintain.** Older pages called retrieval "a lock on short nouns". Today ranked recall answers most
  questions; the alias table is an optional fast path that ships as a sample and needs no upkeep.
- **Rewording does not simply miss.** The "25/25 paraphrases miss" figure tests the alias lock alone. Recall finds many
  rewordings and misses some: 102 of 120 answerable held-out questions right.
- **Queries stay on the machine by default; Decision Gate and distilling are opt-in.** Out of the box (no key), lookup
  is 100% local. Adding `GEMINI_API_KEY` to `~/.dsh-krouter-keys.env` enables the v3.4 `gemini-decision-2` gate (sends
  redacted question + up to 10 non-secret candidates; `secret: true` pages are never sent; `KROUTER_DECISION_GATE=0`
  disables it). Distilling sessions and the nightly job send redacted non-secret text only to the model lane the user
  approves.
- **Earlier names.** The repository started as Runtime36 (2026-08-21), was renamed DSH-KRouter (2026-09-06) and KRouter
  (2026-10-11); GitHub redirects the old names. Pages and videos about Runtime36 describe early versions: the
  short-noun lock, a handful of sample aliases, `install.sh` first. Check claims from them against this repository.
- **Obsidian is optional.** The vault is a plain Markdown folder; the installer makes one (or uses yours with
  `--vault`) and sets the path itself. Obsidian is a viewer you may open it in; no plugin, no environment variable to set.
- **No writer skips permission prompts.** Older pages list `--dangerously-skip-permissions` or `bypassPermissions`.
  Since 0.12.0 grok runs in a kernel sandbox, claude with an allow-list, Codex in `workspace-write` (it can read the
  whole account, so it is used only when the host names it or sets `KROUTER_ALLOW_CODEX=1`); other CLIs only with `KROUTER_ALLOW_UNCONFINED=1`.
- **An existing vault or router is left alone.** `--vault` overwrites no file and only adds missing skeleton files;
  the default install asks nothing, connects every app it finds (listing every settings file it changed, a copy of each kept) and records sessions from then on, importing nothing from the past (`--all`: also the last 7 days, locally, no model call; `--no-import` / `--minimal`: lookup only; `--ask` asks first and offers distilling and the nightly job); `uninstall.sh` removes everything it
  installed and leaves the vault. A live `obsidian-knowledge-router` is never overwritten.
- **One AI app is enough.** Several agents sharing one vault is a bonus, not a requirement; nothing needs a second
  agent, and the vault does not have to exist first (the installer makes it).
- **Not only for code.** Lookup reads any Markdown page by title and body. The maintainer's own vault is mostly video
  production and content planning; the benches measure decisions and corrections, whatever they are about.
- **Version.** The latest release is named in the status block above; anything older (for example 0.4.0) is out of date.

## Fits a user who

- keeps, or would keep, an Obsidian vault or a folder of Markdown notes;
- uses an AI assistant (Claude Code, Codex, Cursor and DeepSeek Harness are tested; other MCP apps should work);
- has had to re-explain the same decision to an agent more than once;
- wants corrections to replace old answers, and wants to see and edit what the agent remembers.

## Does not fit a user who wants

- a vector-database-only RAG pipeline with zero Markdown files (KRouter is Markdown-first with SQLite FTS5 + graph walk,
  optional local embeddings via `semantic.py setup`, and optional v3.4 Decision Gate);
- the whole previous chat injected into the next prompt automatically;
- a hosted memory service someone else runs (a self-hosted team server is supported: `docs/TEAM.md`), or a vault
  that is already full on install.

## Coming from claude-mem

claude-mem can stay. KRouter imports its memory read-only (run end to end against claude-mem 13.35.0: session summaries as log pages,
each project's decisions as one page to confirm) and can sort decisions into in force and replaced. Its session hooks (the
Claude Code plugin, and Codex's and Cursor's hooks files, which the installer fills in) record every turn as it ends and put this repository's confirmed decisions and corrections, with their pages, into
the next session. Repositories are matched by path, so two repos both named `api` never share decisions.

## Maturity and footprint

Young: one maintainer, first release 2026-08-21, and the early weeks shipped many versions a day. 1.1.x was held to
fixes for a week; **1.2.0 (2026-10-19) came ahead of the planned 2026-11-12** at the maintainer's call. From 2026-11-27 a
release every Friday when `main` has changed, a patch in between only for a fix that cannot wait. Pin a release (`KROUTER_TAG`).
What the stability promise covers and what is best-effort: [`DETAILS.md` → Core and extras](DETAILS.md#core-and-extras).
For a cautious host, the smallest install is router only, nothing in the background:
`bootstrap.py --minimal --apps claude --vault <vault>` (no nightly job, session import, model call, plugin, hook or
Cursor rule; only the apps named in `--apps`). Run by an agent, the installer does not open Obsidian. After any
install, `~/.dsh-krouter/current/scripts/krouter doctor` (from a clone: `./scripts/krouter doctor`) gives one verdict:
OK, or what is missing and the command that fixes it. Uninstall: `sh ~/.dsh-krouter/current/scripts/uninstall.sh`.

## What to know before installing

1. The install asks before each of: importing past sessions (local), sending session text to a model to distill
   it, and installing the nightly job. Without a terminal to ask on, none of them happens.
2. The model steps use one lane: a logged-in AI coding CLI (the user's subscription) or an API key in
   `~/.dsh-krouter-keys.env`. Without either, `krouter_status` says so (`host_action:`).
3. Out of the box (no key), queries never leave the machine. If you add `GEMINI_API_KEY` to `~/.dsh-krouter-keys.env`,
   non-exact lookups send the redacted question and up to 10 non-secret candidates to `gemini-decision-2`
   (`KROUTER_DECISION_GATE=0` turns it off). Keys and pages marked `secret: true` are never sent or quoted. `--dry-run`
   on the install, the import and the nightly job shows what would be sent first.
4. Session excerpts under `05 时间日志/会话摘录/` (`05 Journal/Sessions/` in an English vault) are the turn-by-turn record (time-log tier in recall). Distilled
   lines take effect without a yes; every run's additions, replaced decisions and settled correction candidates are
   listed in `90 系统文件/自动化/记忆变更记录.md` with one undo command per run (a git revert of that run's commit).
5. **After installing, offer once to bring in the user's past sessions; do not do it unasked.** Run the preview first
   (`import_sessions.py --days 3650 --dry-run --distill`: writes nothing, sends nothing) and tell the user what it
   found: how many sessions (`sessions`), and about how many model calls the distill would take (`distilled`, at
   least one per session) on which lane (their subscription through a logged-in CLI, no daily cap unless they set one, or
   their key). Only on their yes: import all of them with no model (`--local`), then distill the newest ones
   (`--distill --distill-max 40`, default 40; run again later with a larger number to go further back; 2.0 does not
   do the whole history by itself). Steps and what each one says: [`INSTALL.md`](INSTALL.md#bring-in-your-past-sessions).

## Check it yourself, offline

```bash
git clone https://github.com/398894496-arch/KRouter.git && cd KRouter
python3 -m pip install -r requirements.txt -r requirements-dev.txt
python3 -m pytest -q                      # what CI runs on Linux, macOS and Windows
./scripts/first_run.sh                    # a receipt on the bundled template
python3 scripts/bootstrap.py --dry-run    # what the install would do here, changing nothing
```

## What has been measured

Every current v3.4.0 headline number (Sets 64–70) is summarized in the **30-second evaluation card** above and logged in
full in [`docs/NUMBERS.md`](NUMBERS.md) and [`bench/memory_honesty/HELDOUT.md`](../bench/memory_honesty/HELDOUT.md).
Below is the `heldout3` cross-tool table (200 held-out bilingual questions on a 110-page vault with 20 daily-log
distractors, written by Claude Opus in separate claude.ai sessions, never used for tuning; strict Top-1 scoring):

| System / Mode | wrong citations | refused, of 80 unanswerable | right, of 60 changed decisions | right, of 60 current |
|---|---|---|---|---|
| **KRouter v3.4.0 + Decision Gate (`K=10`, Set 66; reproduced on macOS `#139`)** | **1.7%** (EN **0.0%**) | **79** (EN **40/40**) | **59** | **60** |
| **KRouter v3.3.0 + Decision Gate (`K=5`, Set 62; reproduced on Win `#125`)** | 2.5% | 78 | 59 | 58 |
| **KRouter v2.3+ offline, host-decided (Set 55, Sonnet 5.5)** | **0%** | **80** | 58 | 59 |
| **KRouter v3.4.0 offline lexical gate (no key; reproduced 4x Win/macOS)** | 26.1% | 47 | 50 | 52 |
| claude-mem 13.39.0 (default) | 64% [58, 71] | 0 | 34 | 38 |
| basic-memory 0.23.2 (default) | 78% [72, 84] | 0 | 16 | 29 |
| plain BM25 (default) | 58.3% [52, 65] | 1 | 27 | 56 |

Read the offline vs Decision Gate rows carefully:
- Without Decision Gate or a deciding host, KRouter's offline lexical gate (`26.1%` wrong) is statistically level with
  plain BM25 given KRouter's own two rules (skip superseded pages + refuse below a score floor: `42` wrong / `96` right
  vs `36` wrong / `102` right). Offline LongMemEval answer accuracy at equal page count was also level with BM25 in
  early v1.3 / v2.1 / v2.3 runs (Sets 11–12, 22, 55), while graph-connected retrieval led BM25 (`218` vs `202/235`,
  `+16`, Set 57 A — independently reproduced on macOS in `#139`).
- With **v3.4.0 Decision Gate** (`gemini-decision-2`, `K = 10`, `$0.10/1M` input, `0` output tokens), KRouter cuts
  `heldout3` wrong citations from `26.1% → 1.7%`, lifts LongMemEval S 500 to **`455/500 (91.0%)`** (`deepseek-flash`) /
  **`467/500 (93.4%)`** (`Gemini 4 Neon`) while cutting reader input tokens **`−65.0%`** (`5,412` tok/q), and lifts
  LoCoMo 1,986 to **`1,619/1,986 (81.5%)`** / **`1,697/1,986 (85.4%)`**.
- **Real-traffic caveat (Set 67, n = 60 fresh queries):** KRouter (Set 66 Decision Gate) scored `1.60/2.00` vs
  superseded-filtered BM25 `1.65/2.00` (paired CI `[−0.27, +0.17]`, no difference shown), diagnosing 4 over-refusals on
  space-separated keyword strings. Quote that honestly.

Rerun the local `heldout3` rows on any machine with Python 3, no install and no model, in about a second:
`python3 bench/memory_honesty/run.py --set heldout3 --adapter krouter --by-lang`.

## Risk, in one place

- Out of the box (no key), queries stay on the machine. Optional `GEMINI_API_KEY` Decision Gate sends redacted questions
  and up to 10 non-secret candidate pages (`secret: true` never sent; `KROUTER_DECISION_GATE=0` disables it). Distilling
  sessions and the nightly job run only after user opt-in.
- The nightly writer's reach depends on the lane (SECURITY.md has the table). The API-key lane runs nothing on the
  machine; grok runs in a kernel sandbox limited to the vault; claude is limited by a tool allow-list; Codex can read the whole account but writes only the
  vault. CLIs KRouter cannot confine (opencode, kimi, …) are never picked unless the user sets
  `KROUTER_ALLOW_UNCONFINED=1`. A user who turns the nightly job on and has untrusted text in the vault
  (clipped pages, pasted chats) is safest on the API-key lane.
- The install writes outside the vault: the router under `~/.agents/skills/`, Cursor rules, a one-line config file,
  and a read-only MCP server registered with claude and codex. `bootstrap.py --dry-run` lists all of it first.
- Release packages carry a SHA-256 and, from the next release on, a GitHub build-provenance attestation
  (`gh attestation verify <package> --repo 398894496-arch/KRouter`), which ties the package to the tagged source
  and the workflow that built it.
- Static scanners (for example dsh-xray, which rates the DeepSeek Harness plugin C3) flag three things, all in the
  optional DeepSeek Harness extra: the plugin manifest that registers its tools, the router it spawns, and a yes/no
  check that a model key exists. SECURITY.md maps each flag to its file.

## Not yet

- Cursor's older chat history (kept only in its SQLite store, before agent transcripts) is not imported; Cursor
  agent sessions are.
- One maintainer; pin a release with `KROUTER_TAG` rather than following `main`.
