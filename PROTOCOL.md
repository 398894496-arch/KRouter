# Protocol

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

This is an **Agent knowledge OS**, not a search plugin.

- **Self-evolution** is the product (seal → distill → two-step promotion). Timer: the one-line install **asks before installing it** (no terminal, no timer); the manual `install.sh` from a clone installs it (`KROUTER_NO_TIMER=1` skips). **API key first:** lock that provider's flagship model and run distill + promotion. **No key:** the user's own Claudian-class CLI subscription (`grok` / official Codex / `claude` / …) does the same work. `lamp: unused` = you turned the timer off.
- **Promotion is two-step:** five gates pass → write `provisional` the **same day**, no ask. Next similar task → **ask** (matcher in `skill/krouter/scripts/ask_product.py`; at most one). Host adopts → `record`. This task accepted → `promote` writes `active`. Do not write `active` on `record`.
- **Correction-first:** current instruction and latest `supersedes` beat old logs.
- **Retrieval refuses rather than guesses:** ranked lexical recall over every page (words and Chinese character pairs, rule pages first), with an optional alias lock in front for fixed short nouns; a dual SHA-256 receipt; `recall: none` when nothing covers the question. No vector store by default. Citing a neighbour page as the answer is a protocol violation.

Architecture: [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).

1. Five zones: `01 项目` in progress; `02 经验与方法` verified reusable methods; `03 资料与证据` inputs and evidence; `04 已完成与复盘` finished results; `05 时间日志` what happened that day.
2. Four maturity layers: full logs → distillation → promotion → retrieval. Formal `02` requires the two-step gates above. Candidates stay in projects or materials until the five gates pass.
3. On conflict: the current user instruction and the latest `supersedes` beat old logs.
4. Clippings originals are copied only. Do not move them.
5. Routing, optional fast path: match the alias table (`90 系统文件/canonical_sources.psv` in the vault; the skill's copy is only a sample) with a short noun (exact > alias in query > query in alias; same score and same file → lowest id; otherwise no hit). Open that page. On a miss, print alias suggestions (hints only) and answer with ranked L1 recall over the route’s scope (rebuildable FTS5 cache, rule pages first, a precomputed `answer (generated):` card when one fits); weak overlap prints `recall: none` and only then literal-searches. A single-page route with no answer widens to the vault and says `scope_widened`. A source whose status is superseded / retired / rejected / deprecated / archived never locks. Same-score miss across two files: print `host_prompt` and do not guess. Windows may run `route_knowledge.py` (same contract as the POSIX script). No vector store. Evidence is four layers — implementation, comparison, self-report, real-traffic blind judge: [`docs/VERIFY.md`](docs/VERIFY.md). Neighbor cite is a failure: [`docs/LOCK_VS_NEIGHBOR.md`](docs/LOCK_VS_NEIGHBOR.md). On a miss, which is most questions, ranked recall answers; the alias table needs no upkeep (a sample ships; add a row only to pin a short noun to a page).
6. Every route prints a receipt: time, source path, source SHA-256, map SHA-256.
7. Two lanes, same job (distill + two-step promotion). **API key first:** keys live in `~/.dsh-krouter-keys.env`, never in the vault (a key pasted on `90 系统文件/自动化/自进化钥匙.md` is moved there on the next run); lock the provider's flagship model (`/models` catalog; skip mini/haiku), run `api_writer.py`. **No key:** spawn a logged-in Claudian-class CLI (`grok`, official Codex, `claude`, cursor-agent, opencode, kimi, pi, vibe, antigravity) with that harness's flagship. The nightly steps use the same lane: same provider table, same flagship lock, same CLI list (`llm.py`). Do not use a PATH-level `agent`. Chat/IDE login is not a spawnable harness. No extra env file. Mounted agents must run `status` and tell the host if `host_action` is present. Do not print secrets. Do not commit a live key.
8. **One product: KRouter.** Cursor, Codex, Claude Code, and DeepSeek Harness are sockets on one vault. Sharing is the vault and the alias map, not a second protocol. `extras/dsh` is the DSH socket (read-only tools). `extras/host-daily-evolution` is the writer. They are not two projects. Uninstalling the DSH socket does not delete notes. `dsh plugin add` does not start the timer.
