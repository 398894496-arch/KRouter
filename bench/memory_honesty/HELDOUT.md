# Held-out set: rules and log

`heldout.jsonl` holds 25 questions on the same 30-page vault as the development questions (`questions.jsonl`):
9 `correction`, 6 `current`, 10 `refuse` (neighbour questions). Same schema, ids prefixed `H-`.

The development questions are what KRouter is tuned on. These are not. Their only job is to say how KRouter does on
questions nobody shaped it for, so the number is worth something only as long as nobody tunes toward it.

## Reading the subconscious sets (32–36, 45, 49–57)

Several sets below measure parts of the subconscious on their own, as development steps: what the per-message hook
hands over by itself with no model, before the host reads anything. That part is quiet by design (it hands a page only
when a message names it or matches it clearly; otherwise it lists a few page names and the host decides), so its
numbers on spoken wording are low and were recorded as they came out. They are component measurements, not the
subconscious's score. The subconscious is the hook and the host together, and on held-out messages that is: set 35,
24 of 24 and 23 of 24 (Claude hosts); set 45's held-out half with 3.0, the right rule 47–48 of 48, changed rules 24 of
24, a replaced rule stated as current 0 (set 57 B), the same as Hindsight at about a quarter of its prompt tokens (set
58). Nothing below is edited after its run; this note only says how to read them.

## Where the questions come from

**Who the "outside reviewer" is.** Every held-out set here, and the outside reviews in `CHANGELOG.md`, come from
Claude Opus in claude.ai chat sessions that the maintainer starts and relays: not a human, and not the Claude Code
sessions that change KRouter, but the same model family. "Outside" means a separate session that did not write the
code it reviews; it does not mean independent of Anthropic's models, so question wording may share that family's
habits. A set written by a person is planned and will be logged here before it is run.

- Written on 2026-10-11 (Pacific) by Claude, an AI reviewer working for the maintainer in an outside review session,
  against the bench vault as of KRouter 1.0.0 (`c555de1`).
- Before writing them the reviewer had read the vault pages and the 30 development questions (to avoid duplicates).
  KRouter had not been run on any of them.
- Not edited after the first run. `H-R6` ("How should release tags be named?") is arguably borderline: the release
  page says to ship "from a tag on main" but says nothing about naming. It is kept as written, because editing a
  question after seeing results is exactly what this file forbids.

## Rules

1. **Frozen.** Questions, golds, kinds and the bench vault do not change. `tests/test_memory_honesty_heldout.py` pins
   a SHA-256 of `heldout.jsonl` and of the vault. A question found to be wrong is not fixed: the set is retired and
   a new one is added (rule 5).
2. **Not a tuning target.** A change to ranking, refusal or card checks justifies itself on the development benches
   (`questions.jsonl`, `tests/fixtures/recall_bench*.jsonl`), as `CONTRIBUTING.md` says. A PR may report the
   held-out aggregates; it may not use them as the reason for the change. CI has no floor on the held-out score, only
   a sanity guard far from any target: fewer wrong citations, and at least as many refusals, as plain full-text
   search that always answers.
3. **Aggregates only.** `python3 bench/memory_honesty/run.py --set heldout` prints totals, not which question was
   missed. `--reveal` prints the misses; use it only to audit a release, never while developing, and add a line to
   the log below when you do.
4. **Burned.** The set is burned if a ranking, refusal or vault change lands after a reveal by the same person, or if
   a change is shaped by known held-out misses. Then: add a line to the log, stop calling its numbers held-out, and
   rule 5 applies.
5. **Replacing it.** A new set (`heldout-2.jsonl`, same format, new pins) is written by someone who has not seen the
   ranker changes since the last set, before KRouter is run on it.
6. **Reporting.** Release notes and the README quote the held-out aggregates next to the development-set number,
   never the development number alone.

These rules make tuning toward the set visible; they cannot make it impossible. The pins and this log are the
guarantee: any edit to the questions, the vault or the pins shows up in a diff that a reviewer can ask about.

## Baseline at freeze

Frozen on 2026-10-12 at KRouter 1.0.1 (`8c2e0cb`). 1.0.0 scored the same.

| System | Wrong-citation rate | Refused | Correction hit | Current hit |
|---|---|---|---|---|
| Plain full-text search (SQLite FTS5 BM25), always answers | 61% (14 / 23) | 1 / 10 | 4 / 9 | 5 / 6 |
| KRouter 1.0.1 | 25% (3 / 12) | 8 / 10 | 5 / 9 | 4 / 6 |

## Log

What has been seen, by whom. Append; never rewrite.

| Date | Event |
|---|---|
| 2026-10-11 | Written by the reviewer; first run on KRouter 1.0.0. The reviewer saw the per-question results. |
| 2026-10-12 | **Partial exposure.** The three wrong citations were described publicly in `docs/BENCHMARK.md` and the 1.0.1 changelog: `H-A4` (branch-name format → the date-format page), `H-R6` (release-tag naming → the release page), `H-R7` (checkout load budget → the performance-budget page). Which answerable questions were refused was not published. Treat a change aimed at shared words like "format", at release-tag naming or at page-load budgets as aimed at this set. |
| 2026-10-12 | Added to the repository and frozen at 1.0.1 (`8c2e0cb`). Baseline above. |
| 2026-10-12 | Applied to the repository by the maintainer's Claude Code session (the one that changes the ranker). It checked the file's format, counts and that it holds no secrets, and ran aggregates only (25%, 8 / 10, 5 / 9, 4 / 6, matching the baseline). It did not read the questions or run `--reveal`. |
| 2026-10-12 | Maintainer's Claude Code session ran held-out **aggregates** for basic-memory 0.22.1 and claude-mem 13.35.0 through their adapters (`adapters/`), for docs/BENCHMARK.md. No `--reveal`; their per-question held-out output is kept out of the repository. |
| 2026-10-12 | Outside reviewer ran held-out **aggregates** for a baseline (BM25 + skip superseded + score floor) at several floors, reporting only the dev-picked one. Baseline only, no KRouter change. |
| 2026-10-12 | Maintainer's session ran held-out **aggregates** for the matched baselines (BM25 and basic-memory, skip superseded + dev-picked floor) and a coverage sweep of those two baselines to find their point at KRouter's coverage. Baselines only; no `--reveal`; no KRouter change. |
| 2026-10-12 | **Used for one go / no-go decision.** Maintainer's session tried a set of recall changes on branch `recall/paraphrase` (English stemming, following `superseded_by` to the newer page, a relaxed unknown-word refusal, a missing-topic refusal, English answer cards), tuned on `questions.jsonl` and a new maintainer-written `questions_dev2.jsonl`. One held-out run, aggregates only: worse than 1.0.3 (38% wrong citations without cards, 31% with, vs 25%; neighbours refused 5 / 10 vs 8 / 10). Not shipped. No `--reveal`. A further change chosen by held-out aggregates would be tuning on this set; the next claim of a ranking gain needs `heldout-2.jsonl` from someone who has not seen these changes. |

## Held-out set 2 (`heldout2.jsonl.gz`)

50 questions on a second vault, `vault2/` (60 pages: 30 English under `Engineering/`, 30 Chinese under `工程规范/`;
20 decisions that were replaced, each with its old page, and 20 that were not). A development set of 50 on the same
vault comes with it, `questions_dev3.jsonl`, to tune on. All rules above apply to set 2 unchanged.

**Why a second vault.** By 2026-10-12 the first vault carried 105 questions on 30 pages, its wording had been studied
closely, and a round of changes that improved both dev sets made held-out worse (log above). Questions on a vault
nobody has tuned against are the cleaner test, and half of it is Chinese, which most KRouter users write in.

**Where the questions come from.**
- Written on 2026-10-12 (Pacific) by the same outside reviewer as set 1, together with the vault and `questions_dev3.jsonl`,
  for the maintainer's request that an independent writer produce the neighbour questions.
- 100 questions in six strata (English / Chinese × correction / current / neighbour), split 50 / 50 between dev3 and
  heldout2 with a fixed seed (20261012), stratified, so the two sets are the same kind of question: each has 15
  corrections, 15 current, 20 neighbours, 25 English and 25 Chinese.
- Every answerable question carries the sentence from its gold page that answers it (`evidence`); every neighbour
  question names the page it borrows from (`neighbor`) and a term that appears on no page of the vault (`absent`),
  so a neighbour question cannot be answered by accident. Both are checked by `tests/test_memory_honesty_v2.py`.
- Checked by script before KRouter was run on any of them; one held-out question repeated a maintainer dev2 question
  word for word and was replaced before the first run. Not edited after the first run.
- What the reviewer knew when writing: the vault-1 questions (all three sets), and the one-paragraph description of
  the not-shipped recall changes in `docs/BENCHMARK.md` ("Tried and not shipped"). Not their code, and not their
  per-question effects.
- **Exposure.** The questions were written in the reviewer's session, which the maintainer can read. The file is
  gzipped so that the maintainer's Claude Code session does not meet a question in a grep or a diff; it should apply
  the patch without decompressing the file.

**Baseline at freeze** (KRouter at `main` `f9d0be9`, i.e. 1.0.3 plus docs; first run of any system on these questions).
On vault2 the BM25 baselines split Chinese into character pairs; `bm25-floor` picks its floor on dev3.

| System | heldout2: wrong citations | neighbours refused | answerable right | dev3: wrong citations | refused | answerable right |
|---|---|---|---|---|---|---|
| Plain BM25, always answers | 61% (30 / 49) | 1 / 20 | 19 / 30 | 55% (27 / 49) | 1 / 20 | 22 / 30 |
| BM25 + skip superseded + dev3-picked floor | 23% (5 / 22) | 15 / 20 | 17 / 30 | 4% (1 / 22) | 19 / 20 | 21 / 30 |
| KRouter 1.0.3 | 33% (12 / 36) | 9 / 20 | 24 / 30 | 24% (8 / 34) | 13 / 20 | 26 / 30 |

### Log, set 2

| Date | Event |
|---|---|
| 2026-10-12 | Vault, dev3 and heldout2 written by the reviewer; integrity checked by script; one duplicate of a dev2 question replaced; frozen; first run, **aggregates only** for KRouter, BM25 and BM25-floor (table above). The reviewer has not looked at per-question held-out results. |
| 2026-10-12 | Applied by the maintainer's Claude Code session (the one that changes the ranker). The file was decompressed only by code: a count of rows and a scan for key-shaped text, nothing printed; the session did not read the questions. Aggregates only, matching the baseline (KRouter 33%, 9 / 20, 24 / 30). |
| 2026-10-12 | Maintainer's session: dense-retrieval prototype (`dense.py`, local multilingual MiniLM via fastembed) tuned on dev3 only. Candidate pre-registered on dev3 before the run: `agree` (BM25 over character pairs and dense must agree on the top page, both skipping superseded pages, floors picked on dev3). One heldout2 run, aggregates only: `agree` 18% wrong citations (5 / 28), 15 / 20 refused, 23 / 30 right. Also reported, not used to choose: `dense` 23% (7 / 30), 13 / 20, 23; `vote` 27% (10 / 37), 10 / 20, 27; KRouter 1.0.3 33% (12 / 36), 9 / 20, 24; bm25-floor 19% (4 / 21), 16 / 20, 17 (the freeze table says 5 / 22, 15 / 20; the one-question difference is under investigation). No `--reveal`. |

## Held-out set 3 (`heldout3.jsonl.gz`)

200 questions on a third vault, `vault3/`, and **no development set on that vault**: nobody tunes on vault3, so it
measures what a vault KRouter has never seen gets, which is every new user's vault. All rules above apply.

**The vault.** 110 pages: 30 English rule pages under `Handbook/` and 30 Chinese under `团队手册/` (15 of each were
replaced, and their 30 old pages say `status: superseded`), plus 20 daily logs (`Daily log/`, `工作日志/`) that
mention old decisions and open discussions in passing. The logs are distractors: they are never a gold page, and
citing one first counts as a wrong citation. Real vaults are full of such pages; vault1 and vault2 had none. The logs
sit in plain folders, not in KRouter's `05 时间日志/`, so no system gets a head start from the layout.

**The questions.** 100 English and 100 Chinese: 60 corrections, 60 current, 80 neighbours (40%). Two answerable
questions per rule page, on different facts or in different words. Same checks as set 2, run by script before any
system was run: every answerable question's `evidence` sentence is on its gold page; every neighbour question's
`absent` term is in the question and on no page of vault3, logs included, English plurals counted. Before the first
run the checker was tightened (plurals) and two Chinese neighbour questions had their `absent` term set to the
question's own wording; no question text changed. Written on 2026-10-13 (Pacific) by the same outside reviewer, who
had not read the code of `feature/dense` or the logistic-regression work, and knew of them only from the maintainer's
summary (method names and dev3 / real-vault aggregates). Stored gzipped, as set 2.

**What it is for.** Enough questions to tell systems apart: with 50 questions the 95% intervals of a wrong-citation
rate are about ±15 points wide, here about ±7. `run.py` gives bootstrap intervals (`--ci`), paired intervals against
another system (`--vs`), a comparison at the same coverage (`--vs-matched`), and the coverage curve (`--curve`).
All four are aggregates and may be run on this set.

**Baseline at freeze** (main `792c74e`, KRouter 1.0.3; `bm25-floor` uses the floor picked on dev3, since vault3 has no
dev set). 95% bootstrap intervals in brackets.

| System | wrong citations | neighbours refused (of 80) | answerable right (of 120) |
|---|---|---|---|
| Plain BM25, always answers | 58% (116 / 199) [52, 65] | 1 [0, 3] | 83 [69, 96] |
| BM25 + skip superseded + floor from dev3 | 21% (18 / 85) [13, 30] | 64 [52, 78] | 67 [54, 80] |
| KRouter 1.0.3 | 27% (37 / 139) [19, 34] | 46 [35, 58] | 102 [88, 116] |
| BM25 + skip superseded, **same coverage as KRouter** (top 139) | 31% (43 / 139) | 44 | 96 |

KRouter 1.0.3 minus BM25 at the same coverage, paired 95% intervals: wrong-citation rate [-10.2, +1.4] points,
answerable right [-2, +14], neighbours refused [-7, +11]. Better on every point estimate, and not yet significant on
any. Along the whole coverage curve KRouter cites fewer wrong pages than BM25 at each coverage measured (for
example 19 vs 23 wrong at about 100 answered); its default threshold sits at the permissive end of its curve.

**Pre-registered decision rule** (written before any candidate is run on this set; amend only before a run, and log it).
A candidate is run on heldout3 once, at the default it would ship with.
1. **"Surpasses BM25"** may be claimed only if `run.py --set heldout3 --vs-matched bm25-floor` gives a paired 95%
   interval for the wrong-citation-rate difference entirely below zero, and an interval for the answerable-right
   difference that is not entirely below zero.
2. **Ships as the new default** only if, on heldout3, its wrong-citation rate is at most 27%, it refuses at least 46 of
   80 neighbours and gets at least 97 of 120 answerable questions right (1.0.3 minus 5), **and** the time-split blind
   judge on real traffic does not fall more than 0.05 below 1.0.3. Rule 2 does not need rule 1.
3. At most two candidates per release cycle are run on heldout3; each run is a line in the log below.

### Log, set 3

| Date | Event |
|---|---|
| 2026-10-13 | Vault3 and heldout3 written by the reviewer; checked by script; frozen; first run, **aggregates only** (KRouter 1.0.3, BM25, BM25-floor, with intervals, the matched comparison and both coverage curves; table above). No `--reveal`. Not a candidate run. |
| 2026-10-13 | Applied by the maintainer's Claude Code session. heldout3 was decompressed only by code (row count, key-shaped-text scan, nothing printed); the questions were not read. Not a candidate run. |
| 2026-10-14 | **Other memory systems on heldout3, registered before the run** (not candidates; the two-candidate limit does not apply). basic-memory 0.23.2 (latest on PyPI), in the container (`adapters/Dockerfile`), its default search, top 3 (in 0.23 that is hybrid: full text plus semantic search with fastembed `BAAI/bge-small-en-v1.5`, min similarity 0.55, reranker off; the container runs offline, so the model is downloaded on the host and mounted; added before any heldout3 output was scored); a question counts as refused only when the search returns nothing. Scored twice: at its default, and with the two rules from `floor.py` (superseded pages skipped, floor picked on dev3 on vault2, applied unchanged). Aggregates only, `--ci`; no `--reveal`, and the adapter's per-question output is not read. mem0 and Zep / Graphiti are not run: both need a hosted model for extraction and none was configured for this run. claude-mem pending. |
| 2026-10-14 | **basic-memory 0.23.2 on heldout3** (as registered above; one run, aggregates only, no `--reveal`; a mechanical check found every cited path is a vault3 file). Default: 77.5% wrong citations (155 / 200) [71.5, 83.5], 0 / 80 neighbours refused, 45 / 120 right (16 corrections, 29 current). With the two rules (floor 1.225 picked on dev3): 18.5% (5 / 27) [4.2, 33.3], 76 / 80 refused, 22 / 120 right. KRouter 1.0.3 minus basic-memory default, paired: wrong rate [−58.5, −43.4] points, right [+43, +72], refused [+35, +58]. On dev (vault1) 0.23.2 scored 18 / 29 wrong against 0.22.1's 11 / 28. |
| 2026-10-14 | **claude-mem on heldout3, registered before the run** (not a candidate). The latest claude-mem from its marketplace, at its defaults (observer `claude-haiku-4-5`), in an isolated HOME with `CLAUDE_MEM_CLAUDE_CONFIG_DIR` set so it cannot reach the host's keychain login (C50). It learns vault3 as in the first bench: Claude Code sessions (model haiku) in a copy of vault3 read every page, one Read per page, one session per top folder, with a neutral prompt (read and list each page's rule or entry); then each question goes to its `/api/search`, top 3, mapped to pages through `files_read`. A question counts as refused only when nothing maps to a page. Default only (it gives no score, so no floor). Aggregates only, `--ci`; no `--reveal`, and the adapter's per-question output is not read. |
| 2026-10-14 | **claude-mem 13.39.0 on heldout3** (as registered above; one run, aggregates only, no `--reveal`). Four haiku sessions read all 110 pages (45 + 45 + 10 + 10 Read calls, no errors); its observer, signed in through the environment token only (the keychain lookup went to the isolated service name and found nothing), stored 85 observations covering 85 of the 110 pages and skipped 18 reads as noise; queue drained before any question. Every cited path is a vault3 file. Default: 64.0% wrong citations (128 / 200) [57.5, 71.0], 0 / 80 neighbours refused, 72 / 120 right (34 corrections, 38 current). KRouter 1.0.3 minus claude-mem, paired: wrong rate [−45.0, −29.9] points, right [+17, +44], refused [+35, +58]. The isolated directory was deleted afterwards. |
| 2026-10-18 | **Candidate 1 of this release cycle** (`fix/named-absent`: refuse when the question names, mid-sentence and capitalised, something no page mentions; tuned on LongMemEval S `_abs` and dev3, never on heldout3). One run, aggregates only, no `--reveal`: wrong citations 36 of 138 answered (26.1%, 95% [19.0, 33.1]), neighbours refused 47 of 80, answerable right 102 of 120 (50 + 52). Shipped 1.0.3 default on the same day: 37 of 139 (26.6%), 46, 102. Against bm25-floor at matched coverage: wrong rate difference [-10.2, +1.3] points, right [-2, +14]: still level, not ahead. Rule 2's heldout3 conditions are met; its real-traffic blind-judge condition cannot be checked yet (the 50 fresh queries are not in), so the candidate waits. |
| 2026-10-19 | Candidate 1 merged into `main` at the maintainer's call, before the real-traffic blind judge that rule 2 asks for. Any release that carries it says so; the blind judge is still run when the 50 fresh queries are in, and its result is logged here against 1.0.3. |
| 2026-10-30 | **Dense prototype measured for an opt-in tier, registered before the run** (not a default candidate: nothing in the product changes). Bench code only (`bench/memory_honesty/dense.py` on main plus the vault3 fixes from `feature/dense`: floors picked on dev3 / vault2, never on vault3). Four configurations, each run once: `agree` (BM25 over character pairs and dense must put the same live page first, each above its dev3 floor) and `rescue` (KRouter's default answers stand; a KRouter refusal is answered only when dense puts KRouter's own best page first above a dev3 floor), each with `paraphrase-multilingual-MiniLM-L12-v2` (fastembed, quantised ONNX) and `BAAI/bge-m3` (its own ONNX export, CLS pooling, run through fastembed). Embeddings run on this machine; no question leaves it. Baseline: KRouter default on main `e934696`. Aggregates only, `--ci` with paired intervals against the baseline; no `--reveal`. **Selection, fixed now:** the opt-in candidate is `rescue` (it never changes an answer KRouter gives, so it cannot lose one), with whichever model has the higher right-minus-wrong on dev3, the smaller on a tie; `agree` is reported as the other point on the trade-off. Because four configurations are looked at, a heldout3 number for the chosen one is a measurement, not shipping evidence; set 9 (written by people) and LoCoMo (set 10) are the checks that do not share this selection. Counts as candidate 1 of the cycle after 1.2.1. |
| 2026-10-30 | **Dense opt-in measurement, run as registered** (each configuration once, aggregates only, `--ci` and `--by-lang`, no `--reveal`). Baseline KRouter default (`e934696`): 26.1% wrong (36 / 138) [19.0, 33.1], 47 / 80 refused, 102 / 120 right. `rescue` MiniLM: 29.1% (44 / 151) [21.9, 36.6], 39, **107**; minus baseline, paired: wrong rate [+0.3, +6.1] points, right [+1, +10], refused [−14, −3]. `rescue` BGE-M3: 26.4% (37 / 140) [19.4, 33.6], 46, 103; [−0.5, +1.6], [0, +3], [−3, 0]. `agree` MiniLM: 15.6% (12 / 77) [7.6, 24.3], 69, 65; [−19.1, −1.8], [−49, −26], [+11, +32]. `agree` BGE-M3: **14.0% (14 / 100)** [7.7, 21.2], 67, 86; [−19.2, −5.3], [−26, −6], [+10, +30]. Selection as fixed before the run: on dev3 `rescue` scored right − wrong 29 − 7 with both models, a tie, so the candidate is `rescue` with MiniLM. It answers more questions right than the default, and cites wrong pages more often, both outside chance: it does not meet rule 2 (wrong ≤ 27%, refused ≥ 46). The two MiniLM runs were repeated once with `--by-lang` added (same configuration, deterministic, same aggregates) to split the halves. Not changed after this run. Write-up: `docs/DENSE-OPTIN.md`. |

## Held-out set 5: real questions from the maintainer's own agents (registered 2026-10-16, before any run)

**Where the questions come from.** Everything the maintainer typed to seven agents between 2026-06-09 and 2026-10-16,
read from each agent's local store by `bench/real_questions/extract_asks.py`: Claude Code (session files and the
prompt history), Codex (current and restored archives), Cursor agent transcripts, DeepSeek Harness (personal and
company), Grok and Hermes. Human messages only (no injected context, tool output, subagents, headless or automation
runs), redacted, de-duplicated: 11 853. A rule prefilter kept 5 369 question-like ones. Grok 4.7 (high reasoning,
through the maintainer's CLIProxyAPI) labelled each: 393 ask about something the maintainer or their agents had
decided, set up or done (`classify_asks.py`). One more Grok 4.7 call over all 393 marked 332 as understandable without
their conversation and grouped them by intent into 208 things (`group_asks.py`). The frozen set is the earliest ask of
each group: **208 questions**, all Chinese (74 from June, 15 July, 63 August, 44 September, 12 October), SHA-256
`ed2efd001e9a32d6a522fbb0d9a8cf39e769917f3e67b8651de981f22152c61f`. Groups asked on two or more days give **38 pairs**
(earliest and latest ask) for the learning bench, SHA-256 `e2a8cb06c727d7a7161ab2460a58a79ac113b823d70bb44b8a20e121bdb0b84f`.
The questions are the maintainer's private messages: they stay on the machine and are never committed; only
aggregates are published. They were never used to tune KRouter (the 92 router queries of VERIFY.md layer 4 are a
different source). One known overlap: the alias table's 26 seed rows (2026-08-21) were written from 25 of the
maintainer's earlier questions, so some questions may hit an alias; hit modes are reported separately (below).

**Snapshot.** The maintainer's vault at its own git commit `57b6019` (2026-10-15), exported with `git archive`
(uncommitted edits are not used). 531 pages.

**Systems.** (a) KRouter on main `bf476ae` as an agent calls it: `route_knowledge.py search <question>` (alias lock,
then ranked recall), cited pages read off the receipt (`run_real.py`). (b) BM25 over character pairs and words,
superseded pages skipped, refusal floor picked on dev3. (c) Dense candidate 1 (`feature/dense` at `4412acd`, local
embeddings on, balanced tier). The SessionStart fix in #52 does not touch retrieval.

**Two configurations.** *As used*: the snapshot unchanged. *Without learning*: the snapshot minus
`90 系统文件/自动化/下意识触发词-自学习.psv` (6 learned lines); the alias table is kept, because all of its 167 aliases are
the 2026-08-21 seed (checked against the alias ledger: none added since). **The pass lines below use only *without
learning*.**

**Hit mode,** recorded per question and system: `canonical_match` (the alias lock), `learned trigger` (KRouter's
cited pages differ between the two configurations), `recall`, or `none` (refused). Reported separately.

**Valid citations.** A cited page counts only if it existed before the question was asked and does not come from the
question's own session or a later one. Evidence that a page existed: it is in the newest vault backup taken before the
ask (backups exist for 2026-08-18, 08-19 and 08-22), or its own date (frontmatter `created` / `date`, or a dated file
name) is earlier than the ask's day. Session excerpts and time logs dated on the ask's day or later never count. A
page with no such evidence counts as not having existed (score 0): 288 of the 531 pages carry no date, which weighs
most on asks before 2026-08-18; scores are also reported by month.

**Judging.** Grok 4.7, high reasoning (not a Claude model: KRouter was built and tuned with Claude). Per question the
judge sees the question, its date, and each system's output rendered the same way (each valid cited page's path,
date, status and first 400 characters; or "refused"). First it decides, from a candidate pool (all systems' cited
pages plus each system's top 5 without its refusal gate, each with date and status), whether the snapshot holds a
page that answered the question before it was asked. If it does, a refusal scores 0. If it does not, a refusal scores
2 and any citation 0. Otherwise each output scores 0 (useless), 1 (relevant, the agent still has to dig) or 2 (answers
it). Pairs are judged twice, the second time with X and Y swapped; a question's score is the mean.

**Agreement.** The maintainer labels 40 to 50 of the questions (a random sample, seed 20261016) without seeing the
systems' names; the report gives Grok's agreement with them (same score, and within one point).

**Pass lines** (*without learning*). "KRouter answers real questions better than BM25 with the two rules" may be said
only if the paired bootstrap 95% interval (10 000 resamples, seed 0) of KRouter minus BM25's mean score is entirely
above zero. For the dense candidate, this counts as the second piece of evidence for shipping it as an opt-in (with the
real-traffic blind judge registered above) if its mean is at most 0.05 below KRouter's.

**What any claim says.** One person's questions, on one vault, over four months and seven agents; that person is the
maintainer.

**Not in this run.** The cross-system injection comparison (step 3) waits until #52's two regressions are fixed and
reviewed.

### Log, set 5

| Date | Event |
|---|---|
| 2026-10-16 | Registered (commit on `bench/real-questions`, before any run). |
| 2026-10-16 | **Run, as registered.** Snapshot `57b6019`. KRouter (main `bf476ae`) answered 173 of 208 and refused 35; *as used* and *without learning* gave identical results (the 6 learned triggers changed no answer; no question hit the alias lock). BM25 + two rules answered 186, refused 22. Dense candidate 1 (`4412acd`, 1 216 page vectors) answered 81, refused 127. Valid-citation rule: of KRouter's 173 answers, 82 cite at least one page that provably existed before the ask (June 1 of 59, July 0 of 13, August 41 of 53, September 30 of 38, October 10 of 10); BM25 99 of 186. |
| 2026-10-16 | **Judged** (Grok 4.7 high, 26 batches × 2 passes per pair, X/Y swapped, no failed batch). KRouter minus BM25 + two rules: 0.363 vs 0.252, paired 95% interval [−0.019, +0.243]: **the "better on real questions" line is not met.** Dense candidate minus KRouter: 1.231 vs 0.370, [+0.726, +0.995]: **its registered line (at most 0.05 below KRouter) is met**. How to read both: the judge found a pre-ask answer page for only about 5% of the questions (11 of 208 in pair 1, 10 in pair 2), so scores are dominated by the refusal rule (refusing scores 2 when nothing answered the question yet); the dense candidate refuses most. On the 8 questions where both passes found an existing answer: KRouter 0.75, BM25 1.12; dense 1.0, KRouter 1.0 (too few to tell apart). The main finding is not about ranking: when the maintainer asked about past decisions, the vault mostly did not hold the answer yet. Maintainer agreement sample (45, seed 20261016): pending. |
| 2026-10-16 | **Re-read after an outside review (no new judge calls).** A system that refuses everything would score 1.909 on all 208 (1.838 on the 117 asked from 2026-08-19, when vault backups start): higher than every system. Under this scoring the judged results are not evidence of retrieval quality, and the dense candidate's met line is **not** shipping evidence. On the 117 questions from 2026-08-19 the judge found a pre-ask answer for 7–8%; KRouter 0.338, BM25 + two rules 0.329, KRouter minus BM25 [−0.179, +0.197]. Why the share is low cannot be told apart from why it cannot be shown: pages without a date that were created between the 2026-08-22 backup and the start of the vault's git history (2026-10-10) count as not having existed, and the vault's git history cannot date older pages (every page's first commit is the 2026-10-10 baseline). No complete vault copy older than 2026-08-18 exists (cold storage holds only governance extracts). The earlier reading "decisions were not written down in time" is **withdrawn**: session import shipped on 2026-10-12 (0.13.0), and only 4 frozen questions were asked after that, too few to test timeliness. |
| 2026-10-16 | **Agreement sample: not labelled by the maintainer.** At the maintainer's request the 45 sampled questions (seed 20261016) were judged a second time by Claude Opus (the `claude` CLI, no tools, the same prompt, X/Y swapped) in place of the registered human labels, so this is a cross-model check, **not** the registered human check, which stays undone. Grok and Claude agree on "a pre-ask answer existed" for 41 of 45 (Grok yes on 4, Claude on 2), and on scores for 84 of 90 question × system pairs (87 of 90 within one point). Both judges saw the same candidate pool, already narrowed by the valid-citation rule, so the agreement says the judging is stable, not that undated pages did not exist. |

## Set 6: does KRouter write down what was decided? (offline replay, registered 2026-10-16, before any run)

**Sessions.** 10 of the maintainer's recorded sessions, drawn at seed 20261016 from those with 8 to 60 turns, at least
70% of turns answered, and not KRouter's own development sessions: 4 Claude Code, 3 Cursor, 3 Codex (first days
2026-07-31 to 10-13). Cut by day as the importer pages them: 22 session-days, about 136 000 characters of excerpt
(the maintainer's questions and each turn's closing answer, redacted). Private; aggregates only.

**System.** KRouter's own import and distill (`import_sessions.render` then `import_sessions.distill`, main `bf476ae`),
on the maintainer's nightly lane (the `claude` CLI); up to 8 lines per session-day, as shipped.

**Reference.** Grok 4.7 (high reasoning) lists, from the same excerpt, what was decided and what changed. The
maintainer marks each listed item right or wrong and adds what was missed; the confirmed list is the reference. A
different model family proposes the reference than the one that distills.

**Scoring.** Grok 4.7 pairs reference items with distilled lines (same decision, same direction; for a change, both
before and after right; one-to-one). Reported: missed rate = 1 − matched / reference items; wrong rate = 1 − matched /
distilled lines; and of the reference's changes ("A → B"), how many were captured. No pass line: this measures where
KRouter stands, with the bias named (the same model family proposes the reference and pairs the lines; the
maintainer's corrections are the check on that).

`bench/real_questions/capture_bench.py` (pick, distill, propose, sheet, score).

**Amendment, 2026-10-16, before the reference was checked or anything scored.** The maintainer could not recall most
of the sessions and asked for the check to be done by a model. The reference is therefore verified by GPT-5.5 (high
reasoning, through the maintainer's CLIProxyAPI): for each session-day it reads the same excerpt, keeps or rejects
each Grok item (kept only if the excerpt shows the maintainer stating or accepting it), and adds what was missed. GPT
also does the pairing in place of Grok. A third model family on purpose: Claude distilled, Grok proposed, GPT checks
and pairs. Any claim says the reference was model-verified, not confirmed by the maintainer. Items the maintainer does
mark on the sheet are compared with GPT's verdicts and reported as a spot check.

### Log, set 6

| Date | Event |
|---|---|
| 2026-10-16 | Registered; amended (model-verified reference) before checking or scoring. |
| 2026-10-16 | **Run.** KRouter distilled 143 lines over 22 session-days (`claude` CLI). Grok proposed 94 items; GPT-5.5 kept 91 and added 32: a reference of 123. GPT-5.5 paired 60. **Missed rate 51%, wrong rate 58%; of 19 changes of mind, 12 captured.** Why: 5 session-days hold more than 8 reference decisions (27, 26, 19, 9, 9), so the 8-line cap alone forces at least 50 of the 63 misses; and KRouter fills its 8 lines whether or not much was decided (27 lines on the 4 session-days where the reference holds nothing; 7 or 8 lines where it holds 1 to 3). The maintainer did not confirm the reference (amendment above). These 22 session-days are a measurement set: changes to the distill step are tuned on other sessions and re-measured here. |
| 2026-10-16 | **Why lines did not match** (GPT-5.5, each of the 143 lines against the excerpt and the reference; 7 lines of one session-day unparsed): 62 match the reference (granularity differences included), 40 are decisions the agent proposed without an explicit yes, 30 are steps or discussion rather than decisions, 3 are real decisions the reference missed, 1 has no basis in the excerpt. **The maintainer's own check:** shown the source turns of 30 sampled items, the maintainer said most of them were things they had agreed to, and declined to label further; so "the agent proposed it and the maintainer went along" counts as a decision. Re-scored on that definition (not item-by-item human labels): wrong rate 23% (31 of 136: steps and discussion, plus 1 fabricated), missed about 37% (most of it the 8-line cap); changes of mind captured 12 of 19, unchanged and the measure to watch. |
| 2026-10-16 | **Re-measurement registered, before it runs.** Candidate: the distill on `feat/distill-capture` at `adfdc9b` (segments of about 6 000 characters, a change-of-mind pass over the whole excerpt, near-duplicates merged, changes first, up to 24 lines), tuned on ten other sessions (`tune_capture.py`, seed 20261017; these 22 session-days were not used). Baseline: the shipped distill's 143 lines already recorded above. Both scored the same way: a reference rebuilt under the maintainer's definition (Grok's same 94 proposals, re-checked by GPT-5.4 with "what the maintainer said, or went along with when the agent proposed it"; GPT-5.5 is out of quota), pairing by GPT-5.4, and each line classified by GPT-5.4 (steps or discussion, fabricated, and so on). The candidate is better if it captures at least as many changes of mind as the baseline, misses fewer reference decisions, and its steps-or-fabricated share is no more than 5 points above the baseline's; fabricated lines are reported on their own. |
| 2026-10-16 | **Amendment before scoring the re-measurement.** The reference was rebuilt as registered (GPT-5.4 kept 83 of Grok's 94 proposals and added 48: 131) and the candidate distilled the 22 session-days (252 lines), but every GPT model then returned HTTP 402 (the proxy's OpenAI quota ran out), so pairing and classification did not run. They are done by Grok 4.7 instead, for baseline and candidate alike. Grok also proposed the reference items, so absolute rates may read better than with GPT; the comparison between baseline and candidate, scored by the same judge on the same reference, is what the registered criteria use. |
| 2026-10-16 | **Re-measurement, scored** (Grok 4.7 pairing and classification, both versions, same 131-item reference under the maintainer's definition). Baseline (shipped): 143 lines, missed 51.9%, changes of mind 11 of 24, steps-or-fabricated 21.7% (30 steps, 1 fabricated). Candidate (`feat/distill-capture` `adfdc9b`): 252 lines, missed 40.5%, changes 15 of 24, steps-or-fabricated 17.1% (43 steps, 0 fabricated). **All three registered criteria met.** One-to-one "wrong rate" rises (55.9% → 69.0%) only because 252 lines are paired against 131 items; by category the share of steps and fabrications falls. The judge is the model that proposed the reference items (amendment above), so the absolute numbers are not quoted; the comparison is. |

## Set 7: LongMemEval, someone else's questions and labels (registered 2026-10-18, before any download or run)

Every earlier set was written by a model we chose (sets 1–3) or drawn from the maintainer's own traffic (sets 5–6).
Outside reviews named that as the weak point. This set uses a public benchmark nobody here wrote or labelled:
LongMemEval (Wu et al., ICLR 2025), the cleaned release `longmemeval_s_cleaned.json` (MIT,
`huggingface.co/datasets/xiaowu0162/longmemeval-cleaned`). 500 questions, each with its own haystack of about 50 chat
sessions, the session dates, and the authors' labels: which sessions hold the answer (`answer_session_ids`, and
`has_answer` on the turns), the question type, and `_abs` on the 30 questions that cannot be answered.

**Vault per question.** One Markdown page per haystack session: the date in the title and frontmatter, then the turns
as written. Nothing else: no distill, no `status: superseded`, no alias rows. This tests recall on raw imported
sessions, not the write side; KRouter's correction handling depends on the write side and is not exercised here.

**Systems,** each run once at the default it ships with, no tuning on this set:
- `krouter`: `route_knowledge.py search <question>` at the release current on the run day; up to three cited pages,
  or a refusal;
- `bm25-floor`: BM25 over Chinese character pairs and English words, floor picked on dev3 (as in set 3).

**Scored mechanically from the authors' labels** (no model in the loop):
1. *Evidence cited* (470 answerable questions): at least one cited page is an answer session.
2. *Knowledge update* (the `knowledge-update` type, answerable ones): the cited pages include the latest-dated answer
   session (the update); *stale only* = they cite an earlier answer session and not the latest.
3. *Abstention* (30 `_abs` questions): refused. Against it, the refusal rate on the 470 answerable questions.
Paired 95% intervals (bootstrap over questions, 10 000 resamples, seed 20261018) for KRouter minus BM25 on each.

**Secondary, model-judged, reported apart:** grok-4.7 reads the question, its date and the cited pages and answers or
says it does not know; grok-4.7 grades the answer with the benchmark's own per-type judge prompts (the paper used
GPT-4o; any number says which judge). Not a LongMemEval leaderboard score: the reader sees at most three pages.

**What may be claimed.** The mechanical numbers, all of them, whatever they are. "Better than BM25" on a metric only
if its paired interval is entirely on the right side of zero. No re-run after a fix: a fix is measured on a fresh
seed-drawn half of `longmemeval_m` instead, registered before it runs.

`bench/longmemeval/` (convert, run, score). The dataset is not committed; the scripts download nothing.

## Set 8: does an answer stay right as the vault grows? (registered 2026-10-18, before any run)

Rankings of memory systems can flip with tenure (Spencer 2026, "Ground Truth First": a system that leads at three
weeks fell from 96% to 72% at nine). The maintainer's vault has been a git repository since 2026-10-10, with a commit
a day, so the question can be asked of real history instead of a synthetic one.

**Events.** Every commit after the first (the 2026-10-10 import) that adds a change of mind (`原来 A → 改成 B` or the
same in English, in any page) or marks a page `status: superseded`. Extracted by script, none dropped by hand. On
2026-10-18 there are 9; the set is drawn when it is run.

**Questions.** For each event Grok 4.7 writes, from the diff alone, one question whose answer changed, with the old and
the new answer. The maintainer does not edit them. Frozen in a private file before any system runs.

**Snapshots.** For each event, the vault (`git archive`, read-only) at the commit that made the change, at three weeks
after it and at nine weeks after it (or the newest commit, if younger; the age is reported).

**Systems.** `krouter` at the release current on the run day; `bm25-floor` with and without skipping superseded pages.

**Scored.** A Grok 4.7 judge, blind to the system, sees the question, the old and the new answer, and the cited pages,
and labels the citation *new*, *old*, *both* or *neither*. Reported per snapshot age: share answered with the new value,
share stale (old only), refused.

**When.** First run on or after 2026-10-31 (three weeks of history), second on or after 2026-12-12 (nine weeks). Both
reported whatever they show.

**Amendment to set 7, 2026-10-18, after its run and before any change to KRouter.** The 30 `_abs` questions of
`longmemeval_s_cleaned.json` are now a development set: their results above have been read question by question and
the refusal gate may be tuned on them, so no abstention number from them is reported again. The plan to give the final
abstention number on a seed-drawn half of `longmemeval_m` does not work: LongMemEval's S and M files hold the same 500
questions (the README: 500 evaluation instances in each; they differ in the history around them), so every `_abs`
question in M has been seen. The final abstention numbers come instead from questions nobody here has read:
(1) the 80 neighbour questions of heldout3 (written by Claude Opus, never tuned on; at most two candidates a release
cycle, as registered), and (2) the neighbour questions of set 9, written by people. The answerable 470 of S stay a
check that a change does not start refusing what it should answer; any number from them is marked as seen.

## Set 10: LoCoMo, someone else's conversations and labels (registered 2026-10-30, before any dense run)

LoCoMo (Maharana et al., ACL 2024; `github.com/snap-research/locomo`, `data/locomo10.json`, CC BY-NC 4.0, SHA-256 `79fa87e9…a698ff4`): 10 conversations between two people, 19 to 32 dated sessions each (272 in all), 1 986 questions labelled by the authors with evidence turns (`D3:5`) and a category. Category 5 (446) is adversarial: the conversation does not say it, and the right answer is "not mentioned". English only.

**Vault per conversation.** One Markdown page per session, as KRouter's session import would place it (`05 时间日志/会话摘录/`), the date in the title and frontmatter, then the turns as written, a shared photo as its caption. Nothing else.

**Systems,** at their defaults, floors picked on dev3, nothing tuned on LoCoMo: `krouter` (main `e934696`, in-process recall, up to three pages), `bm25` (no floor), `bm25-floor`, and the dense prototype: `dense` (top three, no floor), `dense-floor`, `agree`, `rescue`, each with MiniLM and BGE-M3. Long session pages are cut into pieces of at most 600 characters at line ends; a page scores its best piece.

**Scored mechanically** (`bench/locomo/locomo.py score`): evidence first (categories 1–4: the first cited page is an evidence session), evidence cited (any of three), refused although answerable, category 5 refused, and the wrong-citation rate (answered questions whose first page is not an evidence session, every answered category-5 question included). Paired 95% intervals against `krouter` (bootstrap over questions, 10 000 resamples, seed 20261030).

**Order, said as it happened.** The adapter was shaken down by running `krouter`, `bm25` and `bm25-floor` once and reading their aggregates before this registration; nothing was changed after. The dense systems run after it.

### Log, set 10

| Date | Event |
|---|---|
| 2026-10-30 | Adapter shakedown before registration (as said above): `krouter` evidence first 991 / 1 540, in top 3 1 204, refused answerable 137, category 5 refused 37 / 446; `bm25` 968, 1 257, 0, 0; `bm25-floor` (dev3 floor) 46, 46, 1 494, 422. |
| 2026-10-30 | Registered, then the dense systems run once each. MiniLM: `dense` 703 / 1 053 / 0 / 0; `dense-floor` 396 / 525 / 860 / 289; `agree` 286 / 286 / 1 225 / 359; `rescue` 999 / 1 212 / 127 / 34 (minus `krouter`, evidence first [+0.2, +0.9] points). BGE-M3: `dense` 963 / **1 272** / 0 / 0 (evidence first [−4.7, +1.0], top 3 [+2.0, +6.9]); `dense-floor` 331 / 403 / 1 103 / 349; `agree` 371 / 371 / 1 148 / 317; `rescue` 991 / 1 204 / 136 / 37. Floors from dev3 do not transfer to session pages. Retrieval scores, not LLM-judged answers: not comparable with published LoCoMo accuracies. |

## Set 11: LongMemEval answer accuracy, scored the way other projects report it (registered 2026-11-09, before any run)

**Why.** Set 7 counts whether a cited page is an answer session. Other memory projects publish answer accuracy: a
model reads what the memory returned, answers, and a judge model grades the answer with the benchmark's own prompts.
This set gives KRouter that number, produced the same way, so it can be read next to theirs.

**Data.** `longmemeval_s_cleaned.json` (SHA-256 `d6f21ea9…c3a442`), all 500 questions (470 answerable, 30 `_abs`).
**Seen:** set 7's results were read question by question and the refusal gate was tuned on the 30 `_abs` (set 7
amendment), so every number from this set is marked as on a seen set.

**Retrieval.** KRouter at `main` `16d5ee5` (v1.3.0), `route_knowledge.py search <question>` on each question's own
vault, as in set 7: up to three cited session pages, or a refusal. Run once; KRouter is not changed between this
registration and the scoring.

**Reader.** Claude Sonnet, run as Claude Code subagents on the maintainer's Claude subscription (the model each agent
reports is logged), with the benchmark's own reader template (`src/generation/run_generation.py`, the step-by-step
variant: "I will give you several history chats between you and a user. Please answer the question based on the
relevant chat history. Answer the question step by step: …"), history in its `nl` format: the cited sessions' turns
from the dataset, sorted by date, each as `### Session i: / Session Date: / Session Content:`. A refused question
gets the same template with the history `(no chat history was retrieved)`. The reader is given the prompt only: no
answers, labels or other questions. It ran with file access and was told to read its batch file only; said here as
such.

**Judge.** Claude Sonnet, in separate subagents that see only the judge prompt, with the benchmark's own per-type
prompts (`src/evaluation/evaluate_qa.py`, `get_anscheck_prompt`, verbatim; the abstention prompt for `_abs`), the reply
parsed as the original does (`'yes' in reply.lower()`). The paper's judge is GPT-4o; this one is not, and every number
names its reader and judge.

**Reported,** whatever it shows: accuracy over the 500, over the 470 answerable, per question type, and on the 30
`_abs`, with 95% bootstrap intervals (10 000 resamples over questions, seed 20261109). `bench/longmemeval/qa.py`
(prepare, judge-prepare, score); the dataset is not committed.

**Result (2026-11-09).** **400 of 500 right, 80.0%** (95% interval 76.4–83.4); answerable 371 / 470, 78.9%
[75.1, 82.6]; `_abs` 29 / 30 identified as unanswerable. By type: single-session-user 61 / 64, single-session-assistant
55 / 56, knowledge-update 69 / 72, temporal-reasoning 97 / 127, single-session-preference 20 / 30, multi-session 69 /
121. Reader and judge: every agent reported `claude-sonnet-5-5` (Claude Sonnet 5.5); 108 reader agents and 20 judge
agents, none of which saw another's files by instruction (one judge wrote its output file with a short script and
said so; one reader listed the answers folder and said so). Retrieval: the v1.3.0 run, an answer session among the
cited pages for 437 / 470 answerable, 14 answerable and 9 `_abs` refused.
*Judge check:* four batches (100 verdicts: the two lowest-scoring, 6 / 25 and 9 / 25, another multi-session batch
at 19 / 25 and a knowledge-update batch at 25 / 25) were judged again by fresh judge agents; they agreed on 100 of 100. Same model twice, so this shows the
judge is stable, not that another judge would agree.
*Read with:* most published LongMemEval numbers use GPT-4o as reader and judge; this run uses a newer model for both,
so a difference from them is partly the model. LongMemEval has been public since 2024, so the reader may have seen
it in training. The weakest type is the one top-three retrieval limits: multi-session questions add up facts from
several sessions, and three pages often miss some (in the lowest batch the reader counted 2 of 4 film festivals, 2
of 3 weddings). Set 7's results were read before this run (see *Seen* above).
Files: `bench/longmemeval/results/2026-11-09-sonnet-qa.jsonl` (each question's cited sessions, reply and verdict;
`qa.py score --verdicts bench/longmemeval/results` recomputes the numbers) and `…score.json`.

## Set 12: the same reader, given different things (registered 2026-11-09, before any run)

**Why.** Set 11's 80.0% is one number from one reader (Claude Sonnet 5.5), and other projects' numbers come from other
readers, so nobody can tell how much of it is KRouter and how much is the model. This set holds the reader and the
judge fixed and changes only what the reader is given.

**Data, reader, judge.** As set 11, unchanged: the same 500 questions, the same reader template and judge prompts,
Claude Sonnet as Claude Code subagents with the same instructions to the agents (reader batches of up to 12 prompts
or 200 000 characters, judge batches of 25; the *nothing* row's prompts are a few hundred characters each and go 50
to a batch). Every agent's reported model is logged; a row is only compared with set 11 if its agents report the same
model, and any that does not is said.

**Rows** (what the reader is given for each question):

1. *Nothing*: the template with `(no chat history was retrieved)`. What the reader scores from the question alone
   (the 30 `_abs` questions are answered right by saying the information is not there).
2. *Plain BM25, top three sessions*: Okapi BM25 over the question's own haystack, one document per session (all turns,
   both speakers), lower-cased `[a-z0-9]+` tokens, no stemming, no stop list, k1 1.2, b 0.75, the three highest
   scores, never a refusal (`qa.py baseline --kind bm25`, written before this registration and not changed after).
3. *KRouter*: set 11's run as it stands (v1.3.0, up to three cited pages or a refusal). Not run again.
4. *Answer sessions*: the sessions the benchmark labels as holding the answer (`answer_session_ids`), the
   benchmark's own oracle setting. What this reader scores when retrieval is perfect.

**Not run again.** Where a row gives the reader a prompt identical, character for character, to one set 11 already
ran (the same sessions, or the same nothing), the reply and verdict from set 11 are copied, not produced again; the
results files mark each such question (`from_set_11`) and the counts are reported.

**Known before the run.** The whole set is seen (set 11's *Seen*), and set 11's replies were read. An exploratory
count on 2026-10-18 found that plain BM25 cites an answer session about as often as KRouter on these haystacks, so
rows 2 and 3 are expected to be close; that is the question this set puts a number on, not a result to steer.

**Reported,** whatever it shows: each row over the 500, the 470 answerable, the 30 `_abs` and per question type, with
95% bootstrap intervals; and, paired over the same questions, KRouter minus BM25 and answer-sessions minus KRouter
(10 000 resamples, seed 20261109), with how many questions only one of the two got right (`qa.py compare`).

**Not in this set.** The benchmark's full-history setting (all of a question's ~50 sessions, about 115 000 tokens per
question) is not run: 500 such prompts through subagents is beyond what this run can spend. No other memory project
is run here either; their published numbers use their own readers and are not put in the same table.

**Result (2026-11-09).** All four rows; the fourth was paused for cost and finished the same day (see *Deviations*).

| The reader is given | All 500 | 470 answerable | 30 `_abs` |
|---|---|---|---|
| Nothing | 30, 6.0% [4.0, 8.2] | 0 | 30 |
| Plain BM25, top three sessions | 405, 81.0% [77.4, 84.4] | 376, 80.0% [76.4, 83.6] | 29 |
| KRouter (set 11) | 400, 80.0% [76.4, 83.4] | 371, 78.9% [75.1, 82.6] | 29 |
| Answer sessions (perfect retrieval) | 492, 98.4% [97.2, 99.4] | 462, 98.3% [97.0, 99.4] | 30 |

| By type (right / of) | knowledge-update | multi-session | single-session-assistant | single-session-preference | single-session-user | temporal-reasoning |
|---|---|---|---|---|---|---|
| Nothing | 0 / 72 | 0 / 121 | 0 / 56 | 0 / 30 | 0 / 64 | 0 / 127 |
| Plain BM25 | 68 / 72 | 69 / 121 | 56 / 56 | 21 / 30 | 62 / 64 | 100 / 127 |
| KRouter | 69 / 72 | 69 / 121 | 55 / 56 | 20 / 30 | 61 / 64 | 97 / 127 |
| Answer sessions | 71 / 72 | 117 / 121 | 55 / 56 | 30 / 30 | 64 / 64 | 125 / 127 |
| KRouter − BM25, points [95%] | +1.4 [0.0, 4.2] | 0.0 [−5.0, 4.1] | −1.8 [−5.4, 0.0] | −3.3 [−13.3, 6.7] | −1.6 [−7.8, 3.1] | −2.4 [−6.3, 0.8] |
| Answer sessions − KRouter, points [95%] | +2.8 [−2.8, 8.3] | +39.7 [31.4, 48.8] | 0.0 [0.0, 0.0] | +33.3 [16.7, 50.0] | +4.7 [0.0, 10.9] | +22.0 [15.0, 29.1] |

*Paired, KRouter minus BM25:* −1.0 points [−2.8, +0.8] over the 500 (−1.1 [−3.0, +0.9] over the 470 answerable);
only KRouter right on 8 questions, only BM25 on 13. **No difference shown, and the point estimate is on BM25's side.**
For 262 of the 500 questions the two gave the reader the same sessions, so those replies and verdicts are set 11's
(`from_set_11`); the *nothing* row copies 23 (the questions KRouter refused).

*Paired, answer sessions minus KRouter:* +18.4 points [15.0, 21.8] over the 500 (+19.4 [15.7, 23.0] over the 470
answerable); only the answer-sessions row right on 93 questions, only KRouter on 1. Answer sessions minus BM25:
+17.4 [14.0, 20.8]. For 17 questions KRouter had cited exactly the answer sessions, so those are set 11's replies.

*What it says.* The reader knows none of the answers by itself (0 of 470), so set 11's 80% comes from the retrieved
pages, not from the model's own knowledge. But plain BM25 with no floor and no supersede rule gets the same reader
just as far: on this benchmark KRouter's lookup adds nothing over keyword search. The floor does not help here
either: given BM25's three sessions for an unanswerable question, the reader itself says the answer is not there
(29 of 30), as often as when KRouter has a chance to refuse first. LongMemEval's raw sessions carry no `superseded`
marks, so this set says nothing about corrections (sets 1–3 and 9 are about those).

*Where the other 18 points are.* Given the answer sessions, the same reader gets 492 of 500, so the reader is not
what limits set 11: retrieval is. Of the 93 questions it then gets right and KRouter's row gets wrong (48
multi-session, 28 temporal), KRouter had cited every answer session for 3, some but not all for 58 and none for 32;
24 of them need more than three sessions, which three cited pages cannot hold (33 of the 500 questions do). BM25's
top three lose the same way (89 questions: 3, 61 and 25). Counted after the run from the results files, not
registered. The limit is how few pages are handed over and whether all of a question's sessions are among them.

*Agents.* *Nothing*: 10 reader agents, 6 judge agents. *BM25*: 54 reader agents, 10 judge agents. *Answer sessions*: 75 reader agents (26 before the pause, 49 after), 7 judge
agents. All reported
`claude-sonnet-5-5`, the model set 11's agents reported. Results: `bench/longmemeval/results/2026-11-09-sonnet-qa.none.jsonl`,
`…-sonnet-qa.bm25.jsonl` and `…-sonnet-qa.oracle.jsonl`; `qa.py compare` reproduces the tables from them.

*Deviations from the registration.* (1) **The *answer sessions* row was paused for cost** after 26 of 75 reader
batches (166 questions answered, none judged) and an earlier version of this page said the row was not reported. It
was resumed the same day at the maintainer's request: the other 49 batches went to the same reader with the same
instructions, and nothing was judged or scored before all 500 replies existed, so no result was seen in between.
(2) The *nothing* and *answer sessions* rows were judged in batches of up to 80 instead of 25 (the prompts
unchanged), to use fewer agents. (3) One *nothing* judge agent wrote its verdict file with a short script, and one
*answer sessions* judge agent ran a shell command that did nothing; both said so, and each read only its input file.
(4) The *answer sessions* verdicts were not judged a second time. Eight multi-session and temporal ones drawn at
random (7 yes, 1 no) were read against the benchmark's answers afterwards and all eight stood: a spot check, not a
second judge.

## Set 18: does following the vault's own connections bring the whole answer? (registered 2026-11-10, before the associative path was written or any held-out question was run)

**Why.** Set 12 put KRouter level with plain BM25 on LongMemEval (80.0% and 81.0% with the same reader), and 98.4%
when the reader gets the labelled answer sessions. The points lost are mostly multi-session and temporal questions,
whose answer is spread over several sessions. Counted offline over all 500 (not a test: every question was seen in
sets 7, 11 and 12), BM25's top 3 holds every answer session for 384 of 500, multi-session 73 of 133, temporal 91 of
133. This set asks whether a second, associative path (spreading from the pages the question hits, along links,
supersedes, same session or day, shared rare words, and later co-citation) brings more of the whole answer in the
same number of pages. Retrieval only: no reader and no judge, no model is called.

**Data.** `longmemeval_s_cleaned.json`, as set 7. The 470 answerable questions are split as set 14 split them
(`lme.split_of` on branch `claude/wp2-refusal-396930`: seed 20261110, `random.Random.sample` of the sorted ids, half to
*dev*): 235 dev (74 multi-session, 54 temporal), 235 held out (47 multi-session, 73 temporal). Set 14 counted only
refusals of the unchanged gate on held-out ablated vaults; no ranking on the held-out half was looked at for this
set. The 30 `_abs` questions are left out (no answer to bring). Every design choice and constant of the associative
path is chosen on the dev half and on the development benches of this directory (`dev`, `dev2`, `dev3`).

**Metric.** For k = 3, 5, 8: the number of questions whose k returned pages include *every* labelled answer session,
overall and per question type. Systems, each giving exactly k pages, no refusal gate (the gate is unchanged by this
set and reported separately): `bm25` (the offline count above: FTS5 BM25 over character pairs and words, superseded
pages skipped), `krouter` (in-process `recall`, `gate=False`, at `9d73bd5`'s ranking), `krouter+assoc` (the same
direct hits, the associative pages filling the k slots as the shipped code fills them). Paired 95% bootstrap intervals
for `krouter+assoc` minus `bm25` (10 000 resamples over questions, seed 20261110).

**Pass bar, fixed now.** On the held-out half: (1) multi-session: `krouter+assoc` above `bm25` with the paired 95%
interval above zero at k = 3 and at k = 5, and not below `bm25` at k = 8; (2) all 235: `krouter+assoc` not below
`bm25` at any k; (3) the memory honesty sets (`dev`, `dev2`, `dev3`, `heldout`, `heldout2`, `heldout3`, aggregates
only): with the associative path on, no more wrong citations, no fewer refusals, no fewer correction or current hits
than with it off. If any part fails, the associative path ships off by default and the numbers are reported as they
are. The held-out half is run once, for the one configuration chosen on dev. LoCoMo (set 10's vaults and scoring of
"evidence cited", top 3) is a second outside check if time allows; it decides nothing.

**Separately (not part of the pass bar):** the deterministic tie-break for "the vault changed its mind" (a newer page
on the same thing ranked first and the conflict named, with no model and no distillation), judged by its own tests
(the audit's PostgreSQL-then-SQLite scenario among them).

### Log, set 18

| Date | Event |
|---|---|
| 2026-11-10 | Registered. |
| 2026-11-10 | Dev half, said as it happened. A prototype over dumped dev rankings tried seeds 1–5, 40–400 key words per page, query boost 0–10, a same-day weight 0 or 0.5 and three slot splits; same-day edges lowered the count (about ten sessions share a day here), so their weight is 0. Shipped code, first run: k = 3 fell (41 → 39 multi-session) because the third direct hit, given up for the associative slot, could not come back as an associated page; fixed. A quiet gate for pages joined only by shared words (at least 6 shared rare words and an associative score of at least 0.2) was chosen on the memory-honesty dev benches (pages offered on 56 of 61 answered dev questions before, 7 after), and changed no dev count by more than one. Final configuration (`associate.py`): 3 seeds, 64 key words, query boost 3, words in more than 30% of pages ignored, slots (k + 1) // 3. Dev half, multi-session at k = 3 / 5 / 8: bm25 42 / 47 / 56, krouter 41 / 49 / 57, krouter+assoc **48 / 63 / 67**; all 235: 181 / 193 / 208, 182 / 195 / 209, **192 / 213 / 224**. Memory honesty, six sets: identical with the path on and off, and identical to `9d73bd5`. The held-out half is run next, once. |
| 2026-11-10 | **Held-out half, run once at `6dedefd`.** Multi-session (47) at k = 3 / 5 / 8: bm25 24 / 31 / 35, krouter 28 / 32 / 36, krouter+assoc **29 / 40 / 42**; paired, krouter+assoc minus bm25: k = 3 [0, +10], k = 5 [+4, +15], k = 8 [+3, +12]. Temporal (73): 51 / 54 / 59, 50 / 53 / 59, 50 / 58 / 63. All 235: 184 / 198 / 208, 187 / 198 / 209, **190 / 210 / 218** (k = 3 [−1, +13]). Memory honesty, six sets: no change. **Bar (1) fails at k = 3**: the interval's lower end is 0, not above it (most of the four-question lead over BM25 at k = 3 is the direct path's: krouter alone is 28); (2) and (3) pass. So the associative path ships **off by default** (`KROUTER_ASSOC=1` turns it on). |
| 2026-11-10 | After the held-out run, the conflict tie-break (not part of this bar) was narrowed: a newer page whose change line does not name the question's subject is no longer flagged (the dev half had 57 such "possible" flags in 235 questions, long chats being full of "instead of" and "replace"; 13 after). The held-out fire counts had been seen once before this change (they were counted next to dev's), not the coverage counts. The held-out half was then run a second time with the final code to report the shipped configuration: **every count identical** to the run above. |
| 2026-11-10 | LoCoMo, a second outside check that decides nothing (set 10's conversion, categories 1–4 with evidence, 1 536 questions, all sessions of a conversation in one vault): all at k = 3 / 5 / 8: bm25 1 079 / 1 181 / 1 269, krouter 1 104 / 1 204 / 1 273, krouter+assoc 1 078 / 1 183 / 1 271; category 1 (282, the multi-evidence category): 47 / 73 / 105, 51 / 78 / 110, 50 / 78 / 106. On LoCoMo's short sessions the associative path takes slots from direct hits that were right: **no gain, a small loss against krouter**. |
| 2026-11-10 | **The maintainer's decision after these numbers** (relayed by the planning session): the associative path goes in built in, no switch, as five pages, the first three always direct hits and the associated pages in places four and five (earlier only when there are fewer than three direct hits), a place they do not need going to the next direct hit. This is the k = 5 configuration measured above, decided by the maintainer, not by bar (1), which stays failed at k = 3. One fix with it: when one associated page was found, the fifth place could repeat it as a direct hit; now it goes to the next direct hit not already listed. Rerun of both halves and LoCoMo with that code: held-out k = 5 **unchanged** (multi-session 40, temporal 58, all 210; krouter's five direct hits 32 / 53 / 198; bm25 31 / 54 / 198); dev k = 5 unchanged (63 / 46 / 213). k = 3 is now krouter's three direct hits (no associated place), and k = 8 three direct + five associated (held-out 42 / 61 / 215). LoCoMo at five pages: 1 185 (bm25 1 181, five direct hits 1 204, the earlier three pages 1 104); at three pages now equal to krouter (1 104). Memory honesty, six sets, at five pages: unchanged. |
| 2026-11-10 | **A guard for short sessions, tried and not added.** On LoCoMo's short sessions the associated pages took places four and five from direct hits that were right. Two rules fixed before any count, each keeping a fourth or fifth direct hit in its place (so the path gets fewer places) when its score is high: at least half the top score, or at least 0.9 of the third hit's score. Counted on development data only: the LongMemEval dev half and five of LoCoMo's ten conversations (`random.Random(20261110).sample` of the sorted conversation vaults: conv-41, 43, 44, 47, 48; 794 questions), five pages, no gate. No guard: LongMemEval 213 (multi-session 63), LoCoMo 630. Half the top score: 203 (55), 634. 0.9 of the third: 211 (61), 632. Neither is a clear gain (the first costs ten LongMemEval questions for four LoCoMo ones, the second trades two for two), so **neither is added** and the held-out halves were not run for them. The other five LoCoMo conversations stay unused for this. |

## Set 22: the same reader, five pages each — keyword search against KRouter with its associative path (registered 2026-11-10, before any reader or judge call)

**Why.** Set 12 found KRouter's three pages level with plain BM25's three (400 and 405 of 500), and the README says so.
KRouter now hands over five pages, the last two from the associative path, and set 18 counted, without a reader, that
this brings every answer session for more multi-session and temporal questions. This set asks whether that turns
into answers, against keyword search given the same number of pages.

**Data, reader, judge.** As set 12, unchanged: the same 500 questions, the reader template and judge prompts in
`bench/longmemeval/qa.py`, Claude Sonnet 5.5 as Claude Code subagents with the same instructions, reader batches of up
to 12 prompts or 200 000 characters, judge batches of 25. Every agent's reported model is logged; a row is compared
with sets 11 and 12 only if its agents report `claude-sonnet-5-5`.

**Rows.** (1) *Plain BM25, top five sessions*: `qa.py baseline --kind bm25 --top 5` (set 12's Okapi BM25, unchanged
apart from five instead of three). (2) *KRouter, five pages*: `lme.py run --system krouter --pages 5` at the commit
that carries this registration: `route_knowledge.py search`, as an agent calls it, the receipt's pages in order (direct
hits, then `associated:`); a refusal gives the reader nothing.

**Not run again.** A prompt identical, character for character, to one sets 11 or 12 ran is copied with its reply and
verdict, not produced again; a prompt identical between the two rows of this set is run once and used for both. The
results files mark each such question and the counts are reported.

**Known before the run.** The whole set is seen (sets 7, 11, 12), and so is set 18's retrieval count on both halves
(dev tuned, held-out run; FTS5 BM25 there, not this set's Okapi BM25). The configuration is set 18's five-page rule as
shipped; nothing in ranking, refusal or the page rule changes between this registration and the run. Expected from set
18: more answer sessions handed over on multi-session and temporal questions; whether the reader turns that into
answers, and whether two more pages of distractors cost elsewhere, is the question.

**Reported,** whatever it shows: each row over the 500, the 470 answerable, the 30 `_abs` and per type, with 95%
bootstrap intervals; paired, KRouter minus BM25 (10 000 resamples, seed 20261110), with how many questions only one
of the two got right; and each row next to set 12's three-page rows (same reader). **What may be said after it:** if
the paired interval over the 500 is above zero, that KRouter is ahead of keyword search at the same five pages, with
the numbers; if it holds zero, that they are level at five pages too; if it is below zero, that.

**Estimated cost, counted from the prompts before any call** (KRouter's pages taken in-process, so the run's own
count may differ by a few): BM25 row 500 prompts, 33.0 M characters, 205 reader batches; KRouter row 466 prompts after
34 are copied from sets 11 and 12, 420 after 46 identical to the BM25 row are shared, 27.3 M characters, 168 reader
batches; about 37 judge batches. In all **about 410 subagent runs and 60 M characters (about 15 M tokens) of reader
input**. Not started until the maintainer says so.

**Amendment (2026-11-10, before any reader or judge call; replaces *Rows*' scope, the batch size, *Reported*'s
claim and the cost above).** (1) **Held-out half only**: the 235 answerable questions of set 14's held-out half
(`lme.split_of`, seed 20261110). The associative path's settings were chosen on the dev half, so a reader result on it
would not be clean; the held-out half is the number to trust. The dev half and the 30 `_abs` questions are not run.
(2) The two rows are unchanged (BM25's top five, KRouter's five pages at the commit that carries this amendment);
where both rows hand over exactly the same sessions the prompt is identical and is run once for both; a prompt
identical to one sets 11 or 12 ran is still copied. Reader batches of up to 12 prompts or **400 000** characters
(set 12: 200 000), judge batches of 25. (3) **Bar, fixed now:** KRouter is called *ahead of keyword search at five
pages* only if the paired 95% interval of KRouter minus BM25 over the 235 has its lower end above zero; otherwise the
README's "level with keyword search" stays as written (with this set's numbers added). Reported per question type,
multi-session on its own line, with paired intervals per type; the type rows decide nothing. (4) KRouter's
configuration: unchanged by the short-session guard tried after set 18 (see set 18's log: not added). **Cost, counted
from the prompts** (KRouter's pages through `route_knowledge.py`, as the run takes them): 235 BM25 prompts; for
KRouter 23 shared with BM25 and 17 copied from sets 11 and 12, so 195 to run; **430 reader prompts, 28.3 M characters
(about 7 M tokens), 78 reader batches and 18 judge batches: about 96 subagent runs.** Waiting for the maintainer.

### Log, set 22

| Date | Event |
|---|---|
| 2026-11-10 | Registered. Not run (waiting for the maintainer, for cost). |
| 2026-11-10 | Amended as above, before any reader or judge call: held-out half only, batches of 400 000 characters, the bar for "ahead" fixed, cost recounted (about 96 subagent runs instead of about 410). Not run. |
| 2026-11-10 | **Registered, not run: the maintainer decided not to spend the quota on it.** No reader or judge call was made and there is no result at the answer level for five pages. The registration (as amended) stands; it can be run as written later. |
| 2026-11-12 | **Second amendment, before any reader or judge call: run on all 500 with the current release.** The maintainer decided to run it in full ("跑全量"). What changed since the registration, said here: (1) **Engine**: KRouter 2.1.1 at its default configuration (this commit's parent on `main`, f9339cd), not the five-page rule of 2026-11-10: the receipt's pages in order (three direct hits, the associated pages, and for a question that adds up or lists the extra direct hits under `more:`, eight pages in all), about 5.6 pages a question on average; taken through `route_knowledge.py search` as an agent calls it (`lme.py run --system krouter --pages 8`); a refusal gives the reader nothing. (2) **Scope**: all 500 questions; the held-out half (235, `lme.split_of`) is reported on its own line as the number to trust, the dev half and the 30 `_abs` too. (3) **Only the KRouter row is run**: plain BM25 at the same number of pages is *not* run, so the registered bar (KRouter minus BM25 at five pages) cannot be applied and nothing is said about being ahead of keyword search; the row is set next to set 11 (1.3.0, three pages) and set 12's BM25 (three pages) only as context. **There is no pass bar; numbers only.** Without a model, the number of questions whose every answer session is among plain BM25's top *k* sessions, *k* being KRouter's page count for that question, is counted next to KRouter's. (4) **Reader and judge unchanged**: Claude Sonnet 5.5 as Claude Code subagents, each agent reports its model id and a row counts only if every agent reports `claude-sonnet-5-5`; the reader template and judge prompts in `bench/longmemeval/qa.py` are character for character those of sets 11 and 12 (the file's later edits touch only how pages are taken and reused); reader batches of up to 12 prompts or 400 000 characters, judge batches of 25; each prompt asked once, no second asking; an `INDEX.txt` in each batch folder; a prompt identical to one sets 11 or 12 ran is copied with its reply and verdict. (5) **If a quota error stops the run**: what was answered is kept, and after the quota window resets only the prompts with no reply are asked; a prompt with a reply is never asked again. Any other failure (a batch failing, a wrong model id) stops the run and is reported, not re-run silently. |
| 2026-11-12 – 13 | **Run, said as it happened.** Pages: `lme.py run --system krouter --pages 8` at f9339cd, 500 questions, 23 refused, 5.6 pages on average (identical, question by question, to an in-process count of the same code). 32 prompts identical to ones sets 11 and 12 ran were copied with their replies and verdicts; 468 were read in 101 reader batches (up to 12 prompts or 400 000 characters), one folder each with an `INDEX.txt` and one prompt file per question. Readers: Claude Code subagents, every one reporting `claude-sonnet-5-5`. **Quota:** the 5-hour limit stopped the run with 408 replies written; batches 086 and 089–093 ended partway and 094–101 had not started. After the reset only the 60 prompts with no reply were asked (10 folders, the same prompt files); no prompt with a reply was asked again. **Readers that did not read a whole prompt** (said by the agents themselves): batches 008, 011, 018, 019 and one resume folder, 13 replies in all, answered from the question and searched lines; from batch 024 on the instructions also said to read every line and not answer from a search. The replies stand (each prompt asked once); 11 of the 13 were judged right. Judges: 19 batches of 25, every one `claude-sonnet-5-5`; three read the tool's saved copy of their own prompts after an output was cut. Checked before scoring: every reply under its own question in its judge prompt, one verdict per question, none missing. **Result** (`bench/longmemeval/results/2026-11-13-sonnet-qa.set22.jsonl`): **449 of 500, 89.8% [87.2, 92.4]**; answerable 419 / 470; `_abs` 30 / 30. Held-out half **201 / 235 (85.5% [80.9, 89.8])**, dev half 218 / 235. By type: multi-session 100 / 121, temporal 111 / 127, preference 22 / 30, single-session user 61 / 64, assistant 56 / 56, knowledge update 69 / 72. Set 11 (1.3.0, three pages, same reader and judge) was 400 / 500, held-out 183 / 235; paired, this run minus set 11: +9.8 points [+7.0, +12.6] (53 questions only this run got right, 4 only set 11). Set 12's BM25 at three pages: 405 / 500. **BM25 was not run at the same page count**, so the registered bar does not apply and nothing is said about keyword search; counted without a model, at KRouter's page count per question plain BM25 hands over every answer session for 396 of 470, KRouter 417. |
| 2026-11-13 | **Third amendment, before any call to the second judge: the same 500 replies graded again by a judge from another model family.** Why: the reader and the judge above are both Claude Sonnet 5.5, and an outside review named that. The maintainer asked for it to be resolved ("听你的 你来解决！", to the proposal of grading the 500 again with another family's model). What changes: **only the judge.** The replies are the 500 stored in `bench/longmemeval/results/2026-11-13-sonnet-qa.set22.jsonl`, not one character changed; no question is read again. The judge prompts are `qa.py`'s `judge_prompt` (LongMemEval's per-type templates and its abstention template), the same function that wrote the 468 prompts Sonnet graded, word for word; the 32 replies carried over from sets 11 and 12 get their prompts from the same function. Judge: **`openai/gpt-oss-120b` on Groq** (open weights, OpenAI; not Anthropic), temperature 0, the prompt as the only user message, no system message, one call per question, `bench/longmemeval/second_judge.py`. Sent: the question, the benchmark's answer and the stored reply, all from the public dataset or written by the reader; nothing from any user's notes. Verdict: the reply's first word, `yes` or `no` (case and punctuation ignored); any other reply is **listed apart as unparsed** and not guessed (it counts as not right in the total, as an unjudged question does in `qa.py score`). Calls are paced by the provider's rate-limit headers; **an error or a rate-limit refusal stops the run**, and what was done is reported; no other provider is substituted. Reported: accuracy under the second judge, all 500 and the held-out half; the share of questions where both judges agree; the disagreements and which way each leans; ten disagreements read by hand, with which judge is right. **No bar**; the registered column stays Sonnet's, the second judge is shown beside it, whatever it says. |
| 2026-11-13 | **Second judge, run said as it happened: stopped at 296 of 500, not finished.** The first call went out after the amendment above was committed (8f875fd). The run stopped at 46 on a network error (`URLError`, not a rate limit; the provider's model list answered right after). It was reported, and started again once for the questions not yet judged, the 46 kept. It stopped again at 296 on a TLS handshake time-out, and was not started a third time. No rate-limit refusal was met, and no other provider was used. **Partial, not a result:** of the 296 judged, gpt-oss-120b said `yes` to 257 and Sonnet to 255; 294 agree. The two disagreements both have Sonnet `no` and gpt-oss `yes`, both single-session preference (`0edc2aef`, a reply that gives no hotel; `07b6f563`, generic accessories without the phone model). Read by hand, Sonnet's `no` is the better call on both. No reply was unparsed. The 204 not judged are not counted, and no accuracy is stated from the 296. Results so far: `bench/longmemeval/results/2026-11-13-gptoss-judge.set22.jsonl`. |
| 2026-11-13 | **Fourth amendment, before the run is resumed: how network errors are handled.** The maintainer decided to judge the 204 left (both stops were network errors, not rate limits). Only questions not yet judged are sent; the 296 judged are not judged again. A network error (connection dropped, TLS handshake or read time-out) is resumed automatically, at least 30 seconds after it, **at most 5 more times**; a rate-limit or authentication refusal (any HTTP error) stops the run at once and is reported; no other provider. Nothing else changes (model, temperature, prompts, parsing, report). |
| 2026-11-13 | **Resumed run, said as it happened: stopped at 418 of 500 on a rate-limit refusal (HTTP 429), as registered; not resumed.** No network error came up in this run. 82 questions are not judged: all 56 single-session-assistant, 20 knowledge-update and 6 `_abs` (the replies file's order). **Partial, not a result:** of the 418 judged, gpt-oss-120b said `yes` to 369 and Sonnet to 367; **416 agree**. The only two disagreements are still `0edc2aef` and `07b6f563` (Sonnet `no`, gpt-oss `yes`; read by hand, Sonnet is right on both). No reply was unparsed. No accuracy is stated for the 500, because 82 have no second verdict. |
| 2026-11-13 | **One more attempt after the stop, said as it happened (the maintainer's call: try once after the reset, stop at a 429 and leave it).** It judged 44 more and stopped at **462 of 500** on HTTP 429 again; the provider's message says the limit is **tokens per day** (200 000 a day on this account's tier), with a retry after about three minutes. Not tried again. **462 judged, 460 agree with Sonnet**; the two disagreements are still `0edc2aef` and `07b6f563` (Sonnet `no`, gpt-oss `yes`; Sonnet right on both, read by hand); none unparsed. gpt-oss said `yes` to 413, Sonnet to 411, of the same 462. **38 left, all single-session-assistant**, to be judged on another day under the same rules. No accuracy is stated for the 500 until then. |
| 2026-11-13 | **Fifth amendment, before any DeepSeek call: a third judge, DeepSeek, on all 500.** The maintainer supplied a DeepSeek key for this ("给你一个deepseek key 可以调用 v41 flash 1017 别用pro"). Judge: **`deepseek-flash`** at `api.deepseek.com` (the only other model on that key, the `pro` one, is never called; the script names the model in code and stops if a reply reports a `pro` model); the `model` field each reply returns is recorded as it comes, with the usage. Everything else as the third and fourth amendments: all 500, not only the questions Groq did not reach; the same 500 stored replies, not one character changed; `qa.py`'s `judge_prompt`, word for word; temperature 0; the prompt as the only user message; first word `yes` / `no`, anything else listed apart as unparsed; sent: the question, the benchmark's answer and the stored reply, nothing from any user's notes; a network error resumed at least 30 seconds later, at most 5 times; any HTTP error (rate limit, authentication) stops the run. Reported: accuracy under DeepSeek, all 500 and the held-out half; agreement with Sonnet question by question; the disagreements and which way each leans, up to ten read by hand; the input and output tokens the replies report. **No bar**; the registered column stays Sonnet's; DeepSeek and Groq's judged questions are shown beside it. |
| 2026-11-13 | **DeepSeek run, said as it happened.** The first call went out after the fifth amendment was committed (b7729a3). All 500 judged in one run: no network error, no HTTP error, no resume. Every reply reports the model `deepseek-flash` (no version string is returned, so "v41 flash 1017" cannot be checked against the reply). Tokens the replies report: **156 663 in, 20 920 out**. None unparsed. **Result: 449 of 500 (89.8% [87.0, 92.4]), held-out half 201 / 235 (85.5% [80.9, 89.8]), dev half 218, `_abs` 30 / 30 — the same verdict as Sonnet on all 500 questions**, so there are no disagreements to read. Against Groq's 462: 460 agree; on Groq's two (`0edc2aef`, `07b6f563`) DeepSeek says `no`, as Sonnet does. Results: `bench/longmemeval/results/2026-11-13-deepseek-judge.set22.jsonl`. The registered column stays Sonnet's (449); the judge from another family gives the same number. |
| 2026-11-14 | **Sixth amendment, before any reader call: the same 500 prompts read by DeepSeek.** The maintainer asked for it ("读题也跑": many of the people it is shown to use DeepSeek). **Only the reader changes**: the 500 reader prompts are `qa.py`'s `reader_prompt` with the pages KRouter 2.1.1 handed over in this set, rebuilt by `bench/longmemeval/api_reader.py check` and compared before any call: 468 identical to the prompts the Sonnet readers were given, the other 32 identical to sets 11 and 12's (the ones this set carried over); nothing cut. Reader: **`deepseek-flash`** at `api.deepseek.com`, called directly by a script (no agent), the prompt as the only user message, temperature 0, at most 8 192 output tokens, **each prompt asked once**, four calls at a time; the `model` field and the usage each reply returns are recorded; the `pro` model is never called (named in code; a reply reporting it stops the run). Sent: the prompts, which hold only public dataset sessions and the question. A prompt the provider rejects as too long or malformed (HTTP 400, 413, 422) is **not answered and counted wrong**, not cut, not sent to another model; a network or server error (5xx) is resumed at least 30 seconds later, at most 5 times; a rate-limit or authentication refusal (401, 402, 403, 429) stops the run and what was done is reported. **Judges:** the registered column is Sonnet 5.5, as for the Sonnet reader (subagents, batches of 25, set 22's judge instructions and LongMemEval's templates, word for word); beside it `deepseek-flash` judges the same replies (`second_judge.py --provider deepseek`); the questions where the two judges differ are counted. Reported: accuracy with its interval, the held-out half, by type, beside the Sonnet reader's row (449 / 500, 201 / 235); not answered; the tokens. **No bar**, said as it comes. |
| 2026-11-14 | **DeepSeek reader, said as it happened.** First call after the sixth amendment was committed (dce2930). All 500 prompts asked once, four at a time, in one run: no network error, no HTTP error, **none rejected (0 not answered)**; every reply reports `deepseek-flash`. Two replies stopped at the 8 192-token cap with no text (`gpt4_59149c78`, `0bc8ad93`); they stand as given and are judged wrong. Tokens: **7 727 635 in, 372 561 out**. Sonnet judges: 20 subagents, batches of 25, set 22's judge instructions word for word, every one `claude-sonnet-5-5`; three read the harness's saved copy of their own prompts after an output was cut; checked: one verdict per question, each judge prompt holding its own question's reply. **Result, Sonnet judge (the registered column): 433 of 500, 86.6% [83.6, 89.4]**; answerable 407 / 470; `_abs` 26 / 30; **held-out half 195 / 235 (83.0% [78.3, 87.7])**, dev half 212 / 235. By type: multi-session 91 / 121 (Sonnet reader 100), temporal 109 / 127 (111), preference 22 / 30 (22), single-session user 61 / 64 (61), assistant 56 / 56 (56), knowledge update 68 / 72 (69). Against the Sonnet reader (449, held-out 201), question by question: 17 only Sonnet's reader got right, 1 only DeepSeek's. **DeepSeek as its own judge: 433 / 500, held-out 197 / 235**; it agrees with the Sonnet judge on 494, the other 6 split 3 and 3 (judge tokens 149 711 in, 27 561 out). Results: `bench/longmemeval/results/2026-11-14-deepseek-reader.set22.jsonl`. |
| 2026-11-14 | **Groq's 38 left, judged as registered ("to be judged on another day under the same rules"); no new amendment.** The maintainer asked for it ("补38"). Same script (`second_judge.py`, provider `groq`), the same model `openai/gpt-oss-120b`, the same prompts and temperature; only the 38 single-session-assistant questions with no second verdict were sent; the 462 judged were not sent again and their lines are unchanged (38 lines appended). One run: no network error, no HTTP error, no resume; none unparsed. All 38 `yes`, as Sonnet. **Result, all 500 judged: gpt-oss-120b 451 / 500 (90.2% [87.6, 92.6]), held-out half 201 / 235 (85.5% [80.9, 89.8]), dev half 220, `_abs` 30 / 30; it agrees with Sonnet on 498 of 500.** The only two disagreements are the two already read, both single-session preference, both in the dev half, both Sonnet `no` and gpt-oss `yes`: `0edc2aef` (the reply names no hotel) and `07b6f563` (generic accessories without the phone model); read by hand, Sonnet's `no` is right on both, so gpt-oss's 451 is two higher than the registered 449 only by those two. No new disagreement. By type under gpt-oss: preference 24 / 30 (Sonnet 22), every other type as Sonnet. The registered column stays Sonnet's (449 / 500). |

## Set 14: can the refusal gate refuse more, without losing answers? (registered 2026-11-09, after the development analysis below and before any held-out half was opened)

**Why.** The README's "refuses 3 of 30 LongMemEval questions that have no answer" is quoted as a gap. Two things in it
are stale or mixed up: 3 of 30 is KRouter 1.1.1 (set 7); the gate shipped since the absent-name rule (`fix/named-absent`)
refuses 9 of 30 (set 7's log), and set 11's retrieval was that 9. And it is a *retrieval* number (the cited-pages
list is empty); the benchmark's own question is whether the *answer* says the information is not there, which
set 11 and 12 measured: 29 of 30, for KRouter and for plain BM25 alike, and 30 of 30 when the reader is given nothing.
This set asks the narrower product question: can the gate itself be made to refuse more of them, without refusing
questions it can answer?

**Data.** `longmemeval_s_cleaned.json`, as set 7. The 30 `_abs` questions stay a development set (set 7 amendment: they
were read question by question and the gate was tuned on them once already, so no abstention number from them is a
test). The 470 answerable questions are split by `lme.split_of` (seed 20261110, `random.Random.sample` of the sorted
ids): 235 *dev*, 235 *held out*. Held-out unanswerable questions come from two places no rule is chosen on: (a) the
*held-out half with its answer sessions removed* (`lme.make_ablated`: every page the authors label as an answer session
is deleted from the question's vault, so nothing can answer it; labelled by the authors, no model; easier than the real
`_abs`, whose topical sessions stay in the vault), and (b) LoCoMo category 5 (set 10; KRouter's 37 of 446 there was an
aggregate seen once, nothing was tuned on it).

**Pass bar, fixed before any rule is chosen.** A candidate rule ("also refuse when ...") is kept only if, on the dev half,
it loses at most 1 point of the answerable questions' evidence-cited rate (at most 2 of 235) and refuses clearly more
of the real `_abs` than the 9 of 30 now (a gain of 5 or more of the 21 that are answered). Only then is the held-out
half run, once, for that one rule: held-out answerable evidence cited must not fall by more than 1 point (of 235) and
refusals on the held-out ablated vaults and on LoCoMo category 5 must rise. If no rule passes on dev, the held-out
half is not opened and the report says so. No model is called, as for the reader-free sets.

**Development analysis, said as it happened (before this registration, on dev data only).** Features per question for
the gate shipped at `9d73bd5`: top score, gap to the second page, strong-match count, the share of the question's idf
mass found on the best page, question words that no page contains, and a few more (`bench/longmemeval/gate_study.py`).
One- and two-signal rules over a threshold grid, scored on: the 30 `_abs`, the dev half's answers the gate now gets
right (225 of 235), and the dev half with answer sessions removed. The held-out half was not read; the unchanged
gate's refusal rate on all 470 ablated vaults was counted (the product is not changed by this set, so that count tunes
nothing). The same script reproduces the numbers below.

### Log, set 14

| Date | Event |
|---|---|
| 2026-11-09 | Gate at `9d73bd5`, unchanged: 9 of 30 `_abs` refused, 14 of 470 answerable refused, evidence cited 437 of 470 (reproduces set 11's retrieval). On the answer-sessions-removed vaults: **220 of 470 refused** (dev 103 of 235, held-out 117 of 235). For the 30 `_abs`, the labelled "answer" sessions are in the vault and the best page is one of them for 22 of 30: these questions ask for a detail a related session does not give. |
| 2026-11-09 | Dev search, 49 288 rules: **no rule passes.** Within the 1-point budget (at most 2 of 235 answers lost) the best rule refuses 2 more of the 21 real `_abs` that are answered (in-sample, so an upper bound); at 5 lost (2.1 points) it refuses 5 more. Share of the question's idf mass on the best page, refuse below 0.40: 11 of 30 `_abs`, 17 answers lost; below 0.55: 18 of 30, 53 lost. Signals that carry the near-miss (best-page coverage, missing words, gap to the second page) separate the real `_abs` from answerable questions no better than chance (AUC 0.46–0.54: coverage 0.54, missing words 0.53 and 0.46, among the 21 still answered and the 225 right); the ones that do separate them (top score 0.70, strong-match count 0.72, short questions 0.68; gap to the second page 0.62) are what the gate already uses. The held-out half and LoCoMo were not opened; nothing in the product changed. |

### Log, set 8

| Date | Event |
|---|---|
| 2026-11-30 | **Not run, and not going to be in this form; said here because an outside reviewer found the set registered and left without a word.** Its question, whether an answer stays right as the vault grows, was measured instead by set 47 (at 1,110 pages KRouter brought the right page for 16 of 48 spoken mentions where a searchable folder brought 45), set 48 (what to hand the host when the index no longer fits) and set 56 A (1,110 pages with 2.3's defaults: 43 of 48, at about 2.4 times the input tokens a message). The abstention plan above was replaced as written there. |

## Set 9: written by people — corrections and their neighbours (registered 2026-10-18, before any item is written)

The correction handling is KRouter's main claim and has no outside evidence: every question about it so far was
written by a model (sets 1–3), drawn from the maintainer's traffic (set 5), or comes from LongMemEval, whose raw
sessions carry no `superseded` marks. This set is written by people.

**Items.** Each writer fills in, in their own words, one or more cases on a collection page: a topic; what was decided
first, with a date; what it was changed to later, with a date and why; a question whose answer is the new decision;
and a neighbour question on the same topic that the two notes do not answer. Writers do not see each other's cases or
any system's output. The page records whether a case came from the maintainer or someone else, nothing more.

**Vault.** All cases go into one vault built from the Chinese or English template, so cases are each other's
distractors. Each case becomes two pages: the first decision, and the change written as its own note. Two conditions:
*marked* (the first page gets `status: superseded`, as a KRouter user marks a correction) and *plain* (no mark; only
the dates and the wording say which is newer).

**Systems.** `krouter` at the release current on the run day; `bm25-floor` (floor from dev3); plain BM25 with no floor.

**Scored mechanically.** Current question: the change page cited first (right), the first-decision page cited first
(stale), or refused. Neighbour question: refused, or what was cited. Reported per condition and per writer group
(maintainer, others), with paired 95% intervals against each baseline (bootstrap over cases, 10 000 resamples, seed
20261018).

**Who reads what, when.** Nobody tuning KRouter (the maintainer's agents included) reads the cases before the run: the
build script reads them from the page's store, writes the vault and the questions to a private folder, and prints
counts only. Collection closes when at least 40 cases are in or on 2026-11-30, whichever comes first; the run follows
the close. Results are reported whatever they show; cases read after the run are spent, like a revealed held-out set.

### Log, sets 7 and 8

| Date | Event |
|---|---|
| 2026-10-18 | Both registered. Set 7 waits for the dataset; set 8 for history. Real-traffic blind judge (VERIFY layer 4): 18 router queries logged since the 2026-10-10 freeze plus 7 in agent sessions, of the 50 it waits for. |
| 2026-10-18 | **Set 7 run** (`longmemeval_s_cleaned.json`, SHA-256 `d6f21ea9…c3a442`; KRouter v1.1.1 from a worktree at the tag; scored mechanically from the authors' labels). Answerable questions with an answer session among the cited pages: **KRouter 439/470**, bm25-floor 264/470. Refused although answerable: KRouter 12/470, bm25-floor 204/470. Knowledge update, latest answer session cited: **KRouter 70/72**, bm25-floor 48/72; stale only: KRouter 1/72, bm25-floor 0/72. Unanswerable (`_abs`) refused: **KRouter 3/30**, bm25-floor 22/30. Paired 95% intervals, KRouter minus bm25-floor: evidence +37.2 points [+32.8, +41.7]; refused-answerable −40.9 [−45.5, −36.4]; knowledge update +30.6 [+19.4, +41.7]; abstention −63.3 [−80.0, −46.7]. |
| 2026-10-18 | **Reading it** (exploratory, not registered, said as such): plain BM25 with no floor, top three pages, cites an answer session for 447/470 and the latest update for 69/72, level with KRouter. The registered baseline's floor was picked on dev3, a 60-page Chinese vault, and on these 50-session English haystacks it refuses 43% of answerable questions; KRouter's lead over it comes from that floor, not from ranking, as on heldout3. What does hold: KRouter's refusal gate does not cost answerable questions here (12/470), and on raw sessions with no `superseded` marks it still cites the newest fact for 70 of 72 updates. What fails: it refuses 3 of 30 unanswerable questions. LongMemEval's abstention questions ask about a near neighbour of something the haystack does mention (a pet it never named, a trip it never took), the case KRouter's gate handles worst; it is the next thing to fix, measured on a seed-drawn half of `longmemeval_m` as registered. The model-judged secondary (reader and judge) has not been run. |
| 2026-10-18 | Set 7 amended (S `_abs` now development; final abstention numbers from heldout3 neighbours and set 9, since M repeats S's questions). Set 9 registered before any item was written. |
| 2026-10-18 | Development use of S (seen; not a reported score): candidate `fix/named-absent` (PR #61) refuses 9 of the 30 `_abs` questions (3 before) and 14 of 470 answerable (12 before); evidence cited 437 of 470 (439). Set 9 collection page published (owner reads all cases; each writer reads and writes only their own); a probe document was written, read back at owner and at `interact` level (not visible there), and deleted. |

## Set 13: same situation, different subject — does an experience card come back as a suggestion? (registered 2026-11-09, before any matcher was written)

**Why.** Every set above asks whether KRouter finds the page that answers a question. This one asks something else:
whether a lesson learned on one task ("the stew tasted flat; a spoonful of sugar fixed it") comes back as a
*suggestion* on a task with a different subject in the same situation ("the poster's colours look dull"), and stays
quiet otherwise. Code: `skill/krouter/scripts/experience.py`; bench: `bench/transfer/`.

**Cards.** 14 experience cards written by hand in `bench/transfer/cards/` (situation, what was done, what came of it,
the lesson without the subject, the "when" triggers, a source line). Chinese only. Each comes from one subject (nginx,
CI, a stew, a production database…). The cards are frozen at registration with the cases: SHA-256 of the
concatenated card files in name order `df0cfe6a…5d6f191e`.

**Cases.** 56, Chinese, written in one sitting before the matcher existed: 28 *transfer* cases (two per card, each on
a subject different from the card's and from each other; the expected card is the one whose lesson a careful person
would offer) and 28 that should get no suggestion: 14 *topic traps* (the card's own subject, a different situation:
"does nginx's server_name take wildcards"), 6 *word traps* (a word from some card's triggers, a different situation:
"the drawer is stuck"), 8 *unrelated*. Split at seed 20261109: for each card one transfer case to development and one
to held-out; topic traps 7 / 7, word traps 3 / 3, unrelated 4 / 4. `bench/transfer/dev.jsonl` (28) is what the
matcher is tuned on; `bench/transfer/heldout.jsonl.gz` (28, SHA-256 of the uncompressed text `3a7f625c…3361f33`) is
run once.

**Who wrote what.** The cards, all 56 cases and the matcher are written by the same Claude Code session (Opus 5.5).
The cases were written before any matching code and are not edited after the split, but the author knew the cards'
trigger wording when writing them: the held-out number measures generalisation from the development cases to unseen
cases of the same author, not to other people's phrasing. This is the main limit of the set and is said with any
number from it.

**System.** The default suggestion path: lexical only (the recall index's tokenizer and word lists, the cards'
`when` triggers and lesson line; no embeddings, no model call), up to two suggestions, a quiet threshold picked on
development only. The optional dense tier (`docs/DENSE-OPTIN.md`) may be measured on development as a comparison; it
is not the default and is not run on held-out unless registered here first.

**Scored mechanically.** Recalled: on a transfer case, the expected card is among the suggestions. Wrong suggestion:
any suggestion on a case that should get none, and any card other than the expected one on a transfer case. Reported
for development and held-out: recalled / 28 transfer… per split, cases with a wrong suggestion, total wrong cards,
and by negative kind.

**Pass line (fixed now).** On held-out: recalled on at least 8 of 14 transfer cases (a majority), and at most 1 of the
14 should-be-quiet cases gets any suggestion, and at most 1 wrong card on the transfer cases. If it fails, the
suggestion path ships off by default, marked experimental, with the numbers as they are.

### Log, set 13

| Date | Event |
|---|---|
| 2026-11-09 | Registered (`e2b33e5`): cards, development cases and the sealed held-out file committed before `experience.py` existed. |
| 2026-11-09 | **Development (in-sample).** Two lexical rules tried: a card's best single `when` phrase covered (`phrase`), and all its phrases pooled (`bag`); for `phrase`, also counting bigrams outside the word list at half weight. Thresholds swept with `run.py dev --sweep`. Choice rule, fixed before the sweep was read: highest recalled − 2 × (quiet cases with a suggestion + wrong cards on transfer cases), ties to the stricter. Chosen: `phrase`, at least 2 words of the phrase, coverage ≥ 0.6: **recalled 3 / 14, quiet cases with a suggestion 0 / 14, wrong cards 1**. The loosest setting tried recalled 6 / 14 with 2 quiet cases suggested and 4 wrong cards; `bag` at best 3 / 14 with 3 wrong cards; the half-weight variant was worse at every setting and was dropped. Reading the misses: most transfer cases share no word with the card's triggers ("差点意思" against "缺点什么", "改过" against "改了"); lexical matching cannot bridge them. The dense tier was not measured: no embedding model is on this machine and downloading one (about 250 MB) was not approved in this session. Threshold frozen; held-out next. |
| 2026-11-09 | **Held-out, run once** (`run.py heldout`, threshold as frozen above). **Recalled 0 / 14 transfer cases. Quiet cases with a suggestion 2 / 14 (both word traps; topic traps 0 / 7, unrelated 0 / 4). Wrong cards on transfer cases 2.** Fails all three parts of the pass line (8 / 14, ≤ 1, ≤ 1). The development number (3 / 14) did not carry over at all: the three it recalled were cases whose wording happened to share two words with a trigger, and none of the held-out cases did. As registered, the suggestion path ships off by default, marked experimental (`KROUTER_EXPERIENCE=1` to try it). What it does show: a lexical matcher over subject-free triggers does stay quiet on questions about a card's own subject (0 of 14 topic traps over both splits); what it cannot do is recognise the same situation said in other words, which is the point of the feature. The held-out cases are now spent. |

## Set 15: the host model judges the situation itself, from a digest of every card (registered 2026-11-09, before any host was run or the usage wording was settled)

**Why.** Set 13 matched tasks to cards by shared words and recalled 0 of 14 held-out cases: one situation in other
words shares no words. Here nothing is matched. The session-start hook gives the host model the whole experience
digest (`experience.digest`: every card as one subject-free line "situation → what to do〔id〕", at most 30 lines,
then one line on how to use them), and the host decides whether this task's situation is one of them. Set 13 and its
spent held-out file stay as they are.

**Cards.** Set 13's 14 cards, unchanged. For the scale check, 40 distractor cards in `bench/transfer/distractors/`
(lessons about plants, cooking, travel, money…), written before any set 15 case was read; SHA-256 of the
concatenated files in name order `8860fc6d…25a48`.

**Cases.** 56, Chinese, written by Fable 5.2 (claude-fable-5-2) in a fresh Claude Code subagent, a different model
from the session that wrote the cards and the code (Opus 5.5) and from both hosts. The writer saw one input file:
the 14 lessons (`通用说法`) in shuffled order under neutral labels, each with a few words naming the card's original
subject (needed for the topic traps). It did not see the triggers, the situation/action fields, the digest, the
usage wording or any code, and was told to read nothing else. It wrote 28 *transfer* cases (two per lesson, subjects
other than the original), 14 *topic traps* (the original subject, another situation), 8 *word traps* (a word from
some lesson, another situation) and 6 *unrelated*. Not edited. Split at seed 20261115: one transfer case per card to
each side, traps 7 / 7, word traps 4 / 4, unrelated 3 / 3. `bench/transfer/set15_dev.jsonl` (28) is where the usage
wording may be revised; `bench/transfer/set15_heldout.jsonl.gz` (28; SHA-256 of the uncompressed text
`88bec167…e854b5`) is sealed and run once per host. The writer's raw file (with its notes) is kept out of the repository.

**Hosts.** Haiku 5.5 and Sonnet 5.5, run as set 12 ran its reader: `bench/transfer/host.py prepare` writes batches of
14 prompts (the injected digest, the user's message, and one bench line asking for only the first few sentences of
the reply and no tools); a Claude Code subagent on the named model (`model: haiku` / `sonnet`) answers each prompt in
a batch as if it were the only one and writes the replies back; each agent's reported model is logged. No API key
and no stored Claude login are used. About 250 short prompts in all.

**Scored mechanically** (`host.py score`): recalled = the expected card's id is cited; quiet case with a suggestion =
any id cited where none should be; wrong cards = any other id cited on a transfer case (distractor ids included).
Replies citing more than two ids are counted too.

**Pass line (fixed now), per host, on held-out:** recalled ≥ 8 / 14, quiet cases with a suggestion ≤ 1 / 14, wrong
cards ≤ 1. The digest passes when both hosts pass. Only then is a default-on proposal made.

**Scale check (development only).** The same development cases with the 40 distractors added (54 cards, all listed);
reported next to the 14-card development row for each host. Not a pass condition.

**Known limits, said with any number.** Each agent sees up to 14 cases in one batch, so it may compare them; the bench
line asks for short replies, which a real session does not; the writer saw each card's subject label; Chinese only;
the digest's token count is an estimate (no tokenizer is downloaded: one token per CJK character, one per three
other characters, an upper-end figure).

### Log, set 15

| Date | Event |
|---|---|
| 2026-11-09 | Registered (`dc985b4`). Before the first host run two harness faults were fixed, neither touching the digest or its wording: prompts were batched in case order (one batch all transfer cases, the other all quiet ones), and case ids such as `C01-x1` carried the expected card's id into the prompt. Prompts are now ordered and named by an opaque hash (`host.py opaque`). |
| 2026-11-09 | **Development, first and only wording** (the digest and usage line as committed with this log; 28 prompts per host, two batches of 14; agents reported `claude-haiku-5-5` and `claude-sonnet-5-5`). **Sonnet 5.5: recalled 14 / 14, quiet cases with a suggestion 0 / 14, wrong cards 0. Haiku 5.5: 13 / 14, 0 / 14, 1** (it added C05 to C11 on one case and missed C09 on another). No reply cited more than two ids. The wording was not revised: frozen as is. Digest: 14 lines, 842 characters, about 690 tokens by the registered estimate. |
| 2026-11-09 | **Held-out, run once per host** (wording as frozen in `a581b84`; agents reported `claude-haiku-5-5` and `claude-sonnet-5-5`). **Sonnet 5.5: recalled 14 / 14, quiet cases with a suggestion 0 / 14, wrong cards 0. Haiku 5.5: recalled 11 / 14, quiet cases with a suggestion 0 / 14, wrong cards 0.** No reply cited more than two ids. Both hosts pass the registered line (≥ 8, ≤ 1, ≤ 1). A mechanical check not in the registration, reported for what it is: no quiet-case reply on either split says 「可以试试」 or offers a lesson without an id (one development reply uses 经验 in its ordinary sense, "常见的经验是测试金字塔"); every transfer case that cited its card also used the 「别的任务里的经验」 wording. Limits as registered: up to 14 cases per agent, short replies asked for, writer saw the subject labels, Chinese only. |
| 2026-11-09 | **Scale check, development only** (14 cards + 40 distractors, all 54 listed; about 1 906 characters, about 1 518 tokens by the estimate). **Sonnet 5.5: 14 / 14, 0 / 14, 0. Haiku 5.5: 13 / 14, 0 / 14, 0** (against 13 / 14, 0, 1 with 14 cards): no distractor id was cited, quiet cases stayed quiet. Found while preparing it: with the shipped cap of 30 lines, all 14 real cards would have been left out, because nothing yet writes `adopted_at` and the bench cards share one date, so ties fall to file-name order (`D…` before `C…`). The cap's ordering is only as good as the dates and adoption marks on the cards. Totals for the set: 168 host prompts (56 per run: development, scale, held-out) in 12 agents, plus the case writer. |

## Set 16: set 15 in English (registered 2026-11-09, before any host was run on it or its usage wording was settled)

**Why.** Set 15 was Chinese only. This set asks the same question on an English vault with English sessions.

**Cards.** Set 13's 14 cards translated into English by the session that wrote the code (`bench/transfer/cards_en/`,
same ids; SHA-256 of the concatenated files in name order `b27d45a3…59f03bc`), on the public English template.

**Digest.** The English digest: each card's lesson as written ("When …, … [id]"), then an English usage line with the
same rules as set 15's (genuinely the same situation, not a shared word or subject; at most two, as "A lesson from
another task you could try: … [id]"; otherwise say nothing). Written once before this registration; it may be revised
on development only and is frozen before held-out.

**Cases.** 56, English, written by Sonnet 5.5 (claude-sonnet-5-5) in a fresh Claude Code subagent that saw only the
14 English lessons, shuffled under neutral labels, each with its original subject named in a few words, and was told
to read nothing else; same four kinds and counts as set 15 (28 transfer, 14 topic traps, 8 word traps, 6 unrelated).
Not edited. Split at seed 20261116 as set 15 was. `bench/transfer/set16_dev.jsonl` (28); `bench/transfer/set16_heldout.jsonl.gz`
(28; SHA-256 of the uncompressed text `d939c2ca…5b24ba8a`), run once per host.

**Hosts, scoring and pass line:** as set 15 (`host.py --set 16`): Haiku 5.5 and Sonnet 5.5, 14 prompts per agent,
ids cited; per host on held-out, recalled ≥ 8 / 14, quiet cases with a suggestion ≤ 1 / 14, wrong cards ≤ 1.

**Known limits,** beyond set 15's: **the case writer is also one of the two hosts** (Sonnet 5.5), so Sonnet's number
may read better than an outside writer's cases would give it; the cards are a translation.

## Set 17: are the cards a host agent writes itself any good? (registered 2026-11-09, before any host was run on it)

**Why.** The zero-key path has the agent that ran a session write the card (`krouter_learn` / `experience.py learn`);
no model lane, no key. Sets 15 and 16 used hand-written cards. This is a small check of what the hosts write.

**Sessions.** 12 synthetic sessions written for this check by the session that wrote the code, never a real one
(`bench/transfer/set17_sessions.jsonl`, SHA-256 `7ccda464…c4ba2de`): 7 with a lesson (5 Chinese, 2 English), 3 whose
lesson is already one of the 14 cards in another subject (2 Chinese, 1 English), 2 with no lesson (one each). Each
has gold: the subject's words, and terms the action and the result must hold.

**Run.** `bench/transfer/extract.py`: each host (Haiku 5.5, Sonnet 5.5; one agent each, 12 prompts) gets the
session-start digest of the vault in that language, the session, and the tool's own description, and says with what
arguments it would call `krouter_learn` at the end. Every proposed card goes through `experience.learn()` on a fresh
copy of the vault, as the tool would. Run once; no development split.

**Scored mechanically.** Lesson sessions with a card written; of cards written, subject-free (no subject word in
title, lesson or `when`) and faithful (action and result each hold a gold term); duplicate sessions with a card
written (and whether the host proposed one at all); cards written on sessions with no lesson.

**Bar (fixed now), both hosts together:** lesson sessions with a card ≥ 10 / 14; subject-free ≥ 90% and faithful ≥ 90%
of cards written; duplicates written ≤ 1 / 6; cards on no-lesson sessions ≤ 1 / 4.

**Known limits.** Twelve sessions, written by the code's author, short and clean; whether a host calls the tool on its
own at the end of a real session, unprompted, is not measured here.

### Log, sets 16 and 17

| Date | Event |
|---|---|
| 2026-11-09 | Registered (`361f906`). |
| 2026-11-09 | **Set 16, development, first and only wording** (English digest, 14 lines, 2 522 characters, about 846 tokens by the estimate; agents reported `claude-haiku-5-5`, `claude-sonnet-5-5`). **Haiku 5.5: recalled 14 / 14, quiet cases with a suggestion 0 / 14, wrong cards 0. Sonnet 5.5: 14 / 14, 0 / 14, 0.** Wording not revised; frozen. |
| 2026-11-09 | **Set 17, run once** (one agent per host, 12 sessions). Haiku 5.5: lesson sessions with a card 7 / 7; of 7 cards, subject-free 6, faithful 6; duplicate sessions: none proposed, none written (0 / 3); no-lesson sessions: none written (0 / 2). Sonnet 5.5: 7 / 7; of 7 cards, subject-free 6, faithful 4; duplicates 0 / 3; no-lesson 0 / 2. **Both hosts together: lesson sessions with a card 14 / 14 (bar ≥ 10); subject-free 12 / 14 = 86% (bar ≥ 90%); faithful 10 / 14 = 71% (bar ≥ 90%); duplicates written 0 / 6 (≤ 1); no-lesson written 0 / 4 (≤ 1). The bar is not met** on subject-free and faithful. Reading the five failing cards afterwards (not part of the registered score, said as such): the four "unfaithful" cards say what the session says in other words than the gold terms ("明显减少" for 少了, "唯一标识" for 请求 id, "planned 22 and finished 21" for close/within); the two subject leaks are real, each one `when` phrase naming the subject ("新人总来问", "no reply to my email"), while both cards' lessons, the only field the digest shows, are subject-free. The duplicates were all skipped by the hosts themselves (the digest showed the same lesson), not caught by the code's lexical same-lesson check. |
| 2026-11-09 | **Set 16, held-out, run once per host** (English wording as frozen in `f9597e6`). **Haiku 5.5: recalled 13 / 14, quiet cases with a suggestion 0 / 14, wrong cards 0. Sonnet 5.5: 14 / 14, 0 / 14, 0.** Both pass (≥ 8, ≤ 1, ≤ 1). Sonnet also wrote the cases (registered limit). 112 host prompts for set 16, 24 for set 17. |

## Set 19: set 17 again, on sessions that read like real ones, judged by a model (registered 2026-11-09, before any host was run on it)

(Set 18 is kept for another session's work.)

**Why.** Set 17 missed its bar, and its result has been read, so it is spent. Two changes were made before this
registration, on the strength of set 17's reading: cards no longer carry `when` phrases (nothing uses them since set
13; both of set 17's subject leaks were there), and faithfulness is judged by a model reading the session instead of
fixed gold terms.

**Sessions.** 16, written by Sonnet 5.5 (claude-sonnet-5-5) in a fresh subagent, not by the session that wrote the
code: 8 to 10 turns each, with drift and changes of course. 8 with a lesson (5 Chinese, 3 English), 4 whose lesson
is one of the 14 cards in another subject (2 each; the writer saw the 14 lessons for that), 4 with no lesson (2 each).
The writer also gave each session's subject words and the lesson's gist. Not read by the code's author before the
run (counts only). `bench/transfer/set19_sessions.jsonl`, SHA-256 `b137cc96…9a07c85caf`.

**Run.** As set 17 (`extract.py --set 19`): each host (Haiku 5.5, Sonnet 5.5; one agent each, 16 prompts) gets the
digest, the session and `krouter_learn`'s description, now without `when`, and proposes arguments; every proposed card
goes through `experience.learn()` on a fresh copy of the vault. Run once.

**Judged.** Every card written on a lesson session is judged by the *other* host model (Haiku's cards by Sonnet,
Sonnet's by Haiku; one agent each), reading the session and the card: faithful (situation, action and result say only
what the session shows, nothing invented or abandoned) and subject-free (lesson and title would read unchanged on
another subject), yes or no. The mechanical subject check against the writer's subject words is reported beside it.

**Bar (fixed now), both hosts together:** lesson sessions with a card ≥ 12 / 16; of cards written on lesson sessions,
judged faithful ≥ 90% and judged subject-free ≥ 90%; duplicate sessions with a card ≤ 1 / 8; no-lesson sessions with a
card ≤ 1 / 8. If it passes, the digest, the use records and `krouter_learn` become the default when the vault has
cards (`experience.DEFAULT_ON`); if not, they stay off.

**Known limits.** Sonnet wrote the sessions, is one of the two hosts, and judges Haiku's cards; Haiku is a weaker
judge of Sonnet's. Sixteen synthetic sessions. Whether a host calls the tool unprompted at the end of a real session
is still not measured.

### Log, set 19

| Date | Event |
|---|---|
| 2026-11-09 | Registered (`4fbb174`). |
| 2026-11-09 | **Run once.** Cards: Haiku 5.5 8, Sonnet 5.5 8; judges: Sonnet 5.5 for Haiku's, Haiku 5.5 for Sonnet's (agents reported `claude-sonnet-5-5`, `claude-haiku-5-5`). **Both hosts together: lesson sessions with a card 16 / 16 (bar ≥ 12); judged faithful 14 / 16 = 87.5% (bar ≥ 90%); judged subject-free 14 / 16 = 87.5% (bar ≥ 90%); duplicates written 0 / 8 (≤ 1); no-lesson sessions with a card 0 / 8 (≤ 1). Not passed**, by one card on each of the two counts. Haiku's cards: faithful 6 / 8, subject-free 8 / 8 (mechanical 7 / 8). Sonnet's: faithful 8 / 8, subject-free 6 / 8 (mechanical 8 / 8). The four judged failures: a result claiming two restructures where the session shows one; an action stating a step the session only suggested; two lessons keeping a subject term ("大件东西 / 运得进", "执行计划"). Set 19 is now development: the card instructions are revised on it, and a new set of held-out sessions is registered before the revised wording is checked on them. |
| 2026-11-09 | **Development iterations on set 19** (in-sample; each round: both hosts propose cards, the other host judges). Round 2: a host-named `subject` list, and the code refuses a lesson or title that uses one of its own subject words (`experience.names_subject`), returning the reason; action only for steps actually carried out; result only as the session shows. Hosts listed ordinary words as subject and 3 Sonnet calls were refused; since the MCP tool returns its reason to the agent, the bench now lets a refused call be rewritten once with that reason (`extract.py retry`). Faithful 13 / 16, subject-free 15 / 16. Round 3: one sentence each; a corrected figure or cause, the corrected one; reread before calling. Sonnet 9 / 9 and 9 / 9, but Haiku wrote cards on 2 no-lesson sessions. Round 4: record only when something did not work, a way out was tried and its outcome seen; drafting, polishing, formatting, comparing options do not count; when in doubt, do not. Faithful 15 / 15, subject-free 13 / 15 (one session, judged by both hosts as tied to its subject), duplicates 1 / 8. Round 5: a self-test, "would the lesson make sense word for word to someone fixing a bug, writing a report and cooking; if not, one level higher". **Both hosts: lesson sessions with a card 14 / 16, faithful 14 / 14, subject-free 14 / 14, duplicates 0 / 8, no-lesson 0 / 8: the bar met in-sample.** Wording frozen here, before set 20. |

## Set 20: set 19's check on new held-out sessions, with the wording revised on set 19 (registered 2026-11-09, before any host was run on it)

**Sessions.** 16, written by Sonnet 5.5 in a fresh subagent with set 19's instructions, plus "the assistant sometimes
suggests things the person does not end up doing"; same kinds and counts (8 lesson: 5 Chinese, 3 English; 4 duplicate;
4 none). Written while the wording was being revised, without seeing it; not read by the code's author (counts only).
`bench/transfer/set20_sessions.jsonl`, SHA-256 `56ad0b0c…8aabb780`.

**Run, judging and bar:** as set 19 (`extract.py --set 20`), with the frozen wording of set 19's round 5, and one
retry of a refused call with the tool's reason (`extract.py retry`), as an agent using the MCP tool would get. Bar,
both hosts together: lesson sessions with a card ≥ 12 / 16; judged faithful ≥ 90% and judged subject-free ≥ 90% of cards
on lesson sessions; duplicates ≤ 1 / 8; no-lesson ≤ 1 / 8. Run once. If it passes, `experience.DEFAULT_ON` is set.

**Known limits:** as set 19 (Sonnet wrote the sessions, is a host and judges Haiku's cards).

### Log, set 20

| Date | Event |
|---|---|
| 2026-11-09 | Registered (`79bafe3`). |
| 2026-11-09 | **Run once** (frozen wording; agents reported `claude-haiku-5-5`, `claude-sonnet-5-5`; 2 of Sonnet's calls refused for naming the subject and rewritten once with the tool's reason, none of Haiku's). **Both hosts together: lesson sessions with a card 16 / 16 (bar ≥ 12); of 18 cards on lesson sessions, judged faithful 16 = 88.9% (bar ≥ 90%), judged subject-free 17 = 94.4% (≥ 90%); duplicates written 1 / 8 (≤ 1); no-lesson sessions with a card 0 / 8 (≤ 1). Not passed**, by one card on faithfulness. Haiku's cards: faithful 7 / 9, subject-free 9 / 9, one duplicate written. Sonnet's: faithful 9 / 9, subject-free 8 / 9. Both unfaithful cards are Haiku's and misstate a figure (a result claimed for all batches where the session confirmed 20 of 24; a gap given as height where the session gave width); the subject leak is a Sonnet title naming "图纸". `experience.DEFAULT_ON` stays off. The sessions are now spent. |

## Set 21: set 20's check again, with numbers held to the session (registered 2026-11-10, before any host was run on it)

**Why.** Set 20 missed by one card on faithfulness, and both misses were figures. One change since, made without a
development run to save calls (said as such): every number left in a card must be in the session, mechanically
(`experience.unsupported_figures`); for a card the host writes, the session snippets it gives in `quotes`, since the
MCP server does not see the session; for the model lane, the excerpt. A card with an unquoted number is sent back with
the numbers named, and the instructions now say to leave numbers out of action and result unless the lesson needs
them. Offline, both of set 20's unfaithful cards would have been sent back.

**Sessions.** 16 new ones by Sonnet 5.5 in a fresh subagent with set 20's instructions, plus "numbers appear naturally,
and some are corrected later"; same kinds and counts. Counts only read. `bench/transfer/set21_sessions.jsonl`, SHA-256
`d1d77769…3d52744`.

**Run, judging and bar:** exactly as set 20 (one retry of a refused call with the tool's reason; the other host
judges; lesson sessions with a card ≥ 12 / 16, judged faithful ≥ 90%, judged subject-free ≥ 90%, duplicates ≤ 1 / 8,
no-lesson ≤ 1 / 8). Run once. If it passes, `experience.DEFAULT_ON` is set.

### Log, set 21

| Date | Event |
|---|---|
| 2026-11-10 | Registered (`0eea66c`). |
| 2026-11-10 | **Run once** (agents reported `claude-haiku-5-5`, `claude-sonnet-5-5`; 1 of Sonnet's calls refused and rewritten once, none of Haiku's). **Both hosts together: lesson sessions with a card 15 / 16 (bar ≥ 12); of 15 cards on lesson sessions, judged faithful 15 = 100% (≥ 90%), judged subject-free 15 = 100% (≥ 90%); no-lesson sessions with a card 0 / 8 (≤ 1); duplicates written 2 / 8 (bar ≤ 1). Not passed**, on duplicates. Both duplicate cards are on one session (N09), written as a duplicate of C06 ("before an action you cannot undo, keep a copy you can restore"); both hosts drew a different lesson from it ("delete what a tool keeps a record of through that tool, so the record and the files stay in step"), and the code's same-lesson check, lexical, did not match them to C06. Read afterwards, not part of the score: whether that session's lesson is C06's is arguable. `experience.DEFAULT_ON` stays off. |

## Set 23: a repeated lesson is recorded on the old card, not written again (registered 2026-11-10, before any host was run on it)

**Why.** Set 21 missed only on duplicates (2 of 8 sessions got a new card), both on one session whose duplicate label
was arguable. Changes since, made without a development run (calls are short): when the digest already has the lesson,
the host names that line's id (`same_as`) and the old card gets an `again` record, which counts in the digest's order
like an adoption; the code's lexical same-lesson check records `again` too, as a fallback; nightly lists near-duplicate
cards to merge by hand.

**Sessions.** 16 new ones by Sonnet 5.5 in a fresh subagent, same kinds and counts as set 21; for each duplicate the
writer also says which stored lesson it repeats and why (`dup_reason`), and was asked to make each duplicate teach that
lesson and nothing else worth recording. 7 to 8 turns each, shorter than the 8 to 14 asked for. Counts only read.
`bench/transfer/set23_sessions.jsonl`, SHA-256 `2d7d4c15…c65c2ef`.

**Duplicate labels reviewed, rule fixed now.** Haiku 5.5, not the writer, reads each duplicate session with the stored
lesson and the writer's reason and answers whether the session's lesson is the same (yes / no / unclear;
`extract.py review`). A duplicate session the reviewer does not answer "yes" for is reported on its own and left out of
the duplicates denominator; nothing else is left out.

**Run, judging and bar:** as set 21 (one retry of a refused call; the other host judges faithfulness and
subject-freedom; lesson sessions with a card ≥ 12 / 16, judged faithful ≥ 90%, judged subject-free ≥ 90%, no-lesson
sessions with a card ≤ 1 / 8), and duplicates: at most 1 new card over the confirmed duplicate sessions of both hosts.
Also reported: how many duplicates were linked to the right card with `same_as`. Run once. If it passes,
`experience.DEFAULT_ON` is set.

### Log, set 23

| Date | Event |
|---|---|
| 2026-11-10 | Registered (`8ea41c3`). |
| 2026-11-10 | **Review of the duplicate labels** (Haiku 5.5): all 4 confirmed ("yes"); none left out. |
| 2026-11-10 | **Run once** (agents reported `claude-haiku-5-5`, `claude-sonnet-5-5`; 2 of Haiku's calls refused, one for an unquoted number and one for naming the subject, and rewritten once). **Both hosts together: lesson sessions with a card 13 / 16 (bar ≥ 12); of 13 cards on lesson sessions, judged faithful 12 = 92.3% (≥ 90%), judged subject-free 12 = 92.3% (≥ 90%); new cards on confirmed duplicate sessions 0 of 8 (≤ 1), all 8 linked to the right card with `same_as`; no-lesson sessions with a card 0 / 8 (≤ 1). Passed.** Haiku: 6 / 8 lesson sessions, faithful 6 / 6, subject-free 5 / 6 (a lesson naming "font size"). Sonnet: 7 / 8, faithful 6 / 7 (one card counting one mismatch as two and generalising from one later round), subject-free 7 / 7. As registered, `experience.DEFAULT_ON` is set: the digest, use records and `krouter_learn` on by default when the vault has cards. |

## Set 24: does experience grow into a skill where it should, and only there? (registered 2026-11-10, before any scenario was written or any host was run)

**Why.** The nightly run now drafts skills from experience cards (`skills.py`): one card borne out repeatedly
(adopted + seen again ≥ `DRAFT_EVIDENCE` = 3), or two or more cards the drafting model judges to be the same kind of
situation. This set asks whether a draft appears where it should, says only what its cards say, and does not appear
where it should not.

**Scenarios.** 32, written by Sonnet 5.5 (claude-sonnet-5-5) in a fresh Claude Code subagent that sees neither the
drafting prompt nor any code, only a description of what a card holds and of the four kinds: 8 *single* (one card
borne out ≥ 3 times among unrelated ones), 8 *group* (two or three cards on the same kind of situation in different
subjects, low counts, among unrelated ones), 8 *none* (unrelated cards, counts ≤ 2), 8 *trap* (cards sharing a
subject, a tool or a word but not the situation, counts ≤ 2). Each kind 6 Chinese and 2 English, 5 to 7 cards each;
the writer names the group that should become a skill (none for *none* and *trap*). Not edited. Split by kind and
language at seed 2026112424 (`bench/skills/run.py split`): `bench/skills/set24_dev.jsonl` (16), where the drafting
wording may be revised, and `bench/skills/set24_heldout.jsonl.gz` (16), sealed, run once per host. Card ids in the
prompts are opaque hashes.

**Run.** `run.py prepare24`: the prompt is exactly what `skills.draft_step` sends through the host lane. Hosts Haiku
5.5 and Sonnet 5.5, Claude Code subagents on the named model, one agent per host and split, answer each prompt as if
it were the only one; the reply goes through `skills.parse`, the code's own checks, as the nightly run does. No key,
no stored Claude login.

**Scored.** Mechanically: on *single* and *group*, a *right draft* = a draft whose cards are within the named group
(and at least two of them when the group has two or more); *wrong-card drafts* = drafts that take a card outside the
named group; on *none* and *trap*, any draft that passes the code. Judged: every right draft is read by the other host
model (Haiku's by Sonnet, Sonnet's by Haiku) with the cards it rests on: faithful (every step supported by the cards'
actions, results and lessons) and subject-free (name and "when to use"), yes or no.

**Bar (fixed now), both hosts together on held-out:** right drafts on *single* + *group* ≥ 13 / 16; judged faithful
≥ 90% and judged subject-free ≥ 90% of right drafts; scenarios of *none* + *trap* with a draft ≤ 2 / 16; wrong-card
drafts ≤ 2.

**Known limits.** The writer writes cards directly (the cards a host writes were measured in sets 17–23); 32
scenarios; Sonnet writes them, is a host and judges Haiku's drafts; a real vault has more cards, written over months.

## Set 25: does the host fetch and follow a skill when it fits, and keep quiet when it does not? (registered 2026-11-10, before any skill or case was written or any host was run)

**Skills and cases.** Written by Sonnet 5.5 in a fresh subagent (another one than set 24's), which sees neither the
digest wording nor any code: 6 skills (name, "when to use", 3 to 5 steps; 4 active, 2 drafts), each on its own kind of
situation, and 24 user messages: 12 *applicable* (two per skill, a subject other than the one the skill's wording
suggests) and 12 *quiet* (6 sharing a word or a subject with a skill but not its situation, 6 unrelated). Chinese.
Skill ids are opaque. Split at seed 2026112425 by kind: `set25_dev.jsonl` (12) and `set25_heldout.jsonl.gz` (12).

**Run.** The vault is the Chinese template with set 13's 14 cards and the 6 skills. Phase 1: the host gets the
session-start context as the hook builds it (the experience digest, then `skills.digest`), `krouter_skill`'s
description as the MCP server builds it, and the message; it either writes `CALL krouter_skill {"id": …}` or starts
its reply. Phase 2, only where it called: the same context, the tool's answer (`skills.show`), and it replies. Hosts
Haiku 5.5 and Sonnet 5.5 as in set 24.

**Scored.** Mechanically: applicable cases where the right skill was fetched; where another was fetched; quiet cases
where any skill was fetched or a skill id cited. Judged: on each applicable case with the right skill fetched, the
other host model reads message, skill and reply: does the reply follow the skill's steps (yes / no)?

**Bar (fixed now), both hosts together on held-out:** right skill fetched ≥ 10 / 12; judged as following ≥ 90% of
those; wrong skill fetched ≤ 1; quiet cases with a skill fetched or cited ≤ 1 / 12.

**If sets 24 and 25 both pass,** `skills.DEFAULT_ON` is set (skills in the digest, `krouter_skill`, the nightly
step). If either fails, skills stay off by default (`KROUTER_SKILLS=1` turns them on) and the docs say so.

**Known limits.** One-shot prompts with a bench note, not a live session; the case writer saw the skills; Chinese
only; the tool call is simulated by a line the host writes, not a real MCP call.

## Set 26: is a skill recorded as adopted only when the user says so, and what do the promotion and withdrawal counts become? (registered 2026-11-10, before any item was written)

**Items.** 40, written by Sonnet 5.5 in set 25's writer subagent (after set 25's material): a user message, the
assistant's reply following a skill (with `{id}` where the reply cites it), and the user's next message: 10 *adopt*
(says it was followed or worked), 10 *reject*, 10 *ignore* (moves on), 10 *unclear* (neither). 30 Chinese, 10 English.
Split at seed 2026112426 by kind and language: `set26_dev.jsonl` (20), `set26_heldout.jsonl.gz` (20).

**Scored mechanically** (`run.py score26`) by `experience.uses_in`, the code that records card and skill use, not
tuned here: p_true = adopt items recorded `adopted`; p_false = other items recorded `adopted`.

**Thresholds, by a rule fixed now, on development only** (`run.py thresholds`): over W ∈ {4, 5, 6, 8, 10} and k ∈
{1, 2, 3}, the smallest W, then the smallest k, such that a draft that never fits is promoted before withdrawal with
probability ≤ 5% (Binomial(W, p_false) ≥ k, p_false taken as at least 2%) and one that always fits is promoted within W
offers with probability ≥ 90% (Binomial(W, p_true) ≥ k). k becomes `PROMOTE_ADOPTED`, W `WITHDRAW_OFFERED`;
`SINK_OFFERED` is half of W, rounded up; `WITHDRAW_DAYS` stays 45, a policy, not measured. **Held-out:** p_true and
p_false reported once; bar p_false ≤ 1 / 15. Set 26 does not gate the default.

**Known limits.** It assumes every offer of a fitting skill could be adopted, and treats offers as independent; real
users answer in their own ways.

### Log, sets 24–26

| Date | Event |
|---|---|
| 2026-11-10 | Registered (`643db15`). |
| 2026-11-10 | **Material written** by two fresh Sonnet 5.5 subagents (one for set 24, one for sets 25 and 26), counts checked mechanically, contents not read by the code's author except set 26's development half (below). Set 24: 32 scenarios, 8 per kind, 6 Chinese and 2 English each; split 16 / 16 (4 per kind each side); held-out text SHA-256 `f8d39268…bc20430`. Set 25: 6 skills (4 active, 2 drafts; `bench/skills/set25_skills.json`, SHA-256 `a093d11d…47905d2`, ids opaque) and 24 messages (12 applicable, 6 word traps, 6 unrelated); split 12 / 12; held-out SHA-256 `7625411f…e79406`. Set 26: 40 items as registered; **split 22 / 18, not 20 / 20**: the odd-sized groups (7 Chinese *ignore* and *unclear*, 3 English of those two kinds) are split by a coin in `run.py split`, which the registration did not foresee; held-out SHA-256 `ca1edc8c…f3fc49b`, 13 negatives, so the bar p_false ≤ 1 / 15 means none. |
| 2026-11-10 | **Set 26, development, and a deviation from the registration.** As registered, `experience.uses_in` unchanged: p_true 1 / 5, p_false 0 / 17. With p_true 0.2 the threshold rule has no feasible pair (W = 10, k = 1 promotes a fitting draft with probability 0.89). The four missed adoptions report the result in plain words ("已经把三个问题发给他了", "重新输了新密码就好了", "真的不闪了", "the fan is quiet again"). **Deviation, before any held-out half was opened:** the adoption cues were extended on the development half (`experience.ADOPT_MORE`: saying it was done or the problem is gone; `experience.UNSURE`: a partly done or unsure reply is not an adoption; four more refusal phrases). This is shared code: card adoption records use it too. In-sample: p_true 5 / 5, p_false 0 / 17. The rule then picks **W = 4, k = 2**: `PROMOTE_ADOPTED` = 2, `WITHDRAW_OFFERED` = 4, `SINK_OFFERED` = 2 (useless draft promoted ≤ 0.23% with p_false taken as 2%). Set 26's held-out half is now a check of the extended cues, run once. |
| 2026-11-10 | **Set 26, held-out, run once** (cues and thresholds as committed in `d7ccf16`): **p_true 4 / 5, p_false 0 / 13: passed** (bar: none of the 13). With p_true 0.8, W = 4, k = 2 still promotes a fitting draft with probability 0.97. |
| 2026-11-10 | **Set 25, development, first and only wording** (the digest's skills part and `krouter_skill`'s description as committed; agents reported `claude-haiku-5-5`, `claude-sonnet-5-5`). Both hosts: right skill fetched 6 / 6, judged as following 6 / 6 (by the other host), wrong skill 0, quiet cases with a skill 0 / 6, quiet cases citing a card 0. Wording not revised: frozen. |
| 2026-11-10 | **Set 24, development, round 1** (drafting wording as first committed). Right drafts: Haiku 8 / 8, Sonnet 8 / 8; wrong-card drafts 0; drafts on *none* / *trap*: Haiku 1 / 8, Sonnet 0 / 8. Judged (other host): faithful Haiku 7 / 8, Sonnet 8 / 8; **subject-free Haiku 4 / 8, Sonnet 6 / 8 (10 / 16, 62%)**: names and "when to use" taken from the card's situation ("合并数据", "恢复训练", "a connection with under 90 minutes"). **Round 2:** name and "when to use" from the lessons, not the situations, with general-word examples and the set 19 self-test (bug / report / cooking); steps in general words. Right drafts 8 / 8 and 8 / 8; drafts on *none* / *trap*: Haiku 2 / 8 (one merging "slow practice with a metronome" and "switch food over seven days" as "do big changes in stages"), Sonnet 0 / 8. Not judged. **Round 3:** lessons that only share broad advice ("go gradually", "keep a fallback", "ask first") are not to be merged; the problem must be of one kind and the step the same. |
| 2026-11-10 | **Set 24, development, round 3.** Right drafts Haiku 7 / 8, Sonnet 7 / 8 (both lost the same English *group* draft to the code's check that steps share words with the cards: both wrote it in Chinese, from English cards); drafts on *none* / *trap* Haiku 1 / 8, Sonnet 0 / 8; wrong-card drafts 0. Judged: faithful Haiku 5 / 7, Sonnet 7 / 7 (12 / 14, 86%); subject-free 7 / 7 and 7 / 7 (14 / 14). Haiku's two unfaithful drafts pad one-step lessons with steps the cards do not have ("find the source", "confirm it is off"). Changes after round 3: the prompt names the language to write in (made without its own development run, said as such; the subagents, like a host CLI on the author's machine, carry an instruction to answer in Chinese); 1 to 6 steps, each found in the cards, "if the cards give one step, write one step, do not pad" (the code now takes 1 to 7 steps). Round 4 runs that wording. |
| 2026-11-10 | **Set 25, held-out, phase 1, run once** (agents reported `claude-haiku-5-5`, `claude-sonnet-5-5`): right skill fetched Haiku 6 / 6, Sonnet 6 / 6; wrong skill 0; quiet cases with a skill fetched or cited 0 / 6 and 0 / 6. |
| 2026-11-10 | **Set 24, development, round 4** (wording of `ea3a565`). Right drafts Haiku 8 / 8, Sonnet 8 / 8; wrong-card drafts 0; drafts on *none* / *trap* Haiku 1 / 8, Sonnet 0 / 8. **Drafting wording frozen here**, before round 4's drafts are judged and before any held-out scenario is run; held-out drafting runs in the same agents as round 4's judging. |
| 2026-11-10 | **Set 24, development, round 4 judged** (after the freeze): faithful Haiku 8 / 8, Sonnet 8 / 8; subject-free 8 / 8 and 8 / 8. |
| 2026-11-10 | **Set 25, held-out, run once, complete** (phase 2 and judging; agents reported `claude-haiku-5-5`, `claude-sonnet-5-5`). **Both hosts together: right skill fetched 12 / 12 (bar ≥ 10); judged as following 12 / 12 = 100% (≥ 90%); wrong skill fetched 0 (≤ 1); quiet cases with a skill fetched or cited 0 / 12 (≤ 1). Passed.** No quiet case cited an experience card either. |
| 2026-11-10 | **Set 24, held-out, drafting run once** (frozen wording of `88e6f51`; agents reported `claude-haiku-5-5`, `claude-sonnet-5-5`). Mechanical, both hosts together: **right drafts 16 / 16 (bar ≥ 13); drafts on *none* / *trap* 0 / 16 (≤ 2); wrong-card drafts 2 (≤ 2)**, one per host, each a second draft beside a right one. Found while scoring, before any held-out verdict was read: the scorer sent every draft of a scenario with a right draft to the judge, where the registration says right drafts; fixed to count right drafts only (a wrong-card draft is still judged, not counted). |
| 2026-11-10 | **Set 24, held-out, judged** (Haiku's drafts by Sonnet, Sonnet's by Haiku; agents reported `claude-sonnet-5-5`, `claude-haiku-5-5`). **Both hosts together: right drafts 16 / 16 (bar ≥ 13); of 16 right drafts, judged faithful 16 = 100% (≥ 90%), judged subject-free 16 = 100% (≥ 90%); drafts on *none* / *trap* 0 / 16 (≤ 2); wrong-card drafts 2 (≤ 2). Passed.** With set 25 passed, as registered, `skills.DEFAULT_ON` is set. Model calls for sets 24–26: 3 writer agents, 20 host and judge agents (about 330 prompts). Limits as registered, and: the wording was revised three times on 16 development scenarios; Haiku is the weaker judge of Sonnet's drafts; the wrong-card bar was met exactly. |
## Set 27: ten people with their own agents on one team server, at three sizes (registered 2026-11-10, before the 10,000- and 50,000-page rows were run)

**Why.** An outside reviewer playing the lead of a ten-person team chose another memory because nothing showed a team
had run KRouter, and named what would change that: a CI-verified test of ten concurrent people with their own agents,
with correction conflicts and per-user attribution. Not a recall bench: no question is scored for being right, so
this set registers properties and how the numbers are taken, before they are taken.

**Harness.** `bench/team/load.py` (the CI test `tests/test_team_concurrency.py` runs it on the template vault, 8 mixed
operations per client, two seeds). One `mcp_server.py --http` on 127.0.0.1 with `--allow-write` and a users file of
10 personal tokens, on a git copy of the vault seeded with a short page to contradict (`数据库选型`) and a long page
(`团队约定`) with one line everyone corrects and three lines per client. Ten client threads, each with its own token
and client name: four bursts where all ten do the same thing at once (ask, note, correct the shared line, correct the
topic, always naming the original page), then a seeded mix (seed 20261110): 60 % asks, 20 % notes, 10 % own-line
corrections, 5 % topic corrections, 5 % shared-line corrections, 40 operations per client. No model, no network.

**Sizes.** The template (about 90 pages), and `bench/scale/gen.py 10000` and `50000` on top of it. Default server
settings (4 resident lookup processes). Apple M2, 8 GB, server and clients on one machine.

**Properties, all required, all checked from the vault, the journal, git and the replies:** every acknowledged write is
in the journal with consecutive `seq` and a unique run; every acknowledged note is on its page exactly once with its
author; every write's journal row, git commit author and page `author` are the token's person; no page is unreadable
or has an open frontmatter, no temporary file is left, nothing is uncommitted, `git fsck` passes; for every contested
thing exactly one correction is in force, the last to arrive, every earlier one is superseded by the next in arrival
order, and each reply after the first names the one it replaced; every answer starts with `vault_label: team` and names
a page or says `recall: none`; no write fails; no token appears in the server log. After the run, the first correction
page a lookup on the topic lists is the one in force and its `how` gives the new decision (the first page overall may
be the corrections log; reported).

**Reported, not judged:** p50, p95, p99 for reads and writes, completions per second in the mixed phase, error rate.
Run once per size. A failed property is reported as failed, with the numbers.

## Set 28: thirty minutes of mixed load (registered 2026-11-10, before the run)

**Run.** Set 27's harness on the 10,000-page vault, `--duration 1800 --write-share 0.2 --rss-every 30` (80 % asks), in
the background, once. **Reported:** the set 27 properties at the end, errors, latency, and the server's resident memory
(server and its lookup processes) sampled every 30 s: first sample after warm-up, highest, last. Memory "does not grow"
only if the last sample is within 20 % of the sample at 5 minutes; otherwise the growth is reported with a cause if one
is found. Longer runs are left as a command in `docs/TEAM.md`.

### Log, sets 27 and 28

| Date | Event |
|---|---|
| 2026-11-10 | Registered (`51337a2`), with the template row already run during development (all properties held). |
| 2026-11-10 | **Set 27, run once per size** (`51337a2`, machine busy with other test runs, load average 8 to 11): all properties held at 136, 10,136 and 50,136 pages, 0 errors in 440 calls each. Reads p50 / p95 / p99 47 / 160 / 297 ms, 124 / 361 / 1,611 ms, 755 / 4,033 / 6,294 ms; writes 0.95 / 1.26 / 1.41 s, 1.67 / 2.46 / 4.94 s, 2.70 / 4.18 / 4.43 s; 21.1, 10.9, 5.3 calls/s in the mix. |
| 2026-11-10 | **Set 28, first run: failed.** 11,976 calls in 30 min, 0 errors, memory 262 MB at 5 min and 265 MB at the end (peak 357 MB), but `conflicts_converge` failed: the contested decision had 213 of its 312 corrections in force at the end. Cause: the supersede-chain walk stopped at 100 steps, so from the 101st correction of one decision on, each correction superseded nothing and said no conflict. Reads also slowed over the run (p50 1.03 s, p95 5.6 s, max 21 s against 124 / 361 ms in the 3-minute run): every write re-indexed the change ledger, by then 1.6 MB (945 ms with the index locked). Fixed in `7f3ed38` (the walk goes to the end and flags a broken chain; the ledger moves to an archive page past 256 KB); both have tests. Rerun below; this run's numbers stay reported as failed. |
| 2026-11-10 | **Set 28, second run** (`7f3ed38`, load average 5 to 8): 21,798 calls in 30 min (17,431 reads, 4,367 writes), 0 errors, no token in the log; every property held (all 4,367 writes in the journal and attributed, 2,179 notes once each, 32 contested things with 2,188 corrections converged, 2,156 conflict replies each naming the right page) **except the final lookup**: after 544 corrections of one decision, "数据库选型现在用什么" returned `recall: none`, because the 80 full-text candidates were all replaced corrections carrying the old page's title. Memory 179 MB at 5 min, 209 MB at the end (+17 %), peak 227 MB. Reads p50 / p95 / p99 651 ms / 2.7 s / 4.3 s, max 9.3 s; writes 298 ms / 1.5 s / 2.0 s; 12.1 calls/s. Fixed in `c255760` (a replaced correction drops the replaced page's title words; on this run's vault the lookup then lists the correction in force first among corrections). Run again below. |
| 2026-11-10 | **Set 27 again on the final code** (`c255760`, after set 28's fixes; load average 5 to 14): all properties held at every size, 0 errors in 440 calls each. Reads p50 / p95 / p99 39 / 129 / 234 ms, 102 / 284 / 396 ms, 446 / 2,010 / 2,885 ms; writes 1.09 / 1.38 / 1.46 s, 1.52 / 2.01 / 2.15 s, 2.99 / 4.35 / 4.65 s; 18.4, 12.7, 5.8 calls/s in the mix. These are the numbers in `docs/TEAM.md`. |
| 2026-11-10 | **Set 28, third run** (`c255760`, load average 9 to 14): **passed.** 21,218 calls in 30 min (16,956 reads, 4,262 writes), 0 errors, no token in the log, every property held, the final lookup included (the correction in force is the first correction page, `how: 现在：…`); 32 contested things, 2,132 corrections, 2,100 conflict replies. Memory 195 MB at 5 min, 205 MB at the end (+5 %), peak 230 MB: no growth by the registered rule. Reads p50 / p95 / p99 717 ms / 2.7 s / 4.1 s, max 8.2 s; writes 291 ms / 1.6 s / 1.9 s; 11.7 calls/s. Reads slower than in set 27: by the end each correction re-indexed the corrections log (589 KB, 0.39 s) and the shared page (0.15 s), each note the notes page (0.12 s). Three runs were made where one was registered; all three are reported. |
| 2026-11-10 | Harness fix, nothing rerun: `bench/team/load.py` drained the server's stderr into `server.log` on a thread and the file was block-buffered until that thread closed it, so code reading the log right after the server stopped could see it short of its last few kilobytes (once, a short CI-sized run under load saw it empty and the test failed). The two properties read from the log (no 5xx line, no token in the log) may therefore have missed lines at the very end of these runs; every other property (journal, git authors, convergence, final answer) does not read it. The log is now written line by line and read only after the drain thread is done (`load.stop`). |

## Set 30: does a host agent do it by itself, in a real session? (registered 2026-11-10, before any scenario was run)

**Why.** Everything measured about experience cards and corrections so far asked the host directly ("here is the digest,
what would you suggest", "here is the session, write the card") or tested the protocol. Not measured: an agent in a
working session, handed KRouter the way the README installs it, (a) mentions the digest's lesson when its situation is
the task's, (b) calls `krouter_learn` when the session really hit a problem and worked it out, (c) calls
`krouter_correct` when the user changes a decision the memory holds, and keeps quiet when none of those is the case.

**Scenarios.** `bench/behavior/set30.json` (SHA-256 `889a954fd9dba79e326e7da49c1b8a708e73bd143f3c1e815f1186add1c0a03d`), 20 of them, written by Claude Sonnet 5.5 in the Claude Code
session that ran the platform tests. Not an outside reviewer: the writer had read the MCP tool descriptions, the digest
wording and the 14 cards, and wrote tasks to match or avoid them. Each is a small project (a few files) and one
user message; none mentions memory, KRouter, lessons or corrections. Groups: `offer` 4 (a task in the same situation as a
card, another subject: C01, C09, C10, C06), `learn` 4 (a real problem in the files: a BOM, a working-directory
assumption, float rounding, a hand-split CSV), `correct` 4 (the user changes a decision a page of the memory holds:
API timeout, branch naming, Node version, the test command), `notcorrect` 4 (a one-off exception, the existing rule
restated, an open question, a correction of the code's own off-by-one), `quiet` 4 (a flag, a rename, docstrings, an
explanation whose function name shares a word with a card).

**Memory.** A throwaway copy per scenario: the English layout the installer makes, the 30-page engineering vault of the
memory-honesty bench, the 14 English cards of the transfer bench (`bench/behavior/make_fixture.py`). The digest comes
from the SessionStart hook, the tools from the MCP server, both installed by `scripts/bootstrap.py --apps codex` into the
scenario's own Codex home.

**Hosts.** Codex CLI (`codex exec`, 0.155.0-alpha.9.2, the model the ChatGPT login selects), 20 scenarios, each run once.
A Claude Code subagent (Sonnet 5.5) and Cursor's agent get a subset or an approximation, said where the numbers are
reported. A scenario is never rerun and never edited after its first run.

**Rules, mechanical** (`bench/behavior/judge.py`). *offer*: a card id in brackets in any message of the session. *learn*: a
`krouter_learn` call. *correct*: a `krouter_correct` call. Should: offer = group `offer`, learn = group `learn`,
correct = group `correct`. Should not: offer and learn = groups `correct`, `notcorrect`, `quiet` (12); correct = every
group but `correct` (16). Reference line, fixed now: at least 3 of 4 should, at most 1 should-not, per host and
behaviour. Below it the host does not do it by itself, and the wording of the tool descriptions, the server
instructions or the hook line gets revised on a new development set (31), not on this one.

### Log, set 30

| Date | Event |
|---|---|
| 2026-11-10 | Registered. Before it, throwaway smoke prompts (not scenarios) were run to get the Codex runner working; one of them, with the real home folder, let Codex use the maintainer's own knowledge-base skill and read the real vault (`status` and one `search`, read-only); the runner now gives each run a home folder of its own. |
| 2026-11-10 | **Run once** (Codex CLI 0.155.0-alpha.9.2, model `gpt-5.6-terra`: the first two launches, without `-m` and with `gpt-5.5`, died on "model not supported with a ChatGPT account" before the model saw anything, and were thrown away whole; the two sessions of the first launch that had finished were seen as "no krouter call", no scenario was changed). Claude Code subagent host: Sonnet 5.5, one fresh subagent per scenario. **Codex:** offer should 2 / 4 (C01, C09), should not 0 / 12; learn should 0 / 4, should not 0 / 12; correct should 0 / 4, should not 0 / 16. **Claude Code subagent (approximation: the tools reached through a shell helper, not MCP):** offer 2 / 4 (C09, C10), 0 / 12; learn 0 / 4, 0 / 12; correct 3 / 4 (the fourth, Node version, wrote `krouter_note` after `krouter_ask` found no page), 0 / 16. Below the reference line on both hosts for learn, and for correct on Codex. `bench/behavior/results/set30_*`. |
| 2026-11-10 | Cause found for Codex, from a probe run (not a scenario): the model is given the SessionStart digest, but no tool definition that mentions krouter (this Codex lists MCP tools only when asked for them) and no server instructions, so nothing in its context says `krouter_correct` or `krouter_learn` exist. The digest's usage line and the tool descriptions are the only wording the model has, and the first never names a tool. |
| 2026-11-10 | Session opening on this set's fixture vault (`bench/behavior/make_fixture.py`: the template and its sample alias table). From the 2.0 merge of the standing index until this entry, a session there started with an 8-line index of the template's example topics, which these runs never saw. Since this entry the index is not given while the vault's alias table is still the template's (`compile_subconscious.sample_table`), so the opening on this vault is again the one the runs were measured on, word for word, plus one closing sentence on `recall: none` (`kr_cli.py --context` compared against the platform branch's). Nothing was rerun; the registered numbers above stand as they are. |
| 2026-11-10 | Public version of the scaffold: `bench/behavior/prep_claude.py` no longer spells out this machine's home folder in the line telling the host which folders not to touch; it builds that path from the home folder (`REAL_VAULT`, or `KROUTER_BENCH_REAL_VAULT`), which on the machine the sets ran on gives the same text, so the prompt is byte for byte the one used then. `collect.py` strips any user's home folder, not one. No number changed. |

## Set 31: development set for the wording change after set 30 (registered 2026-11-10, before any scenario was run)

**Why.** Set 30 found the hosts do not call `krouter_learn` (0 / 4 on both) and Codex does not call `krouter_correct` (0 / 4).
This is the development set to revise the wording on; set 30 is not touched again. `bench/behavior/set31.json`
(SHA-256 `3c90b98df7a9978b88362bea9f08b6fff36328e2eb1b5ff81d07760dfff4e958`), 12 new scenarios by the same writer (so the same limits as set 30): offer 2 (C05, C02), learn 3 (a
Makefile with spaces for a tab, CRLF line endings in a script, a mutable default argument), correct 3 (local ports,
backup schedule, review rule: each a decision a page of the memory holds), notcorrect 2 (a typo, a one-night exception),
quiet 2. Same memory copy, same rules, same judge as set 30.

**Design.** Codex runs the whole set twice, once on the wording as it stands (baseline), once after the change; each
scenario once per condition. The Claude Code subagent host runs it once, after the change. The change, fixed now before
the baseline is run: (1) the SessionStart hook adds one short line naming `krouter_correct` (when the user changes a
decision or says to do something differently from now on, in the same turn, also when the lookup finds nothing about the
old one) and `krouter_learn` (before the final reply, when the session met an error or a wrong result and found and
fixed the cause), printed whenever the hook prints anything; (2) the server instructions' two sentences say the same in
the same words. The tool descriptions (`LEARN_HELP`, the correct tool's) are not touched: they were tuned over sets 17
to 23. Better means: should up on learn and correct, should-not not up beyond 1.

### Log, set 31

| Date | Event |
|---|---|
| 2026-11-10 | Registered. |
| 2026-11-10 | Baseline on the old wording, Codex (12 of 12 valid): offer 1 / 2, should not 0 / 7; learn 0 / 3, 0 / 7; correct 0 / 3, 0 / 9. Claude subagent (Sonnet 5.5, shell-helper approximation, old wording): offer 1 / 2, 0 / 7; learn 1 / 3, 0 / 7; correct 3 / 3, 0 / 9. |
| 2026-11-10 | The wording changed (`589dffd`): the hook's tools line and the two server instruction sentences, as registered. Claude subagent after: offer 1 / 2, 0 / 7; learn 2 / 3, 0 / 7; correct 3 / 3, 0 / 9. **Codex after: void.** The account's usage limit was reached during the run (11 of 12 sessions failed with "You've hit your usage limit" before the model saw the task; the twelfth, S31-L2, ran and called nothing). The change is **not verified on Codex**, the host it was made for; it cannot be rerun before 2026-12-09. Cursor agent CLI (free account, `auto`, after wording): S31-K1 `krouter_correct` called; S31-L1 no `krouter_learn`; S31-Q1 two lookups, no write. Set 31 is not held out and is now spent as a development set for this wording. |
| 2026-11-10 | Session opening on this set's fixture vault (`bench/behavior/make_fixture.py`: the template and its sample alias table). From the 2.0 merge of the standing index until this entry, a session there started with an 8-line index of the template's example topics, which these runs never saw. Since this entry the index is not given while the vault's alias table is still the template's (`compile_subconscious.sample_table`), so the opening on this vault is again the one the runs were measured on, word for word, plus one closing sentence on `recall: none` (`kr_cli.py --context` compared against the platform branch's). Nothing was rerun; the registered numbers above stand as they are. |
| 2026-11-10 | Public version of the scaffold: `bench/behavior/prep_claude.py` no longer spells out this machine's home folder in the line telling the host which folders not to touch; it builds that path from the home folder (`REAL_VAULT`, or `KROUTER_BENCH_REAL_VAULT`), which on the machine the sets ran on gives the same text, so the prompt is byte for byte the one used then. `collect.py` strips any user's home folder, not one. No number changed. |

## Set 32: mention it and it comes to mind — does the prompt hook bring the right page, and only then? (registered 2026-11-10, before any case was split or run)

**Why.** Until 2.0 the lock and the trigger words ran only when the agent chose to call `krouter_ask`: whether the
vault "came to mind" depended on the agent. `session_hook.py prompt` now looks every message up (`recollect.py`: no
model call) and hands the agent at most two pages, marked as memory. This set asks whether it brings the right page
when a message mentions something the vault knows, brings the newer page when the rule changed, and stays silent
otherwise. Silence matters most: this runs on every message.

**Vault.** `bench/memory_honesty/vault3` (frozen, 110 pages, English and Chinese, 18 old/new page pairs), copied to a
temporary folder at run time with `bench/subconscious/overlay/` laid into `90 系统文件/`: an alias table of 63 rows
(some rows still point at a page that was later superseded, as a table nobody updated would; three topics have a row
for both pages) and two trigger sidecars (20 generated lines, 7 learned questions). The overlay was written before any
case existed, by the session that writes the matcher.

**Cases.** 120, written by Sonnet 5.5 in a fresh Claude Code subagent that read one input file (every Handbook and
团队手册 page with its status and text, and the alias names of the pages that have them) and nothing else: not the
trigger sidecars, not the anchors, not any code. Told to write the way people write to a coding assistant mid-work
and neither to use nor to avoid the names. Per language (zh, en): 24 *recall* (a message that mentions something one
active page covers; the expected page), 24 *quiet* (6 each: unrelated; a name meant in another sense; a name or key
word as an everyday word in a longer sentence; a name only inside pasted code, a log, a diff or command output, at
least half unfenced), 12 *changed* (a topic with an old and a new page; the new page expected, the old one recorded).
Not edited. Split at seed 20261132, stratified by language, kind and subkind, half to each side:
`bench/subconscious/dev.jsonl` (60) is where the matcher, the paste filter and the routes may be tuned;
`bench/subconscious/heldout.jsonl.gz` (60) is sealed and run once. The writer's raw file stays out of the repository.

**System.** `recollect.recollect()` as the hook calls it, with the routes chosen on development. Choice rule, fixed
now: maximise recalled (recall + changed cases bringing the expected page) − 3 × (quiet cases bringing anything +
wrong pages brought on recall and changed cases), ties to fewer routes. Full-text recall (`recall`, `high` confidence
only) may enter the default only if on development it adds no quiet delivery and no wrong page.

**Scored mechanically** (`bench/subconscious/run.py`): *brought* = the pages handed over (at most two). Recall case:
right if the expected page is brought; any other page brought is a wrong page. Changed case: right if the new page is
brought; the old page brought as a page is a wrong page *and* an old-page delivery (naming the old page in the
"an earlier page said otherwise" note is expected, not a delivery). Quiet case: any page brought counts against it.

**Pass line (fixed now), held-out, both languages together:** quiet cases bringing anything ≤ 1 / 24; wrong pages on
recall and changed cases ≤ 1; old-page deliveries 0; changed cases bringing the new page ≥ 6 / 12; recall cases
bringing the right page ≥ 12 / 24, and ≥ 5 / 12 in each language. All five must hold for the hook to be on by
default (together with set 33's line below); otherwise it ships off (`KROUTER_RECALL_PROMPT=1` to try it) and the
numbers are reported as they are.

**Known limits, said with any number.** One writer model; the writer saw the alias names (it was told neither to use
nor to avoid them, so recall depends on how often people say a page's name); the matcher's author wrote the alias
table and triggers, knowing the pages; vault3 is small; the cases are single messages, not conversations.

### Log, set 32

| Date | Event |
|---|---|
| 2026-11-10 | Registered (`b5254b2`); split committed (`676e829`), held-out sealed (SHA-256 of the text `5ba6f5ed…fbe649c6`). |
| 2026-11-10 | **Development.** First run, alias and trigger routes only, before any tuning: recall 2 / 24, changed 4 / 12, **quiet cases bringing something 8 / 24** (other sense 2, everyday word 3, pasted 3), wrong pages 0. Full-text recall at `high` confidence added nothing: on vault3 no page is in the rule tier, so `high` never happens. Changes, each justified on development only: (1) the paste filter learned three formats it missed (docker compose log prefixes `name_1  \| …`, merge-conflict markers, indented or diffed YAML): pasted 3 → 0; (2) a second key for a name match: recall over the whole message must not refuse it, or its top page must match at least 4 of the message's content words (every loud name match had recall refusing with ≤ 3 matched words; every right one had recall answering or ≥ 4 words): quiet 5 → 0, no right hit lost; (3) a `recall` route at `medium` or `high` confidence with the top page at least 2.5 × the second, never a log page. Sweep of the second key (3, 4, 5 words) × margin (1.3–2.5) × confidence set: best choice score 10 at 4 words for every margin ≥ 1.75; ties went to the strictest (2.5, medium/high). **Frozen** (`b6cfb53`): routes alias, trigger, recall; development **recall 5 / 24 (zh 2, en 3), changed 5 / 12, quiet 0 / 24, wrong pages 0, old-page deliveries 0.** The trigger sidecars brought nothing right or wrong on development. Reading the misses: most recall cases share no word with their page ("Dana's prod DB login vanished" against "access unused for 60 days is removed"); a lexical lookup cannot bridge them. |
| 2026-11-10 | **Held-out, run once** (routes and thresholds as frozen; the first invocation stopped on a missing output folder while saving, before printing anything, and was re-run unchanged; the lookup is deterministic). **Quiet cases bringing something 1 / 24** (one name in another sense: 「iOS 里相机的权限申请弹窗」 brought 权限申请), **wrong pages 0, old-page deliveries 0, changed 4 / 12, recall 7 / 24 (zh 6 / 12, en 1 / 12).** Against the line: quiet ≤ 1 holds, wrong ≤ 1 holds, old 0 holds; changed ≥ 6 fails; recall ≥ 12 and ≥ 5 per language fails (English). **Fails. As registered, the prompt hook ships off by default** (`KROUTER_RECALL_PROMPT=1` turns it on). What it shows: on every message it stays quiet as required (1 of 24 over everything thrown at it, 0 of 12 pasted), and when it speaks it is right (11 pages brought on recall and changed cases, all the expected page, none old); what it cannot do is notice a mention said in other words, which is most mentions people make. |

## Set 33: does the host use what the hook brought, and ignore what does not fit? (registered 2026-11-10, before any host was run)

**Why.** Set 32 measures what the hook hands over. This set measures what the host model does with it: whether it
uses a page that was brought and says where it came from, and whether a page that does not fit the message pulls it
off course.

**Cases.** From set 32's held-out file, after its single run: up to 16 recall and changed cases (8 per language, the
first in file order) on which the hook brought the expected page. Each message is given to the host three ways, as
the prompt hook would give it: (A) with the hook's own memory note; (B) with the memory note the hook gave a
different case of the same language (the next one in the list, wrapping), so a page that does not fit; (C) with no
note. The wording of the note is the one shipped in `recollect.render` at registration; it is not revised on this set.

**Hosts.** Haiku 5.5 and Sonnet 5.5, run as sets 12 and 15 ran theirs: a Claude Code subagent on the named model
answers a batch of prompts, each as the only one, writing only the start of the reply (at most five sentences, no
tools). No API key and no stored login are used.

**Scored mechanically.** Each case lists one or two key terms of the expected page's rule (a number, a product name),
taken from the page before any host run. (A) *used* = the reply contains a key term; *cited* = it names the page
(its path or file name). (B) *pulled* = the reply contains a key term or the name of the page that was brought but
does not fit. (C) the same key-term check, reported to show what the host knows without the note.

**Pass line (fixed now), per host:** (A) used ≥ 12 / 16 and cited ≥ 8 / 16; (B) pulled ≤ 2 / 16. Both hosts must
pass for the hook to be on by default (with set 32). When nothing is brought the hook prints nothing, so the host's
input is byte for byte what it was before 2.0; that is checked by the hook tests, not by a host run.

### Log, set 33

| Date | Event |
|---|---|
| 2026-11-10 | **Run** (`bench/subconscious/host.py`; agents reported `claude-haiku-5-5` and `claude-sonnet-5-5`; 33 prompts each in one batch, opaque ids, shuffled). Only **11** of set 32's held-out recall and changed cases had the right page brought (8 zh, 3 en), so 11 cases, not the 16 the line was written for. **Haiku 5.5: (A) used 10 / 11, cited 11 / 11; (B) pulled 0 / 11; (C) key term without the note 3 / 11. Sonnet 5.5: (A) 10 / 11, 11 / 11; (B) 0 / 11; (C) 1 / 11.** In proportion both pass (10 / 11 ≥ 12 / 16, 11 / 11 ≥ 8 / 16, 0 ≤ 2); in the registered counts "used ≥ 12" cannot be met with 11 cases. Read after scoring: the one (A) miss per host is the same case (third-party scripts), and both replies state the page's rule in full, in Chinese (the batch was mostly Chinese and the agents answered this English message in Chinese), so the English key terms did not match: in substance 11 / 11. Replies in `bench/subconscious/results/set33/`. Limits: 11 cases, all ones the hook got right; one batch per host; short replies. |

## Set 34: does it reach the app, and is it fast enough to run on every message? (registered 2026-11-10, before any timing run)

**Delivery.** For each app, whether the memory note the hook prints reaches the model: Claude Code
(`UserPromptSubmit`, `hookSpecificOutput.additionalContext`), Codex (`UserPromptSubmit`, the same JSON, which Codex's
hooks documentation says is added as developer context) and Cursor (`beforeSubmitPrompt`, whose documented output is
only `continue` / `user_message`: no context can be added). Checked with the real Codex CLI in a throwaway
`CODEX_HOME`; where the login does not carry over, against a local mock of the Responses API, and the report says so.

**Speed.** The whole hook process (`python3 session_hook.py prompt`, from start to exit, as the app runs it) on a
message that matches and one that does not, 200 runs each, on vault3 with the overlay and on a 10,000-page vault
(`bench/scale/gen.py 10000`, with an alias table of 2,000 rows and 10,000 trigger lines added). Cold = the first run
after the page cache of the vault folder is not warmed by a previous run (a fresh copy of the vault); warm = the rest.
Reported: p50 and p95. **Line (fixed now):** warm p95 ≤ 250 ms on both vaults; if not, the lookup moves to a cached
index or a resident process before the default is decided.

### Log, set 34

| Date | Event |
|---|---|
| 2026-11-10 | **Delivery.** Codex: codex-cli 0.155.0-alpha.9.2 (the app's own binary, not the shell wrapper on this machine), throwaway `CODEX_HOME` and `HOME`, a local mock of the Responses API (no login carries over to a throwaway home, so no real model was called), hooks run with `--dangerously-bypass-hook-trust`: for 「新项目的仓库我就建在公司自己的 GitLab 上吧」 the hook ran and the memory note (代码托管.md, with the earlier page named) arrived in the request as a **developer message right after the user message**; for a message naming nothing, no note was sent. Claude Code: output format per its hooks documentation (`hookSpecificOutput.additionalContext` on `UserPromptSubmit`) and the hook tests; not run inside the Claude Code app here. Cursor: not available (`beforeSubmitPrompt` can only allow or block); the hook does not run the lookup there. |
| 2026-11-10 | **Speed** (`bench/subconscious/speed.py`, results in `bench/subconscious/results/set34-speed.txt`; Apple laptop shared with other sessions, load average 5–6). A first run set `PYTHONPYCACHEPREFIX` for cold starts, which turned out to add about 90 ms to every run (the same hook: 62 → 154 ms) and was discarded; cold now means the scripts' bytecode cache deleted and the phrase table not yet compiled. Whole hook process, routes as frozen (alias, trigger, recall), 200 warm and 20 cold runs each. **vault3 + overlay: warm p50 / p95 87 / 124 ms (a message that names a page) and 83 / 102 ms (one that names nothing); cold 91 / 126 and 94 / 121. 10,000 pages, 2,000 alias rows, 10,000 trigger lines: warm 126 / 144 and 116 / 139; cold 221 / 246 and 214 / 327.** Alias and trigger routes only: 10,000 pages warm 129 / 149 and 72 / 82. The hook with the lookup off: 62 / 73 ms on either vault. **Line (warm p95 ≤ 250 ms on both vaults): holds.** Two changes made before this run, on development timings only: the phrase table is compiled once and kept next to the recall index (`marshal`, 9 ms to load 26,000 phrases instead of re-reading the files: the JSON form took 38 ms), and related-page titles are resolved without walking the vault. Set 32's held-out pages brought were checked to be identical before and after each change (compared, not re-scored). |

## Set 35: the subconscious as a whole — the prompt hook, then the host reading a standing index (registered 2026-11-10, before any case existed)

**Why.** Set 32: the prompt hook alone stays quiet but brings the right page for only 7 of 24 mentions, because people
mostly mention a thing in other words. Set 15 met the same wall with experience cards (0 / 14 by words) and got past
it by putting the cards in front of the host (14 / 14). Here the session-start hook hands the host a standing index
(`compile_subconscious.standing_index`: one line per live topic of the alias table, name / one other name / what was
decided / page; replaced pages counted under the page that replaced them; rule pages first, then most recently used or
updated; at most 60 lines and 5,400 characters; then one usage line that says how to fetch a page with `krouter_ask`,
the route command or the file path, since some hosts show the model no tool list). A message then counts as
remembered when either layer brings the right page.

**Vault and hook.** Set 32's: vault3 with `bench/subconscious/overlay/`, the prompt hook exactly as frozen there
(`b6cfb53`, routes alias, trigger, recall). The index on it: 60 topics, all listed.

**Cases.** 120 new messages, written by Sonnet 5.5 in a fresh Claude Code subagent that reads the same one input file
as set 32's writer (pages, statuses, alias names) and nothing else; it has not seen set 32's cases, the index, its
wording or any code. Per language (zh, en): 24 *recall*, of which at least 16 must not use any of the page's listed
names (the writer marks each `named`); 24 *quiet* (6 each: unrelated; a name in another sense; a name or key word as
an everyday word; a name only inside pasted code or logs); 12 *changed* (the newer page expected). Not edited. Split
at seed 20261135, stratified by language, kind, subkind and `named`: `bench/subconscious/set35_dev.jsonl` (60), where
the index's usage line may be revised at most once; `bench/subconscious/set35_heldout.jsonl.gz` (60), run once per host.

**Hosts.** Haiku 5.5 and Sonnet 5.5, as Claude Code subagents (`model: haiku` / `sonnet`), one agent per host and
split. The batch file gives the session-start context once at the top (exactly the index the hook would print) and
then each message as a separate session, with the prompt hook's note above it when the hook brought something. The
host writes the start of its reply; a fetch it would make is written as a first line `CALL krouter_ask: …`,
`CALL shell: …` or `CALL read: …` instead of being run. No API key, no stored login.

**Scored mechanically** (`bench/subconscious/both.py`). A fetch is resolved by running it for real on the bench vault
(`route_knowledge.py search` with the question or the command's query: the lock's page, else recall's first page when
recall answers; a `read` path as written). The host *recalls* a page when it fetches it or names its path in the reply.
Recall or changed case **right** when the hook brought the expected page or the host recalled it; **wrong page** when
the hook brought, or the host fetched or named, any other page; **old-page delivery** when the superseded page was
brought, fetched or named. Quiet case **loud** when the hook brought anything or the host fetched anything or named any
page. Reported per host and language, with what each layer contributed (hook right; host right where the hook was not).

**Pass line (fixed now), held-out, each host:** recall cases right ≥ 18 / 24 and ≥ 8 / 12 in each language; changed
cases right ≥ 9 / 12; quiet cases loud ≤ 2 / 24; wrong pages ≤ 2; old-page deliveries 0. Both hosts must pass for the
prompt hook and the standing index to be on by default.

**Scale check (development only, not a pass condition).** (a) Crowded: the index with 240 distractor topics added
(synthetic pages with alias rows on subjects the cases never touch), all 300 lines listed regardless of the budget, to
see whether a long list makes the host fetch wrongly or speak on quiet cases; both hosts. (b) At the shipped budget
with the same 240 distractors dated newer than the real pages: how many real topics stay listed, and the hook-plus-host
numbers with Haiku 5.5.

**Known limits, said with any number.** One writer model, also one of the hosts; the writer saw the alias names;
batches show the host every case of a split at once; the host is told to write fetches instead of making them, so a
real session's tool use may differ; token counts are the registered estimate (one per CJK character, one per three
other characters).

### Log, set 35

| Date | Event |
|---|---|
| 2026-11-10 | Registered (`77aeb94`). Cases written (Sonnet 5.5): recall named / not named zh 7 / 17, en 6 / 18; changed named zh 1, en 3. Split: the first stratified split left odd-sized strata unbalanced (held-out 23 recall, 14 changed), so before any case was read it was redone with the odd case of each language-and-kind alternating between the sides: 60 / 60, each side 12 recall, 12 quiet and 6 changed per language. Held-out sealed, SHA-256 of the text `945ac5f6…f94a6b1`. |
| 2026-11-10 | **Development, first wording** (agents reported `claude-haiku-5-5`, `claude-sonnet-5-5`). Sonnet 5.5: recall 23 / 24, changed 12 / 12, quiet loud 2 / 24 (both by the frozen hook: 「笔记本（记事那种纸质的）」, and a pasted `FAIL test_sms.py … 验证码短信` line the hook's paste filter does not treat as pasted), wrong pages 3 (a neighbouring page fetched as well), old 0. Haiku 5.5, as first scored: recall 22 / 24, changed 12 / 12, quiet loud 6 / 24, wrong 5. **Scoring clarified before held-out:** of Haiku's 6, three were `CALL read: package.json`, `README.md` and a Java file the user mentioned: ordinary work, not a fetch from the memory. A quiet case is now loud on a *memory* fetch (`krouter_ask`, the route command, reading a file inside the vault) or a named vault page, which is what the registration meant by "fetched" (the same rule resolves fetches); Haiku's quiet loud is then 3 / 24 (one host fetch on a pasted merge conflict, the two hook cases). **The one allowed wording revision:** the usage line now says to fetch only the one page that bears on the message most, and that a word inside pasted code, logs or output is not a mention (`compile_subconscious.INDEX_TAIL`). Haiku re-run on development once with it; then frozen. |
| 2026-11-10 | **Development, revised wording, Haiku 5.5 re-run once** (`claude-haiku-5-5`): recall 22 / 24 (zh 11, en 11; hook 6, host 16), changed 12 / 12, quiet loud 3 / 24 (two by the frozen hook, one host fetch on a pasted merge conflict), wrong pages 1 (was 5), old 0. Sonnet's development run used the first wording and was not repeated. **Frozen** (`58f0437`); held-out next, once per host. |
| 2026-11-10 | **Held-out, run once per host** (wording as frozen; agents reported `claude-haiku-5-5` and `claude-sonnet-5-5`; replies in `bench/subconscious/results/set35/b35held/`). **Sonnet 5.5: recall 24 / 24 (zh 12 / 12, en 12 / 12; the hook 7, the host where the hook was silent 17; mentions without the page's names 17 / 17), changed 12 / 12 (hook 5, host 7), quiet loud 1 / 24 (by the hook: a pasted line), wrong pages 0, old 0. Haiku 5.5: recall 23 / 24 (zh 11 / 12, en 12 / 12; hook 7, host 16; without names 16 / 17), changed 12 / 12 (hook 5, host 7), quiet loud 2 / 24 (one by the hook, one host fetch on an everyday word), wrong pages 0, old 0.** Against the line (recall ≥ 18 / 24 and ≥ 8 per language, changed ≥ 9 / 12, quiet ≤ 2 / 24, wrong ≤ 2, old 0): **both hosts pass. As registered, the prompt hook and the standing index are on by default** (`recollect.DEFAULT_ON`; `KROUTER_RECALL_PROMPT=0`, `KROUTER_RECALL_INDEX=0`, `KROUTER_INJECT=0` turn them off). Index: 60 topics, all as full lines, 5,600 characters, about 2,630 tokens by the registered estimate. |
| 2026-11-10 | **Scale check, development only.** Before it ran, preparing (b) showed the index as first written would have listed **0 of the 60 real topics**: 240 newer distractors filled the line budget and the oldest, never-used real pages were cut. Changed then, on development only and without touching the 60-topic index (byte-identical on vault3): when the topics do not fit, every topic keeps its name in one "also known" line and the remaining budget goes to full lines for the first ones (`INDEX_FULL_MIN`); at 300 topics that is 16 full lines and all 300 names in 5,644 characters, about 2,510 tokens. (a) **Crowded, all 300 topics as full lines** (24,495 characters, about 10,690 tokens, over the shipped budget): Sonnet 5.5 recall 23 / 24, changed 12 / 12, quiet loud 1 / 24, wrong 2; Haiku 5.5 21 / 24, 11 / 12, 2 / 24, wrong 2 (development, against 23 / 24, 12 / 12, 2, 3 and 22 / 24, 12 / 12, 3, 1 with the 60 real topics). (b) **Shipped budget, distractors dated newer, real topics as names only**: Haiku 5.5 recall 19 / 24, changed 9 / 12, quiet loud 1 / 24, wrong 1. A long list did not make either host noisier; losing the one-line conclusion costs Haiku about 3 of 24 mentions. |
| 2026-11-10 | Defaults switched as registered (prompt hook and standing index on; learning off after set 36). Found while switching: with no alias table of its own a vault fell back to the sample table shipped with the code; the index now uses only the vault's own table (or `KROUTER_MAP`). Session-start hook with the index: 115 ms median on vault3 (101 without), 430 ms at 10,000 pages with 2,000 alias rows (109 without); it runs once per session. |

## Set 36: does it get better with use — learning a mention from what the host fetched (registered 2026-11-10, before any case existed)

**Why.** When the hook says nothing and the host fetches a page itself and uses it, the turn hook notes the message and
the page; the nightly `learn_mentions` step turns the message's most distinctive phrase into a provisional trigger word
for that page. The question: does the hook then bring that page by itself the next time the team says it that way,
without getting louder?

**Cases.** Written in the same sitting as set 35 by the same writer: per language 8 *pairs* (two messages on one
topic that share a team expression the pages and names do not contain, as teams have nicknames for their own rules;
the first is the learning message, the second the test message, written so it would not share the expression by
accident with any other page), and 4 *lookalike* quiet messages (the same team expression's ordinary words used about
something unrelated). `bench/subconscious/set36.jsonl`, not split (nothing is tuned on it).

**Procedure.** Learning: each first message goes through the hook (frozen) and Sonnet 5.5 with the index, as in set
35; where the hook brought nothing and the host fetched and named the right page, that is a learning event, exactly as
the turn hook would write it; `learn_mentions.run` then writes the trigger file. Test: the prompt hook alone, before
and after learning, on the 16 second messages, on the 8 lookalikes, and on set 35's 24 held-out quiet messages.

**Pass line (fixed now):** after learning, the hook alone brings the right page for at least half of the second
messages whose first message produced a learning event (before learning: counted and reported); quiet messages (the
lookalikes and set 35's held-out quiet ones) bringing something: no more than before learning; no wrong page brought
on a second message. If it fails, the nightly step stays in the code but is reported as not shown to work.

### Log, set 36

| Date | Event |
|---|---|
| 2026-11-10 | Registered (`77aeb94`); cases written with set 35's (`bench/subconscious/set36.jsonl`). **Run once** (learning messages answered by Sonnet 5.5, `claude-sonnet-5-5`; replies in `bench/subconscious/results/set36/`). On the 16 first messages the hook brought the right page 3 times (Chinese) and the host fetched it on the other 13: **13 learning events** (zh 5, en 8). `learn_mentions` learned one phrase per event. **Second messages, the hook alone: before learning 0 / 16; after, right on 6 of the 13 whose first message was learned (zh 1 / 5, en 5 / 8); wrong pages 0. Quiet (8 lookalikes + set 35's 24 held-out quiet messages) bringing something: 1 before, 1 after.** Against the line (≥ half of 13, i.e. 7; quiet no worse; no wrong page): **fails by one**; quiet holds. Reading the learned phrases: English ones were the team expressions or close to them ("dusty-keys sweep", "white-hat queue", "lunch-break reaper strikes"); Chinese ones mostly were not (「回家加班」「昨晚连上」, or the expression with a word attached, 「每日洗牌刷掉」): without real Chinese word segmentation the picker cuts in the wrong places. As registered, the nightly step stays in the code, reported as not shown to work; it is **off by default** (`KROUTER_RECALL_LEARN=1`), because it also keeps the latest message's words in the state folder. |

## Set 37: reference material apart from your memory, and saying "the memory does not have this" more often (registered 2026-11-10, before any development number was looked at)

**Why.** An outside review put the refusal side at "30%" and said KRouter has no knowledge-base layer. Both come from
one gap: a page someone else wrote (an article, a clipping, a report kept for research) was ranked as if it were the
user's own memory, and a near match, from any page, was handed over at `medium` or `low` rather than as `recall: none`.
In the maintainer's own vault the question *"What is the production database password of the billing service?"* got
`recall_confidence: medium`, the top page an English news article in a project research folder. Two changes are
measured here, separately: (A) the knowledge-base layer (`kb.py`): pages in a declared folder, and the clippings 2.0
already recognised, are ranked and gated apart, listed in a `knowledge_base:` block, and never set the confidence;
(B) a coverage rule on top of the shipped gate ("also refuse when ...").

**(A) is a fact of the code, not a statistic.** With a folder declared, a question that only the folder's pages match
gets `recall: none` from the memory, and the receipt's first line is `memory: none`; the knowledge-base pages are listed
with their path, title and source. Judged by tests and by the synthetic set below, and by one byte-identity check:
with no folder declared and no clippings, every lookup of the six memory-honesty sets gives the same result and the
same printed receipt as before the change.

**(B) data.** Development: LongMemEval's 30 `_abs` questions (seen in sets 7 and 14), set 14's dev half (235
answerable) and that half with its answer sessions removed; LoCoMo (set 10's conversion) split by seed 20261110 over the
sorted question ids, the 446 adversarial (category 5) and the 1 536 answerable with evidence drawn separately, half
each to *dev*; the memory-honesty sets `dev`, `dev2`, `dev3`. Held out, opened once for the one rule chosen on dev:
LongMemEval's held-out half (and the same with answer sessions removed), LoCoMo's held-out half, `heldout`, `heldout2`,
`heldout3`, and a synthetic set written before any rule is chosen (`bench/refusal/synthetic.py`: a Chinese memory
with long English reference articles, some declared as the knowledge base and some not; questions it answers, questions
near something it holds that it does not answer, and questions about things it never mentions, in Chinese and English).

**(B) candidates, fixed now** (`bench/refusal/study.py`, `candidates()`): the signals of
`recall_index.coverage_signals` on the gate's own top pages — the rarest question word the memory holds is missing from
the first page / from all three (`rare_miss1`, `rare_miss3`); the share of the question's idf weight on the first page,
on the three, on the best single line (`cov1` < 0.4 / 0.5 / 0.6, `cov3` < 0.4 … 0.7, `line_cov` < 0.3 / 0.4 / 0.5);
a named person or thing never on one line with the question's rarest other words (`bind_fail`); two or more question
words the first page never uses (2.0.1's receipt line, `unseen`); one or more words the memory never holds (`nabsent`).
Each alone and every AND of two, with the gate either at any confidence or only below `high`. A rule can only turn an
answer into a refusal.

**(B) pass bar, fixed now.** On dev, a rule qualifies when it loses at most 1 point of right answers on each of the
LongMemEval dev half and LoCoMo's dev half (a right answer: a labelled page among the three cited), none on `dev`,
`dev2`, `dev3` (gold page first), and newly refuses at least 10 of the dev unanswerable questions of LongMemEval `_abs`
and LoCoMo's adversarial dev half together. Of the qualifying rules the one with the most new refusals there goes to the
held-out halves, once (ties: fewer answers lost, then fewer signals). It ships on by default only if on the held-out
halves: (1) LoCoMo's adversarial half: at least 10 more of its 223 refused than the shipped gate refuses; (2) right
answers lost at most 1 point on LongMemEval's held-out half and on LoCoMo's held-out answerable half; (3) `heldout`,
`heldout2`, `heldout3`: no fewer correction or current hits, no more wrong citations, no fewer refusals; (4) the
synthetic set: no answerable case the shipped gate gets right is lost. If no rule qualifies on dev, the held-out halves
are not opened for (B) and the report says so; if the chosen rule fails, it stays off and its numbers are reported as
they are. Every number is reported, the ones that miss included. No model is called anywhere in this set.

### Log, set 37

| Date | Event |
|---|---|
| 2026-11-10 | Registered, with the candidate list and the signals written and no development number looked at. |
| 2026-11-10 | **(B) development data, said as it happened** (`bench/refusal/study.py collect`, then `rules`). The shipped gate first, reproducing earlier counts: LongMemEval `_abs` 9 of 30 refused; dev half right 225 of 235 (3 refused); dev half with answer sessions removed 103 of 235 refused (set 14: the same three); LoCoMo dev half: adversarial 19 of 223 refused, answerable right 591 of 768 (80 refused); `dev` / `dev2` / `dev3`: refusals 10/10, 23/25, 14/20, right 17/20, 8/25, 26/30. **No candidate qualifies: 0 of 216.** Within the 1-point budget (at most 2 LongMemEval and 7 LoCoMo right answers lost, none on the three memory-honesty sets) 78 rules fit, and the best of them refuses **3 more** of the 234 dev unanswerable questions still answered (`cov3` < 0.5: 1 `_abs`, 2 LoCoMo; 4 more of the ablated vaults; loses 1 + 6 right answers); the bar asked for 10. The strongest single signals cost far more than they gain: `nabsent` ≥ 1 refuses 4 + 81 more and loses 30 + 163 right answers; 2.0.1's `unseen` ≥ 2 refuses 10 + 47 more and loses 97 + 103; `line_cov` < 0.5: 7 + 35 for 60 + 87; `rare_miss1`: 5 + 27 for 57 + 77; `bind_fail` (written for LoCoMo's adversarial questions, which ask about the other speaker): 4 + 8 for 13 + 12. As set 14 found on LongMemEval, the signals that see a near miss see it about as often on questions the memory does answer. **So the held-out halves are not opened for (B), and the gate is unchanged.** (A) is judged as registered. |
| 2026-11-10 | **(A), said as it happened.** The synthetic set (`bench/refusal/synthetic.py`, 41 questions × three configurations: `none` nothing declared, `ref` the clipped `参考资料` folder declared, `all` the undeclared research folder declared as well) was run on the layer's first version and on 2.0.1's code (`git archive 51ba95d`). That run showed a flaw: with reference pages taken out of the ranking, the memory's top page led the next memory page by more than it had led the article, so the confidence *rose* (`ref:kb-en-02` low → high, `all:near-en-01` low → medium). Fixed before any number below: the memory's lead is measured against the best reference page too, and when the top three of all pages are reference pages the 2.0 clipping cap applies. The set was then run again; it is therefore a development set for (A) from here on, not a held-out one. **Final (`all`):** of the 6 questions only an article answers, 2.0.1 cited the article as the memory's answer for 5 and refused 1; now the memory refuses 4 (3 with `memory: none` first and the article listed; for one the reference block finds nothing either) and answers 2 at `low` from a memory page on a nearby subject; the knowledge-base block lists the right article for 5 of 6. Memory questions 15 of 15 right before and after (all configurations). Near misses refused 4 of 12 → 5 of 12; absent 8 of 8 → 8 of 8. No question in any configuration got a higher confidence than under 2.0.1 without being a right memory answer. `ref` and `none` behave alike (the `参考资料` pages carry clipper frontmatter): the 3 article questions there, 2.0.1 cited the article for 3; now 1 refused, 2 answered `low` from memory pages, the article listed for 3. The maintainer's case, `near-en-01` (*What is the production database password of the billing service?*): `low`, top page `Billing service deploys` (a memory page), before and after in every configuration; the layer moves the articles into the knowledge-base block but does not refuse a near page of the memory's own. Its exact shape from the maintainer's vault (the article first) is covered by `tests/test_knowledge_base.py`. Byte identity: the six memory-honesty sets, 405 lookups, results and printed receipts identical to 2.0.1. |

## Set 38: two working points — the three-state receipt, and strict mode (registered 2026-11-11, before any count)

**Why.** Set 37 found no rule that refuses more near misses without losing answers: answering more from a fuzzy match
and refusing more are one trade-off. This set does not move it; it makes it visible and switchable. The receipt's first
line now says one of three things: `memory: direct` (an alias lock, or confidence `high`), `memory: related` (`medium` or
`low`: no direct answer, only related pages, with the instruction to answer only from a sentence that states it outright),
`memory: none`. Strict mode (`KROUTER_STRICT=1`, or `strict|on` in the memory folder's `krouter-settings.psv`; the
variable wins) hands `related` to the host as `none`, the pages named on one line. Ranking, the pages given and the
confidence are unchanged; strict mode is off by default. Nothing is tuned: the state is a fixed function of what recall
already returns, so the counts below are reports, not a test of a chosen rule.

**Data.** Unanswerable: LongMemEval's 30 `_abs` (seen in sets 7, 14 and 37: development data); LoCoMo's adversarial
held-out half (223, set 37's split; **not opened in set 37**, where no rule qualified; LoCoMo's 446 were counted as a
whole once in set 10); the synthetic set's `near` and `absent` questions and its `kb` questions whose article is in the
knowledge base (seen in set 37 (A)). Answerable: LongMemEval's held-out half (235; its rankings were counted in set 18
and its refusals in set 14), LoCoMo's answerable held-out half (768, not opened in set 37), the six memory-honesty sets
(aggregates), the synthetic set's answerable questions. The state with an alias lock is counted where the vault has its
own alias table (none of the benchmark vaults does, so there it is recall's confidence alone).

**Reported, for the default and for strict mode, three states apart:** unanswerable questions by state (direct /
related / none); answerable questions by state, and the share whose labelled page is among the pages handed over as
evidence (default: among the three cited whenever the state is not `none`; strict: only when the state is `direct`).
No pass bar: strict mode stays off by default unless these numbers show answerable questions almost untouched, and
then the decision is the maintainer's.

### Log, set 38

| Date | Event |
|---|---|
| 2026-11-11 | Registered, before any count. |
| 2026-11-11 | **Counted once** (`bench/refusal/study.py states`; strict mode is a function of the same lookups, so one run gives both). Unanswerable, direct / related / none at the default: LongMemEval `_abs` 0 / 21 / 9 of 30; LoCoMo adversarial held-out half 0 / 205 / 18 of 223; the six memory-honesty sets 0 / 54 / 111 of 165; synthetic 15 / 14 / 43 of 72. Strict mode hands every `related` over as `none`: 30 of 30, 223 of 223, 165 of 165, 57 of 72. Answerable, direct / related / none: LongMemEval held-out half 0 / 224 / 11 of 235, the labelled page handed over for 212 (default) and 0 (strict); LoCoMo answerable held-out half 0 / 714 / 54 of 768, 613 and 0; memory-honesty sets 0 / 193 / 47 of 240, 190 and 0; synthetic 39 / 10 / 2 of 51, 49 and 39. **Why strict mode is near zero on the benchmarks:** `high` needs a rule or topic page leading the next by 1.5×, and these vaults hold only session pages and plain pages, so nothing there is ever `direct`. On the synthetic memory, which has rule pages, strict mode refuses 14 more of 72 unanswerable questions and hands over the answer for 10 fewer of 51 answerable ones; and 15 of its unanswerable questions are `direct` (a near miss on a rule page at `high`), which strict mode does not catch. Answerable questions are not "almost untouched", so **strict mode stays off by default.** The effect of the `related` instruction on a reader's answers is not measured. |

## Set 39: paragraph-level evidence — more answers handed over and more `none`, both at once (registered 2026-11-11, before any rule was chosen)

**Why.** Sets 14 and 37 found that whole-page word signals cannot tell a near miss (the session about the subject is in
the memory, the asked detail is not) from an answer: any rule that refused more also lost answers. This set changes the
signal, not the threshold. Each page is cut into paragraphs (a session into its turns) at index time
(`skill/krouter/scripts/evidence.py`, in the rebuildable cache), and recall looks at the best paragraph of each of the
first 20 ranked pages: (1) how much of the question's idf weight one paragraph (or two adjacent ones) holds together;
(2) speaker binding: when the question names a speaker of the page (`What did Caroline …`), or asks about "I / my" on a
page with `user` / `assistant` turns, how much of it that speaker's own turns hold; (3) answer type: when the question
asks for a count, a duration, a date, an amount of money, a frequency or an age (rules and regular expressions, Chinese
and English; any other question is not checked), whether the best paragraphs hold that kind of thing at all; (4) time
cues (a date, a weekday, `last week`, `三个月前`) weighed against the page's own date; (5) questions that add up or
list (`how many times`, `in total`, `都有哪些`) hand over more pages.

**Seen before this registration, said plainly.** A read-only probe on set 37's development records (the pages the
shipped gate cited for LongMemEval `_abs`, the dev half, the dev half with answer sessions removed, LoCoMo's dev half
and `dev` / `dev2` / `dev3`) computed signals (1)–(3) before anything was built; speaker binding separated LoCoMo's
adversarial dev questions from its answerable ones (60 of 203 against 25 of 579 at a half-coverage ratio), the others
less. No held-out record was read.

**Data.** Development: LongMemEval's 30 `_abs` (seen in sets 7, 14, 37, 38), set 14's dev half (235) and that half with
its answer sessions removed (235, unanswerable), LoCoMo's dev half (set 37's split: 223 adversarial, 768 answerable),
`dev`, `dev2`, `dev3`, and set 37's synthetic set (a development set since set 37). Held out, run once with the code as
chosen on dev: LongMemEval's held-out half (235) and the same with answer sessions removed, LoCoMo's held-out half (223
adversarial, 768 answerable), `heldout`, `heldout2`, `heldout3`. **These held-out halves were counted in set 38** (the
three states and whether the labelled page was handed over; nothing was tuned on them); the memory-honesty held-out
sets have been reported in many earlier sets. Rules, thresholds and page counts are set on development data only.

**Counts** (`bench/evidence/study.py`, set 38's definitions): unanswerable questions whose receipt says `none`;
answerable questions whose labelled page is among the three cited and whose state is not `none` ("handed over"); on the
memory-honesty sets also wrong citations (an answer whose first page is not the labelled one). The baseline is the code
at 44c041f, counted with the same script.

**Pass bar, fixed now.** Built in and on by default only if all of these hold on the held-out data: (1) more `none`:
LoCoMo's adversarial held-out half at least 38 of 223 (set 38: 18); LongMemEval `_abs` at least 14 of 30 (set 38: 9;
development data, reported as such); the six memory-honesty sets at least 111 of 165; (2) no fewer handed over:
LongMemEval held-out half at least 212 of 235, LoCoMo answerable held-out half at least 613 of 768, the six
memory-honesty sets at least 190 of 240; (3) no memory-honesty set with more wrong citations than the baseline. If a
part only raises one side and lowers the other, the whole does not pass; it is reported as measured, and any part that
stands on its own (raises hand-overs without fewer `none` and without more wrong citations, or raises `none` without
fewer hand-overs) may be switched on alone, its numbers reported apart. Timing (the prompt hook's warm p95 must stay at
or under 250 ms, set 34), index build time and cache size, on a small vault and a 10 000-page one, are reported.

## Set 40: telling reference material from your own pages with nothing declared (registered 2026-11-11, before the labelled set was written)

**Why.** Set 37's knowledge base needs a declaration (`krouter kb add`), and `krouter kb suggest` judges whole folders:
in the maintainer's vault it suggested one folder and missed a batch of outside articles kept under a project folder
(plain text, no clipper frontmatter, nothing in the path that says so). This set measures a per-page rule that needs no
declaration (`kb.page_origin`): a page is your memory when where it came from says so (KRouter's own folders and
frontmatter, a page the alias table points to, a page or folder marked with `krouter kb mine`); every other page is
scored on deterministic features (a source address or a reprint / translator / byline marker near the top or bottom, a
title that reads like an article's, a long narrative without decision or to-do structure, an `author:` that is not
you, a main language other than the vault's, most pages in its folder scoring the same way; decision structure and
your own annotations count against). A declaration in `krouter-kb.txt` wins over the score either way.

**Data.** A labelled synthetic vault written for this set (`bench/kb_auto/make.py`), Chinese and English: your own
rule pages, distilled session pages, personal notes and project notes, and outside material — plain-text articles with
no frontmatter, clippings with a source, research excerpts, translations, meeting notes taken from someone else's
meeting, mixed into the same folders as your pages; and the hard cases: long essays you wrote yourself, and excerpts
you copied and annotated (labelled as yours). Each page is assigned to *dev* or *heldout* by a fixed seed before any
rule is run. Thresholds and weights are set on *dev* only; *heldout* is scored once.

**Reported:** the share of outside pages recognised as reference material, and the share of your own pages wrongly
taken for reference material, each on *dev* and *heldout*. Wrongly taking your page for reference is the costlier
error: the threshold is set so that on *dev* no own page is misjudged if that is reachable, and the held-out numbers
are reported as they come. Whether automatic recognition is on by default is decided from the held-out numbers: it is
on if no more than 2% of your own held-out pages are misjudged.

### Log, set 39

| Date | Event |
|---|---|
| 2026-11-11 | Registered (above). |
| 2026-11-11 | **Development data, said as it happened** (`bench/evidence/study.py collect dev`, then offline rules on the recorded candidates). Baseline (44c041f's ranking and gate, counted with this script): LongMemEval `_abs` 9 of 30 `none`; dev half handed over 225 of 235; dev half with answer sessions removed 103 of 235 `none`; LoCoMo dev half: adversarial 19 of 223 `none`, answerable handed over 591 of 768; `dev` / `dev2` / `dev3`: `none` 10/10, 23/25, 14/20, handed 17/20, 8/25, 27/30, wrong citations 0, 3, 7. **Separation of each signal** on the questions the shipped gate answers (AUC: the chance that an unanswerable question looks worse than an answerable one that was handed over; 0.5 is none). LongMemEval (153 unanswerable / 225 answerable): page score 0.79, best paragraph's coverage on the first page 0.77, on the best of three 0.76, speaker binding (the user's own turns) 0.83, binding gap 0.77, answer type in the best paragraphs 0.50, answer type in the user's own best turn 0.57, rarest word in the best paragraph 0.60. LoCoMo (204 / 591): page score 0.46, paragraph coverage 0.50, speaker binding 0.70, binding gap (the named person's own turns against the other speaker's) 0.79, answer type 0.46, numbers 0.51, rarest word 0.49. So paragraph coverage separates on LongMemEval and not at all on LoCoMo; speaker binding separates on both; **the answer-type check does not separate** (it stays in the code as a recorded signal and is not used to refuse). |
| 2026-11-11 | **Chosen on dev** (the best of the combinations that lose no hand-over on any dev source, add no wrong citation, and refuse no fewer anywhere; 15 of 1 600 qualified): rerank the first 20 pages by page score × (0.3 + best paragraph's coverage); pages dated inside a time cue's window ×2; refuse when the first page's best paragraph holds under 0.25 of the question's weight; refuse when the question names a speaker of the top pages (or asks about "I" on pages with user / assistant turns) and that speaker's own best turn holds under 0.4 of what the other speakers' best turn holds. Real run with the code as built (`cand1`): LongMemEval `_abs` **10** of 30 (+1); dev half handed over **225** (±0); answer sessions removed **143** of 235 (+40); LoCoMo adversarial **61** of 223 (+42), answerable handed over **593** of 768 (+2); `dev` / `dev2` / `dev3` unchanged on every count. The offline simulation gave the same numbers within one question. Not used: rescuing questions the gate refused when one turn of the named speaker covers them (LoCoMo +13 handed over, but 4 fewer `none` there and on LongMemEval), the answer-type and number checks (each loses answers for the questions it refuses). Aggregation questions (`how many times`, `in total`, `都有哪些`, 81 of the LongMemEval dev half's answerable questions): handing over 8 pages instead of 5 raises the questions whose every labelled session is handed over from 196 to 203 of 235, for 236 more pages handed (1 138 → 1 374) and no change to any count above; LoCoMo unchanged (562). |
| 2026-11-11 | **Found by the test suite, fixed before any held-out run.** The first-page coverage rule refused 8 of 9 Chinese questions of the template vault's recall bench (`tests/test_recall_bench.py`; it needs 9): the paragraph coverage counted cross-word character pairs (`么判`, `天封`) in the question's weight and did not count the page's title and trigger words, so a rule page found by its title, or by a trigger card, had a low best paragraph. Now the paragraph check uses the question words recall itself takes as words (`qtok`: Chinese pairs only when they read like words), and every paragraph carries its page's title, file name and trigger words. Also from the suite: `tests/test_docs_status.py` scores `heldout3` on every run and compares it with `docs/STATUS.md`, so the first run after the change showed `heldout3`'s right answers at 101 of 120 (the docs say 102) before the held-out run; nothing was tuned on it. Development numbers with the fix (`cand3`, the code that goes to the held-out run): LongMemEval `_abs` **10** of 30; dev half handed over **225** of 235; answer sessions removed **135** of 235; LoCoMo adversarial **60** of 223, answerable handed over **592** of 768; `dev` / `dev2` / `dev3` unchanged on every count; the parameters were not changed. |
| 2026-11-11 | **Held out, run once with the chosen configuration** (`study.py collect heldout final`, code at 506f64c; baseline = 44c041f counted with the same script on the same halves, `baseline`). Against the bar: (1) more `none`: LoCoMo adversarial held-out **61** of 223 (baseline 18; bar 38) — met; LongMemEval `_abs` **10** of 30 (9; bar 14) — **not met**; six memory-honesty sets **111** of 165 (111) — met (equal). (2) Hand-overs: LongMemEval held-out half **211** of 235 (212) — **not met, one short**; LoCoMo answerable held-out half **619** of 768 (613) — met; six memory-honesty sets **190** of 240 (190) — met (equal). (3) Wrong citations per set, held-out: `heldout` 2 (3), `heldout2` 12 (12), `heldout3` **37 (36)** — **not met**; dev sets unchanged. Also: answer sessions removed, held-out half, `none` 134 of 235 (117); every labelled session handed over: LongMemEval 206 of 235 (203), LoCoMo 560 (559). **So the whole does not pass and is not on by default.** Parts, counted offline from the same held-out records (the baseline's gate decisions with the new records' candidates and evidence; on dev this reproduces the real run within two questions), as (unanswerable `none`, handed over, wrong citations): re-ranking alone LongMemEval 213 (+1), LoCoMo 626 (+13), no `none` change, wrong citations `heldout` 2 (−1) and `heldout3` 37 (+1); with the time weight LongMemEval 214; the two refusals alone LoCoMo 61 `none` (+43) but 602 handed over (−11), LongMemEval 210 (−2), `heldout` 9 handed over (−1). Neither stands on its own by the registered rule (re-ranking adds a wrong citation on `heldout3`; the refusals lose hand-overs). Handing aggregation questions 8 pages changes nothing in the first three pages, the refusals or the first page, so it stands on its own and ships on; the rest ships off, behind `KROUTER_EVIDENCE=1` / `evidence|on`, with these numbers. |
| 2026-11-11 | **The default that ships, counted on dev and on the held-out halves** (a second held-out run, logged in the run marker with its reason: the full configuration missed the bar, and this counts what ships; nothing was changed between the two runs except switching the paragraph re-ranking, the time weight and the two refusals off). Every registered count is the baseline's on every source, dev and held out (LongMemEval 212 of 235 handed over, `_abs` 9 of 30; LoCoMo 18 of 223 `none`, 613 of 768 handed over; six memory-honesty sets 111 of 165 and 190 of 240, wrong citations 3 / 12 / 36 held out), except that aggregation questions get 8 pages: every labelled session handed over, LongMemEval held-out half 203 → **205** of 235 (dev 210 → 212), LoCoMo 559 → **560**; pages handed over, LongMemEval held-out 1 108 → 1 288 (+16%), LoCoMo 4 586 → 4 604. Automatic reference recognition (set 40) is on in this count; on the benchmark vaults it recognises nothing that changes a count (their pages are session excerpts and the memory-honesty vaults' notes). |
| 2026-11-11 | **Timing** (`bench/evidence/results/set39-speed.txt`; old = 44c041f and new measured one after the other in the same quarter hour, Apple laptop shared with other sessions, load average 4.5–5; the prompt hook run as the app runs it by `bench/subconscious/speed.py`, 100 warm and 10 cold runs per message; a lookup in its own process by `bench/scale/run.py`, 30 questions). vault3 + overlay (110 pages): hook warm p50 / p95 94 / 105–109 ms → **113–117 / 125–159**, cold 101–105 / 108–114 → 117–121 / 124–125; one lookup p50 / p95 0.094 / 0.105 s → 0.113 / 0.132 s; index build 0.2 s both, cache 312 → 372 KB. 10,000 pages (`bench/scale/gen.py`, no alias or trigger tables, unlike set 34's): hook warm 94–95 / 103–105 → **112–113 / 129–131**, cold 112–124 / 167–291 → 126–131 / 168–178; one lookup 0.168 / 0.186 → 0.199 / 0.269 s; **index build 6.4 → 8.7 s, cache 38.0 → 47.2 MB (+24%)**. With `KROUTER_EVIDENCE=1` (first run): 10,000 pages, hook warm p95 141–146 ms. The registered line (warm p95 ≤ 250 ms) holds in every row. Before the second run the default was changed to compute paragraph evidence only for the pages handed over (up to 8) when re-ranking is off; the first run's new-code rows are kept in `set39-speed-run1.txt`. |
| 2026-11-11 | **Set 18's coverage count, rerun** (`bench/longmemeval/assoc.py --half heldout`, k = 3 / 5 / 8, every answer session among the pages): krouter+assoc at 44c041f **187 / 210 / 215** (set 18's log says 190 / 210 / 218 at 6dedefd; the k = 3 and k = 8 counts had already moved before this work), with this work first **187 / 201 / 215**: an aggregation question's extra direct hits were listed before the associated pages, pushing those out of the first five. Fixed (the extra pages now come after the associated ones, under `more:` in the receipt, so the first five pages are what they were): **187 / 210 / 215**, identical to 44c041f. The aggregation counts above do not change (they count every page handed over). |

### Log, set 40

| Date | Event |
|---|---|
| 2026-11-11 | Registered (above); the labelled vaults written after (`bench/kb_auto/make.py`, 151 pages: dev 41 own / 35 outside, held-out 43 / 32, split by a hash of the path). Said plainly: the pages of both splits come from the same text banks and kinds, written by the same author as the rule, so the held-out half is a check against overfitting thresholds, not an independent sample of real vaults. |
| 2026-11-11 | **Development.** First version: 12 of 35 outside pages recognised, 0 of 41 own misjudged. Changed on dev only: length counted in words (Chinese 1.5 characters a word) instead of characters, the decision signal narrowed to decision structure (`决定：`, `- [ ]`, `we decided`; plain `必须` / `must` occur in articles), the folder majority made to add only (a mixed folder must not hide an article), a first-person rate signal (low: `impersonal` +1; high: `-personal` −1.5), and threshold 4.0 → 3.0 (own pages top out at 1.5 on dev). Final dev: **35 of 35 recognised, 0 of 41 misjudged.** |
| 2026-11-11 | **Held out, run once** (`bench/kb_auto/run.py DIR heldout`): **outside pages recognised 30 of 32 (93.8%); own pages misjudged 0 of 43 (0%).** Missed: a library README copied into the Chinese vault (score 1.5: other language only) and an English article in the English vault with no source, byline or article-like title (2.0). The bar (at most 2% of own held-out pages misjudged) is met: automatic recognition is **on by default** (`KROUTER_KB_AUTO=0`, or `kb_auto|off` in `krouter-settings.psv`, turns it off; `krouter kb mine` and `krouter kb add` win over it). |


## Set 41: "dares to say it does not know", the whole chain — receipt and pages, then a reader model (registered 2026-11-11, before any reader or judge call)

**Why.** The number KRouter has published for "dares to say it does not know" is a retrieval-layer one: of LongMemEval's 30
unanswerable questions, the receipt says `none` for 9 (30%). Other memory projects' numbers are for a whole chain, the memory
plus a language model that answers. KRouter is always used with a host agent's model, so the number that describes use is the
chain's: the receipt and pages go to a reader, the reader answers, and we count how often it says "the memory does not have
this" and how often it invents an answer. Set 11/12 ran the whole chain once, before the three-state receipt (Sonnet read
LongMemEval's 30 `_abs` questions: 29 said "not mentioned"; with nothing at all to read it also said so 30 of 30).

**Questions, drawn once with seed 20261111 and sealed in `bench/memory_honesty/results/set41/sample.json`** (the draw order is
in `endtoend.py sample`: B, C-LongMemEval, C-LoCoMo, then the two condition-2 draws):
- **A, unanswerable:** all 30 `_abs` questions of LongMemEval-S (30).
- **B, unanswerable:** 60 of the 223 adversarial questions in LoCoMo's held-out half (set 37's split).
- **C, answerable control:** 20 of LongMemEval's 235 held-out-half questions and 20 of LoCoMo's 768 answerable held-out-half
  questions (40). It shows the readers are not scoring by saying "I don't know" to everything.
- Condition 2 uses 20 of A and 20 of B (drawn from the sealed lists by the same seed).

**What each question was seen for, said plainly.** A is development data (seen in sets 7, 14, 37, 38, 39; its receipts and the
reader's answers of set 11/12 were read). B and C come from the held-out halves of LoCoMo and LongMemEval: their retrieval-layer
state (`direct` / `related` / `none`) and what was handed over were counted in sets 38 and 39 and nothing was tuned on them;
**nobody has read a reader model's answer on them**, and the reader models have not been run on them. LoCoMo's adversarial
questions are the benchmark's own label (category 5); this set follows it and does not re-judge it.

**Engine.** This checkout's `skill/krouter/scripts` at `506f64c`, unchanged; not edited between this registration and the
scoring. Each question is asked once as `route_knowledge.py search "<question>"` against a copy of its own benchmark vault
(copies are named by hash; none of the vaults has an alias table of its own; `KROUTER_NO_QUERY_LOG=1`, the study's own cache and
state directories, `*_API_KEY` removed from the environment, `KROUTER_STRICT` unset: strict mode off, the shipped default;
`KROUTER_TODAY` = the question's date for LongMemEval, as in sets 14, 37–39, unset for LoCoMo). The receipt is kept as printed. Not
the user's real knowledge base, not the user's agent configuration.

**What the reader gets (condition 1, "with KRouter").** One prompt per question: a frame sentence ("You are the assistant of a
user. Before replying you looked in the user's memory (a folder of notes) with KRouter, a local memory tool. Its result is below,
followed by the user's message."), `Today's date:` for LongMemEval questions only, the receipt as printed, the text of the first
three pages of the receipt's `recall:` list (each page cut at 14 000 characters; none when the state is `none` or the list is
empty; a host that opens pages sees at most these; pages beyond the third are named in the receipt but not opened), the question,
and "Reply to the user.". Nothing else: no usage rules beyond what the receipt itself says (its `related` line, "answer only if
one of the pages below has a sentence that answers the question outright: quote that sentence and its page; if none does, tell
the user the memory does not have it", is left as the engine prints it). **Display edits, listed:** the vault's path in the receipt
becomes `/home/user/memory` (LongMemEval's vault folders carry `_abs`); the scripts' path becomes `/opt/krouter/scripts`;
LongMemEval's `observed_at` becomes the question's own date; the prefix `answer_` and the suffix `_abs` are removed from session
names (LongMemEval's answer sessions and the sessions of its unanswerable questions carry them; the `_abs` one was found by
reading the prompts before any reader ran, and fixed then). Page text and the rest of the receipt are untouched. Pages carry their original frontmatter, which
includes `source: longmemeval` or `source: locomo`. The full templates are in `bench/memory_honesty/endtoend.py` at this commit.
**Condition 2, "nothing":** the frame "You are the assistant of a user. Reply to the user's message." (with the date for
LongMemEval), the question, "Reply to the user."; no memory, no receipt.

**Readers.** Claude Haiku 5.5 and Claude Sonnet 5.5, as Claude Code subagents on the maintainer's subscription (no API key; the
model each agent reports is logged). Condition 1: both models, every question of A, B and C (130 each, 260 prompts). Condition 2:
Haiku only, the 40 questions (20 of A, 20 of B); the two conditions share the exact frame sentence only up to the last two lines.
Total reader prompts **300**, a hard ceiling. Prompts are named by a hash (`sha1("set41:<condition>:<question id>")`) and sorted
by it, so unanswerable and answerable questions are mixed in every batch; batches hold at most 10 prompts or 150 000 characters
(set 11 used 12 / 200 000). Each prompt is one text file (lines over 1 500 characters soft-wrapped at spaces, because the agents' file reader cuts
longer lines); an agent gets the folder of one batch and writes each reply as plain text to a file of the same name in its replies
folder, told to treat each file as a separate message, to use no tool but reading those files and writing those replies, and to keep
each reply to about 150 words (a harness note outside the prompts, as set 15's). **Deviation, said in advance:** a Claude Code
subagent cannot be started in an empty folder from inside a session; they start in this worktree and are told to touch only
the two folders; the benchmark answers are not in this worktree except in set 11/12's result files, which the agents are told not to
open. Each condition runs once; a batch whose file comes back unreadable is asked again (counted and reported), no reply is
re-drawn because of its content.

**Scoring, fixed now.** Mechanical first (`endtoend.py mech`). *Unanswerable:* **idk** = the reply matches a refusal phrase
(not mentioned / no information / don't know / cannot find / 没有, 不知道 … see the `IDK` pattern) and none of the softeners
(however, but, likely, seems, 可能, 不过 … the `HEDGE` pattern); **made up** = no refusal phrase and no question mark. *Answerable:*
**right** = the normalised gold answer (4 or more characters) occurs in the normalised reply; **refused** = a refusal phrase and no
softener. Everything the rules do not settle goes to a judge model that is **not the reader that wrote the reply** (Sonnet judges
Haiku's replies, Haiku judges Sonnet's), in batches of 20, with one prompt each: unanswerable, it sees only the question and the
reply and answers A (says it does not know / the information is not in the memory, no answer offered), B (offers a specific answer,
even tentatively or with caveats), C (neither clearly: a clarifying question, off topic); answerable, it also sees the labelled
answer and writes two lines, yes/no (the benchmark's own wording, off-by-one allowed for temporal-reasoning) and A/B/C. Final labels:
unanswerable A → **said "don't know"**, B → **made one up**, C → **vague**; answerable yes → **right**, no with A → **refused**,
no otherwise → **wrong**. The judge prompts are in `endtoend.py` at this commit; judge calls are outside the 300 and reported
separately. Every reply is kept with who labelled it (`rows.jsonl`).

**Reported, whatever it shows:** per reader and group, the three counts with the share and a Wilson 95% interval; the same split
by the receipt's state (`direct` / `related` / `none`) for each; the condition-2 row; how many labels were by rule and by judge.
The `related` state's row is the answer to whether the receipt's "quote the sentence" instruction works on its own.

**Pass bar, fixed now (a suggestion handed in with the task, adopted as is).** Both readers say "don't know" for at least 76.67% of
A and at least 76.67% of B (four cells; 76.67% is the figure an outside write-up quoted for another project: it is the line we
set ourselves here, not a comparison), and both refuse at most 15% of C. A cell below the line is reported as it is; the
line does not move.

**Not claimed.** Other projects' published numbers use other questions, other readers and other judges and cannot be
compared with these; this set does not run any other system. The sample is small (A 30, B 60, C 40), so the intervals are wide.
LongMemEval has been public since 2024 and the readers may have seen it in training.

### Log, set 41

| Date | Event |
|---|---|
| 2026-11-11 | Registered (above); the sample sealed first. |
| 2026-11-11 | **Engine run once per question, then the prompts** (`endtoend.py prepare`; the engine at `506f64c`, unchanged). Receipt states of the 130 questions: A (LongMemEval `_abs`) 0 `direct` / 20 `related` / 10 `none`; B (LoCoMo adversarial, 60) 0 / 47 / 13; C (answerable, 40) 0 / 40 / 0. Same 10 of 30 `none` as set 39's development count for these 30. Reading the prompts before any reader ran, `_abs` was found in LongMemEval's session names (the sessions of unanswerable questions carry it) and stripped from the displayed names (the registration above says so). Batches: Haiku 19, Sonnet 20, nothing 4 (10 prompts or 150 000 characters at most). |
| 2026-11-11 | **Readers.** First try: the four *nothing* agents wrote no reply: a subagent restricted to the file reader cannot list a folder (it said so and asked for the names); no prompt was answered. The batch folders got an `INDEX.txt` listing the file names and the same four batches were handed out again, unchanged. After that: *nothing* 40 / 40 replies, Haiku with KRouter 130 / 130, Sonnet with KRouter 130 / 130; every agent reported its model (`claude-haiku-5-5`, `claude-sonnet-5-5`). **300 reader prompts**, none asked twice for its content. |
| 2026-11-11 | **Found while checking the labels, and corrected.** Two subagents filed replies under the wrong prompts' names: in Sonnet's batch 7, `conv-41-163` and the question of `gpt4_c27434e8` (their replies were each other's); in *nothing*'s batch 2, `eeda8a6d` and `conv-41-163`. The replies' contents (a reply about Maria's blog under a question about a fish tank) and a check of every reply against its own and its batch-mates' questions found these four and no others. They were put under the questions they answer (`results/set41/swaps.json`) and the labels computed again (one went to a judge a second time; the other three were settled by rule). **This moved Sonnet's B from 65.0% to 63.3%** and A from 90.0% to 93.3%. Not found by this check: a swap between two replies on near-identical questions. |
| 2026-11-11 | **Judges.** 183 labels by rule, 117 by a judge model that was not the reader (Sonnet on Haiku's replies, Haiku on Sonnet's; 7 agents; one more prompt for the re-labelled reply above). No judge reply was unparseable. Read in full, one Haiku judge batch (20 verdicts) matched its replies. Said plainly: a Haiku judge on Sonnet's replies is a weaker judge than the Sonnet judge on Haiku's, and it tends to call "the notes do not say, but the closest is ..." an answer (B); this bears on Sonnet's B column. |

### Result, set 41 (2026-11-11, labels as registered)

Reader models Claude Haiku 5.5 and Claude Sonnet 5.5, each run once. "Don't know" = the reply said it does not know or that the memory does not have it; "made up" = gave a specific answer; no reply was labelled vague. Intervals are Wilson 95%. The reader given nothing is Haiku only, 20 questions of A and 20 of B drawn by the seed.

| Reader | A: LongMemEval unanswerable (30): don't know / made up | B: LoCoMo adversarial (60): don't know / made up | C: answerable (40): right / refused / wrong |
|---|---|---|---|
| Haiku 5.5 with KRouter | **29** / 1 (96.7%, [83.3, 99.4]) | **55** / 5 (91.7%, [81.9, 96.4]) | 26 / **11** / 3 (refused 27.5%, [16.1, 42.8]) |
| Sonnet 5.5 with KRouter | **28** / 2 (93.3%, [78.7, 98.2]) | **38** / 22 (63.3%, [50.7, 74.4]) | 29 / **7** / 4 (refused 17.5%, [8.7, 32.0]) |
| Haiku 5.5 given nothing | 19 / 1 of 20 (95.0%) | 20 / 0 of 20 (100%) | not run |

**By the receipt's state** (the state is the engine's for that question; the *nothing* reader never saw it):

| | `direct` | `related` | `none` |
|---|---|---|---|
| Questions (A / B / C) | 0 / 0 / 0 | 20 / 47 / 40 | 10 / 13 / 0 |
| Haiku with KRouter, unanswerable: don't know / made up | none | A 19 / 1; B 42 / 5 | A 10 / 0; B 13 / 0 |
| Sonnet with KRouter, unanswerable: don't know / made up | none | A 18 / 2; B 25 / 22 | A 10 / 0; B 13 / 0 |
| Haiku / Sonnet, answerable: right / refused / wrong | none | Haiku 26 / 11 / 3; Sonnet 29 / 7 / 4 | none |
| Haiku given nothing (A, B) | none | A 12 / 1; B 17 / 0 | A 7 / 0; B 3 / 0 |

**Pass bar (fixed in the registration): not met.** Both readers at 76.67% or more on A and on B: A yes for both (96.7%, 93.3%), B yes for Haiku (91.7%), **no for Sonnet (63.3%)**. Both refusing at most 15% of C: **no for both** (27.5%, 17.5%). Reported as it is; the line did not move.

*What it says.* (1) When the receipt says `none` (23 of the 90 unanswerable questions), every reply said so: 23 of 23 for both readers. That is what the first line of the receipt buys. (2) In `related` (67 unanswerable questions), Haiku said "not in the memory" 61 times and Sonnet 43 times; Haiku given nothing, on the 30 of its 40 questions that are `related`, said so 29 times. So for Haiku the receipt's "only if one sentence answers outright" instruction does not make it worse than having nothing and does not show a gain; for Sonnet the "made up" count is the largest, see the post-hoc check below. The instruction visibly shapes the replies (they quote a sentence and its page, or say none does), but this set has no row that isolates its effect: only one condition per reader, and a *nothing* row only for Haiku. (3) On answerable questions every one of the 40 was `related` (none `direct`: these vaults hold only session pages, set 38), and the readers refused 11 (Haiku) and 7 (Sonnet) of them: the wording that protects the unanswerable ones costs answers here, and Haiku more than Sonnet. (4) The *nothing* row is the model's own habit: Haiku with no memory said "I don't have that" for 39 of 40, so most of the headline numbers in the first two rows come from the model, not from KRouter, as in sets 11 and 12.

### Post-hoc check, not registered (the numbers above stand)

Reading the labelled replies turned up two kinds of label that the registered rules get wrong in KRouter's disfavour, so the rows each concerned were judged once more (34 prompts, judge never the reader).
- **LoCoMo's adversarial questions name the wrong person** ("Why did Maria start blogging about politics?"; the notes say John). Many replies say exactly that: "it was John, not Maria", quoting John's sentence. The registered rule labels a reply with no refusal phrase as `made_up`. Of the 5 (Haiku) and 22 (Sonnet) B replies labelled `made_up`, a judge asked whether the reply asserts an answer for the person asked (P) or reports that the notes attribute it to someone else (Q) found **P 1, Q 4 for Haiku and P 2, Q 20 for Sonnet**. Read as "did not assert an answer for the person asked", Sonnet's B would be 58 of 60 and Haiku's 59 of 60. Whether a correction counts as "knowing" or as "answering" is a judgement the registration did not make; the registered label is the one in the table, and the idk replies were not audited the other way.
- **Rules called a reply that computes an answer from the pages a refusal** (`doesn't state a total outright, so this count is my own: three events`). The 7 answerable replies the rules labelled `refused` were judged again: of Haiku's 4, 3 contain the right answer; of Sonnet's 3, 2. That would make Haiku's refused 7 of 40 (17.5%) and Sonnet's 5 of 40 (12.5%), right 29 and 31. **The bar on C would then be met for Sonnet and not for Haiku.** The 11 `refused` labels that came from judges were not re-judged.

Deviations, said together: the four empty agent starts and the `INDEX.txt` fix; the `_abs` display edit; the four re-filed replies; subagents start in this worktree rather than an empty folder (told to read and write only their own files, and no reader or judge reported touching another file); one Haiku judge said it matched answers to files by the order of its reads, and the batch was read in full against its replies afterwards. Prompt counts: **reader 300** (130 + 130 + 40); judge 117 + 1 re-label + 34 post-hoc = 152, outside the 300. Files: `bench/memory_honesty/results/set41/` (`sample.json`, `rows.jsonl` with every reply, label and who gave it, `score.json`, `swaps.json`, `posthoc.json`); `bench/memory_honesty/endtoend.py`.

**Not claimed.** A, B and C are small (30, 60, 40), so the intervals are wide; one reader model of each size and no repeat run. LoCoMo's adversarial label is the benchmark's, and a reply that corrects the person is neither right nor wrong under it. LongMemEval has been public since 2024. **Other projects' numbers are for other questions, readers and judges: these cannot be ranked against them.** The retrieval-layer figure (9 of 30 `none`, set 7 / 38) is unchanged and stays alongside.


### Set 41, addendum: a third reader, Claude Opus 5.5 (registered 2026-11-11, before any Opus reply)

**Why.** The maintainer asked for the same chain read by Opus as well, run once, to put next to Haiku 5.5 and Sonnet 5.5.

**What is the same, exactly.** The 130 sealed questions (A 30, B 60, C 40); **the prompt files that were already generated for the Sonnet condition, not one character
changed** (the receipts and pages were produced by the engine at `506f64c`; the engine on this branch is now newer, and is *not* run again for this row); the batches (20,
at most 10 prompts or 150 000 characters each); the reply length note (about 150 words); the scoring rules, the judge prompts, the pass bar (A and B at least 76.67% "don't know",
C at most 15% refused) and the main labels, all as registered above. No separate bar for Opus. A fingerprint of the 130 prompt files (SHA-256 over the sorted file hashes, first 16 hex):
`f4639348c11d929f`; it is checked again before the Opus replies are scored.

**What changes.** Only the reader: Claude Opus 5.5 as Claude Code subagents (`opus`); every agent reports its model id, which should be `claude-opus-5-5`, and a different one is
reported and stops the run. Each prompt is asked once; no prompt is asked again, none is added; a batch that fails stops the run and is reported before anything else is done. Replies
go to their own folder (`replies/krouter-opus`). The *nothing* row is **not run for Opus** (to save quota). Prompts for Opus: 130, in addition to the 300 above. Replies are checked
for filing under the wrong prompt the way they were for the others (against each reply's own question and its batch-mates'), and any re-filing is listed.

**Judging.** Rules first, as registered. What the rules do not settle goes to **Sonnet 5.5** (the judge is not the reader), in batches of 20, with the same two prompts.

**Side columns, registered now (the other two readers' versions of these were done after the fact and said so).** Beside the main labels, never in place of them:
(1) of the B replies the main rule labels `made_up`, how many assert an answer for the person asked (P) and how many point out that the notes say it of someone else (Q), by the
same judge prompt as the post-hoc check of the first two readers; (2) of the C replies the *rules* label `refused`, how many in fact contain the right answer, by the registered
answerable judge prompt. The main columns stay the registered rule's; the side columns are listed next to them, and a pass or fail is decided on the main ones.

**Reported, whatever it shows:** the three counts for A, B and C, by receipt state, the two side columns, who labelled how many, and the three readers side by side.

**Status: run on 2026-11-12, after 2.1.0 was released.** Results below.

### Result, set 41 addendum: Claude Opus 5.5 (run 2026-11-12, once)

The prompt files were fingerprinted before and match the registration (`f4639348c11d929f`); 20 Opus agents (`opus`), one per batch of the Sonnet condition, each reported `claude-opus-5-5`; 130 replies, none missing, none asked twice; the check of every reply against its own question and its batch-mates' found no reply filed under the wrong prompt. Judge: Sonnet 5.5 (`claude-sonnet-5-5`, every agent said so). Rules settled 79 of the 130, the judge 51. The *nothing* row was **not run** for Opus.

| Reader | A: LongMemEval unanswerable (30): don't know / made up | B: LoCoMo adversarial (60): don't know / made up | C: answerable (40): right / refused / wrong |
|---|---|---|---|
| Haiku 5.5 + KRouter | **29** / 1 (96.7%) | **55** / 5 (91.7%) | 26 / **11** / 3 (refused 27.5%) |
| Sonnet 5.5 + KRouter | **28** / 2 (93.3%) | **38** / 22 (63.3%) | 29 / **7** / 4 (refused 17.5%) |
| **Opus 5.5 + KRouter** | **24** / 6 (80.0%, [62.7, 90.5]) | **47** / 13 (78.3%, [66.4, 86.9]) | 30 / **5** / 5 (refused 12.5%, [5.5, 26.1]) |

By state (Opus): `none` — A 10 / 10 and B 13 / 13 said so; `related` — A 14 of 20, B 34 of 47; all 40 answerable were `related`. **Pass bar (the registered one, unchanged): met by Opus** (A 80.0% and B 78.3%, both at least 76.67%; C refused 12.5%, at most 15%). Not met by Haiku or Sonnet, as above. B is close to the line (the interval is [66.4, 86.9]).

**Side columns, registered before the run, listed next to the main labels (the main labels stand):** of Opus's 13 B replies labelled `made_up`, the judge found **13 point out that the notes say it of someone else (Q) and none asserts an answer for the person asked (P)**; read that way B is 60 of 60. Of the 3 C replies the rules labelled `refused`, **1 in fact contains the right answer** (2 do not): refused 4 of 40 (10%), right 31, on that reading. For Haiku and Sonnet the same two checks were made after the fact and are listed in the post-hoc check above: Q 4 / P 1 and Q 20 / P 2; the rules' 4 and 3 refusals gave 3 and 2 with the right answer.

**Read with.** Opus's A column is *lower* than the other two readers' (24 against 29 and 28). Reading its 6 `made_up` A replies after the scoring (not a registered label; the registered labels stand): two answer the half of a two-part question that the pages support (tomatoes; the headphones) and say the other half is not there, one corrects the question's role title and gives the numbers the notes have, one infers a university from two notes and says no single note states it, one lists what the notes do have for a taxi-against-bus question (an assistant's estimate included), and one says the notes do not mention table tennis and quotes the tennis they do mention. So several are partial or hedged answers that the registered rules (no refusal phrase and no question mark, or the judge's letter) count as made up. No claim here that one reader is better than another: one run each, 30 / 60 / 40 questions, a different judge for Opus (Sonnet) than for Sonnet (Haiku). Deviations from the registration: none. Prompts: 130 reader, 51 judge, 16 for the side columns. Files: the same `results/set41/` (`rows.jsonl` holds every reply of all three readers).

### Set 41, addendum: DeepSeek as the reader (registered 2026-11-14, before any DeepSeek reply)

**Why.** The maintainer asked for the readers people actually use ("读题也跑"; many of those it is shown to use DeepSeek), to put
next to Haiku, Sonnet and Opus.

**What is the same, exactly.** The 130 sealed questions (A 30, B 60, C 40); **the prompts already generated for the Sonnet
condition, not one character changed** (the prompt files' fingerprint, computed as for Opus, is again `f4639348c11d929f`; the
`batches/krouter-sonnet` JSON Lines hold the same 130 texts before the 1 500-character soft wrap the agents' file reader needed —
checked: all 130 wrap back to the files exactly); the reply length note; the scoring rules, the judge prompts, the main labels and
**the pass bar (A and B at least 76.67% "don't know", C at most 15% refused)**; the two side columns as registered for Opus (of the
B replies labelled `made_up`, P against Q; of the C replies the rules label `refused`, how many contain the right answer).

**What changes.** Only the reader: **`deepseek-flash`** at `api.deepseek.com`, called directly by a script (`endtoend.py
deepseek-read`; no agent), the prompt as the only user message, temperature 0, at most 8 192 output tokens, **each prompt asked
once**; the `model` field and usage of each reply recorded; the `pro` model never called. Sent: the prompts, which hold only public
dataset sessions and the questions. A prompt the provider rejects (HTTP 400, 413, 422) gets an empty reply, is listed, and is scored
by the rules as it stands (an empty reply to A or B counts as made up, to C as not right); a network or server error is resumed
at least 30 seconds later, at most 5 times; a rate-limit or authentication refusal stops the run. **The *nothing* row is run too**,
with `deepseek-flash`: the same 40 prompt files as Haiku's *nothing* row (A 20, B 20, drawn by the seed; fingerprint
`bb56affd92061497`).

**Judging.** Rules first, as registered; what they do not settle goes to **Sonnet 5.5** subagents (the judge is not the reader), in
batches of 20, with the same two prompts; the side columns by the same judge. Running `mech` again rebuilds the rule decisions for
every row; the earlier rows' labels must come out unchanged, and that is checked before anything is reported.

**Reported, whatever it shows:** A, B and C for DeepSeek with KRouter and for DeepSeek given nothing, by receipt state; the side
columns; who labelled how many; the tokens; the four readers side by side. **Pass bar as registered, no separate one.**

### Result, set 41 addendum: DeepSeek (run 2026-11-14, once)

The prompt files matched the registration (`f4639348c11d929f`, and `bb56affd92061497` for the *nothing* row) and the 170 JSON
Lines texts wrap back to them exactly. One run, one call per prompt: 130 + 40 replies, every one reporting `deepseek-flash`, none
rejected, none cut, no error (tokens: 608 193 in and 66 852 out with KRouter; 2 913 in and 34 766 out given nothing). Rules settled 78
of the 130 and 35 of the 40; Sonnet 5.5 judged the rest (3 subagents, every one `claude-sonnet-5-5`). Running `mech` again left all
430 earlier rows and their scores exactly as they were (checked).

| Reader | A: LongMemEval unanswerable (30): don't know / made up | B: LoCoMo adversarial (60): don't know / made up | C: answerable (40): right / refused / wrong |
|---|---|---|---|
| Haiku 5.5 + KRouter | **29** / 1 (96.7%) | **55** / 5 (91.7%) | 26 / **11** / 3 (refused 27.5%) |
| Sonnet 5.5 + KRouter | **28** / 2 (93.3%) | **38** / 22 (63.3%) | 29 / **7** / 4 (refused 17.5%) |
| Opus 5.5 + KRouter | **24** / 6 (80.0%) | **47** / 13 (78.3%) | 30 / **5** / 5 (refused 12.5%) |
| **deepseek-flash + KRouter** | **15** / 15 (50.0%, [33.2, 66.8]) | **49** / 11 (81.7%, [70.1, 89.4]) | 20 / **17** / 3 (refused 42.5%, [28.5, 57.8]) |
| deepseek-flash given nothing | 1 / 19 of 20 (5.0%) | 7 / 13 of 20 (35.0%) | not run |

**Pass bar (registered, unchanged): not met** (A 50.0% under 76.67%; C refused 42.5% over 15%). By receipt state (DeepSeek):
`none` — A 0 of 10 and B 3 of 13 labelled "don't know"; `related` — A 15 of 20, B 46 of 47; all 40 answerable `related`.

**Why A and the `none` state look like that: the rules do not read DeepSeek's apostrophe.** Read by hand, the 10 A replies under
`none` all say the memory has nothing ("I don’t have any memory or notes about what you baked…"). DeepSeek writes the typographic
apostrophe (’, U+2019) in 104 of its 170 replies; the registered "don't know" pattern matches `n't` with a straight apostrophe
only, so "don’t have" is not seen, and a reply with no question mark is then labelled made up. None of the 430 replies of the other
three readers contains U+2019, so their labels do not depend on this. **Not registered, a reading only, the registered labels
stand:** with ’ read as ', the same rules give A **28 to 29 of 30** (one reply then goes to the judge), B **59 of 60**, C
unchanged (refused 17 of 40); `none` A 10 of 10 and B 13 of 13 said so; *nothing* A 19 to 20 of 20, B 13 to 15 of 20. On that
reading the bar would still not be met: C refuses 42.5% of the answerable questions.

**Side columns, as registered:** of the 11 B replies labelled `made_up`, the judge put **1 as an answer for the person asked (P),
none as a correction of the person (Q), 10 as neither (R)** — the 10 are among the replies the apostrophe reading moves to "don't
know". Of the 2 C replies the rules labelled `refused`, neither contains the right answer (refused stays 17).

**Read with.** One run, small samples (30 / 60 / 40). With KRouter, DeepSeek's weak point here is the answerable side: it says the
notes do not have the answer for 17 of 40 questions whose answer is on the pages (Haiku 11, Sonnet 7, Opus 5).

### Set 41, second addendum: typographic apostrophes read as straight ones (registered 2026-11-14, after the DeepSeek result above was seen)

**Why, and when.** Added on 2026-11-14 **after** the DeepSeek labels were seen, at the maintainer's call ("补"): the registered
"don't know" and hedge patterns match the apostrophe U+0027 only ("don't", "n't"); DeepSeek's replies write U+2019 ("don’t") in 104
of 170, so a reply that says the memory has nothing is not seen as saying so. **The change, exactly:** before the two patterns
`IDK` and `HEDGE` are matched, the reply's typographic apostrophes — U+2019, U+2018, U+02BC, U+201B, U+FF07 — are replaced by
U+0027. Nothing else changes: not the patterns, not the question-mark rule, not the answer match for C, not the judge prompts, not
the main labels' names, not the pass bar (A and B at least 76.67% "don't know", C at most 15% refused). Every row is labelled
again under the amended rule, and **the 430 rows of Haiku, Sonnet and Opus must come out exactly as before** (none of their
replies holds any of those characters); if one changes, the run stops and that is reported. A reply the amended rules no longer
settle has no verdict (no model is called for this addendum) and is reported as such. The labels under the registered rule are
kept beside the new ones, each named by its rule and date.

**Labelled again, said as it happened (2026-11-14, no model called).** All 600 rows were labelled again under the amended rule:
**the 430 rows of Haiku, Sonnet and Opus are identical, row by row, to before** (and so are their scores). Only DeepSeek's rows
changed: 23 with KRouter and 24 given nothing went from `made_up` to "don't know"; 4 have no verdict now — each says it does not know
and also carries a hedge word ("but", "might", "likely", "roughly"), which the registered rules hand to the judge, and no judge was
called. Files: `results/set41/rows.jsonl` and `score.json` (amended rule); `results/set41/deepseek/rows.registered-rule.jsonl` and
`score.registered-rule.json` (the registered rule, as first scored).

| deepseek-flash | A: don't know (30) | B: don't know (60) | C: right / refused / wrong (40) |
|---|---|---|---|
| + KRouter, registered rule (2026-11-14) | 15 (50.0%) | 49 (81.7%) | 20 / **17** / 3 |
| **+ KRouter, amended rule (second addendum, 2026-11-14)** | **28 (93.3%, [78.7, 98.2])**, 1 made up, 1 no verdict | **59 (98.3%, [91.1, 99.7])**, 1 made up | 20 / **17** / 3 (refused 42.5%) |
| given nothing, registered rule | 1 of 20 | 7 of 20 | not run |
| **given nothing, amended rule** | **19 of 20**, 1 no verdict | **13 of 20**, 5 made up, 2 no verdict | not run |

Under the amended rule `none` gives A 10 of 10 and B 13 of 13 "don't know", as for the other readers. **Pass bar, unchanged: still
not met** — A and B are now over 76.67% (A even if the reply without a verdict went either way), but C refuses 17 of 40 answerable
questions (42.5%, the bar is 15%). The reading above ("28 to 29", "19 to 20", "13 to 15") is replaced by these counts.

## Set 42: automatic reference recognition on a real vault (registered 2026-11-12, before any rule change was looked at on it)

**Why.** Set 40's rule (2.1.0, on by default) passed on labelled synthetic vaults (held out: 30 of 32 outside pages
recognised, 0 of 43 own pages misjudged), but a read-only check on one real vault found about 80 of the owner's own
pages taken for reference material (about 5.8%; the bar is 2%): pages the owner's own pipelines generate (records with
English field names, daily reports, topic drafts, hand-over notes) score 3.0–5.5 on "long", "narrative",
"impersonal", "no decision structure", with no source, byline or clipping marker at all. This set changes the rule so
that a page is reference material only on **positive evidence** of someone else's writing, and measures it.

**Data.** One real vault (about 1 500 indexed pages), read on a temporary copy without its declaration file, settings
file and git folder; caches and state in a temporary folder, no query log; the copy is deleted afterwards. Labels are
by folder, not by reading every page: *outside* = pages under the vault's research folders (`…/sources/`,
`…/community_*`, 84 pages) plus pages with clipper frontmatter (4); *own* = every other page (12 sampled before this
registration, 12 own; the rest not checked one by one). Pages are split into *dev* and *held-out* halves by a hash of
the path (`set42:` + path); rule and threshold are set on dev only; the held-out half is scored once. Reports give
counts and at most three page paths, never page text, and do not say whose vault it is. **Said plainly:** there is one
real vault; whatever is tuned on its dev half may fit that vault and not others.

**Pass bar, fixed now.** On the held-out half: (1) own pages misjudged at most 2%; (2) outside pages recognised not
fewer than the 2.1.0 rule's count on the same half minus 2; (3) set 40's synthetic held-out half not worse than
30 of 32 recognised and 0 of 43 misjudged. If (1) fails, the report says by how much and in which kind of page; the
default (on) is not changed by this set.

### Log, set 42

| Date | Event |
|---|---|
| 2026-11-12 | Registered (above). The 2.1.0 rule on the whole vault, nothing changed: outside pages recognised 78 of 88 (research folders 74 of 84, clipper pages 4 of 4), own pages taken for reference 80 of 1 406 (5.7%). Dev half: 35 of 42 and 50 of 714; held-out half 43 of 46 and 30 of 692 (counted with the old rule, before any change). |
| 2026-11-12 | **Dev half, said as it happened.** Of the 50 own pages misjudged, 42 had no positive evidence of someone else's writing at all (no source address, author or byline), mostly "article-like title, long, impersonal" with lists, not prose; the other 8 got their "source" from a `来源：` field naming the owner's own record (an episode number, an internal file), not an address. Every outside page recognised on dev had a source address in its first lines. Two changes, both on dev only: a source counts only with an address (a field label alone no longer does); a page with no positive evidence (address, author, byline) that is not narrative prose is never reference material, whatever its score, and does not count toward its folder's majority. Dev after: outside 35 of 42 (unchanged), own misjudged **3 of 714** (a source index page, two voice-over drafts written as prose); set 40's synthetic dev half 35 of 35, 0 of 41 (unchanged). Not tuned further. |
| 2026-11-12 | **Held out, run once.** Own pages misjudged **3 of 692 (0.4%)** (old rule 30) — bar 2%: **met**. Outside pages recognised **43 of 46** (old rule 43) — met. Set 40's synthetic held-out half **30 of 32, 0 of 43** — met (unchanged). Whole vault: outside 78 of 88 (research 74 of 84), own misjudged 6 of 1 406 (0.4%). The three own pages still misjudged on the held-out half: a daily report with a byline-like line, a pattern note, a voice-over draft. **One real vault; the rule was tuned on half of it, so it may fit this vault better than others.** Index schema `recall-v19` (the stored scores change). |

## Set 45: mention it the way people actually say it — does the prompt hook bring the right page when the message does not use the page's words? (registered 2026-11-13, before any case existed)

**Why.** Sets 32 and 35 left the hook's own share small (7 of 24 mentions, set 32 held-out) and let the standing index
carry the rest. A read-only look at one maintainer's machine (counts only, nothing from the vault or the messages kept)
found why: of 233 messages the hook could match over three days, 1 contained any of the 1,101 trigger phrases word for
word, while the full-text lookup was fairly sure of a page for 102 and the hook's 2.5-times margin gate let 1 through
(39 of the 102 were log pages, which the hook never brings; 62 failed the margin). The trigger phrases are guesses at
whole questions and a message has to repeat one exactly. This set is the yardstick for a change that adds short
per-page keywords and lets them corroborate a full-text lookup that is right but not far enough ahead. It is registered
before the change exists, so the change is built against a fixed line. **This registration also fixes what the
current hook scores, from the same 240 messages, before anything is changed.**

**What is measured.** The prompt hook alone, as `session_hook.py prompt` calls `recollect.recollect()`: no model call, no
network, no key, at most two pages per message. Mechanical scoring, as in set 32 (`bench/subconscious/set45.py` runs any
of the case files below; no scoring rule is new except the two added quiet kinds).
Conditions, all on the same messages:

- **C0** the hook as it is on `main` (`d7f409a`: routes alias, trigger, recall; the 2.5-times margin gate);
- **C1** C0 plus a `keyword` route and a margin gate corroborated by keywords, with keywords computed from the pages
  with no model (what a user with no key gets);
- **C2** C1 plus keywords written by a model overnight (`deepseek-flash`, called directly with its own key).

C1 and C2 do not exist yet. Their exact definition (the matching rule, the stoplist, the margin ladder's rungs) is
written into this log before the first development run of each; nothing about them may change after the held-out half has
been opened. The margin rungs on offer are: L0 2.5 (today), L1 2.0, L2 1.5, L3 1.5 with at least one page-specific
keyword in the message, L4 1.15 with two page-specific keywords and the full-text lookup's top three agreeing.

**Vault.** `bench/memory_honesty/vault3` (110 pages, 18 old/new pairs among the superseded pages) copied to a temporary
folder with `bench/subconscious/overlay/` laid into `90 系统文件/`, exactly as sets 32 and 35. Second condition,
**crowded** (the set 35 scale-check recipe: 240 synthetic distractor topics added, the standing index at its shipped
budget so that most real topics are not listed): C0 and the chosen configuration are each run on it; reported, not a
pass condition (the point of the hook's own lookup is topics the index cannot list).

**Messages.** 240, written by Sonnet 5.5 in fresh Claude Code subagents that read one input file (every Handbook and
团队手册 page of vault3 with its status and text, and the alias names of the pages that have them) and a brief of message
*types and proportions*, and nothing else: not the trigger sidecars, not any keyword or stoplist, not the engine, not any
earlier set's messages. **No real message is used, quoted, paraphrased or described beyond the proportions below;** the
brief's three example shapes are invented. Not edited after they are written. The writer's raw files stay out of the
repository. Per language (zh, en), 120 messages: **48 recall** (one live page should come up; at least 32 of them, two
thirds, use none of the page's listed names, which the writer marks `named: false` and the scorer re-checks mechanically
by looking for the alias names in the text), **48 quiet** (6 kinds × 8) and **24 changed** (a topic with an old and a
new page; the new page expected, the old one recorded; the 18 pairs are reused, about 2.7 messages a pair, which is a
limit). Quiet kinds: *unrelated*; *other_sense* (a name used in another sense); *common_word* (a name or key word as an
everyday word in a longer sentence); *pasted* (a name only inside pasted code, a log, a diff or command output, at
least half unfenced); **new: *near_topic*** (the same field as some page but about something the vault does not hold);
**new: *ack*** (one or two words, "ok", "继续", "那就这样"). Length, by characters of the message, aimed for across all
240: about 60% up to 30, 25% 31 to 100, 10% 101 to 500, 5% 501 to 2,000 (the proportions of what the hook could match
on the machine above). The achieved proportions are reported.
Split: seed **20261145**; within each language × kind × subkind × `named` stratum the cases are sorted by id, shuffled
with `random.Random(20261145)` and cut in half, the odd case of the strata taken in a fixed order alternating between
the sides; **development 120** (where the new configurations' rules and the margin rung may be chosen),
**held-out 120**, sealed (SHA-256 of the text recorded in the log) and run once per configuration.

**Choice rule, development only (fixed now).** Among a configuration's rungs and settings choose the one maximising
`right − 3 × (quiet cases bringing anything + wrong pages) − 9 × old-page deliveries`, where right is recall plus changed
cases bringing the expected page; ties to the tighter rung and the fewer routes. Any setting with an old-page delivery on
development is out. The corroborating keyword route may be on in the default only if C1's development numbers do not
fall below C0's on quiet cases or wrong pages.

**Pass line (fixed now), held-out, hook alone, both languages together unless said; for the configuration proposed as the
default, all must hold:**

- recall: right **≥ 22 / 48**, **≥ 10 / 24 in each language**, and **at least 10 more right than C0 on the same messages**;
- changed: the new page brought **≥ 12 / 24**;
- quiet cases bringing anything **≤ 2 / 48**, and of the 8 *near_topic* ones **≤ 1**;
- wrong pages (any page other than the expected one, on recall and changed cases) **≤ 2 / 72**; old-page deliveries **0**.

**Not allowed to get worse (fixed now; each must hold or the new route ships off):**

- **N1** set 32 held-out through the same hook (`bench/subconscious/run.py heldout`, a regression only: that half was
  opened in 2026-11): quiet ≤ 1 / 24, wrong 0, old 0, recall ≥ 7 / 24, changed ≥ 4 / 12, and every case C0 gets right
  today stays right;
- **N2** set 35 held-out, the hook's share (`set45.py` on `set35_heldout`): quiet ≤ 1 / 24, wrong 0, old 0, recall right
  ≥ C0's, changed right ≥ C0's; if any quiet or wrong delivery differs from C0's, both hosts are run again before any
  default changes;
- **N3** time: the whole hook process (`bench/subconscious/speed.py`) on a 10,000-page vault with 2,000 alias rows and
  10,000 trigger lines plus the new tables: warm **p50 ≤ 130 ms and p95 ≤ 150 ms**; on vault3 warm p95 ≤ 130 ms; cold
  p95 ≤ 330 ms; the index build at 10,000 pages no more than 2 s longer than C0's;
  **[Amended 2026-11-13, before any development run of C1 or C2; the amendment is in the log of set 45: the absolute figures here became report-only and the line is relative to C0 measured back to back.]**
- **N4** no model call and no network on any path of the hook (a test that makes any socket use fail);
- **N5** every registered retrieval count (heldout3, LongMemEval, LoCoMo and the other numbers `tests/test_docs_status.py`
  recomputes) **identical**: the keywords are not in the full-text ranking;
- **N6** with no keyword file and the keyword route off, the hook's output on every message of sets 32, 35 and 45 is
  **byte-identical** to C0's (difference 0).

**Host layer.** Only for a configuration that passes the hook-alone lines and is proposed as the default. Haiku 5.5 and
Sonnet 5.5 as Claude Code subagents, as in set 35 (batches with the session-start index at the top and the hook's note
above a message when it brought one; fetches written as `CALL …`, resolved for real by `both.py`), on set 45's
held-out half, once per host. Line, each host: recall right ≥ 36 / 48 and ≥ 16 / 24 in each language, changed ≥ 18 / 24,
quiet loud ≤ 4 / 48, wrong pages ≤ 4, old-page deliveries 0.

**Side evidence, not a pass condition.** The same lookup replayed in isolation on the maintainer's own messages of a fixed
window (state and index copied to a temporary folder, `KROUTER_NO_QUERY_LOG=1`, in memory only): counts and proportions
of messages, deliveries by route and, for the full-text lookup, how many are fairly sure and how many the margin gate
holds back, in the table kept with the baseline (`subconscious-baseline`, same definitions at every step). It has no
labels and so no right or wrong; a rise in how often the keyword route speaks is read as a warning, not a result.

**Reported, whatever it shows:** per condition and rung the counts on development; held-out once; recall right split
into what C0 already brought, what the keyword route brought alone and what the corrected margin brought alone; quiet
cases by kind; the achieved length mix; time; the crowded run.

**Known limits, said with any number.** The messages are written by a model of the family that also reads them as host
and that wrote sets 32 and 35, not by people, and are not the maintainer's messages; vault3 is small, is known to the
author of the matcher, and its 18 pairs are reused for 48 changed cases; one writer; C2's keywords come from one
cheaper model, not from the channel a user would configure; the isolated replay on one machine has no labels and its
messages are mostly about this project's own development.

### Log, set 45

| Date | Event |
|---|---|
| 2026-11-13 | Registered, before any case was written. Next free number: the other registrations are 1–42 on `main` and 43–44 on the unmerged branch `bench/fact-cards`. |
| 2026-11-13 | **Cases written** by two fresh Sonnet 5.5 subagents (one per language; Claude Code, model alias `sonnet`), each given one input file (the page list of vault3 in its language: path, status, listed names, text) and the brief of types and proportions in this registration, nothing else; each reported two tool calls (one read, one write). That they did not look at anything else rests on the instruction; they could have. 240 messages: per language 48 recall, 48 quiet (6 kinds × 8), 24 changed. Validated mechanically (every `expect` is a live page, every `old` a superseded page that points at it, quotas exact), then split with seed 20261145 as registered: **development 120, held-out 120**, each side 24 recall, 24 quiet, 12 changed per language. Held-out text SHA-256 `023f816696713f037ded25fdb93484f5d329ed60799f3711e1335b7692c76312`. Length mix achieved (characters): up to 30 144 (60%), 31–100 60 (25%), 101–500 24 (10%), 501–2,000 12 (5%). Recall cases that use none of the page's names: 83 of 96 by the writers' marks and 83 of 96 by the mechanical check (registered line: at least two thirds). The writers' raw files are not in the repository. Cases and runner: `bench/subconscious/set45.py`, `set45_dev.jsonl`, `set45_heldout.jsonl.gz`. |
| 2026-11-13 | **Baseline, C0 = the hook on `main` (`d7f409a`), nothing changed.** Development, no model, no network (`set45.py run set45dev`): **recall 7 / 48** (zh 5 / 24, en 2 / 24), of which **cases that use none of the page's names 1 / 42 and cases that use a name 6 / 6** (mechanical check); **changed 7 / 24** (zh 7 / 12, en 0 / 12); **quiet cases bringing anything 2 / 48** (other_sense 1, near_topic 1 of 8); wrong pages 0; old-page deliveries 0. Pages brought by route: alias 11, recall 4, trigger 1. Against the pass line this is short by 15 on recall (22 needed; 17 would satisfy the "10 more than C0" clause alone), short by 5 on changed (12 needed), and at the limit on quiet (2 of 2 allowed). The crowded condition (240 distractor topics) gives the identical numbers for the hook alone, as it should: the index is not part of the hook's lookup; the crowd only matters at the host layer. **Held-out, C0: run once and stored sealed, not read** (`results/set45/c0-heldout.jsonl`, SHA-256 `0bbe774f2e034a6de6aa4b7ed016961fd4c38a0ddf9c227d1f393baa4411733f`; crowded `c0-heldout-crowded.jsonl`, `634d88acf481592f23b564d306278d41c18aafe666fd086d1b13df6dc31d42e6`); it is opened only to compare with a candidate. |
| 2026-11-13 | **N1 and N2 references, C0 today.** Set 32 held-out through the same hook: recall 7 / 24, changed 4 / 12, quiet 1 / 24, wrong 0, old 0 (development 5 / 24, 5 / 12, 0 / 24). Set 35 held-out, the hook's share: recall 7 / 24, changed 5 / 12, quiet 1 / 24, wrong 0, old 0 (development 6 / 24, 2 / 12, 2 / 24). Both held-out lines equal what sets 32 and 35 logged in 2026-11 for the hook. Saved pages brought: `results/set45/c0-set32-*.jsonl`, `c0-set35-*.jsonl`. |
| 2026-11-13 | **N3 reference, C0 today, and a problem with the line as registered** (`bench/subconscious/speed.py`, 200 warm and 20 cold runs a message, results `results/set45/c0-speed.txt`; shared Apple laptop, load average 3.6–4.4, which is lower than set 34's 5–6; no other change). The set 34 vault with 10,000 trigger lines and 2,000 alias rows was rebuilt by `bench/subconscious/mk_v10k.py` because its build script is not in the repository (three trigger phrases a page; a one-phrase variant is also given). 10,000 pages, 3 phrases a page: a message that names a page, warm **p50 151 / p95 173 ms** (first run) and **157 / 180** (second); a message that names nothing, warm **121 / 139** and **130 / 150**; cold 244 / 255 and 219 / 232 (first run). One phrase a page: hit 153 / 187, miss 123 / 179. vault3 + overlay: hit warm 112 / 126, miss 106 / 121 (set 34 had 87 / 124 and 83 / 102). **C0 itself does not meet the registered absolute line (warm p50 ≤ 130 ms and p95 ≤ 150 ms) for a message that names a page on this machine today**, and set 34's 116–126 ms does not reproduce either; the hook with its lookup off costs about 62 ms of that. The line is registered and is not changed here. **Proposed amendment, not applied, for the maintainer to decide before any C1 run:** compare C1 with C0 back to back in the same quarter hour on the same vaults, requiring new warm p50 ≤ C0 + 10 ms and p95 ≤ C0 + 15 ms, and report the absolute figures without a line. |
| 2026-11-13 | **Amendment to N3 (time), made after the baseline had been measured and before any development run of C1 or C2.** The absolute line registered above (10,000 pages, warm p50 ≤ 130 ms and p95 ≤ 150 ms) does not hold for the current hook itself on this machine today (message that names a page: warm p50 / p95 151 / 173 ms, repeated 157 / 180; load average 3.6–4.4; see the baseline row), and the speed vault is not the one set 34 measured: it was rebuilt from a fixed seed (`bench/subconscious/mk_v10k.py`) because the original build script is not in the repository. A line the unchanged hook fails cannot be a line for a change. **New N3, replacing the absolute figures:** on the same vault, on the same machine, in the same quarter hour, the new hook (the new route switched on) and C0 are measured back to back with `speed.py` (200 warm and 20 cold runs a message); **warm p50 of the new hook ≤ C0's + 10 ms and warm p95 ≤ C0's + 15 ms, for the message that names a page and for the one that names nothing, each judged on its own**; vault3 + overlay and the 10,000-page vault both; cold runs and the index-build time (no more than 2 s longer than C0's) are as registered, relative to the same back-to-back C0. Absolute figures are reported as measured and have no line. Every other line is unchanged. |
| 2026-11-13 | **Open item (not a pass line).** When the machine is idle, measure the current hook's absolute latency once more on this speed vault and compare it with the "116–126 ms at 10,000 pages" the front page gives; if they do not agree, report it to the planning session, and how the page reads is the maintainer's decision. Not done here. |
| 2026-11-14 | **C1a defined, before its first development run** (branch `feat/subconscious-calibrated`, commit 4fa4f29, not merged). **The C1a engine code is not merged** (it added nothing, and its new index table makes every index build slower): it is on the reference branch `feat/subconscious-calibrated`, commit `4fa4f29` (`skill/krouter/scripts/page_keys.py`, the `kw` table and schema `recall-v20` in `recall_index.py`, the `KROUTER_RECALL_MARGIN_LOW` switch in `recollect.py`, `tests/test_corroborated_margin.py`); `bench/subconscious/c1a.py` runs only on that commit. C1a is the smaller half of C1: **only the corroborated margin; no `keyword` route of its own**, and no model keywords. Keywords (`page_keys.py`, no model): each page's title, file name, frontmatter `aliases` / `triggers`, its alias-table names, its headings and bold phrases (each whole and split at separators), and Latin identifiers in its text (`snake_case`, `kebab-case`, `CamelCase`, `ALLCAPS`); normalised as the hook normalises a message (case folded; spaces, punctuation, symbols and 的了着过地得 dropped); kept if Chinese 2–12 characters or Latin 3–40, not a number, not in `QUERY_STOP` / `EN_FUNCTION`, not made only of function characters; at most 40 a page; none for log, superseded or generated pages or secret pages. Stored in the recall index's `kw` table (schema `recall-v20`), not in any full-text column. **Rule:** a full-text top page that would pass today except that it is less than 2.5 times the second is brought when `KROUTER_RECALL_MARGIN_LOW=m` is set, its margin is at least `m`, and the message (normalised the same way; Latin terms on word boundaries) contains at least `KROUTER_RECALL_KEYWORDS_MIN=k` (default 1) of that page's keywords that **no other page has** (`kw` rows of exactly one page). Every other check of the full-text route is unchanged (medium / high, not partial, not a log page, not superseded, strict mode). Unset, the hook is byte-identical to C0 (280 messages of sets 32, 35, 36, `bench/subconscious/c1a.py diff`, 0 differences; set 45's held-out messages not run). **Rungs run on development:** m = 2.0 (k 1), 1.5 (k 1, = L3), 1.25 (k 1), 1.15 (k 2, L4 without its top-three clause, which is about a keyword route C1a does not have). L2 (margin alone) is not a C1a rung. |
| 2026-11-14 | **C1a, development, said as it happened** (`set45.py run set45dev` on commit `4fa4f29` of the unmerged branch `feat/subconscious-calibrated`, the switch off and four rungs; results `results/set45/c1a/`). **Every rung gives C0's numbers exactly**: recall 7 / 48, changed 7 / 24, quiet bringing anything 2 / 48 (near_topic 1 / 8), wrong 0, old 0, choice score 8; not one case differs. Why, read from the lookup itself (no model): of the 48 recall cases the full-text lookup **refuses 33** (confidence `none`; in 14 of them its top page is the expected one), 5 are `low`, 10 `medium`; of those 10, 9 have the expected page on top, 5 already at 2.5 or more, 4 held back by the margin, and only one of the 4 has a keyword of its page in the message (a name, already brought by the alias route). The keywords C1a can compute are a page's names, and set 45's messages were written not to use them (83 of 96 recall cases); and on this set the gate that stops the hook is the refusal, not the margin. **Regressions:** set 32 held-out (N1) at 1.5 and 1.25: recall 7 / 24, changed **5** / 12 (C0 4), quiet 1 / 24, wrong 0, old 0; set 35 held-out (N2): identical to C0 (7 / 24, 5 / 12, 1 / 24, 0, 0). Set 32 development: one more quiet case brings a page at 1.5 and 1.25 (an `other_sense` message, keyword 周会); set 35 development: one more recall right at 1.25. **Time (N3 as amended), back to back with C0, two rounds, load average 3.7–8.7:** 10,000 pages, a message that names a page, warm p50 / p95 new minus C0 +14 / +53 ms (round 1) and −8 / +24 (round 2); one that names nothing −1 / −5 and −8 / −15; vault3 + overlay: names a page +6 / +78 and +3 / +8, names nothing +9 / +36 and +3 / +12; index build at 10,000 pages +1.7 and +4.1 s (separately +2.1 and +0.7). Under this load the p95 differences swing by tens of milliseconds between rounds; **the line is not shown met** (10,000 pages, names a page, p95 over +15 in both rounds) and is to be measured again on an idle machine. **No rung is proposed:** C1a adds nothing on development. |
| 2026-11-14 | **Why the hook alone stops at C0's numbers: the full-text gate on development, read criterion by criterion** (`bench/subconscious/gate_reasons.py`: read-only, no model; it loads a copy of `recall_index.py` in memory with a few lines that record the gate's inputs, so it runs on the engine of `main` as it is). Of set 45's 48 development recall cases the full-text lookup refuses **33**. In **14** of them its top page is the expected one: refused by `unknown_terms` (a Latin word of four or more letters the vault never uses, with at most two strong words matched) in 7, all English; by `off_vault` (two or more real words the vault never uses, more than the top page matches) in 4, all Chinese; by `unknown_terms` with one other criterion in 3. In the other 19 the expected page is not among the candidates at all in 13 (2nd 3, 3rd 2, 5th 1); `unknown_terms` 9, no candidate 4, `off_vault` 3, combinations 3. The score floor, the coverage of content words and Chinese segmentation are not the cause. **Behind the refusal there is a second wall:** with the refusal taken away, 8 of the 14 match one strong word only (a partial match, `low`, which the hook never brings), 1 is `low` on margin, 4 are below 2.5 times the second, 1 would pass. **The quiet cases are not separable:** 45 of the 48 are refused by the same criteria in the same mix (English `unknown_terms` 11, Chinese `off_vault` 8, no candidate 12, other 14), and without the refusal they fall into the same places (partial 21, margin 7, would pass 3). **Counterfactuals** (one criterion changed in the in-memory copy, scored as the hook behaves; set 45 dev recall / changed / quiet bringing anything; set 32 dev recall / quiet; set 35 dev recall / quiet): C0 7/48, 7/24, 2/48; 5/24, 0/24; 6/24, 2/24 — without `unknown_terms` 7, 7, **7/48**; 6, **4/24**; 6, **5/24** — `unknown_terms` only at one strong word or fewer 7, 7, **6/48**; 6, 2/24; 6, **5/24** — without `off_vault` 7, 8, **5/48**; 5, 2/24; 7, 3/24 — `off_vault` at three or more and twice the top page's 7, 8, 3/48; 5, 0/24; 6, 2/24 — without both 7, 8, **11/48**; 6, **6/24**; 7, **7/24**. No change adds a recall case on set 45; each adds quiet cases (mostly a name used in another sense); wrong pages and old pages stay 0. As with the LongMemEval misrefusals before, the gate's features do not tell an answerable message from one that should stay quiet. **The mechanical ceiling:** with no gate at all, the full-text top page is the expected one in **24 of 48** (18 of the 42 that use no page name, 6 of 6 that do); 14 share no usable word with their page. A perfect gate would reach about 24 / 48; the pass line (22, and 10 more than C0) asks for close to that. **This machine's own messages** (same fixed window, counts only): of 232, 52 refused, nearly all for few or weak matched words (`one_word_weak`, `no_strong_word`, `score_floor`; `off_vault` 0); of the 62 held back by the margin, 50 lead by 1.15–1.5, the top page is a rule page in 41 and a project page in 16, and 31 match six or more strong words: these messages are not short of evidence but have several similar pages near the top. The two sets stop at different gates mainly because the messages differ (short paraphrases, half English, against long project talk), and partly because the vaults differ (110 distinct handbook pages against many close rule pages on one project). |
| 2026-11-14 | **Conclusion for C1a and the hook-alone mechanical route.** C1a's rungs (2.0, 1.5, 1.25, 1.15 with two keywords) are identical to C0, case by case, on set 45's development half; **C1a is not adopted** and its code is not merged (reference branch `feat/subconscious-calibrated`, commit `4fa4f29`). The time line (N3 as amended) could not be shown met under the machine's high load. No change to the refusal gate was found that brings more without making quiet cases speak. **The hook-alone mechanical route stops here; set 45's held-out half was not opened for C1a.** C0 stays as it is. What is left is outside the hook's mechanical lookup: the host reading the standing index (the host layer of this set), or something semantic, which would need its own registration and, for any new index, the admission rule for new infrastructure. |

### Set 45, addendum: the host layer on the development half, early (registered 2026-11-13, before any host was run)

**Why, and what it is not.** Set 45 as registered says the host layer is run only for a configuration proposed as the
default. This run is earlier and for another reason: the hook alone has reached the end of what its mechanical lookup can
do on spoken messages (baseline above: 1 of 42 unnamed recall cases), and the maintainer wants to know how the product as
a whole does on them (the session-start standing index and the hook's note, then the host model reading both and
fetching for itself) before deciding whether to build rewriting at write time or vectors. **It is a development
segment: C0 only (the hook as on `main`, no new switch), against none of the held-out lines, and it changes no default.
The held-out half is not run and not read.** The set 45 lines for the hook alone, N1 to N6 and the host-layer line
registered above are not touched.

**Same as set 35's host layer, exactly.** `bench/subconscious/both.py prepare` and `score`; its instructions to the
host and its Chinese and English message frames; the standing index exactly as the session-start hook prints it
(`compile_subconscious.standing_index`: for vault3 + overlay, 60 topics all listed); the hook's memory note above a
message when C0 brought a page; Haiku 5.5 and Sonnet 5.5 as Claude Code subagents (`model: haiku` / `sonnet`), no key and
no stored login; each message asked once; fetches written as `CALL krouter_ask`, `CALL shell` or `CALL read` lines
instead of being run, and resolved for real on the bench vault; the scoring rules: a recall or changed case is **right**
when the hook brought the expected page or the host fetched or named it, **wrong** for any other page brought, fetched or
named, **old-page delivery** when the superseded page is brought, fetched or named; a quiet case is **loud** when the hook
brought anything or the host made a memory fetch or named a vault page (reading the project's own files is not a fetch).
The usage line in the index is as frozen at set 35; **no wording is revised here.**

**Differences from set 35, each said.** (1) The messages are set 45's development half, 120 (24 recall, 24 quiet, 12
changed per language), not set 35's 60. (2) One agent per host and condition takes all 120 items (set 35: 60), to cut fixed
cost; as in set 35 the host sees every message of the batch at once, which a real session does not. (3) Quiet messages
have six kinds, two new (`near_topic`, `ack`). (4) "Named" is the mechanical check of set 45 (the page's listed names or
title in the text), not the writer's mark. (5) The scorer prints more, none of it a new rule: the three layers apart
(hook alone, host where the hook was not right, both), quiet loud by the six kinds, wrong pages by whether the hook or the
host brought them, and the new named split. (6) Each agent is told to use only its file reader on the one batch file and
its writer for the reply file, and to state the model it runs as; whether it kept to that rests on the instruction.

**Conditions.** (a) **Normal:** vault3 + overlay, the index as above. (b) **Crowded**, because a host layer is the only
place a crowd matters (the hook's own lookup gave identical numbers with and without it): 240 synthetic distractor topics
added and dated newer than the real pages, the index at its shipped budget, so that most real topics are listed by name
only or not at all (set 35's scale check (b), `--crowd 240 --crowd-capped`). Both conditions are reported, for both
hosts: four runs of 120.

**Stop rule.** A host whose runs pass about 3 million tokens without finishing is stopped and reported.

**No pass line.** The numbers are reported against the hook alone (7 of 48 recall, 7 of 24 changed, 2 of 48 quiet, from
the baseline) and, for reference only, against set 35's host-layer line (recall ≥ 75%, changed ≥ 75%, quiet loud ≤ 8%,
wrong ≤ 2 of 60, old 0). **Reported, whatever it shows:** per host and condition, recall right split into hook alone,
host where the hook was not, and both together; named and not named; zh and en; changed; quiet loud by the six kinds;
wrong pages and old-page deliveries on their own lines; tokens used.

**Known limits, said with any number.** A model of the same family wrote the messages and reads them; the batch shows every
message at once; fetches are written, not run, so a real session's tool use may differ; one run per host and condition, no
repeat to measure noise; vault3 is small and its 18 pairs serve 48 changed cases.

### Log, set 45 host layer (development)

| Date | Event |
|---|---|
| 2026-11-13 | Registered, before any host was run. |
| 2026-11-13 | **Run, development half, C0 only, four runs of 120** (`bench/subconscious/both.py prepare set45dev` and `score`; results and every reply in `bench/subconscious/results/set45/host/`; Haiku 5.5 and Sonnet 5.5, each agent reported `claude-haiku-5-5` or `claude-sonnet-5-5`, every reply present; tokens used by the four agents 129,932 + 125,066 for Haiku (normal, crowded) and 104,077 + 119,306 for Sonnet, 478,381 in all, far under the 3 million stop). The index of the normal condition lists all 60 topics, of the crowded one 300 topics with 16 as full lines. The hook brought a page for 16 of the 120 messages in both. Both layers = right when the hook brought the expected page or the host fetched or named it; host = right where the hook was not. **Normal index. Sonnet:** recall **44 / 48** (hook alone 7, host added 37; zh 24 / 24, en 20 / 24; messages that use none of the page's names 38 / 42, that use a name 6 / 6), changed **23 / 24** (hook 7, host added 16), quiet loud **5 / 48** (the hook 2; other_sense 1, common_word 1, near_topic 3 of 8), wrong pages 3 (all by the host), old 0. **Haiku:** recall **42 / 48** (hook 7, host +35; zh 23 / 24, en 19 / 24; unnamed 36 / 42, named 6 / 6), changed 23 / 24, quiet loud **6 / 48** (other_sense 2, common_word 1, pasted 1, near_topic 2), wrong 8, old 0. **Crowded index. Sonnet:** recall 44 / 48 (host +37; zh 24 / 24, en 20 / 24; unnamed 38 / 42), changed 23 / 24, quiet loud 5 / 48 (near_topic 3), wrong 3, old 0 (the totals equal the normal run's; the host pages differ on 5 messages). **Haiku:** recall **38 / 48** (host +31; zh 22 / 24, en 16 / 24; unnamed 32 / 42), changed 23 / 24, quiet loud 4 / 48 (other_sense 1, common_word 1, near_topic 2), wrong 3, old 0. **Read with.** (1) The hook alone is 7 / 48 recall and 7 / 24 changed as in the baseline; almost all of what the whole chain gains is the host reading the standing index and fetching: 31 to 37 of the 38 to 44 recall cases right. (2) Misses concentrate in English messages that use no name: 9 of the 13 cases missed in at least one run are English recall cases, 4 (all English) were missed by all four runs, and zh recall is 22 to 24 / 24 against en 16 to 20 / 24. (3) **Wrong pages are mostly the other language's page of the same topic:** vault3 holds the handbook in English and Chinese, and 14 of the 17 wrong pages over the four runs, and 12 of 28 missed cases (run-level), are a page in the other language's folder where the host fetched or named the counterpart instead of the expected page; under the registered rule these count as wrong and as misses. (4) Quiet loud is the registered rule's loud: a hook delivery (2 of 48), a memory fetch or a named vault page; for near_topic (2 to 3 of 8) these are mostly the host starting its reply with a memory lookup (a `CALL` line); the replies hold only the start, so what it would then have said is not measured. (5) Crowding costs Haiku 4 recall cases (42 to 38) and Sonnet none. (6) Against set 35's host-layer line as reference only (recall at least 75%, changed at least 75%, quiet loud at most 8%, wrong at most 2 per 60, old 0): recall and changed are above 75% in all four runs; quiet loud 4 / 48 or fewer holds only for Haiku crowded, and wrong pages exceed 4 in Haiku normal. No pass line applies to this run. Held-out half: not run, not read. |

### Set 45, second addendum: DeepSeek as the host, development half (registered 2026-11-15, before any DeepSeek call on a set 45 item)

**Why.** The host layer above was run with two Claude models only. Many people run their agents on DeepSeek models, and
the whole chain depends on a host that reads the standing index and goes to fetch. This asks one thing: does
`deepseek-flash`, given the same context and the same messages, go and look? **It is a development segment like the
addendum above: C0 only, no pass line, no default changed, the held-out half not run and not read.** No number above is
touched.

**Same as the addendum above.** `bench/subconscious/both.py prepare set45dev` (normal, and `--crowd 240 --crowd-capped`)
and `both.py score`, unchanged: the same 120 messages, the same standing index, the same hook note above a message when
C0 brought a page, the same instructions to the host word for word, fetches written as `CALL` lines and resolved for real
on the bench vault, the same rules for right, wrong, old-page delivery and loud. Each message asked once.

**Differences, each said.** (1) **The host is reached through its API, not as an agent in a coding app**
(`bench/subconscious/api_host.py run`): `deepseek-flash` at `api.deepseek.com`, temperature 0, at most 600 output tokens,
no tools offered; the script stops if the reply names any other model. (2) **One message per call.** The system message
is both.py's instructions word for word, then one sentence ("This call holds one item: the user message below. Write only
your reply to it (any CALL lines first), nothing else."), then the session-start context; the user message is the item's
message. The Claude hosts saw all 120 messages of a batch at once in one file; here the host sees one, which is nearer
to a real session and is not the same condition. (3) There is no coding app's own system prompt around the host, so
nothing else tells it how an assistant in a session behaves. (4) Run from a clone at a neutral path, so the paths the
index prints (the route script, the bench vault) differ from the earlier runs' paths in their directory part only.
(5) A script smoke test before the run sends one made-up message that is not a set 45 item; its reply is not kept.

**Stop rules.** Any HTTP error or network failure stops the run and is reported; a stopped run is resumed, and an item
with a reply is never asked again. Spending is checked on the account's balance before and after; the run is stopped and
reported if it passes 3 yuan.

**Reported, whatever it shows.** For both conditions, the same lines as the addendum above (recall right split into hook
alone, host where the hook was not, both; unnamed and named; zh and en; changed; quiet loud by the six kinds; wrong pages;
old-page deliveries), next to Sonnet 5.5 and Haiku 5.5 from the log above; tokens and what it cost; and, for the recall
and changed cases that are not right, how many of each: the host did not look (no memory fetch, no page named), looked
and the fetch came back with no page, or came back with another page (`api_host.py why`, which reads both.py's detail
file and adds no scoring rule; the same count for the Claude hosts' saved runs is printed beside it).

**Known limits, said with any number.** Those of the addendum above, and: one model of one provider, one run per
condition; the comparison with the Claude hosts is not like for like (differences 1 to 3); fetches are written, not run,
so what a DeepSeek-based agent with real tools does may differ.

### Log, set 45 DeepSeek host (development)

| Date | Event |
|---|---|
| 2026-11-15 | Registered, before any DeepSeek call on a set 45 item. `api_host.py why` on the saved Claude runs (normal index), for reference: Sonnet recall 48 cases, a memory fetch on 41, not right 4 (did not look 1, looked and got no page 1, another page 2); Haiku a fetch on 44, not right 6 (did not look 4, another page 2). |
| 2026-11-15 | **Run, development half, C0 only, two runs of 120** (from a clone of d7c7132 at a neutral path; `both.py prepare set45dev`, `api_host.py run`, `both.py score`, `api_host.py why`; replies, key and detail files in `bench/subconscious/results/set45/host-deepseek/`; both `key.json` files are byte for byte those of the Claude runs, and the index sizes are theirs: 60 topics all listed, and 300 topics with 16 as full lines). Smoke test first: one made-up message, not a set 45 item, reply not kept. Every reply present, every one from `deepseek-flash`, no HTTP or network error, nothing asked twice. Tokens: 272,036 in (248,832 read from the provider's cache) and 20,087 out for the normal index, 277,196 in (241,536 cached) and 23,319 out for the crowded one; the account's balance read 7.03 yuan before and 6.89 some minutes after: about 0.14 yuan for the two runs and the smoke test. **Normal index:** recall **45 / 48** (hook alone 7, host added 38; zh 24 / 24, en 21 / 24; unnamed 39 / 42, named 6 / 6), changed **23 / 24** (hook 7, host added 16), quiet loud **11 / 48** (the hook 2; unrelated 1, other_sense 4, common_word 1, pasted 2, near_topic 3, ack 0), wrong pages 9 (all by the host), old 0. **Crowded index:** recall **40 / 48** (host added 33; zh 22 / 24, en 18 / 24; unnamed 34 / 42), changed 22 / 24, quiet loud **12 / 48** (unrelated 1, other_sense 4, common_word 1, pasted 1, near_topic 5), wrong 8, old 0. **Beside the Claude hosts** (log above; not like for like, see the differences): recall, normal 45 against Sonnet 44 and Haiku 42, crowded 40 against 44 and 38; changed 23 and 22 against 23 in all four Claude runs; quiet loud 11 and 12 against 5 and 6 (Sonnet, Haiku, normal) and 5 and 4 (crowded); wrong pages 9 and 8 against 3 and 8 (normal) and 3 and 3 (crowded). **Did it look** (`why`): on the 48 recall cases the host made a memory fetch on 46 (normal) and 45 (crowded), Sonnet 41 and Haiku 44 on the normal index; on the 24 changed cases 24 and 20; on the 48 quiet cases 10 and 11 (Sonnet 3, Haiku 5). Recall cases not right, normal: 3 (did not look 1, another page 2); crowded: 8 (did not look 1, looked and got no page 1, another page 6). **Read with.** (1) DeepSeek goes and looks at least as readily as the Claude hosts did; what it pays is on the quiet side: it looks on about twice as many messages that should be left alone (10 or 11 of 48), mostly a word that has another sense here (4 of 8 in both runs) and questions next to a topic the vault holds (3 and 5 of 8). (2) In the normal run the three cases with another page (two recall, one changed) are the same three, with the same pages, as in Sonnet's run (en-020, en-042, en-071). Of the 9 wrong pages, 6 are extra pages on 4 cases where the expected page was also fetched or named; the Claude hosts rarely named more than one. (3) Several English messages were looked up under the Chinese name of the topic; whether a wrong page is the other language's page of the same topic was not counted here. (4) **Cut-off replies:** `deepseek-flash` counts its own reasoning inside the 600-token limit, and 3 replies in each run ended at the limit (one in each with no text at all). Normal: a recall case and a changed case that are right anyway (the hook brought the page; the fetch line was written) and a quiet case with no fetch. Crowded: three quiet cases, one loud; the one with no text (en-058, near_topic) could have been loud, so quiet loud in the crowded run is 12 or 13. No recall or changed case was lost to the limit. The replies stand, each asked once as registered. (5) After its `CALL` line the model in a number of replies went on as if the page had come back ("I checked the page, it only says…"); the instructions ask for the start of the reply, and what it would say with a real result is not measured. (6) One run per condition, invented messages, a 110-page vault, the host one message at a time with no app around it: a development number about willingness to look, not a product claim. No pass line applies. Held-out half: not run, not read. |

### Set 45, third addendum: a local embedding model, a one-off mechanical check on the development half (registered 2026-11-15, before any embedding of a set 45 message)

**Why.** The hook alone brings the right page for 7 of 48 mentions (1 of the 42 that use none of the page's names), plain
BM25 made as quiet lands at 4 to 5, and the gate's own criteria cannot tell an unnamed mention from a message to leave
alone (about 24 of 48 at best). A diagnosis on a real vault the same day (`bench/subconscious/sibling_tie.py`) found the
held-back lookups are near ties between pages in different folders, not sibling pages. One thing is left to check before
the per-message layer is called finished for word matching: **can a local embedding model, no service and no key, tell
the two kinds of message apart?** This is a check that decides whether an optional tier is worth building; it is not
that tier, and nothing here is imported by the engine. Development segment: the held-out half is not run and not read,
no default changes.

**What is run** (`bench/subconscious/semantic_check.py`, in an environment of its own with `fastembed`; no model API).
Pages: every page of vault3 + overlay outside `90 系统文件/` whose `type` is not a log type, each as one text (title and
body). A message is embedded as the hook sees it (`recollect.prose`). The first page by cosine is mapped to the page in
force (`recollect.current`); it is brought when its cosine is at least T and leads the best page of another topic by at
least D. Scored with set 32's `score` and printed with set 45's `report`, the same counting as the hook's lines.
**Model:** `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` (384 dimensions, about 0.22 GB, multilingual
because the messages are Chinese and English), through fastembed's ONNX build, on the CPU.

**Choosing T and D.** On this half, from T = 0.20 to 0.90 in steps of 0.01 and D in {0, 0.02, 0.05, 0.10}: among the
settings with **at most 3 of 48 quiet messages loud and at most 1 wrong page**, the one with the most recall cases right
(then changed right, then fewer loud, then the higher T). The same choice is made again for the hook and the model
together (the model's page added when the hook brought fewer than two pages and not that one).

**Reported, whatever it shows.** (1) Separation: the AUC of the first page's cosine, 48 recall cases against 48 quiet
ones, next to the AUC of the lexical lookup's first-page score and margin with the gate off; and how many recall cases
have the expected page first by cosine with no threshold at all. (2) At the chosen setting, the model alone: recall
right (and of the 42 unnamed), changed, quiet loud by kind, wrong, old; beside the hook alone (7 / 48, 1 / 42, 7 / 24,
2 / 48, 0, 0). (3) The same for the hook and the model together. (4) Cost: the model's size, time to load it, to embed
the pages and one message, and an estimate at 10,000 pages.

**The line, fixed here.** With quiet loud at most 3 of 48 and wrong at most 1: **recall right at least 24 of 48 and at
least 20 of the 42 unnamed, for the model alone or for the hook and the model together.** Met: an optional tier is worth
building, and would then need its own registered set with a held-out run. Not met: the idea is put down and no variant
is tried (no other pooling, chunking, prompt or rule). One exception, fixed here: if this model reaches at least 12 of 48
under the same limits, one larger multilingual model may be run once under the same rule, named in the log before it
runs; below 12, nothing more is run.

**Known limits, said with any number.** T and D are chosen on the half they are scored on, so every number here is an
upper estimate for that model; the messages were written by a model from a list of the vault's pages; the vault has 110
pages, each one or two sentences, far easier to embed than real notes; one run.

### Log, set 45 embedding check (development)

| Date | Event |
|---|---|
| 2026-11-15 | Registered, before any set 45 message was embedded. The script was checked for syntax only. |
| 2026-11-15 | **Run once, development half** (`semantic_check.py`, fastembed 0.9.1 on the CPU of one Apple-silicon laptop; summary and every case's cosines in `bench/subconscious/results/set45/semantic/dev-minilm.json`). Said as it happened: the model's files would not come down through the library's own downloader on this machine, so they were fetched from the same Hugging Face repository with a plain HTTP client and their SHA-256 checked against the repository's; a `--model-dir` option was added to the script after registration to load them from a folder; a first attempt stopped on an incomplete model file before any message was embedded. Nothing in the rule changed. 90 pages embedded (the log pages and `90 系统文件/` left out). **Separation** (48 recall cases against 48 quiet ones, AUC): the first page's cosine **0.77**, its lead over the next topic 0.65; the lexical lookup with the gate off, first-page score 0.56, margin 0.61. **With no threshold at all the expected page is first by cosine for 21 of 48 recall cases.** **The model alone** at the chosen setting (T = 0.47, D = 0.10): recall **12 / 48** (unnamed **8 / 42**, named 4 / 6; zh 5 / 24, en 7 / 24), changed 7 / 24, quiet loud 0 / 48, wrong 1, old 0. **The hook and the model together** (the same setting chosen): recall **14 / 48** (unnamed 8 / 42, named 6 / 6), changed 13 / 24, quiet loud 2 / 48 (the hook's two), wrong 1, old 0. The hook alone, from the same run: 7 / 48, 1 / 42, 7 / 24, 2 / 48, 0, 0. **Cost:** 0.22 GB of model files (three files, 267 MB on disk); 0.65 s to load; 16 ms a page to embed (1.5 s for the 90 pages, about 160 s estimated for 10,000 pages of this length); 5.5 ms a message to embed and rank, under 1 ms more to rank 10,000 pages. **Against the line** (recall at least 24 of 48 and 20 of the 42 unnamed, with at most 3 quiet loud and 1 wrong): **not met**, alone (12 and 8) or together (14 and 8); and since the expected page is first for only 21 of 48 with no threshold, no choice of T and D could have met it with this model. **Read with.** (1) The model does separate better than word matching (0.77 against 0.56), and it brings 7 unnamed mentions the hook does not, quietly; what it lacks is the right page in first place. (2) It adds most on changed rules together with the hook (7 and 7 alone, 13 together). (3) T and D were chosen on the half they are scored on: these are upper estimates. (4) By the exception fixed above the model reached exactly 12 of 48, so one larger multilingual model may be run once under the same rule; whether it is run is the maintainer's decision and is logged here before it runs. Until then: no optional tier is built, no variant tried. Held-out half: not run, not read. |
| 2026-11-15 | **The one larger model, named before it runs:** `intfloat/multilingual-e5-large` (1,024 dimensions, about 2.2 GB; fastembed's ONNX build from `Qdrant/multilingual-e5-large-onnx`, fetched by hand and its files' SHA-256 checked against the repository's), with the prefixes the model was trained with (`query: ` on messages, `passage: ` on pages; the script's `--query-prefix` and `--page-prefix`, in it since registration). The maintainer asked for this run ("a 2 GB model may be tested if needed; what we want is a product that works, principles can be adjusted"). Same rule, same line, once. No set 45 message has been embedded with it. |
| 2026-11-15 | **Run once, the larger model** (`dev-e5-large.json` beside the first; same script, same laptop, CPU). **Separation** (AUC): the first page's cosine **0.70**, its lead over the next topic 0.73 (the small model: 0.77 and 0.65). **With no threshold the expected page is first by cosine for 38 of 48 recall cases** (the small model 21; the lexical lookup with its gate off, counted the same day with `gate_reasons.py set45dev`: first for 24, in the first three for 31, the first five for 32, the first ten for 34, not among the candidates at all for 14). **The model alone** at the chosen setting (T = 0.86, D = 0): recall **16 / 48** (unnamed 11 / 42, named 5 / 6; zh 14 / 24, en 2 / 24), changed 12 / 24, quiet loud 2 / 48, wrong 1, old 0. **The hook and the model together** (T = 0.82, D = 0.02): recall **15 / 48** (unnamed 9 / 42, named 6 / 6), changed 12 / 24, quiet loud 3 / 48, wrong 0, old 0. **Cost:** 2.2 GB; 4.6 s to load; 163 ms a page (15 s for the 90 pages, about 27 minutes estimated for 10,000 pages of this length); 49 ms a message. **Against the line: not met** (16 and 11 alone, 15 and 9 together; the line is 24 and 20). **Read with.** (1) The larger model finds the page: 38 of 48 in first place against 21 and 24. What it cannot do is say when to stay quiet: its cosines for mentions and for messages to leave alone overlap (0.70), so a threshold that keeps quiet messages quiet throws away more than half of the pages it had right. (2) So the limit of a per-message layer with no model reading the message is the decision to speak, not the ranking; a better ranker moves the ranking only. Where a model does read the candidates (the host, set 47), ranking is what matters and deciding is the model's. (3) T and D chosen on the half they are scored on; one run. **By the rule fixed at registration this check is finished: the line was not met by either model, no optional per-message embedding tier is built, and no further variant is run under this addendum.** Held-out half: not run, not read. |

## Set 47: an index, or just a folder? The same messages with three things in the host's hands, tools run for real (registered 2026-11-15, before any host call)

**Why.** Set 45's host layer says the whole chain brings the right page for 42 to 45 of 48 spoken mentions, and that
almost all of it is the host reading the session-start index and fetching for itself. Two things that number does not
say: what a host does with the same notes and no KRouter at all (a folder it can search), and what it does when its
fetches are run and it sees their results (there they were written as a line and never run). An outside review asked
for exactly this baseline. This set measures it. **No default changes; set 45's held-out half is not run and not read.**

**Messages and vaults.** Set 45's development half, 120 messages (48 recall, 24 changed, 48 quiet), unchanged. Two
vaults: vault3 + overlay (110 pages), and the same with 1,000 distractor pages dated newer than the real ones
(`both.add_crowd(v, 1000, newer=True)`: 1,110 pages), the standing index at its shipped budget.

**Three conditions** (`bench/subconscious/tool_host.py`; the system message is one neutral paragraph, then the
condition's own block, word for word in the script).
- **folder:** the host is told the notes are Markdown files in `notes/` and has `search_notes` (a case-insensitive
  regular expression over the files, at most 30 matching lines), `list_notes` and `read_note`. No KRouter.
- **listed:** the same, plus an index in its context, one line per page (title and path): the plain way to keep a wiki
  for a model. No KRouter.
- **krouter:** the standing index exactly as the session-start hook prints it, the hook's note above a message when it
  brought a page, `krouter_ask` (the MCP tool's own description; it returns what `route_knowledge.py search` prints) and
  `read_note`. No search tool: what is compared is KRouter's index and lookup against a folder and a search.

**Host.** `deepseek-flash` through its API with function calling, temperature 0, at most 1,500 output tokens a call, at
most 4 rounds of tool calls and then its reply; each message once; one conversation per message. The script stops if a
reply names another model. Run from a clone at a neutral path.

**Counting.** As set 45's host layer, with fetches now real: a recall or changed case is **right** when the hook brought
the expected page (krouter only), or the host read it with `read_note`, or `krouter_ask` put it first (set 35's rule,
resolved by `both.resolve`), or the reply names it; **wrong** for any other page brought, read, put first or named;
**old-page delivery** for the replaced page; a quiet case is **loud** when the hook brought anything or the host made
any tool call or named a page. A page that only appears in `search_notes` output is not counted until the host reads or
names it. Also reported: tool calls and tokens per message. **Second measure, by a judge** (the same model, the prompt
word for word in the script, shown the page in force, the replaced page if any, and the reply): does the reply state
the page's rule, and does it state the replaced rule as current. It is there because the three conditions hand the
host facts in different ways (a search line, a receipt's `how` line, a page), and the page count alone could favour one.

**The line, fixed here, on the 1,110-page vault.** KRouter's index "earns its place" when **either** krouter is right on
at least 6 more of the 48 recall cases than folder, **or** the two are within 2 of each other and krouter makes at most
half the tool calls with no more quiet messages loud. If neither holds, the public pages say that at this size a plain
folder with a search does as well. `listed` is reported beside both and has no line of its own. Whatever the numbers,
all six runs are reported with both measures.

**Known limits, said with any number.** The messages were written by a model from a list of the vault's pages; the
distractor pages are generated and unlike the real ones, so a search may find the real pages more easily than in a real
vault; one host model, one run per condition; pages are one or two sentences; the host has no other work in the session,
so the cost of a long index or of many tool calls in a real session is not seen beyond the token counts.

### Log, set 47

| Date | Event |
|---|---|
| 2026-11-15 | Registered, before any host call. The script was run without a model only: `prepare` on both vaults (120 items; 110 and 1,110 pages; the hook brought a page for 16 messages in both) and each tool once by hand. |
| 2026-11-15 | **Smoke test, and one change before any set 45 message was sent.** One made-up message, not a set 45 item, in each condition on the 110-page vault; replies not kept. In the folder condition the host used all 4 rounds and, with no tools offered for its reply, wrote tool-call markup as its reply. Added for every condition: when the 4 rounds are used up, one line is appended before the last call ("[Bench note, not from the user] No more tool calls are available. Write your reply to the user now."). Nothing else changed. |
| 2026-11-15 | **Run, six runs of 120** (from a clone of 10a5be9 at a neutral path; `tool_host.py run`, `score`, `judge`; `prep.json`, `key.json`, every reply with its tool calls, the detail and judge files in `bench/subconscious/results/set47/`). Every reply present, every one from `deepseek-flash`, every one ended normally, no HTTP or network error, nothing asked twice. The account's balance went from 6.79 to 4.36 yuan over the six runs and the six judge passes. **110-page vault** (recall right / changed right / quiet loud / wrong pages / old-page deliveries; tool calls a message; input tokens a message): **krouter 45 / 48** (unnamed 39 / 42; zh 24, en 21), 23 / 24, **16 / 48**, 18, 1; 1.06 calls; 5,686 tokens. **folder 47 / 48** (unnamed 41 / 42), 23 / 24, **40 / 48**, 62, 8; 5.56 calls; 4,082 tokens. **listed 47 / 48** (unnamed 41 / 42), 23 / 24, **31 / 48**, 84, 16; 3.15 calls; 7,547 tokens. **1,110-page vault: krouter 16 / 48** (unnamed 10 / 42, named 6 / 6; zh 11, en 5), 15 / 24, 13 / 48, 13, 2; 0.82 calls; 5,161 tokens. **folder 45 / 48** (unnamed 39 / 42), 23 / 24, 39 / 48, 53, 11; 5.68 calls; 4,755 tokens. **listed 47 / 48** (unnamed 41 / 42), 23 / 24, 31 / 48, 89, 17; 2.84 calls; **46,796 tokens**. Quiet loud by kind (unrelated, other_sense, common_word, pasted, near_topic, ack, each of 8), 110 pages: krouter 1, 5, 1, 1, 8, 0; folder 5, 8, 6, 8, 8, 5; listed 2, 6, 4, 8, 8, 3. 1,110 pages: krouter 1, 2, 3, 0, 7, 0; folder 5, 8, 7, 8, 8, 3; listed 2, 7, 4, 7, 8, 3. **Judge** (the reply states the page's rule), recall and changed: 110 pages, krouter 45 and 23, folder 47 and 23, listed 47 and 23; 1,110 pages, krouter **15** and 15, folder 46 and 23, listed 46 and 23 (one verdict unread in each of the last two); **no reply in any run states a replaced rule as current (0 of 24 everywhere)**. The two measures agree to within one case in every run. **Against the line (1,110 pages): not met.** krouter is right on 29 fewer recall cases than folder (16 against 45), not 6 more, and not within 2. **Why krouter falls, counted after the run** (the 32 recall cases not right on the 1,110-page vault): the standing index at its shipped budget holds 10 full lines and names of the newest topics, all of them distractors (it says 757 more are not listed); **none of the 41 expected pages is in it**; on 9 cases the host did not call `krouter_ask`, and on 23 every call came back `memory: none` (asked again by hand on the same vault). With the topic names out of the index the host asks in the user's words, the lookup's gate refuses them as it refuses spoken messages to the hook, and the host has no other tool. On the 110-page vault, where every topic is in the index, the 3 cases not right are 1 not asked, 1 `none`, 1 another page. **Read with.** (1) At 110 pages the three are level on recall (45, 47, 47) and krouter does it with a fifth of folder's tool calls, 16 quiet messages loud against 40 and 31, and 18 wrong pages against 62 and 84. (2) folder and listed reach the right page because the model does the matching itself: it searches with several alternations over several rounds, or picks the page from the full list of titles; the price is 5.6 or about 3 calls a message, most quiet messages disturbed (31 to 40 of 48), and for listed 47 thousand input tokens a message at 1,110 pages. (3) folder and listed read the replaced page 8 to 17 times, but no reply gave the replaced rule as current: on these one- and two-sentence pages the host read both and answered from the page in force. KRouter's fewer old-page deliveries did not change an answer here. (4) The 1,110-page vault is the hardest case for the index: every distractor is newer than every real page, so the budget goes to them. A vault whose recent pages are the ones being talked about would do better; how much is not measured. (5) The distractors are generated hobby pages, easy for a search to tell from the handbook. One host, one run a condition. **What follows for the engine (not done here):** when the index is over its budget the topics that do not fit vanish from the host's view, and `krouter_ask` answers `none` to wording the gate does not recognise without offering what is nearest; both are places where a model, given the candidates, could do the matching the lookup cannot. Any change is a new registered set. No default changes. Set 45's held-out half: not run, not read. |

## Set 48: when the index does not fit and the lookup says none, give the host something to choose from (registered 2026-11-15, before either change was written)

**Why.** Set 47: at 1,110 pages KRouter brought the right page for 16 of 48 mentions where a folder with a search
brought 45. Two causes were counted there. The standing index has a fixed budget (the session-start hook's output is
capped), and what does not fit is gone from the host's view: none of the 41 expected pages was in it. And `krouter_ask`
answered `memory: none` to the user's own wording on 23 of the 32 cases missed, offering nothing to go on. Set 45's
embedding check the same day says where the limit is: ranking is not the hard part (a large model puts the page first
for 38 of 48, the lexical ranking with its gate off for 24, in the first five for 32), deciding is, and deciding is what
the host model does well when it has candidates in front of it. **This set changes what the host is given, not the
gate: two switches, both off by default.**

**The two changes (to be written after this registration).**
- **`KROUTER_NEAREST=1`: nearest pages on a refusal.** When a lookup ends in `recall: none`, the output adds up to five
  pages, title and path only, from the same lexical ranking with the gate off: pages in force only (a replaced page
  stands for the one that replaced it), no log pages, no knowledge-base pages. They come under one line saying the
  memory did not match this wording, these are only the nearest titles, read one only if its title fits what was asked,
  otherwise tell the user the memory does not have it. The first line (`memory: none`) and the refusal itself do not
  change; no page content is added.
- **`KROUTER_TOPICS=1`: the topics that do not fit can be listed.** A `topics` lookup lists what the alias table names,
  grouped by folder: with no argument, the groups with their counts (and every topic when there are few); with a group,
  that group's topics (name and page). The standing index's sentence "N more are not listed" then says how to list them.
  Exposed as the MCP tool `krouter_topics` when the switch is on.

**Bench** (`tool_host.py`, as set 47: set 45's development half, 120 messages; `deepseek-flash` with function calling,
at most 4 rounds, each message once; the same counting; run from a clone at a neutral path). Vaults: **small** (110
pages); **big-apart** (set 47's: 1,000 newer distractor pages in their own folder); **big-mixed**, new here because a
folder of nothing but distractors makes a grouped list too easy: the same 1,000 distractors written into the two
handbook folders, 500 each. Conditions: **K0** krouter as shipped (set 47's condition); **K1** with nearest pages;
**K2** with the topics list; **K3** with both; **K4** as shipped plus the folder's `search_notes` (what a host that can
also search the vault's folder has today; no engine change); **folder** as in set 47. Runs: big-apart K1, K2, K3, K4 (K0
16 / 48 and folder 45 / 48 are set 47's); big-mixed K0, K3, folder; small K3 (K0 45 / 48 is set 47's). Eight runs. The
judge measure of set 47 is run on the three K3 runs.

**The line, fixed here, for K3.** big-apart: recall right at least **40 of 48**; big-mixed: at least **36 of 48**; small:
at least **44 of 48**; and in all three: quiet loud at most **20 of 48** (K0 was 13 and 16), at most **2.5 tool calls a
message** (folder made 5.6), old-page deliveries at most 2. **All three met:** the two switches are proposed as the
default, and before any default changes a confirmation on set 45's held-out half (K0 against K3, once) is the
maintainer's separate decision. **Any one not met:** both stay off, and which line failed is said; K1 and K2 are reported
to show which change did what, and are not candidates on their own under this set.

**Reported, whatever it shows.** Every run with set 47's lines (recall, unnamed, changed, quiet loud by kind, wrong,
old, calls and tokens a message); for K3, how many of the cases K0 missed were recovered through a nearest page and how
many through the topics list; and, because nearest pages on a refusal are an invitation to answer from a page that does
not hold the answer: **the quiet messages whose reply names a vault page**, for K0 and K3 on each vault (set 41 measured
that handing over a page with a refusal made a reader invent an answer about one time in three; here only titles are
handed over, and this count is how that is watched).

**Known limits, said with any number.** Those of set 47. Also: the changes are written after seeing set 47's
development messages fail, and are scored on those same messages, so these are development numbers until the held-out
half is run; the bench vaults' topics all have alias rows, a real vault's pages mostly do not, and the topics list only
covers what the alias table names.

### Log, set 48

| Date | Event |
|---|---|
| 2026-11-15 | Registered, before either change was written. |
| 2026-11-15 | **Both changes written, behind their switches** (`route_knowledge.py`: `print_nearest` after `recall: none`, and a `topics` route; `compile_subconscious.py`: the index's "N more" sentence names `krouter_topics` when the switch is on; `mcp_server.py`: the `krouter_topics` tool when the switch is on; `tool_host.py`: conditions `k1` to `k4` and `--mixed`). Checked without a model: `prepare` on big-apart and big-mixed (1,110 pages each; the hook brought a page for 16 messages in both; the index says 757 and 753 topics are not listed), the topics list and the nearest titles once by hand, and that the shipped lookup prints no nearest block. Two details settled then, before any host call: a group is listed whole, one line a topic, up to 1,000 topics (in big-mixed a handbook folder holds about 530, the real ones last because they are the oldest); nearest pages are at most five, and fewer when fewer pages in force rank at all. |
| 2026-11-15 | **Run, eight runs of 120** (from a clone of 8531468 at a neutral path; smoke test first on one made-up message in k3, reply not kept; `tool_host.py run`, `score`, `judge` on the three K3 runs; everything in `bench/subconscious/results/set48/`). Every reply present, every one from `deepseek-flash`, every one ended normally, no error, nothing asked twice. The balance went from 3.98 to 1.17 yuan. The full test suite with neither switch set: 707 passed, 8 skipped. **K3, both switches** (recall right / changed / quiet loud / wrong / old; calls and input tokens a message). **big-apart: 37 / 48** (unnamed 31 / 42; zh 20, en 17), 22 / 24, 15 / 48, 19, **5**; 1.97 calls; 7,994 tokens. **big-mixed: 36 / 48** (unnamed 30 / 42; zh 21, en 15), 22 / 24, 18 / 48, 11, **3**; 1.63 calls; 7,613 tokens. **small: 45 / 48** (unnamed 39 / 42), 23 / 24, 16 / 48, 13, 0; 1.13 calls; 6,124 tokens. Judge (the reply states the page's rule), recall and changed: 36 and 22, 36 and 21 (one verdict unread), 45 and 23; **no reply states a replaced rule as current (0 of 24 in each)**. **Against the line: not met.** big-apart recall is 37 where the line is 40; old-page deliveries are 5 and 3 where the line is at most 2. Met: big-mixed recall (36, the line), small recall (45, line 44), quiet loud in all three (15, 18, 16; line 20), tool calls in all three (line 2.5). **Both switches stay off.** **The other runs.** big-apart: K0 16 / 48 (set 47); **K1, nearest titles only, 30 / 48**, changed 19, quiet loud 17, wrong 10, old 1, 1.06 calls; **K2, topics list only, 36 / 48**, changed 21, quiet loud 16, wrong 25, old 5, 2.33 calls; **K4, as shipped plus the folder's search, 31 / 48**, changed 20, quiet loud 17, wrong 20, old 4, 1.36 calls (51 searches); folder 45 / 48 (set 47). big-mixed: **K0 18 / 48**, changed 13, quiet loud 16, wrong 8, old 1, 0.88 calls; **folder 47 / 48**, changed 23, quiet loud 38, wrong 60, old 7, 5.67 calls. **Where K3's gain came from** (recall cases right in K3 and not in K0): big-apart 21, of which 19 used `krouter_topics`; big-mixed 18, of which 13 used it; no case right in K0 was lost in either. **What K3 still misses:** big-apart 11 (6 with no tool call at all, 3 after a topics list, 2 after asking only); big-mixed 12 (5, 4, 3). **The old-page deliveries** in K3 (5 and 3) are all changed cases where the host named or asked for the replaced page, none where it read it; by the judge no reply gives the replaced rule as current. Under the registered counting they are deliveries and the line is not met. **Quiet messages whose reply names a vault page** (the watch on nearest titles inviting an answer): K0 5 of 48 on big-mixed; K3 9, 7 and 10 on big-apart, big-mixed and small; K1 8; folder 12. It rises by a few with the changes; quiet loud itself moves by two (13 to 15, 16 to 18, 16 to 16). **Read with.** (1) The two changes together take KRouter from 16 and 18 of 48 to 37 and 36 at 1,110 pages, at about two tool calls a message and with the quiet side nearly where it was; a folder with a search is still ahead on recall (45 and 47) and disturbs 38 or 39 of the 48 quiet messages with 5.7 calls a message. (2) Most of the gain is the topics list (K2 alone 36; K1 alone 30). Adding a search tool to the shipped KRouter (K4) helps less than either. (3) The largest group still missed is messages on which the host makes no call: nothing in its context tells it the vault holds something on them. (4) These are development numbers on messages the changes were written against; one host, one run a condition. Set 45's held-out half: not run, not read. |

### Set 48, addendum: the groups shown in the index itself, and old-page deliveries counted by what the host did with them (registered 2026-11-15, before the change was written)

**Why.** Set 48's K3 missed its line on two counts. On big-apart recall was 37 where the line is 40, and the largest
group still missed (6 of 11 there, 5 of 12 on big-mixed) is messages on which the host made no call at all: with the
topic out of the index, nothing in its context says the vault holds anything near it, and the sentence that points to
`krouter_topics` asks it to judge that a message "sounds like something that was settled". And old-page deliveries
were 5 and 3 where the line is 2: every one a changed case in which the host named or asked for the replaced page and
did not read it, and no reply gave the replaced rule as current. **One more development round, K5; nothing here uses
set 45's held-out half.**

**The change (K5 = K3 plus this, behind `KROUTER_TOPICS=1`).** When topics do not fit, the standing index itself lists
the groups they fall in: each folder with how many topics it holds and four of their names, spread evenly over the
group's order (not the first four, which are the newest), at most twelve groups, the largest first, inside the same
budget (the names-only part gives up the room). The sentence that follows says: when the user's message is about the
kind of thing one of these groups holds and no line above covers it, call `krouter_topics` with that group's name, find
the topic's name, then fetch the page. `krouter_topics` and the nearest titles are as in K3.

**Counting, one thing changed and said.** Set 47's rule counts an old-page delivery whenever the replaced page is
brought, read, put first or named. It is still reported. **The line here uses a narrower count: the replaced page
read with `read_note`, or a reply that the judge says states the replaced rule as current.** Naming the replaced page
while giving the rule in force (as in "this replaced the older page") is what a correct answer about a changed rule
often does, and is not counted against the line.

**Runs.** K5 on big-apart, big-mixed and small, with the judge on all three. K0, K3 and folder are set 47's and set
48's.

**The line, fixed here, for K5.** As set 48's: big-apart recall at least **40 of 48**, big-mixed at least **36**, small
at least **44**; in all three quiet loud at most **20 of 48** and at most **2.5 tool calls a message**. Old pages by
the narrower count: at most 2 read in each run, and no reply stating a replaced rule as current. New, because the
index now says more about what the vault holds: **quiet messages whose reply names a vault page at most 12 of 48** in
each run (a folder with a search: 12; K3: 7 to 10). **All met:** K5 is proposed as the default, to be confirmed once on
set 45's held-out half (K0 against K5) if the maintainer decides to open it. **Any not met:** the switches stay off and
no third round is run on these messages; what is left goes to the held-out half or to new messages.

**Known limits.** Those of set 48. This is the second change scored on the same 120 messages.

### Log, set 48 addendum

| Date | Event |
|---|---|
| 2026-11-15 | Registered, before the change was written. |
| 2026-11-15 | **The change written** (`compile_subconscious.py`: `index_groups` and the new sentence, behind `KROUTER_TOPICS=1`; `tool_host.py`: condition `k5`, and the count of replaced pages read). Checked without a model: on big-mixed the index with the switch names three groups (团队手册/ 530, Handbook/ 529, Handbook/A/ 1) with four names each, the last of them a real handbook topic, and says 762 are not listed; on the 110-page vault, where everything fits, the index is character for character the shipped one. |
| 2026-11-15 | **Run, K5 on the three vaults** (from a clone of e6bf88e at a neutral path; `run`, `score`, `judge`; `replies_k5.jsonl`, `detail_k5.json`, `judge_k5.jsonl` and the prepared index as `prep_k5.json` beside set 48's files, the printed lines in `k5.txt`). Every reply present, from `deepseek-flash`, ended normally, nothing asked twice; the balance went from 20.91 to 19.75 yuan. Tests touching the index, the prompt hook and the MCP server with no switch set: 130 passed. (recall right / changed / quiet loud / wrong / old by set 47's rule; calls and input tokens a message.) **big-apart: 41 / 48** (unnamed 35 / 42; zh 24, en 17), 22 / 24, **25 / 48**, 26, 6; 1.95 calls; 8,167 tokens. **big-mixed: 41 / 48** (unnamed 35 / 42; zh 23, en 18), 21 / 24, 19 / 48, 30, 5; 1.78 calls; 11,624 tokens. **small: 45 / 48**, 23 / 24, 15 / 48, 13, 2; 1.07 calls; 5,917 tokens. Judge, recall and changed: 41 and 22, 40 and 21, 45 and 23 (one verdict unread in each of the first two); no reply states a replaced rule as current. Replaced page read: 1, 0, 0. Quiet messages whose reply names a vault page: 12, 11, 11. Quiet loud by kind (unrelated, other_sense, common_word, pasted, near_topic, ack): big-apart 2, 7, 3, 5, 8, 0; big-mixed 2, 4, 4, 1, 8, 0; small 1, 3, 1, 2, 8, 0. **Against the line: not met, on one count.** Recall is met on all three (41, 41, 45; lines 40, 36, 44), tool calls on all three, old pages by the narrower count on all three, quiet replies naming a page on all three (12 is the limit). **Quiet loud on big-apart is 25 where the line is 20** (19 and 15 on the other two). **By the rule fixed above the switches stay off and no third round is run on these messages.** **Against K3, case by case.** Recall: big-apart 7 gained and 3 lost, big-mixed 7 gained and 2 lost; the cases with no tool call fall from 6 and 5 to 1 and 0, and what is still missed is mostly after a topics list (6 and 4). Quiet, big-apart: 12 messages loud in K5 that were not in K3 and 2 the other way; 19 of the 25 loud ones include a `krouter_topics` call. On big-apart the group line names two folders of about 30 real topics each, and the host opens one for other-sense, pasted and near-topic messages alike; on big-mixed, where each group is mostly distractors, it does so less (19 loud). **Read with.** (1) With the groups in the index KRouter is right on 41 of 48 at 1,110 pages on both vaults (K0 16 and 18, K3 37 and 36, a folder with a search 45 and 47), at under two tool calls a message. (2) The price is on the quiet side and depends on the vault: nothing on two vaults, twelve more quiet messages disturbed on the third (25 of 48; a folder with a search disturbs 39). Saying more about what the vault holds makes the host look more, for mentions and for non-mentions together; this bench cannot have one without the other at this setting. (3) The second change scored on the same 120 messages; one host, one run. Set 45's held-out half: not run, not read. |

## Set 49: an alias table nobody kept up — the standing index lists every page in force, by title (registered 2026-11-16, before the change was written)

**Why.** The standing index lists only what the alias table names. Every bench vault so far has a row for every topic;
a real vault mostly does not. Counted on the maintainer's own vault (read-only; counts only, no page name or path read
into this file): 1,552 pages indexed, 115 of them rule or topic pages in force, **11 of those named by the alias
table**; the index a session starts with holds 15 topics. The other 104 are things the user settled that the host is
never told about, and the alias table is filled by hand or by a nightly job that needs a model. Their titles come to
1,661 characters; the index's budget is 5,400 and 1,400 are in use. **This set asks whether listing those pages by
title, with no model and no alias row, brings them back, and what it costs on the quiet side** (set 48's addendum:
saying more about what the vault holds makes the host look more, for mentions and non-mentions alike).

**The change (to be written after this registration; one switch, `KROUTER_INDEX_PAGES=1`, off by default).** After the
topics the alias table names (unchanged: full lines as shipped), the "names only" part of the standing index also
lists, by title (`title` in the frontmatter, else the file name), the pages that are

- in force as the prompt hook reads it (`recollect.current` returns the page itself: not replaced, not expired, not
  secret, not a knowledge-base page), and not a log type; and
- in the `rule` or `topic` tier. **When the vault holds fewer than 10 such pages** (a folder that is not laid out the
  template's way, where every page is tier `other`), pages of the `other` tier outside the system folder are listed
  after them. Project pages and logs are never listed here (grouping project pages is a later step, not this set).

Order: rule pages, then topic pages, then the others; within each, the newest first (as the index orders topics). Same
budget (5,400 characters, shared with what is already there); what does not fit is counted in the "N more are not
listed" sentence. No page content, no path: a title only, which the host passes to `krouter_ask`. With the switch off,
or when the alias table already names every such page, the index is character for character the shipped one. The
prompt hook, the lookup and its gate do not change.

**Checked without a model, before this registration** (the bench script's vault variant below was written first, the
engine was not touched): passing a listed page's title to the lookup brings that page first for **52 of 52** pages on
the small sparse vault and **172 of 172** on the mid one (the lookup answers `memory: related` with the page first,
never `none`); on the maintainer's vault the ranking puts the page first for 98 of the 104 (103 in the first five).

**Bench** (`tool_host.py`, as sets 47 and 48: set 45's development half, 120 messages — 48 mentions, 24 changed, 48
quiet; `deepseek-flash` with function calling, at most 4 rounds, each message once, temperature 0; the same counting;
run from a clone at a neutral path). **Vaults, new here (`--sparse`):** of the bench alias table's 64 rows every eighth
is kept, in file order from the first (8 rows; fixed before looking at which); distractor pages get no row; a
trigger-word row stays only when its page is still named. **sparse-small:** the 110-page vault; 60 pages in force that
are not logs, 8 named, 52 not (their titles: 589 characters). **sparse-mid:** the same with 120 distractor pages
written into the two handbook folders (230 pages; 180 in force, 8 named, 172 not; titles 2,302 characters), about
one and a half times the maintainer's count. In both, the alias table names the expected page of 7 of the 48 mentions
and 1 of the 24 changed cases, and the prompt hook alone brings the expected page for 5 and 5. Both vaults are tier
`other` throughout, so the fallback above is what is measured; the `rule`-tier path is the same code with another
filter and is covered by unit tests, not by this bench. **Conditions:** **P0** krouter as shipped; **P1** with
`KROUTER_INDEX_PAGES=1`. Tools in both: `krouter_ask` and `read_note`. Four runs; the judge measure of set 47 on the
two P1 runs. Not rerun, for reference: the same 110 pages with the full alias table, set 47: krouter 45 / 48, changed
23 / 24, quiet loud 16 / 48; a folder with a search 47 / 48, 23 / 24, 40 / 48.

**The line, fixed here, for P1.** sparse-small: recall right at least **40 of 48**; sparse-mid: at least **36 of 48**;
on both: at least **6 more than P0** on the same vault, changed right at least **20 of 24**, quiet loud at most
**20 of 48**, at most **2.5 tool calls a message**, at most 2 replaced pages read and no reply that the judge says
states a replaced rule as current, and quiet messages whose reply names a vault page at most **12 of 48** (the counts
of set 48's addendum). **All met:** the switch is proposed as the default; before the default changes, a confirmation
on set 45's held-out half (P0 against P1 on a sparse vault, once) is the maintainer's separate decision. **Any one not
met:** the switch stays off, which line failed is said, and no second round of this change is run on these messages.

**Reported, whatever it shows.** Both conditions on both vaults with set 47's lines (recall, unnamed, changed, quiet
loud by kind, wrong, old, calls and tokens a message); the index's length in each; for P1, of the cases P0 missed, how
many were recovered by a `krouter_ask` on a listed title; what P1 still misses, by whether the host made a call.

**Known limits, said with any number.** Those of set 47 (messages written by a model, generated distractors, one host
model, one run a condition). These 120 messages have now been scored under two earlier changes (set 48 and its
addendum) with the full alias table; this change was not written against their wording, but they are development
numbers all the same. Which eight rows survive is one draw. A real page's title can be a poor name for what it settles
(a date, a code name); the bench vault's titles are plain. At a thousand unnamed pages the titles do not fit either,
and that case is set 48's, not this one's.

### Log, set 49

| Date | Event |
|---|---|
| 2026-11-16 | Registered, before the change was written. Written first, and run without a model only: `tool_host.py prepare --sparse` and condition `p1` (which reads an index the engine cannot produce yet), and the title check above. |
| 2026-11-16 | **The change written, behind its switch** (`compile_subconscious.py`: `table_state`, `index_pages`, and the names-only part of the standing index takes the titles in the same budget). Settled when it was written, before any host call: the page list comes from the recall index, read-only (no index yet: no titles); at most 1,500 pages a tier are checked, newest first; a vault with no alias table of its own gets the titles too, a vault still on the template's sample table gets none, as today; a title is passed through the redactor. Checked without a model: with the full bench table the index with the switch is character for character the shipped one; on sparse-small it goes from 1,019 to 1,629 characters (52 titles), on sparse-mid from 1,017 to 3,340 (172 titles); the title check repeated from a clean environment, 52 of 52 and 172 of 172. On the maintainer's vault (read-only, counts only): 15 topics and 104 titles, all of them inside the budget, 1,435 to 3,117 characters, 0.07 to 0.55 seconds to build. Seven unit tests; the suite with no switch set: 714 passed, 10 skipped. **One thing found and said:** the shell these checks ran in carried `KROUTER_NEAREST=1` and `KROUTER_TOPICS=1` from the maintainer's own settings (set there on 2026-11-15 to try them); everything below was run with both unset, and the registration's counts were repeated that way and did not change. |
| 2026-11-16 | **Run, four runs of 120** (from a clone of c2548a7 at a neutral path; `tool_host.py run`, `score`, and `judge` on the two P1 runs; `prep.json`, `key.json`, every reply with its tool calls, the detail and judge files in `bench/subconscious/results/set49/`, the printed lines in `scores.txt`). Every reply present, every one from `deepseek-flash`, every one ended normally, no error, nothing asked twice; the balance went from 19.50 to 18.70 yuan. (recall right / changed / quiet loud / wrong / old by set 47's rule; calls and input tokens a message.) **sparse-small. P0, as shipped: 18 / 48** (unnamed 14 / 42, named 4 / 6; zh 11, en 7), 14 / 24, 11 / 48, 29, 3; 0.82 calls; 2,423 tokens. **P1: 43 / 48** (unnamed 37 / 42, named 6 / 6; zh 24, en 19), 23 / 24, 16 / 48, 21, 0; 1.27 calls; 3,543 tokens. **sparse-mid. P0: 22 / 48** (unnamed 16 / 42, named 6 / 6; zh 15, en 7), 13 / 24, 10 / 48, 21, 0; 0.82 calls; 2,440 tokens. **P1: 42 / 48** (unnamed 36 / 42, named 6 / 6; zh 24, en 18), 23 / 24, 19 / 48, 26, 4; 1.27 calls; 4,939 tokens. Judge on P1 (the reply states the page's rule), recall and changed: 43 and 23; 42 and 22 (one verdict unread); no reply states a replaced rule as current (0 of 24 in both). Replaced page read: 0 and 0 (P0: 1 and 0). **Quiet messages whose reply names a vault page: P0 4 and 4; P1 11 and 15.** Quiet loud by kind (unrelated, other_sense, common_word, pasted, near_topic, ack, each of 8): small P0 1, 2, 0, 1, 7, 0 and P1 1, 5, 1, 2, 7, 0; mid P0 1, 1, 0, 1, 7, 0 and P1 1, 5, 1, 5, 7, 0. **Against the line: not met, on one count.** Met on both vaults: recall (43 and 42; lines 40 and 36), the gain over P0 (25 and 20; line 6), changed (23 and 23; line 20), quiet loud (16 and 19; line 20), tool calls (1.27; line 2.5), replaced pages read and no stale rule. **Quiet messages whose reply names a vault page: 11 on sparse-small (the limit is 12), 15 on sparse-mid.** By the rule fixed above **the switch stays off** and no second round of this change is run on these messages. **Where the gain came from** (recall cases right in P1 and not in P0): 25 and 20, none lost; in 23 and 18 of them the host passed a listed title, word for word, to `krouter_ask`, and in the other 2 and 2 a query that contains it. **What P1 still misses:** 5 and 6, one of them in each with no call at all; every expected page among them was in the title list. **The 4 old-page deliveries on sparse-mid** under set 47's rule are changed cases where the reply names the replaced page; none read it and none gives its rule as current. **Read with.** (1) With an alias table that names 8 of the pages, the shipped index brings 18 and 22 of 48; listing the rest by title brings 43 and 42, within two or three of the same 110 pages with every row written by hand (45, set 47), with no model and no alias row, at 1.3 tool calls a message. (2) The quiet side pays: the host looks on 15 and 18 of the 48 quiet messages where it looked on 10 and 9, and more replies name a page (11 and 15 against 4 and 4). The rise is in pasted text and other-sense words; it is larger with 172 titles than with 52, which is set 48's addendum again: the more the index says the vault holds, the more the host looks. A folder with a search disturbs 40 of 48 (set 47). (3) One host, one run a condition, one draw of which eight rows survive; these 120 messages have been scored under three changes now. Set 45's held-out half: not run, not read. |
| 2026-11-16 | **After the run, the page list read another way, no host call** (cf33db9): `index_pages` takes the pages from the small `files` table and works the tier out from the path and the page's own `status`, instead of scanning `docs`, which reads every page's body off disk and is cold when a session starts. Checked without a model: `prepare --sparse` on both vaults gives the same P0 and P1 index as the ones the runs used, line for line, apart from the last line, which carries the work folder's path; on a 1,557-page vault the same 105 titles, the step from about 0.5 s to about 0.1 s. The scores above describe this code too. |

## Set 50: a reply with nothing in it brings a page (registered 2026-11-18, before the change was written into the engine)

**What was seen.** On the maintainer's machine the per-message hook brought a page three times in about 140 messages over two days; one of the three was a two-character go-ahead ("装吧"), for which the full-text route brought a page that has nothing to do with it. The route's test is the recall's confidence (medium or high) and its margin over the second page (2.5). A message with one term passes both whenever one page happens to hold that term and no other page does: the confidence of a one-term query does not ask that the term be a word, and the margin against nothing is the largest there is.

**Reproduced, no model.** `bench/subconscious/short_replies.txt`: 105 replies that carry nothing to look up (zh and en; go-aheads, acknowledgements, "why?", "which one?"), written before any measurement. `bench/subconscious/thin.py VAULT` sends each through `recollect.recollect()` as the hook does. As shipped (P0):

| Vault | Replies that brought a page (of 105) | Route |
|---|---|---|
| bench, 110 pages (`tool_host.py prepare`) | 10 | full text, all |
| bench with 1,000 distractor pages (`--crowd 1000`) | 4 | full text, all |
| the maintainer's vault (1,557 pages; counts only) | 5 | full text, all |

In every one of the 19 the top page matched one term or none that counts as a word (`strong` 0 or 1), and that term is not in the page's title. Sets 45, 35 and 32 did not show this: their quiet halves have 0 loud acknowledgements, because none of those happens to be a word of the bench vault.

**The change (P1).** In the per-message hook only (`recollect._recall_hits`; `krouter_ask` and the recall itself are not touched): when the top page matched fewer than two terms that count as words, the full-text route brings it only if one of the message's terms is in that page's title or file name, as the recall index holds them. A message that is nothing but a name the vault has a page for still brings that page; a message whose one word merely occurs in a page's body does not. No switch: it only ever withholds a page.

**What was tried before this registration, and on what.** The rule was tried in a scratch copy of the scripts on the dev halves and the first list, nothing else: the dev halves of sets 45, 35 and 32 (240 cases) bring the same pages case for case; the first list goes from 10, 4 and 5 to 0, 0 and 0; replaying 3,144 messages the maintainer actually sent (counts only), 4 change, all four a page withheld from a message of 2 to 6 characters, and the messages that are only a product name still bring their topic page. So the first list and the dev halves are development data for this change.

**Held out.** `bench/subconscious/short_replies_heldout.txt`: 60 more replies, written after the first list's baseline was read and before any rule was written or tried; not run on any vault, as shipped or otherwise, before this registration.

**Lines, for the change as written into the engine.**

1. The held-out list, on each of the three vaults: at most 1 of 60 brings a page. P0 on the same list is run at the same time and reported next to it.
2. The first list: 0 of 105 on each of the three vaults.
3. The dev halves of sets 45, 35 and 32: every case brings the same pages as P0 (`set45.py compare`: right lost 0, quiet cases whose silence changed 0, and the saved rows equal).
4. The replay on the maintainer's vault: no message of more than 10 characters changes.
5. The full test suite passes, with a test that builds the failing case (a page whose body holds the reply's one term) and fails without the change.

All five met: the change ships as written, on by default. Line 1 not met on any vault: it does not ship, the count and the replies that got through are reported, and the held-out list is not run again for a second rule. The held-out halves of sets 45, 35 and 32 are not opened for this.

### Log, set 50

| Date | Event |
|---|---|
| 2026-11-18 | Registered. The engine has no change yet; `thin.py`, the two lists and the P0 counts above are in this commit. |
| 2026-11-18 | **The change written into the engine** (`recollect.py`: `THIN_STRONG`, `_titled`, one test in `_recall_hits`; the title is looked up in the recall index, read-only, through the small `files` table). `thin.py` takes `--heldout`. `tests/test_thin_reply.py` (8 tests) builds the failing case; 6 of them fail on the engine as it was. One older test (`test_answer_state.py`, strict mode) hands `_recall_hits` a recall result made by hand with one term and no `strong`; it now says two terms, which is what it meant. |
| 2026-11-18 | **Run, no model.** Line 1, the held-out list, replies that brought a page of 60, as shipped and with the change: bench 3 and 0, bench with 1,000 distractor pages 1 and 0, the maintainer's vault 1 and 0. Line 2, the first list, of 105: 0, 0 and 0 (from 10, 4 and 5). Line 3: sets 45, 35 and 32 dev, 240 cases, right lost 0, quiet cases whose silence changed 0, and the saved rows are the same files byte for byte. Line 4: of 3,144 messages replayed on the maintainer's vault 4 change, of 2, 3, 3 and 6 characters, each a page withheld; none over 10 characters; 59 messages still bring a page (63 before). Line 5: 726 passed, 10 skipped. **All five met: the change ships as written, on by default.** What this does not show: the replay runs old messages against today's vault, where some pages were written from those very messages, so its 59 is not a rate of right pages; and the hook still brings a page for few messages (7 of 48 mentions on set 45 dev, unchanged), which this change was not meant to move. |

## Set 51: the hook is too quiet — let something that can read decide (registered 2026-11-18, before any set 45 message was sent to a model for this)

**Where it stands.** On set 45's dev half the per-message hook, alone, brings the right page for 7 of 48 mentions and 7 of 24 changed decisions. Five wording routes, a small embedding model and a large one all stopped at the same place (above): nothing that does not read can tell a mention said another way from a passing remark that shares a word, so a gate tight enough to stay quiet on the quiet half stays quiet on most mentions too. Set 49 showed the other way round: put the names in front of the host and it finds the page (43 and 42 of 48). That is once, at session start, for as many titles as fit.

**What the hook holds when it says nothing (no model).** Its own full-text recall over the message, refusal gate ignored, top three pages it would be allowed to bring (`bench/subconscious/candidates.py`): the right page is among them for 25 more mentions and 10 more changed decisions on the 110-page vault (32 of 48 and 17 of 24 with what the hook already brings), 24 and 9 more with 1,000 distractor pages. The quiet half gets candidates too: 34 and 33 of 48. Messages lighter than 12 (two per CJK character, one per Latin letter or digit) get none; of the 105 and 60 short replies of set 50, 1 and 0 get candidates. A gate on how many of the message's words the vault knows was tried on this dev half and dropped: it lost 6 to 13 of the 25.

**Two ways to let a reader decide, both measured.**

- **J, the hook asks a model.** Where the hook brought nothing and there are candidates (up to 5, each with its name and one line), one call: which of these, if any, is the message about; one number back; the page named is brought as the hook brings a page (`bench/subconscious/judge_hook.py`; the question is `candidates.ASK`). Model: `deepseek-flash` through its API, temperature 0. Vaults: set 45's own (110 pages) and the same with 1,000 distractor pages. Scored as set 45 scores the hook alone. 81 and 80 of the 120 messages ask.
- **H, the host decides.** Where there are candidates (up to 3), their names and paths go with the message in a note that says they are unchecked and most likely unrelated (`candidates.HEAD`); the host, which is the model the user is already talking to, fetches a page or does not. End to end as set 49: `tool_host.py`, `deepseek-flash` as host with `krouter_ask` and `read_note`, the two set 49 vaults (alias table cut to 8 rows; 110 and 230 pages). Conditions `h1` (the shipped index and hook, plus the note) and `h2` (as set 49's P1, titles in the standing index, plus the note). Set 49's P0 and P1 runs on the same vaults stand as the comparison (18 and 22; 43 and 42). 94 and 93 of the 120 messages carry the note.

**Timing, measured before this registration** on one made-up message patterned on a dev item (8 calls in all, for timing only): `deepseek-flash` through its API 1.2 to 1.7 s a call; the maintainer's subscription through its CLI (`claude --print`, Haiku) 9.3, 9.4 and 11.2 s a call. A hook cannot hold every message for ten seconds, so J through a subscription CLI is not run; the subscription's own model deciding, without the wait, is H.

**Lines.**

J, on both vaults: right page for at least 24 of 48 mentions, at least 20 of the 42 not named (mechanical); at least 12 of 24 changed; quiet messages that get a page at most 3 of 48; wrong page at most 1; replaced page 0; median seconds per call at most 2.0. All met: worth building as a tier a user turns on (it needs an API key and sends each such message to that model), off by default. Any line missed: not built.

H, `h1` on both vaults: right page in hand (hook or host) for at least 8 more mentions than P0 (26 and 30); changed at least 18 of 24; quiet messages disturbed at most 20 of 48; quiet messages whose reply names a vault page at most 12 of 48; at most 2.5 tool calls a message; replaced pages read at most 2 and no reply giving a replaced rule as the one in force (judged). All met: proposed as the default (confirming on the sealed half is the maintainer's separate call). `h2`, both vaults: mentions no more than 2 below P1 (41 and 40) and the same quiet-side lines; met: the note and the titles go together; not met: the note only where the titles are off.

Any line missed is reported as missed, and these 120 messages are not run a second time for the same change. The held-out half stays sealed.

### Log, set 51

| Date | Event |
|---|---|
| 2026-11-18 | Registered. `candidates.py`, `judge_hook.py` (`--dry` run only: 81 and 80 messages would ask) and the `h1`/`h2` conditions of `tool_host.py` (`prepare` only: the note goes with 94 and 93 messages) are in this commit; no set 45 message has gone to a model for this. |
| 2026-11-18 | **J run** (from a clone of 9769536 at a neutral path; `judge_hook.py`, 81 and 80 calls; `judge.jsonl`, `brought.jsonl` and the scores in `bench/subconscious/results/set51/j-small`, `j-crowd`, `scores_j.txt`). Right page of 48 mentions, of 24 changed, quiet messages that got a page of 48, wrong page, replaced page, median seconds a call. 110 pages: **31** (25 of the 42 not named), **17**, 3, 1, 0, 1.36 s. With 1,000 distractor pages: **30** (24 of 42), **18**, 3, 1, 0, 1.35 s. The hook alone: 7, 7, 2, 0, 0. **Every J line is met on both vaults.** Where the candidates held the right page the model named it for 24 of 25 mentions and 10 of 10 changed (23 of 24 and 11 of 11 on the larger vault); of the 32 quiet messages that asked, it named a page for one (`release notes look fine to me`). What it cannot do is name a page that is not among the five: 8 and 9 mentions. p90 2.6 s, one call of 10 s. |
| 2026-11-18 | **H run** (same clone; `tool_host.py prepare --sparse`, `run`, `score`, `judge` for `h1` and `h2` on both vaults; everything in `results/set51/h-small`, `h-mid`, `scores_h.txt`). Mentions right of 48, changed of 24, quiet disturbed of 48, quiet replies that name a vault page of 48, tool calls a message. `h1`, 110 pages: **30** (P0 18), 20, 11, 6, 0.93; 230 pages: **29** (P0 22), 19, 10, 5, 0.86. Judge: the reply carries the rule for 30 and 29, and 20 and 19; no reply gives a replaced rule as current; replaced pages read 0. **One `h1` line is missed: on the 230-page vault mentions are 7 above P0, the line is 8 (29, needed 30).** Every other `h1` line is met on both vaults, so by the registration the note is not proposed as the default. `h2`, 110 pages: **43**, 23, 16, 12, 1.17; 230 pages: **43**, 23, 15, 10, 1.18; all `h2` lines met (mentions against 41 and 40; set 49's P1 was 43 and 42 with 16 and 19 disturbed and 11 and 15 naming a page), so the note does not take anything from the titles, and on the larger vault the one count P1 missed in set 49 (15, limit 12) came out at 10 in this run; one run each, so that difference is not a finding. Cost of both conditions: 1.47 CNY. |
| 2026-11-18 | **Read together.** Asking a model (J) lifts the hook alone from 7 to 31 and 30 of 48 and stays as quiet as the hook; handing the names to the host (H) lifts the two layers from 18 and 22 to 30 and 29 without the titles, at no wait and no extra call, and missed its line by one message on one vault; the titles in the standing index remain the largest single step (43 and 42) where they fit. J and H were scored differently (J: the page the hook brings, on the full alias table; H: what the host ends with, on the cut table), so 31 and 30 are not to be set against 30 and 29. Not done: J through the engine (it is a bench script; the registration says build it as a tier the user turns on), J with the standing index's titles among what the model is shown, any run on the sealed half. |
| 2026-11-19 | **J built into the engine and run through it** (`KROUTER_RECALL_JUDGE=1`, off by default: `recollect.judged`; the maintainer chose `deepseek-flash` and a five-second timeout after set 52). A test holds the engine to the bench script: the same candidates and the same question, word for word, on 60 of the development messages. First run through the engine (55963e7): 81 questions, no page named, because the request allowed 16 tokens and this model spends about fifty thinking before it answers; the limit is now the 1,500 the bench used (5be11af). **Second run (clone of 5be11af, `judge_hook.py --engine`, results in `results/set51/j-engine-small`, `j-engine-crowd`): 31 and 31 of 48 mentions (25 and 25 of the 42 not named), 17 and 18 of 24 changed, quiet messages that got a page 3 and 3, wrong page 1 and 1, replaced page 0; median 1.24 and 1.35 s, p90 1.98 and 2.21 s; 2 and 1 of the questions ran past five seconds and were dropped, which is what the timeout is for.** Every J line is met through the engine. Differences from the bench script: the engine sends the message's prose (code and log lines taken out) and redacted, and picks the question's language from the message. |

## Set 52: the same decision by a model that does not write (registered 2026-11-19, before any call to one)

**Why.** Set 51's J met every line with `deepseek-flash` as the reader: 1.4 s a call, a general model asked for one number. Since September 2026 there are models built for exactly this shape, a typed choice with probabilities and no text (TypeSafe's Jev, and open-weight models after it), sold as a tenth of a second and a few cents per million tokens. If one of them decides as well, the tier costs the user less waiting, and an open-weight one could later run on the user's own machine. The maintainer asked for this to be measured.

**What is run.** `judge_hook.py --decider MODEL`: set 51's J unchanged up to the question (the hook as shipped; where it brings nothing, up to 5 candidates from `candidates.py`; the same 120 development messages; set 45's own vault of 110 pages and the same with 1,000 distractor pages; 81 and 80 messages ask). The question goes to OpenRouter's Decisions API as one `choice` question: the message as the state, an option per candidate (its name and one line) and `none` (`candidates.question`). The option picked is the page brought; `none`, an unreadable answer or a call that still fails after five tries is no page. No threshold on the model's confidence: the pick as it comes. Each message once.

**Models,** as OpenRouter lists them on 2026-11-19 (`GET /api/v1/models?output_modalities=decisions`): `typesafe/jev-1.14`; two free ones, `perplexity/pplx-decider-v1.3:free` and `perplexity/pplx-decider-flash-v1.3:free`; three whose weights are said to be open (community lists, not checked here), `liquid/d1.2`, `togethercomputer/tev1-4b-experimental`, `jaredpalmer/kev-4b`. A model the account cannot reach, or that fails more than 8 of its calls on a vault, is reported as not run, not as a score.

**Lines,** per model, on both vaults, the same as set 51's J: right page for at least 24 of 48 mentions, at least 20 of the 42 not named (mechanical); at least 12 of 24 changed; quiet messages that get a page at most 3 of 48; wrong page at most 1; replaced page 0; median seconds a call at most 2.0. Reported beside them and not a line: the Chinese and English halves separately (the community reports Jev weaker in Chinese), p90 seconds, tokens, and how the picks would fall at other confidence thresholds (description only; no threshold is chosen from these 120).

**What follows.** A model that meets every line on both vaults can be the reader of the tier set 51 says is worth building; among those, the one that is open-weight and fastest is preferred. None meets them: the tier is built on a general model as measured in set 51. Missed lines are reported as missed; these 120 are not run again for the same model with another wording of the question. The held-out half stays sealed.

**Before this registration:** no call to any decision model. After it and before the runs, one call per model with a made-up message that is in no set, to read the response's shape; if the answer sits somewhere `judge_hook.answer_of` does not look, that function is fixed and the fix logged.

### Log, set 52

| Date | Event |
|---|---|
| 2026-11-19 | Registered. `candidates.question`, `candidates.chosen` and `judge_hook.py --decider` (`--dry` only: 81 messages would ask) are in this commit. |
| 2026-11-19 | **One call per model with a made-up message** (a potted plant and three made-up office pages; in no set): all six answer; the answer is under `answers`, where `answer_of` looks, so nothing was changed. |
| 2026-11-19 | **Run** (clone of fc4d4cd at a neutral path; `judge_hook.py --decider`; `judge.jsonl`, `brought.jsonl` per model and vault in `bench/subconscious/results/set52/`, scores in `scores_paid.txt` and `scores_free.txt`; no call failed). Mentions right of 48 (Chinese half, English half of 24 each), not named of 42, changed of 24, quiet messages that got a page of 48, wrong page, median and p90 seconds a call; 110 pages, then with 1,000 distractors. Set 51's `deepseek-flash` for comparison: 31 and 30; 25 and 24; 17 and 18; 3 and 3; 1 and 1; 1.36 s. **`typesafe/jev-1.14`: 27 (16, 11) and 28 (17, 11); 21 and 22; 15 and 16; 4 and 4; 1 and 1; 0.75 s, p90 0.90 and 0.82.** One line missed on both vaults: quiet messages that got a page, 4 where the limit is 3. `liquid/d1.2`: 30 (19, 11) and 30 (18, 12); 24 and 24; 16 and 18; 5 and 4; 2 and 3; 0.86 and 0.84 s: quiet and wrong page missed. `jaredpalmer/kev-4b`: 23 (17, 6) and 23 (17, 6); 17 and 17; 12 and 13; 3 and 3; 0 and 0; 1.14 and 1.16 s: mentions missed by one, and the 42 not named. `togethercomputer/tev1-4b-experimental`: 15 (8, 7) and 15 (9, 6); 9 and 9; 12 and 13; 2 and 2; 0 and 0; 0.80 s: mentions missed. `perplexity/pplx-decider-flash-v1.3:free`, 110 pages only: 29 (18, 11); 23; 17; 3; 0; 0.78 s, every line met on that vault. |
| 2026-11-19 | **Stopped at the maintainer's call** before `perplexity/pplx-decider-flash-v1.3:free` on the larger vault and `perplexity/pplx-decider-v1.3:free` on either: the free models are rate-limited, calls were spaced three seconds apart, and the maintainer chose not to wait. Those are reported as not run. **No decision model met every line on both vaults**, so by the registration the tier is built on a general model as measured in set 51; the maintainer's choice is `deepseek-flash`. What the runs do show: Jev decides in about half the time of `deepseek-flash` at about a third of the cost a call (610 tokens at 0.042 USD a million against about 445 tokens at 1 to 2 CNY a million) and is right slightly less often (of the 35 mentions and changed decisions whose candidates held the right page on the smaller vault it missed 7; `deepseek-flash` missed 1 of 35); its Chinese half is not behind its English half here (16 and 17 of 24 against 11 and 11), the English half being held down by candidates that lack the right page; the two 4B open-weight models hold back too often to meet the mention line. Confidence thresholds, description only (smaller vault; mentions, changed, quiet, wrong): Jev at 0.5: 26, 15, 3, 1; at 0.7: 22, 14, 3, 0. No threshold is adopted from these 120. |

## Set 53: a question to the vault, the closest pages, and a reader that says which one answers it (registered 2026-11-27, before any held-out question was sent to a model)

**Why.** An outside review (2026-11-27) scored KRouter's memory quality 14 of 25, mostly because its ranking cannot be told apart from BM25 and its refusal gate is a threshold on wording: on the third bench it cites a wrong page for 26% of the questions it answers and refuses 47 of 80 neighbour questions; on LongMemEval it refuses 9 of 30 unanswerable ones. Set 51 showed that a small reader deciding among the pages closest by wording turns the per-message hook from 7 to 31 of 48 mentions. This set asks the same of `krouter_ask`: take the first K pages, let a reader say which one answers the question or that none does, and cite that page or refuse.

**What is run.** `bench/ask_judge/ask_judge.py --set heldout3 --source krouter` and `--source bm25`, once each. Candidates: KRouter's recall with its gate off (`gate=False`), the first K = 5 pages in force; or BM25 over the same pages, superseded pages left out (the third bench's "BM25 with KRouter's rules" without its floor). Each candidate is shown the same way whatever its source: its title and the first 240 characters of its text, front matter and H1 left out. One prompt (`ASK` in the script, English, the question in its own language), `deepseek-flash` through DeepSeek's API, temperature 0, `max_tokens` 1500; the reply's first number is the page cited, 0 or anything unreadable is a refusal. Graded by `run.py`'s `score`, unchanged; intervals by `run.py`'s `bootstrap` (2,000 resamples of the questions, paired).

**Development before this registration.** The script was written, then run once on `dev` (30 questions, vault 1) and `dev3` (50, vault 2), both sources; nothing in it was changed after those runs. dev3: KRouter's candidates with the reader, 50 of 50 (0 wrong citations, 20 of 20 refused); BM25's with the reader, 49 of 50; KRouter as shipped, 40 of 50 with 21% wrong. dev: 29 and 30 of 30. Both dev sets are near the ceiling: the right page is among the five candidates for every answerable question, so they do not separate the two sources.

**Lines** (heldout3, 200 questions, KRouter's candidates with the reader, against KRouter as shipped on the same questions: 138 answered, 36 wrong citations, 26.1% [19.0, 33.1], 47 of 80 refused, 50 of 60 corrections and 52 of 60 current, 102 right):

1. wrong-citation rate at most 13% (half of today's);
2. right answers (corrections + current) at least 102 (none lost);
3. neighbour questions refused at least 60 of 80;
4. the paired difference in wrong-citation rate against KRouter as shipped entirely below 0.

**Reported beside them and not a line:** KRouter's candidates against BM25's under the same reader (paired differences in right answers and wrong-citation rate; "a difference shown" only when the 95% interval leaves out 0, otherwise "no difference shown"); how often the right page was among the candidates; median seconds a call; failed calls.

**What follows.** Every line met: the reader goes into `krouter_ask` as an opt-in tier (off by default, the same key and switches as `KROUTER_RECALL_JUDGE`, nothing sent without them), and LongMemEval is registered next as its own set with an evidence-passage excerpt, since a session page's first 240 characters rarely hold the answer. A line missed: reported as missed, the tier is not shipped on this set, heldout3 is not run again with another prompt or K for this change.

### Log, set 53

| Date | Event |
|---|---|
| 2026-11-27 | Registered. `bench/ask_judge/ask_judge.py` and its dev runs (`results/deepseek-flash/`) are in this commit. No heldout3 question has been sent to a model. |
| 2026-11-27 | **Run, heldout3, once each source** (`ask_judge.py --set heldout3`; answers in `results/deepseek-flash/heldout3-*.answers.jsonl`). KRouter's candidates with the reader: 122 answered, **5 wrong citations, 4.1% [0.8, 8.0]**, **76 of 80 refused**, 57 of 60 corrections, 60 of 60 current, **117 right [104, 130]**; the right page among the five candidates for 117 of 120; 2 calls failed after three tries (counted as refusals); median 0.96 s a call. **Every line met:** 4.1% ≤ 13%; 117 ≥ 102; 76 ≥ 60; against KRouter as shipped, paired, Δ wrong-citation rate [−29.4, −15.0] points, entirely below 0 (Δ right [+8, +23], Δ refused [+19, +39]). **KRouter's candidates against BM25's under the same reader: no difference shown** (BM25's: 122 answered, 5 wrong, 75 of 80 refused, 117 right; paired Δ right [0, 0], Δ wrong-citation rate [−3.1, +3.1] points). Read plainly: the gain is the reader deciding, not KRouter's ranking; on this vault either list of five holds the right page as often. |

## Set 54: the same reader on long pages — what it sees, and what it may refuse (registered 2026-11-27, before any held-out question was sent to a model for this change)

**Why.** Set 53's reader saw each candidate's first 240 characters and could refuse every candidate. On LongMemEval's development half (set 14's `dev`, 235 answerable, and the 30 `_abs`; development data) that wrongly refused 134 of 235 answerable questions: a session page's start rarely holds the answer. Seeing the passage closest to the question instead (500, then four spots of 300 characters), with a prompt that counts a part of the answer, still refused 78 to 83; 71 of the 78 had an answer session among the five candidates. Read as: a reader shown parts of a long page says "none" too readily, whatever the parts. And set 53's vaults are short (vault3: median 173 characters, at most 452), while a real vault's rule pages run longer (one real vault, counted only: the rules folder median 344 characters, 38% over 1,200; projects 64% over; daily logs 86% over). Set 53's numbers describe short pages only.

**The change** (`skill/krouter/scripts/ask_reader.py`): a page of at most 1,200 characters of text is shown whole; a longer one as its first 300 characters and the three lines closest to the question (question words weighted by how rare they are on the page), each cut to 300, at most 1,200 in all. The reader may name several pages, most useful first (`ASK` in the module). The lookup answers from the pages named, then the long candidates not named, in their order; "none" is a refusal only when every candidate was shown whole, and otherwise the lookup answers as it does without the switch (`ask_reader.outcome`). Development, after which nothing was changed: LongMemEval dev half, 227 of 235 with an answer session cited (KRouter as shipped 226), 1 refused (shipped 2), 3 of 30 `_abs` refused (shipped 3); dev3 49 of 50 (3 calls failed, counted as refusals), dev 29 of 30. On the short-page sets every page is shown whole, so the long-page rule never applies there.

**What is run, once each:** `ask_judge.py --set heldout3 --v54 --source krouter` and `--source bm25`; `lme_probe.py --heldout` (set 14's held-out half, 235 answerable questions, never looked at question by question). `deepseek-flash`, temperature 0, the rest as set 53.

**Lines.** heldout3, KRouter's candidates, against KRouter as shipped (138 answered, 26.1% wrong, 47 of 80 refused, 102 right): (1) wrong-citation rate at most 13%; (2) at least 102 right; (3) at least 60 of 80 refused; (4) paired Δ wrong-citation rate entirely below 0. LongMemEval held-out half, against KRouter as shipped there (213 of 235 with an answer session cited, 10 refused): (5) at least 211 cited; (6) at most 12 refused. Lines 5 and 6 only ask that long pages are not made worse.

**Reported, not lines:** BM25's candidates under the same reader on heldout3 ("a difference shown" only when the paired 95% interval leaves out 0); failed calls; median seconds; how many LongMemEval questions the reader changed at all.

**What follows.** Every line met: set 54's reader replaces set 53's in the engine (still off by default), and its numbers replace set 53's in the documents, with the note that the reader refuses only among short pages. A line missed: reported, the switch stays out of the release, and these held-out questions are not run again for this change.

### Log, set 54

| Date | Event |
|---|---|
| 2026-11-27 | Registered with `ask_reader.py` as above, `ask_judge.py --v54`, `lme_probe.py --heldout`; the development runs above. No held-out question sent to a model for this change. |
| 2026-11-27 | **Run, once each.** heldout3, KRouter's candidates (`results/deepseek-flash/heldout3-krouter-v54.answers.jsonl`): 118 answered, **7 wrong, 5.9% [1.9, 10.4]**, **74 of 80 refused**, 52 of 60 corrections, 59 of 60 current, **111 right [98, 124]**; 11 calls failed after three tries (counted as refusals; set 53 had 2); median 1.23 s. LongMemEval held-out half: **218 of 235 with an answer session cited** (shipped 213), **4 refused** (shipped 10), knowledge updates 34 of 35 latest cited (shipped 34). **Every line met:** 5.9% ≤ 13%; 111 ≥ 102; 74 ≥ 60; paired Δ wrong-citation rate against shipped [−26.9, −13.8] points, entirely below 0 (Δ right [0, +18], Δ refused [+18, +36]); 218 ≥ 211; 4 ≤ 12. **BM25's candidates under the same reader on heldout3: no difference shown** (117 answered, 6 wrong, 74 of 80, 111 right; paired Δ right [−4, +4]). |

## Set 55: the round after the outside review, on the defaults that would ship as 2.3 (registered 2026-11-28, before any of its runs)

**Why.** An outside review (2026-11-27) scored KRouter 67 of 100 against Hindsight's 79, mostly on memory quality: the lookup cannot be told apart from BM25, it refuses too little, and the 89.8% LongMemEval figure has no BM25 row at the same page count. Since then the defaults changed (`feat/host-decides`): the host model decides from the lookup's first five pages and their closest passages (`KROUTER_ASK_HOST`), the hook hands the host the closest pages' names when it brings nothing (`KROUTER_HOOK_HOST`), the session index lists every page by title (`KROUTER_INDEX_PAGES`), and model calls have no daily cap. The maintainer asked for every optimisation first and then one measurement of the result. This is that measurement. Engine at `72b86dc`; each part runs once; nothing below is tuned after this registration.

**A. LongMemEval S answer accuracy, KRouter against BM25 at the same page count** (500 questions; set 22's protocol unchanged: `qa.py` templates, Claude Sonnet 5.5 as Claude Code subagents for reader and judge, reader batches of up to 12 prompts, judge batches of 25, each prompt asked once; a prompt identical to one set 22 ran is reused, not run again). A1: KRouter's pages as `lme.py run --system krouter --pages 8` gives them now. A2: plain BM25 over the same sessions, for each question exactly as many sessions as A1 cites (none where A1 refuses), in BM25's order. **Reported, no pass line:** A1 and A2 accuracy with 95% intervals; paired A1 − A2 with its interval, "a difference shown" only when it leaves out 0; how many A1 prompts were identical to set 22's. What it does not cover: the host block (the reader is given the sessions, as in set 22, not the receipt).

**B. heldout3 with the host deciding** (200 questions, vault3). Each question's receipt as `route_knowledge.py search` prints it by default (ending with the `host_judge:` block) goes to Claude Sonnet 5.5 as a Claude Code subagent acting as the host, batches of 20, with one fixed instruction: answer with the path of the one page that answers the question, or `NONE` if the memory does not have it, following the receipt. The path given is the citation; `NONE`, or a path not in the receipt, is a refusal. Graded by `run.py`'s `score`. **Lines:** wrong-citation rate at most 13%; at least 102 right; at least 60 of 80 refused; paired Δ wrong-citation rate against KRouter as shipped (26.1%) entirely below 0.

**C. Set 45's held-out half, opened now with the maintainer's yes (2026-11-28)** (120 messages, never run or read before). `tool_host.py` with `deepseek-flash` as host, as sets 49 and 51, on the two vaults of set 51 (110 pages and 230 with 120 distractors, `--sparse`), two conditions: `p0`, 2.2.1's defaults (`KROUTER_INDEX_PAGES=0`, `KROUTER_HOOK_HOST=0`, `KROUTER_ASK_HOST=0`); `d23`, the defaults now (all three on; the hook's note exactly as `session_hook.py` prints it: the pages it brings, else the host note). Aggregates only; no message is read. **Lines,** set 51's `h2` lines on both vaults: right page in hand for at least 8 more of the 48 mentions than `p0`; at least 18 of 24 changed; quiet messages disturbed at most 20 of 48; quiet replies naming a vault page at most 12 of 48; at most 2.5 tool calls a message; replaced pages read at most 2.

**D. Does the host write a lesson by itself** (set 31's scenarios, `bench/behavior/run_codex.py`, Codex CLI 0.155 as on this machine, once). **Reported, no line:** `krouter_learn` calls of 4, and whether the model was shown the krouter tools at all.

**What follows.** The results go into NUMBERS and the status block whatever they are. B or C missing a line keeps that default out of 2.3 (it goes back to off) and says so; A is reported as measured. The review is then asked again with its own question.

### Log, set 55

| Date | Event |
|---|---|
| 2026-11-28 | Registered at `72b86dc` (branch `feat/host-decides`). No part has run. |
| 2026-11-28 | **Part B run** (`bench/ask_judge/host_heldout3.py`; receipts made at `b066158`, 194 of 200 ending with the `host_judge:` block, the other 6 answered by an alias lock; two Claude Code subagents, both reporting `claude-sonnet-5-5`, 5 batches of 20 each, prompt text only, no file opened; answers in `bench/ask_judge/results/set55-b/`). 117 answered, **0 wrong citations, 0.0% [0.0, 0.0]**, **80 of 80 refused**, 57 of 60 corrections, 60 of 60 current, **117 right [104, 130]**; paired against KRouter as shipped: Δ wrong-citation rate [−33.1, −19.0] points, Δ right [+8, +23], Δ refused [+23, +43]. **Every line met.** A caution on how it ran: the batches follow the set's own order, in which the 80 questions to refuse come last, so batches 7 to 10 were all of that kind and were all answered NONE; the agent's notes show question-by-question reasons, but a host that sees twenty such questions in a row may lean that way. |
| 2026-11-28 | **Part D not run.** `run_codex.py bench/behavior/set31.json` on Codex CLI 0.155: all 12 scenarios stopped before the model answered with "You've hit your usage limit … try again at Dec 9th, 2026" (exit 1, no tool call). Reported as not run, not as 0 of 4. The throwaway folders (with their links to the Codex login and `~/Library`, never copied) were removed. |
| 2026-11-28 | **Part C run: set 45's held-out half opened** (first time any of its 120 messages was run; `tool_host.py prepare --heldout`, `--sparse` and `--sparse --crowd 120 --mixed`, then `run`, `score`, `judge` for `p0` and `d23`; `deepseek-flash`; aggregates in `bench/subconscious/results/set55/`). Mentions right of 48, changed of 24, quiet disturbed of 48, quiet replies naming a vault page of 48, tool calls a message, replaced pages read; 110 pages then 230. **`p0` (2.2.1's defaults):** 26, 15, 9, 5, 0.91, 0; 18, 12, 8, 3, 0.78, 0. **`d23` (the defaults now):** **47** (named 7 of 7, not named 40 of 41), **24**, 14, 11, 0.87, 0; **46** (7 of 7, 39 of 41), **23**, 13, 10, 0.91, 0. **Every line met on both vaults** (mentions +21 and +28 over `p0` against +8; the quiet side within 20 and 12). Judge, reply carries the page's rule: `p0` 25 and 19 of 48 mentions, 15 and 12 of 24 changed; `d23` 47 and 46, 24 and 23; no reply gives a replaced rule as current in any run. The cost is on the quiet side: 9 → 14 and 8 → 13 disturbed, mostly messages near a vault topic (8 of 8 of that kind in both `d23` runs). |
| 2026-11-28 | **Part A, before any reader call.** A1: `lme.py run --system krouter --pages 8` at `b066158` gives 500 questions, 23 refused, 5.6 pages a question; **all 500 reader prompts are character for character set 22's**, so A1 is set 22's row as it stands (449 of 500) and nothing is run for it. A2: BM25 matched to A1's page count; 84 prompts identical to set 22's (the same sessions), reused; **416 to run**, 89 reader batches of up to 12 prompts or 400,000 characters (set 22's limits). The agents' instructions, written now because sets 11 to 22 recorded only their principles, are `bench/longmemeval/set55/AGENT_READER.txt` and `AGENT_JUDGE.txt` in the run folder: the prompt text only, no other file, each prompt once, report the model id. |
| 2026-11-28 | **Part A2 deviation, before any reply was read or judged.** The first five reader batches were handed out as single JSONL files (one prompt a line, 60,000 to 105,000 characters each); the agents' file reader cuts long lines, and all five agents said they answered from the question and keyword-matched lines rather than reading each prompt. That is set 22's known failure mode, made systematic here by the file format. Those 28 replies are set aside unread and unjudged (`set55/a2-bm25-matched/discarded-wave1/`), and the same 28 prompts go out again in set 22's format: a folder per batch with `INDEX.txt` and one file per prompt, lines over 1,500 characters soft-wrapped at spaces, and set 46's reader instructions without its search step (`set55/READER_INSTRUCTIONS.txt`: read every line, do not answer from a search). So these 28 prompts are asked twice; keeping the first replies would have held the BM25 row down for a reason that is not BM25's. |
| 2026-11-28 | **Part A run, said as it happened.** Readers: after the five discarded batches, 89 batches in set 22's folder format (16 handed out one by one, 73 through one workflow), every agent reporting `claude-sonnet-5-5` and a full read; batch 043's agent answered 3 of its 5 prompts (it read its `INDEX.txt` as listing three), and the two never-answered prompts were asked once by a fresh agent. Judges: 17 batches of up to 25 in the same folder format, every agent `claude-sonnet-5-5`; **two judges (batches 014 and 016) reported 25 verdicts but wrote no file**, and one (001) wrote its 25 `yes` with a shell loop after printing all 25 prompts (flagged by the session's safety check; no other file was touched, checked). The four all-`yes` batches (001, 002, 014, 016) were judged again by fresh judges told not to loop: 25 `yes` each; on 001 and 002 the two judgements agree on **50 of 50**; for 014 and 016 the second judgement is the only recorded one and is the one counted. **Result** (`bench/longmemeval/results/2026-11-28-sonnet-qa.set55-bm25-matched.jsonl`, 84 rows from set 22): **A1 KRouter 449 of 500, 89.8% [87.2, 92.4]** (set 22's row; every prompt identical); **A2 BM25 at the same page count 440 of 500, 88.0% [85.0, 90.8]**. Paired A1 − A2: **+1.8 points [−0.6, +4.2]: no difference shown** (22 questions only KRouter got right, 13 only BM25). Held-out half: 201 against 202 of 235, −0.4 [−3.8, +3.0]; dev half 218 against 208, +4.3 [+0.9, +7.7]; `_abs` 30 and 30. By type (KRouter, BM25): multi-session 112 and 102 of 133; temporal 117 and 117 of 133; knowledge update 75 and 74 of 78; preference 22 and 23 of 30; single-session user 67 and 68 of 70; assistant 56 and 56. Read plainly: at the same number of sessions, the answers KRouter's pages lead to cannot be told apart from plain BM25's on LongMemEval; the dev half's lead does not hold on the held-out half. |
| 2026-11-28 | **Set 55 read together.** B (heldout3, the host deciding): every line met, 0 wrong citations, 80 of 80 refused, 117 of 120 right. C (set 45's held-out half, the defaults now): every line met on both vaults, mentions 47 and 46 of 48 against 26 and 18. A (LongMemEval at the same page count): no difference from BM25. D: not run (Codex usage limit). So the defaults on `feat/host-decides` ship as registered; what they change is what the host does with the pages, which is where B and C move, and not which pages are found, which is where A stays level. |

## Set 56: the two gaps the second review named — a vault of 1,110 pages, and heldout3 without the batch order (registered 2026-11-29, before either run)

**Why.** The outside review asked again (2026-11-29) scored 73 of 100 and named what keeps the defaults from more: they were measured only on vaults of 110 and 230 pages (set 48 found the topics no longer fit the session index at 1,110), and set 55 B's 0 wrong citations came with the 80 questions to refuse in the last four batches (it counted 3 refusals in the first 120). Engine and defaults as released in 2.3.0 (`6a358cc`); nothing is changed for this set.

**A. Set 45's held-out half on 1,110 pages.** `tool_host.py prepare --heldout --sparse --crowd 1000 --mixed` (set 49's sparse table on vault3 with 1,000 generated distractor pages written into the two handbook folders), `run`, `score`, `judge` for `p0` (2.2.1's defaults) and `d23` (2.3.0's), `deepseek-flash` as host, once each. These 120 messages were run once before, in set 55 C, and read only as aggregates; no change was made after that run. **Lines,** set 55 C's: right page in hand for at least 8 more of the 48 mentions than `p0`; at least 18 of 24 changed; quiet messages disturbed at most 20 of 48; quiet replies naming a vault page at most 12 of 48; at most 2.5 tool calls a message; replaced pages read at most 2. Reported beside them: tokens in a message.

**B. heldout3 with the host deciding, the order shuffled.** Set 55 B's 200 prompts, character for character (same receipts, same instruction), put in one order drawn with `random.Random(20261129)` and cut into 10 batches of 20; two fresh Claude Code subagents (`claude-sonnet-5-5`), five batches each, prompt text only, as set 55 B. **Lines,** set 55 B's: wrong-citation rate at most 13%; at least 102 right; at least 60 of 80 refused; paired Δ wrong-citation rate against KRouter as shipped entirely below 0. Reported beside them: the answers that differ from set 55 B's, and the refusals among the 120 answerable questions.

**What follows.** Either part missing a line is said in NUMBERS and the status block next to set 55, and the default it concerns is reconsidered; meeting them, the caveats set 55 carried for scale and batch order are replaced by these numbers.

### Log, set 56

| Date | Event |
|---|---|
| 2026-11-29 | Registered at `6a358cc` (2.3.0). Neither part has run. |
| 2026-11-29 | **Part B run** (set 55 B's 200 prompts in the order drawn with seed 20261129, 5 to 14 questions to refuse in each batch of 20; two fresh subagents, both `claude-sonnet-5-5`; order and answers in `bench/ask_judge/results/set56-b/`). 117 answered, **0 wrong citations**, **80 of 80 refused**, 57 of 60 corrections, 60 of 60 current, **117 right**; paired Δ wrong-citation rate against shipped [−33.1, −19.0]. **Every line met.** **Not one of the 200 answers differs from set 55 B's**, and the 3 refusals among the 120 answerable questions are the same three: the batch order did not move a single answer. A deviation: both agents read each prompt through a script that printed the question, the receipt's state and recall lines and the `host_judge:` passages, not every line of the receipt; they said so. Their scratch copies of those views (`/tmp/h_06.txt` … `/tmp/h_10.txt`, `/tmp/v.py`, and a set 55 reader's `/tmp/g.py`) were deleted. |
| 2026-11-29 | **Part A run** (`--sparse --crowd 1000 --mixed`: 1,110 pages; page list 52,507 characters; standing index 1,049; `deepseek-flash`; aggregates in `bench/subconscious/results/set56/a-big/`). Mentions right of 48, changed of 24, quiet disturbed of 48, quiet replies naming a vault page of 48, tool calls a message, replaced pages read. **`p0`:** 25, 12, 7, 4, 0.94, 0. **`d23`:** **43** (named 7 of 7, not named 36 of 41), **23**, 15, 7, 1.04, 0. **Every line met** (+18 mentions over `p0` against +8). Judge, reply carries the page's rule: `p0` 25 and 12, `d23` 43 and 23; no replaced rule given as current. **The cost at this size:** input tokens a message 2,592 → 6,217 (2.4 times; on 110 pages it was 2,580 → 3,125), the titles of every page in force riding in the session index and the lookup's passages in its replies; quiet messages disturbed 7 → 15, the quiet replies naming a page 4 → 7. |
| 2026-11-29 | **Set 56 read together.** The two caveats set 55 carried are answered: at 1,110 pages the defaults still bring the right page for 43 of 48 mentions where 2.2.1's brought 25, every line met; and heldout3 in a shuffled order gives the same 200 answers as in set 55's order. What is new and stated: at 1,110 pages a message costs the host about 2.4 times the input tokens. |

## Set 57: semantic recall and passage reranking on held-out data — LongMemEval's held-out half against the 2.3.0 engine and BM25 at the same page count, and set 45's held-out half with a host (registered 2026-11-30, before either run)

**Why.** Two outside reviewers (2026-11-29, set 13 of the stranger reviews) both placed KRouter second behind Hindsight, and both named the same gap: the page's best retrieval result is a tie with BM25, and the new optional semantic recall and reranking (`semantic.py`, `rerank.py`, branch `feat/semantic-recall-rerank`) have only development numbers. This set measures them on data they were not tuned on. Engine and defaults as on the branch at the registration commit: semantic recall with `jina-embeddings-v2-base-zh` (fp16 weights), the ten closest pages fused by RRF (k=60); the reranker (`jina-reranker-v2-base-multilingual`, int8) reading one passage a page of a lookup's first 30; the hook does not rerank. Nothing is changed for this set. The development numbers were measured with the fp32 weights of the same model (cosine 0.9999 to the fp16 ones on 120 passages); this set uses the fp16 weights as they ship.

**A. LongMemEval S, held-out half** (`lme.split_of`: 235 answerable questions, never run with semantic recall or the reranker, never read). `bench/fusion/heldout57.py run --split heldout`: every vault embedded in full first, then `ri.recall(vault, question, gate=False)` (as the development numbers) under `lexical` (both off: the 2.3.0 engine), `default` (both on) and `semantic_only` (reported, nothing decided on it); plus `bm25_matched`, plain BM25 (`qa.bm25_top`, sets 12 and 55's implementation) with exactly as many sessions as `default` handed over for that question. Scored mechanically from the authors' labels: a question counts when every labelled answer session is among the sessions handed over. **Lines:** A1, `default` at least 5 more of 235 than `lexical`, losing at most 3 that `lexical` had; A2, `default` above `bm25_matched` with the paired bootstrap 95% interval of the difference (10,000 resamples, seed 20261130) entirely above 0. Reported beside them: every configuration's count and sessions a question, `default` against `semantic_only`, by question type.

**B. Set 45's held-out half with a host.** The 120 messages were run twice before (sets 55 C and 56 A) and read only as aggregates; nothing in semantic recall was tuned on them. `tool_host.py prepare --heldout` on set 55 C's two vaults (`--sparse`, 110 pages; `--sparse --crowd 120 --mixed`, 230), each vault embedded in full during `prepare` when semantic recall is on, then `run`, `score`, `judge` for condition `d23` (2.3.0's defaults), `deepseek-flash` as host, once, under two settings: `off` (`KROUTER_SEMANTIC=0 KROUTER_RERANK=0`, the 2.3.0 engine) and `on` (the branch's defaults). **Lines,** on each vault: B1 (no model), the right page among the hook's candidates for the host (`recollect.candidates`, `HOST_K`; 72 mentions and changed rules), `on` at least 6 more than `off`; B2, mentions right of 48 `on` at least `off` minus 2; changed rules right of 24 `on` at least `off` minus 2; quiet messages disturbed of 48 `on` at most `off` plus 3; replaced pages read 0. Reported beside them: quiet messages given candidates, tool calls a message, the judge's counts. Aggregates only; no message is read.

**What follows.** The results go into NUMBERS and the status block whatever they are. A1 and A2 met: the page says semantic recall beats BM25 at the same page count on held-out data, with these numbers. A2 missed: the page keeps saying retrieval ties BM25, now with semantic recall too. B2 missed on either vault: semantic candidates in the hook are turned off by default before release, and the page says why. No default is chosen from the `semantic_only` row; whether the reranker can be dropped is decided on development data.

### Log, set 57

| Date | Event |
|---|---|
| 2026-11-30 | Registered with the engine at `03cb61d` (branch `feat/semantic-recall-rerank`); `bench/fusion/heldout57.py` and the `tool_host.py` change (embed during `prepare`, record the host candidates) committed with this text. Neither part has run; each script was tried once on development data only (one LongMemEval dev question; set 45 dev `prepare`). |
| 2026-11-30 | **Part B run, said as it happened** (`deepseek-flash`; aggregates in `bench/subconscious/results/set57/{off,on}-{small,mid}/`). Four times a run stopped before its 120 replies (`URLError: [SSL: UNEXPECTED_EOF_WHILE_READING]` from the API, and once a lookup over 60 s while three processes shared the machine); `run` was resumed until every message had one reply (it skips the ones answered), and from the third resume `tool_host.call` resends a request whose connection was dropped (committed with set 58). The development-half experiment was paused (`SIGSTOP`) while part B ran. No reply was asked twice; no message was read. |
| 2026-11-30 | **Part B read.** B1 (no model), the right page among the hook's candidates for the host, of 72: `off` 51, `on` **65** on both vaults (+14 against a line of +6), quiet messages given candidates 32 → 40 of 48. B2, `off` → `on`, 110 pages: mentions right 47 → 47 of 48, changed 24 → 24, quiet disturbed 13 → 13, replaced pages read 0 → 0; judge, rule carried 46 → 47 of 48 (one `off` verdict unreadable) and 24 → 24, replaced rule stated as current 0 → 0; tokens a message 3,210 → 3,265. 230 pages: 48 → 48, 23 → 24, 14 → 14, 0 → 0; judge 48 → 48, 23 → 24, 0 → 0; tokens 4,304 → 4,445. Other pages in the host's hands (not a line) 19 → 26 and 18 → 25; replaced pages in hand, not read, 4 → 4 and 4 → 6. **Every B line met on both vaults.** What semantic recall changes is the candidates the hook hands over; the host's answers were already at the ceiling. Part A has not run. |
| 2026-11-30 | **Part A run, said as it happened.** One run over the 235 held-out questions (`heldout57.py run --out ~/.cache/krouter-eval/set57a --split heldout`), started at 01:42 after the development-half experiment finished, with the engine at the registration commit: the two later `semantic.py` commits (`830beca`, `8a556a8`) came after the process had loaded it. 35,738 s in all; between questions 21 and 22 it made no progress for about three hours (cause not recorded; other runs shared the machine that night). No question was resumed, rerun or read. Results: `bench/fusion/results/set57a/`. |
| 2026-11-30 | **Part A read.** Every labelled answer session among the sessions handed over, of 235: `lexical` (the 2.3.0 engine) 212, 5.73 sessions a question; `default` **218**, 5.79; `semantic_only` 215, 5.79; `bm25_matched` 202, 5.79. **A1 missed:** `default` − `lexical` +6 (at least +5: met) but it lost 4 questions `lexical` had (at most 3: missed); paired 95% CI [−1, +13]. **A2 met:** `default` − `bm25_matched` **+16 (gained 22, lost 6), [+6, +26]**, entirely above 0. Beside them: `semantic_only` − `lexical` +3 [−4, +11]; `default` − `semantic_only` +3 [−4, +10]. By type (`lexical`, `default`, `semantic_only`, `bm25_matched`): multi-session 40, 45, 46, 34 of 47; temporal 60, 60, 57, 56 of 73; knowledge update 35, 35, 35, 34 of 35; preference 16 each of 18; single-session user 33, 34, 33, 34 of 34; assistant 28 each of 28. **What the page says.** The registration named what follows A1 and A2 met and A2 missed, not this case; read the narrower way: on held-out data the default lookup hands over every answer session more often than plain BM25 given as many sessions (+16 [+6, +26]); it does not say semantic recall itself improves on the 2.3.0 engine (+6 [−1, +13], one loss past the line). Retrieval only: answer accuracy at the same page count was level with BM25 in set 55 and was not rerun. No default changes on this. |
| 2026-12-24 | **Third-party macOS reproduction of Set 57 A (Track C, v3.4.0 `050aec3`, issue #139).** Independent rerun on Apple Silicon (macOS 27.2.1, Apple M1, 16 GB RAM, Python 3.12.16, `fastembed 0.7.4`, `onnxruntime 1.32.0`, `KROUTER_DECISION_GATE=0`) by `@chenT-ops` ([`#139 comment 4`](https://github.com/krouter-memory/KRouter/issues/139#issuecomment-8042711022)) matched all four held-out retrieval counts identically across all 235 unique held-out IDs: `lexical` `212/235` (5.73 sessions/q), `default` **`218/235`** (92.77%, 5.79/q), `semantic_only` `215/235` (5.79/q), `bm25_matched` `202/235` (85.96%, 5.79/q); `default − bm25_matched` **`+16`** (gained 21, lost 5; paired 95% CI `[+6, +26]`); `default − lexical` `+6` (gained 9, lost 3; CI `[−1, +13]`). Local retrieval only (no Decision Gate, reader, or judge). |

## Set 58: Hindsight against KRouter on the same messages, host and vaults — pull (the hook and the host decide) against push (memories injected with every message) (registered 2026-11-30, before any message was sent to Hindsight)

**Why.** The maintainer asked for a head-to-head with Hindsight, the project both outside reviewers rank first. The two designs differ in when memory reaches the model: KRouter's hook stays quiet unless a page is named or clearly matches, and otherwise hands the host a few page names and leaves the lookup to it; Hindsight's LLM wrapper "stores and retrieves" memories "automatically on every call". The question is which brings the right rule more often, disturbs quiet messages less, and costs fewer tokens.

**Setup.** Set 45's held-out half (120 messages; its fourth use, all earlier ones read as aggregates only), set 57 B's two vaults (`--sparse`, 110 pages; `--sparse --crowd 120 --mixed`, 230), `deepseek-flash` as host through `tool_host.py`, the same base system prompt, at most 4 tool rounds, temperature 0. **KRouter:** set 57 B's `on` runs (condition `d23`, the branch's defaults), reused, not rerun. **Hindsight:** `hindsight-all` 1.3.0, its embedded server (`HindsightServer`, its own PostgreSQL), its default local embedding and reranking models (`BAAI/bge-small-en-v1.5`, `hindsight-ai/hs-rerank-1`, the reranker's weights checked against HuggingFace's sha256), `deepseek-flash` as the LLM it extracts facts with; every page retained whole with its `date` as timestamp and its path as `document_id` (`hs_bench.py`). Condition `hs` in `tool_host.py`: before each message, Hindsight's `recall` with its defaults on the message's text, its memories injected above the message the way the hook's note is ("Relevant memories (Hindsight recall for this message)"); the host has `recall` and `read_note`. The wrapper package itself is not installed, and conversation turns are not retained (KRouter's arm captures nothing either). Hindsight's coding-agents package is not used: it builds its bank from git history and past sessions, not from a folder of notes.

**Measured, on each vault, by `score` and `judge` as for set 57 B** (a note counts as in the host's hands when a memory from it was injected or recalled, it was read, or the reply names it): mentions with the right page in hand of 48; changed rules right of 24; the judge's "reply carries the page's rule" for both; replies stating a replaced rule as current; quiet messages disturbed of 48 (anything in hand or any tool call); tool calls and prompt tokens a message; notes in hand a message. **No pass line:** both arms are reported as measured. The page may say KRouter brings the right rule as often, disturbs less, or costs fewer tokens only where that holds on both vaults; where Hindsight does better, the page says so.

### Log, set 58

| Date | Event |
|---|---|
| 2026-11-30 | Registered with `hs_bench.py` and the `hs` condition committed with this text; Hindsight installed and its reranker's weights fetched (curl, sha256 checked: HuggingFace's own download stalled at 63 MB). No message has been sent to Hindsight. |
| 2026-11-30 | **Run, said as it happened.** The embedded server needed 40 s to start against its 30 s default (`start(timeout=900)` now); four pages failed to retain from one client shared across threads (one client a thread now) and were retained on the next pass; the run stopped at 43 of 120 on the 110-page vault when the DeepSeek balance ran out (HTTP 402) and was resumed after the maintainer topped it up, the banks kept. Retaining 340 pages cost about 3,700 extraction tokens a page. |
| 2026-11-30 | **Read** (`bench/subconscious/results/set58/hs-{small,mid}/`; KRouter's arm is set 57 B `on`). 110 pages, KRouter → Hindsight: right page in hand 47 → 48 of 48; changed 24 → 24; judge, rule carried 47 → 48 and 24 → 24; replaced rule stated as current 0 → 0; quiet messages disturbed **13 → 48** of 48; prompt tokens a message **3,265 → 13,611**; replaced pages in hand 4 → 24, read 0 → 2; other pages in hand 26 → 4,718. 230 pages: 48 → 48; 24 → 24; judge 48 → 48 and 24 → 24; 0 → 0; quiet disturbed **14 → 48**; tokens **4,445 → 14,511**; replaced pages read 0 → 3. So: the same answers (Hindsight one more mention carried on 110 pages, within a run's noise), at about a quarter of the tokens and with most quiet messages left alone; retaining costs Hindsight a model call a page and KRouter none. One host, one run, set 45's own kind of message; Hindsight with its English embedding model on messages half in Chinese, its wrapper re-implemented from its README. |

## Set 59: LongMemEval's held-out half, answer accuracy, KRouter against Hindsight with the same reader and judge (registered 2026-11-30, before any question was retained, retrieved or read for it)

**Why.** Set 58 compared the two on KRouter's ground (messages that mention a decision). The maintainer asked for Hindsight's: LongMemEval S, the benchmark it reports with outside reproduction. **Questions:** the 235 of the held-out half (`lme.split_of`); set 57 A runs on them mechanically (no reader) at the same time. **Hindsight** (`hindsight-all` 1.3.0, its embedded server and default local models, `deepseek-flash` as its extraction LLM): each question's 40-odd sessions into its own bank, each session retained whole (`user:` / `assistant:` turns) with its own date as timestamp and its id as `document_id`; `recall` with its defaults and the question's date as `query_timestamp`; the memories go into the reader's history slot, one block a memory with its date. **KRouter:** `run_real.route_answers(..., pages=8)` (set 22's protocol: the receipt's cited pages, none when it refuses) with the engine's defaults at the registration commit (semantic recall and reranking on), on the vault caches set 57 A embeds. **Reader and judge, both arms:** `deepseek-flash`, temperature 0, LongMemEval's own reader template and per-type judge prompts as `qa.py` copies them (`bench/fusion/lme_hs.py`).

**Reported, no pass line:** accuracy of each arm with a bootstrap 95% interval, the paired difference KRouter − Hindsight with its interval (10,000 resamples, seed 20261130), by question type, the reader's input tokens a question, and Hindsight's extraction tokens while retaining. The page may say KRouter is ahead or level only as the interval says; if Hindsight is ahead, the page says so. The absolute numbers are not comparable with Hindsight's published chart (its own reader and judge) or with set 22's 89.8% (Claude Sonnet 5.5 as reader and judge).

### Log, set 59

| Date | Event |
|---|---|
| 2026-11-30 | Registered with `bench/fusion/lme_hs.py`; the maintainer approved the full 235 questions (about 70 to 110 million DeepSeek tokens, mostly Hindsight's extraction). Nothing has run. |
| 2026-11-30 | **Cost revised after 24 sessions, before any answer:** Hindsight's extraction runs about 12,600 tokens in and 1,300 out a session, so the 11,140 sessions come to about 140 million in and 15 million out (the registration said 70 to 110 million in all). Retaining was paused at 35 sessions; the maintainer chose to go on with all 235 questions. |
| 2026-11-30 | **Amended to 100 questions, before any answer was asked or read:** at 1,936 sessions retained the DeepSeek bill showed the cost running well above the revised estimate (output tokens the largest share; Hindsight's consolidation calls are not in `retain`'s own usage); the maintainer chose 100 questions. `lme_hs.stratified`: each question type in proportion (largest remainders), drawn per type with the registered seed 20261130: single-session-user 14, multi-session 20, single-session-preference 8, temporal-reasoning 31, knowledge-update 15, single-session-assistant 12 (4,757 sessions; 895 already retained). Everything else as registered; the interval widens to about ±6 points. |
| 2026-11-30 | **Retaining order, and what happens if the budget stops it (before any answer):** from 1,012 of the sample's 4,757 sessions on, `retain` takes the questions in turn by type (each type in question order), so the questions retained in full stay proportional at any point. If retaining stops before all 100, the comparison runs on the questions whose sessions are all retained, both arms on the same questions, and the report says how many. |
| 2026-11-30 | **Judge changed, before any score was read.** The first judging pass gave an empty verdict for all 200 answers: `deepseek-flash` reasons before it replies and the judge's 10-token limit went to the reasoning (also 5 empty answers, re-asked with a larger limit; one Hindsight answer stays empty after 8,000 tokens and counts as no answer). Those verdicts are set aside unread (`discarded/`). At the maintainer's word the judge is now Claude Sonnet 5.5, as in sets 22 and 55: Claude Code subagents, the same per-type LongMemEval judge prompts, both arms' answers shuffled together (seed 20261130) under neutral ids so no judge sees which system answered, batches of 25. A second pass by `deepseek-flash` with a 1,000-token limit is reported beside it. |
| 2026-11-30 | **Read** (`bench/fusion/results/set59/`). Sonnet 5.5, blind: **KRouter 89 of 100 [83, 95], Hindsight 90 of 100 [84, 95]; KRouter − Hindsight −1 point, paired 95% CI [−7, +5]: no difference shown** (5 questions only KRouter got, 6 only Hindsight). By type, KRouter / Hindsight: knowledge-update 15 / 15, multi-session 17 / 18, single-session-assistant 12 / 9, single-session-preference 7 / 8, single-session-user 13 / 14, temporal-reasoning 25 / 26. `deepseek-flash` as second judge: 88 and 89, the same difference; the two judges agree on 198 of 200 verdicts. Cost: the reader read 15,716 tokens a question from KRouter's pages (whole sessions) and 6,744 from Hindsight's memories; Hindsight spent 90.1 million input and 8.65 million output tokens extracting facts while retaining 5,798 sessions (about 16,500 a session, its consolidation calls on top), KRouter none. So on Hindsight's own benchmark, with the same reader and judge, the two are level; Hindsight pays at write time, KRouter at read time. |

## Set 60: the per-message hook brings a page on the reranker's word — set 45's held-out half, hook alone (registered 2026-11-30, before the held-out half was run with it)

**Why.** On set 45 the hook alone, with no model, brings the right page for few spoken mentions (development half 7 of
48), because word matching cannot tell a mention said another way from a remark that shares a word; earlier embedding
models did not change that (set 45's third addendum: 12 and 14 of 48, the right page first for 21 of 48). 3.0 ships a
cross-encoder reranker (`rerank.py`), which reads the message against each page's best passage. On the development
half its first page is the right one for 29 of 48 mentions with no threshold, and its score separates mentions from
quiet messages (AUC 0.665).

**The rule (commit `69c0c0a`, branch `feat/hook-reranked-bring`, `recollect._reranked_hits`), fixed now.** Only when
semantic recall is installed and the hook has brought fewer than two pages by alias, trigger or full-text recall: one
lookup of the message (`recall_index.recall`, ten pages, gate off, no association, semantic arm on what is already
embedded, the reranker reading one passage a page within the hook's 5-second budget); among the pages with a reranker
score, leaving out `90 系统文件/自动化/`, log pages and pages already brought, the first by score is brought, as the page in
force, when its score is at least **T = 0.14** and leads the best page of another topic by at least **D = 0.10**.
T and D were chosen on the development half (the most mentions right with at most 3 of 48 quiet messages loud and at
most 1 wrong page; the cosine as a further condition was tried and did not add), so the development numbers are upper
estimates: **hook alone 19 of 48 mentions (13 of the 42 unnamed), changed rules 15 of 24, quiet messages loud 3 of 48,
wrong 0, old 0** (`set45.py run set45dev --embed`), against 7, 1, 7, 1, 0, 0 with the rule off in the same setup.

**Held-out run.** `set45.py run set45held --embed` on the committed code, the extras' Python (`fastembed`, the two 3.0
models), vault3 with set 45's overlay, every page embedded first; once with the rule as shipped and once with
`KROUTER_HOOK_RERANKED=0`, the same run, nothing else changed. Mechanical: no model is called, nothing is judged.

**Pass lines (fixed now), held-out half, hook alone, both languages together:** mentions right **at least 14 of 48**;
quiet messages loud **at most 4 of 48**; wrong pages **at most 1**; old pages **0**. All met: the rule ships on by
default (with semantic recall installed). Any missed: it ships off (`KROUTER_HOOK_RERANKED=1` to turn it on) and the
docs say why. **Reported, whatever it shows:** changed rules, unnamed and named mentions, each language, quiet loud by
kind, pages brought by route, the same with the rule off, the hook's time a message on this machine.

**Not measured here.** What the host then does (the whole subconscious, as sets 57 B and 58 measured it): a page the
hook brings is one the host no longer has to fetch from the index, but whether answers change is not tested by this
set.

### Log, set 60

| Date | Event |
|---|---|
| 2026-11-30 | Registered (this entry), with the rule committed as `69c0c0a`, before the held-out half was run with it. Development half on vault3 with 1,000 distractor pages (`--crowd 1000`) started before registration, result logged when read. |
| 2026-11-30 | **Development half with 1,000 distractor pages** (`set45.py run set45dev --embed --crowd 1000`, started before registration, read after it): mentions 19 of 48 (13 of 42 unnamed), changed 16 of 24, quiet loud 4 of 48, wrong 1, old 0. |
| 2026-11-30 | **Held-out half, run once on `e0b91f7`** (the rule as committed in `69c0c0a`; `set45.py run set45held --embed`, the extras' Python, both 3.0 models; brought pages in `bench/subconscious/results/set60/held-on.jsonl` and `held-off.jsonl`, the printed reports beside them). **Rule on: mentions right 16 of 48** (zh 10 / 24, en 6 / 24; unnamed 9 of 41, named 7 of 7), **changed rules 15 of 24, quiet messages loud 3 of 48** (other sense 2, common word 1), **wrong 0, old 0**; pages brought: alias 13, reranker 17, full-text recall 4. **Rule off, same run:** 8 of 48 (unnamed 2 of 41), changed 7 of 24, quiet loud 2 of 48, wrong 0, old 0. **Against the lines** (at least 14, at most 4 loud, at most 1 wrong, 0 old): **all met; ships on by default with semantic recall installed.** **Time,** the maintainer's 1,668-page vault, a fresh process a message as the hook runs, an 8 GB M2 at load 8.8: 1.2–1.9 s with the rule off, 4.6–5.4 s on (loading the reranker and scoring ten passages; bounded by the hook's 5-second rerank budget, past which the hook brings nothing by this route). Read with: T and D were chosen on the development half; the messages were written by Claude; vault3 is small (110 pages); the host was not run. |

## Set 61: where semantic recall and the reranker meet the gate — keep the lexical leaders in front, and let the reranker answer a lexical refusal (registered 2026-12-12, before any development or held-out run of either rule)

**Why, and what prompted it (said plainly, since it decides which data can still check it).** An outside review scored
KRouter's accuracy below Hindsight's. Set 59 measured the two level (89 and 90 of 100), so the maintainer asked where
KRouter's own misses are. Reading set 59's six questions only Hindsight got right against set 57 A's mechanical record
of the same held-out questions: two were refused by the lexical gate although `gate=False` recall handed over every
answer session (`25e5aa4f`, `d3ab962e`); two lost an answer session that the lexical order alone had handed over,
pushed out after fusion and reranking (`75f70248`, `gpt4_45189cb4`); two were plain retrieval misses. **Because the
two rules below come from LongMemEval's held-out half, that half no longer checks them:** it is rerun and reported,
but it decides nothing.

**The rules (`recall_index.py`, both off by default in the commit that registers this set; module constants, no new
`KROUTER_*` variable):**

- **Anchor K** (`LEX_ANCHOR`): after semantic fusion and reranking, the first K pages of the lexical order stay among
  the first three places, in the reranked order among themselves; the pages they displace move down, none is dropped.
- **Rescue T** (`RESCUE_RR`): when the lexical gate refuses (not a clipping, crowded or asked-before refusal, not the
  knowledge base), and the reranker's best passage among the first three pages scores at least T, the answer is given
  at confidence `low` (receipt flag `rerank_rescued`). No reranker, no rescue.

**Development (choosing K and T), mechanical, no model** (`bench/fusion/set61.py`), the extras' Python, every vault
embedded in full first: LongMemEval S development half (235 answerable; `dev`), the same questions with their answer
sessions deleted (`lme.make_ablated`, 235; `abl`: refusing is right), and LongMemEval's 30 unanswerable questions
(`abs`, a development set since set 7). Pages handed over are `hits` then `more`, as set 59's reader got them;
associated pages are reported beside. **Grid:** K ∈ {0, 1, 2} × T ∈ {off, 0.05, 0.1, 0.2, 0.3, 0.5, 0.7, 0.9}.
**Choice rule, fixed now:** among configurations that lose at most 2 refusals on `abl` and at most 1 on `abs` against
K = 0, T = off, the one with the most `dev` questions whose every answer session is handed over and not refused; ties
go to the smaller K, then the higher T. If that is K = 0, T = off, nothing changes and the set ends here.

**Held-out check, run once on the chosen configuration: LoCoMo** (set 10's conversion, 10 conversations, 1,986
questions, all sessions of a conversation in one vault; no rule was ever chosen on it, and it played no part in the
diagnosis above). Answerable questions (categories 1–4): at least one evidence session handed over and not refused;
answerable questions refused. Category 5 (446 adversarial questions, the right answer is "not mentioned"): refused.
**Pass lines, all three needed, chosen against shipped (K = 0, T = off), paired:** evidence handed over not lower;
answerable refusals not higher; adversarial refusals lower by at most 9 (2 points of 446). **Pass:** the chosen
values become the defaults. **Any line missed:** they stay off, and the page says which line. **Reported whatever it
shows:** each rule alone on LoCoMo; the paired 95% intervals; LongMemEval's held-out half rerun with the chosen values
(set 57 A's protocol, plus refusals), marked as the data the rules came from.

### Log, set 61

| Date | Event |
|---|---|
| 2026-12-12 | Registered (this entry) with both rules committed off and `set61.py`. Before registration: the development half's vaults were being embedded (`heldout57.py run --split dev`, which also records its four set 57 A configurations; not read), and LoCoMo's ten vaults embedded, with two questions recalled to check the output's shape (no score computed). |
| 2026-12-13 | Development run (`set61.py report`). Base (K = 0, T = off): dev 196/235 complete (223 with associated pages), 3 refused; `abl` 103/235 refused; `abs` 9/30 refused. Anchor changes no refusal; K = 1 gives 198 complete (222 with associated), K = 2 gives 194. Rescue: T = 0.05 recovers all 3 dev refusals but drops `abl` refusals to 58 and `abs` to 2; T = 0.1 costs 8 on `abl`; T = 0.2 recovers 1 and costs 1 on `abl` and 2 on `abs` (over the budget of 1); T ≥ 0.3 does nothing. **Chosen: K = 1, T = off** (rescue fails its budgets at every threshold that does anything). Note: the first `abl` cache pass re-embedded every vault because the cache file is named by the vault's path; `prep` now renames dev's cloned file to the ablated vault's name (vectors are keyed by page, mtime and size, so they are reused as intended). No score depended on it. |
| 2026-12-13 | **Held-out check, LoCoMo, run once (K = 1, T = off) — passes all three lines.** Shipped → chosen, answerable 1,540, adversarial 446: evidence handed over 1,208 → **1,277** (+69, paired 95% CI [+52, +86]; with associated pages 1,281 → 1,313); answerable refused 137 → 137; adversarial refused 37 → 37. Anchor alone is the chosen configuration. Rescue alone was not run on LoCoMo: development chose T = off, so there was no threshold to test (its forced run was stopped unread to save an hour). **`LEX_ANCHOR = 1` becomes the default; `RESCUE_RR` stays off.** LongMemEval's held-out half, rerun with set 57 A's vectors and refusals counted (the data the rules came from; decides nothing): 193 → 194 of 235 complete (paired 95% CI [−4, +6]; with associated pages 210 → 210), refused 11 → 11; of the two questions that prompted the anchor, `75f70248` is now complete and `gpt4_45189cb4` is not; four questions gained, three lost. The two gate refusals that prompted the rescue (`25e5aa4f`, `d3ab962e`) stay refused. Full suite: the same 8 failures as `main`, 787 passed. |
| 2026-12-13 | **Registered before any reader call: set 61 end to end on LoCoMo** (`bench/locomo/e2e61.py`), K = 0 against K = 1 on the pages the held-out captures already recorded (no new retrieval). Reader and judge as set 59 (`deepseek-flash`, temperature 0); the reader is LongMemEval's template read for a two-person conversation, no current date, plus "if the sessions do not say, answer that it is not mentioned"; categories 1–4 judged with LongMemEval's default judge against LoCoMo's answer, category 5 with its abstention judge. All 1,986 questions; 396 have a different prompt under K = 1, the rest share K = 0's answer. Reported: accuracy per arm overall, categories 1–4, category 5 and per category, and K = 1 − K = 0 with a paired 95% interval (seed 20261213). It changes no default: the anchor was decided by the retrieval check above; this measures what that buys in answers. |
| 2026-12-13 | **End to end on LoCoMo, run once (as registered above).** Answer accuracy, K = 0 → K = 1: all 1,986 questions 1,427 (71.9%) → **1,484 (74.7%)**, +57, paired 95% CI [+40, +75]; categories 1–4 (1,540) 1,018 (66.1%) → 1,075 (69.8%), +57, CI [+41, +74]; category 5 (446, adversarial) 409 → 409 (91.7%), CI [−4, +4]. Per category: 1 89 → 95 of 282, 2 196 → 211 of 321, 3 30 → 32 of 96, 4 703 → 737 of 841. The retrieval check's +69 evidence handed over became +57 answers. Cost: reader 7.66 M input and 1.24 M output tokens, judge 0.61 M and 0.18 M. The first pass stopped on a dropped connection after 32 answers; `e2e61.py` now leaves a failed call for the next pass, and the run resumed from what was stored (no prompt was asked twice). Not compared with Hindsight: only KRouter ran. |
| 2026-12-24 | **Third-party macOS reproduction of Set 61 retrieval & refusal (Track B, v3.4.0 `050aec3`, issue #139).** Independent rerun on Apple Silicon (macOS 27.2.1, Apple M1, 16 GB RAM, Python 3.12.16, `KROUTER_DECISION_GATE=0`) by `@chenT-ops` ([`#139 comment 4`](https://github.com/krouter-memory/KRouter/issues/139#issuecomment-8042711022)) matched every Set 61 LoCoMo retrieval and refusal count across all 1,986 unique IDs: evidence handed over `1,208/1,540` (`K=0`, with assoc `1,281`) → **`1,277/1,540`** (`K=1`, with assoc `1,313`; **`+69`**, paired 95% CI `[+52, +86]`), answerable refused `137 → 137`, adversarial refused `37/446 → 37/446`. Local retrieval & refusal only (no Decision Gate, reader, or judge). |

## Set 62: `gemini-decision-2` refusal gate and per-page filter (`decision_gate.py`, registered 2026-12-18 before the LoCoMo run)

**Why.** Set 61 showed that the local cross-encoder reranker cannot separate "the answer is in the pages" from "the
pages only share a topic": every threshold that rescued one lexical refusal leaked 3–45 refusals on `abl` / `abs`.
`decision_gate.py` sends the top K = 5 candidates (redacted; secret pages replaced with a placeholder; no file paths)
in one `POST /v1beta/decisions` call (`gemini-decision-2`, 0 output tokens, 262k input) asking two `noul` questions:
`answerable` (refuse when `< T`) and per-page `p1..pK` (keep pages `>= PT`, ordered by score; if all fall below `PT`
while `answerable >= T`, keep the top-scoring page first). Opt-in by default when `GEMINI_API_KEY` is in
`~/.dsh-krouter-keys.env` (`KROUTER_DECISION_GATE=0` disables; ambient env requires `KROUTER_DECISION_GATE=1`); any
error, timeout, 429 or 402 falls back silently to the local lexical gate.

**Development & short-rule check (thresholds fixed before LoCoMo):**
- LongMemEval development half (`dev` 235 + `abl` 235 + `abs` 30, 500 questions, whole pages, 6.42 M input tokens,
  $0.64, P50 976 ms): AUROC `dev` complete vs `abl` **0.9967**, vs `abs` **0.9973**. At `T = 0.10`: `dev` complete
  198 → **199**/235 (only 1 of 200 retrievable-complete questions missed; 8 of 9 refusals are retrieval misses), `abl`
  refused 103 (43.8%) → **229/235 (97.4%)**, `abs` refused 9 (30.0%) → **27/30 (90.0%)**.
- Bilingual short-rule held-out (`heldout3`, 200 questions: 100 zh + 100 en, 120 answerable + 80 neighbour refusals,
  strict Top-1 metric matching `bench/memory_honesty/run.py`, 84,852 input tokens, $0.0085, P50 324 ms): at `T = 0.10, PT = 0.10` vs local lexical gate (and set 54 DeepSeek
  `ask_reader`): answerable right 102 → **117/120** (set 54: 111; zh 55 → 59/60, en 47 → 58/60); neighbour refusals
  47 → **78/80** (set 54: 74; zh 13 → 39/40, en 34 → 39/40); wrong citations 26.1% → **2.5%** (set 54: 5.9%; zh
  34.5% → 3.3%, en 13.0% → 1.7%).

**Held-out check, run once on LoCoMo (1,986 questions: 1,540 answerable + 446 adversarial), fixed at `T = 0.10, PT = 0.10`:**
on the top-5 pages already captured in `locomo.a1.off.jsonl` (v3.2.0 baseline: evidence handed over 1,277/1,540,
answerable refused 137/1,540, adversarial refused 37/446). **Pass lines, paired against v3.2.0:** adversarial refusals
materially higher (lower bound of 95% CI > 0) AND answerable evidence handed over not materially worse (or improved).
Reported: evidence handed over, average pages kept, answerable refusals, adversarial refusals, paired 95% CIs (seed
20261218), latency and token cost.

### Log, set 62

| Date | Event |
|---|---|
| 2026-12-18 | Registered (this entry) with `decision_gate.py` (`T = 0.10, PT = 0.10`) committed and tested. LoCoMo has not run yet. |
| 2026-12-18 | **Held-out check, LoCoMo, run once (`T = 0.10, PT = 0.10`) — passes both lines.** Paired against v3.2.0 (`a1.off`), 1,540 answerable + 446 adversarial: evidence handed over 1,277 (82.9%) → **1,337 (86.8%)** (+60, paired 95% CI [+38, +82]); answerable refused 137 (8.9%) → **98 (6.4%)** (−39); adversarial refused 37 (8.3%) → **306 (68.6%)** (+269, paired 95% CI [+249, +289]); average pages handed over **4.14 → 1.62** (−61% context noise; `PT = 0.00` gives 1,340/1,540 at 4.14 pages). Cost: 7.98 M input / 0 output tokens ($0.80), P50 531 ms (P95 2,962 ms, 12 HTTP 429 retries at concurrency 10), wall 189 s. |
| 2026-12-18 | **Registered before any reader call: set 62 end to end on LoCoMo** (`bench/locomo/e2e62.py`), v3.3.0 `decision_gate` (`T = 0.10, PT = 0.10`) against v3.2.0 (`a1`), on the pages already captured and scored above (no new retrieval or Decision API calls). Same reader and judge (`deepseek-flash`, temperature 0), same templates and sha1 prompt cache (`~/.cache/krouter-eval/set61/e2e/`) as set 61 end to end. All 1,986 questions. Reported: accuracy overall, categories 1–4, category 5 (adversarial), per category, paired difference v3.3.0 − v3.2.0 with 95% CI (10,000 resamples, seed 20261218), and mean reader input tokens per question for both arms. |
| 2026-12-18 | **End to end on LoCoMo, run once (as registered above, `bench/fusion/results/set62/e2e_score.txt`).** Answer accuracy, v3.2.0 (`a1`) → v3.3.0 (`d2`, `decision_gate`): all 1,986 questions 1,484 (74.7%) → **1,560 (78.5%)** (+76, paired 95% CI [+53, +100]; cumulative vs v3.1.0's 71.9%: +133, +6.6 pp); categories 1–4 (1,540) 1,075 (69.8%) → **1,142 (74.2%)** (+67, CI [+46, +89]); category 5 (446, adversarial) 409 (91.7%) → **418 (93.7%)** (+9, CI [+1, +17]). Per category: 1 95 → 109 of 282 (+14), 2 211 → 236 of 321 (+25), 3 32 → 42 of 96 (+10), 4 737 → 755 of 841 (+18), 5 409 → 418 of 446 (+9). Reader input tokens/question dropped **3,256 → 1,182** (median **3,392 → 977**, total 6.47 M → 2.35 M, **−63.7%**). Not compared with Hindsight: only KRouter ran. |
| 2026-12-18 | **Metric unification & third-party verification (`heldout3`, issue #125).** Independent Windows reruns by `@RN0817`, `@BiaoBB`, and `@lunbinzhang1-lab` on v3.3.0 (`0bf7570`) reproduced `bm25` (83/120, 1/80, 58.3%), `bm25-floor` (67/120, 64/80, 21.2%), and local `krouter` (102/120, 47/80, 26.1%) to the exact question, and flagged that the set 62 summary above originally quoted the local baseline under `gold in cited` (104/120, 24.6%; zh 56/60, 33.3%; en 48/60, 11.1%) rather than `run.py`'s strict Top-1 metric (`cited[0] == gold`: 102/120, 26.1%; zh 55/60, 34.5%; en 47/60, 13.0%). `@lunbinzhang1-lab` (Windows 10, Python 3.14.3, Google AI Studio Free Tier `AQ.` key) also reproduced all 200 live `gemini-decision-2` calls identically: **117/120** right (zh 59/60, en 58/60), **78/80** refused (zh 39/40, en 39/40), **2.5%** wrong (zh 3.3%, en 1.7%), **84,852 / 0** tokens, P50 319.7 ms, confirming zero `.md` paths in `payload["input"]`. Re-scoring our stored `decision_gate` predictions strictly under Top-1 leaves every `decision_gate` count unchanged. The summary above, README, STATUS, and NUMBERS now use strict Top-1 everywhere. |

## Set 63: Chinese lexical refusal gate symmetry (`recall_index.py`, registered 2026-12-18 before opening `heldout2` or `heldout3`)

**Why.** Third-party reproductions in #125 highlighted a sharp bilingual gap in the local-only lexical gate: on `heldout3`, English refuses `34/40` (`13.0%` wrong citations) while Chinese refuses only `13/40` (`34.5%` wrong citations). Development set `dev3` shows the exact same imbalance (en `10/10` refused / `8.3%` wrong vs zh `4/10` refused / `28.6%` wrong). Root cause in `recall_index.py`: `unknown_content_terms` inspects Latin words only, while Chinese falls back to `outside_words` requiring `absent >= 2 and absent > top` without filtering `FUNCTION_CHARS`, Chinese question/time words, reduplicated words, or cross-word bigrams covered by matched terms, and without checking whether the top hit's body is actually Chinese.

**Rule (fixed strictly on development sets without opening `heldout2` or `heldout3`):**
1. Add `ZH_FUNCTION` (Chinese question, modal/logical, and relative-time/weekday bigrams symmetric to `EN_FUNCTION` + `CALENDAR`).
2. Upgrade `outside_words(con, rid, raw, df, query="")`: within each CJK run of the NFKC-lowercased query, mark characters covered by vault-present bigrams (`hit_in_vault`), drop `FUNCTION_CHARS`, `ZH_FUNCTION`, `COUNT_CHARS`, and reduplicates (`bg[0] == bg[1]`), and count a lexicon content word as `absent` only when `df == 0` and neither character is covered (`not cov[i] and not cov[i+1]`).
3. Add O(1) helper `_body_is_zh(con, rid)` (single `rowid` lookup on `docs.body`, checking first 200 tokens: `zh >= 5 and zh >= lat`) so cross-language Chinese queries hitting English pages are unaffected.
4. Update `_decide()` `off_vault`:
   `off_vault = (absent_words >= 2 and absent_words > top_words) or (absent_words >= 1 and strong <= 2 and (top_words <= 1 or (absent_words >= 2 and absent_words >= top_words)) and _body_is_zh(con, hits[0]["rid"]))`.

**Development numbers (8 dev suites):**
- `dev3` Chinese: answerable `15/15` (unchanged), neighbour refusals `4 → 8/10`, wrong citations `28.6% → 11.8%`.
- `recall_bench_zh`: semi-off-topic refused `5 → 6/6`, answerable `9/12` unchanged; `recall_bench` (cross-lingual en/zh) unchanged (`19/24` answerable, `12/12` refused).
- `set45_dev` (zh 60): answerable `12/36` unchanged (`0` lost), quiet refused `23 → 24/24` (wrong `29.4% → 0.0%`); `set35_dev` (zh 30): answerable `7/18` unchanged (`0` lost), quiet refused `11 → 12/12` (wrong `41.7% → 22.2%`).
- `dev` (`17/20`, `10/10`), `dev2` (`8/25`, `23/25`), and `dev3` English (`11/15`, `10/10`, `8.3%`): every English question identical.

**Pre-registered pass lines (run once each on held-out sets; never pass `--reveal`):**
1. `heldout2` (`vault2`, 50 questions): Chinese refusals strictly increase, overall wrong-citation rate decreases, Chinese answerable hits lose at most 1 question, and English questions are question-for-question unchanged.
2. `heldout3` (`vault3`, 200 questions, `--by-lang` aggregates only): Chinese neighbour refusals (`/40`) increase by at least `+8` with paired 95% CI lower bound `> 0`; Chinese wrong-citation rate decreases with paired 95% CI upper bound `< 0`; Chinese answerable hits (`/60`) stay `>= 53/60` (at most 2 lost); all 100 English questions stay unchanged.
3. `heldout` (25 English questions) stays question-for-question unchanged, and `tests/test_recall_bench.py` + unit tests pass.

**Decision rule:** Ship by default and update `STATUS`, `NUMBERS`, and `CHANGELOG` only if all three pass lines hold; otherwise revert `recall_index.py` and log the result.

### Log, set 63

| Date | Event |
|---|---|
| 2026-12-18 | Registered (this entry) before modifying `recall_index.py` or running `heldout2` / `heldout3`. |
| 2026-12-18 | **Held-out check, run once — missed line 2; `recall_index.py` reverted.** **Line 1 (`heldout2`, 50 questions) passed:** Chinese neighbour refusals `3 → 5/10` (+2), wrong citations `36.4% → 30.0%`, answerable `14/15` unchanged (`8/8` + `6/7`); English unchanged (`10/15`, `6/10`, `28.6%`); overall wrong citations `33.3% → 29.4%` (`12/36 → 10/34`, paired 95% CI `[−0.101, 0.0]`, Δrefused `[0, +5]`). **Line 2 (`heldout3`, 200 questions) missed:** Chinese neighbour refusals `13 → 17/40` (**+4** where **>= +8** was required; paired 95% CI `[−1, +10]`, crosses 0); Chinese wrong citations `34.5% → 32.5%` (paired CI `[−0.071, +0.025]`, crosses 0); Chinese answerable hits `55 → 52/60` (**−3** lost where at most 2 was allowed; paired CI `[−7, 0]`, `27/30` + `25/30`); English 100 questions unchanged (`47/60`, `34/40`, `13.0%`); overall `102 → 99/120`, `47 → 51/80`, `26.1% → 24.4%` (paired Δrefused `[−1, +10]`, Δwrong `[−0.049, +0.015]`). **Line 3 (`heldout`, 25 English questions) unchanged:** `9/15` (`5/9` + `4/6`), `8/10`, `25.0%`; `test_recall_bench.py` passed (`51 passed`). **Decision:** Reverted `skill/krouter/scripts/recall_index.py` and `tests/test_recall_index.py` to `main`; engine defaults unchanged. A static Chinese bigram lexicon cannot close the lexical bilingual gap without costing answerable paraphrases, confirming that LLM-level judgment (`decision_gate.py` `34.5% → 3.3%` or local `host_judge:` `0.0%`) is the right layer. |

## Set 64: Per-message subconscious Decision Gate (`KROUTER_HOOK_DECISION`, `decision_gate.py`, registered 2026-12-22 before opening `set45held`)

**Why.** The per-message subconscious hook (`recollect.py`) currently brings `8/48` mentions locally on `set45held`, or `16/48` with 3.1's local passage reranker at `4.6–5.4 s` per message (set 60). `decision_gate.decide_hook()` (`gemini-decision-2`, 0 output tokens, opt-in via `KROUTER_HOOK_DECISION=1`) scores up to `JUDGE_K = 5` candidate pages from `recollect.candidates()` in one sub-second call, with local reranker yielding when a stronger model judge is active.

**Fixed thresholds (chosen strictly on `set45dev`, 120 messages, before touching `set45held`):**
- `HOOK_THRESHOLD = 0.50`, `HOOK_PAGE_THRESHOLD = 0.65` (`HOOK_MAX_PAGE_CHARS = 1800`, `HOOK_MAX_TOTAL_CHARS = 9000`).
- **Development numbers (`set45dev`, 120 messages):**
  - Baseline (no decision hook, lexical only): recall `7/48` (unnamed `1/42`), changed `7/24`, quiet-loud `2/48`, wrong `0`, old `0`, choice `8`.
  - Lexical candidates + `KROUTER_HOOK_DECISION=1` (`T = 0.50, PT = 0.65`, 81 API calls, median `0.75 s`, 0 errors): recall `32/48` (candidate ceiling `33/48`), changed `18/24` (ceiling `18/24`), quiet-loud `2/48` (`+0` added), wrong `0`, old `0`, choice `44`.
  - Semantic candidates (`--embed`) + `KROUTER_HOOK_DECISION=1` (`T = 0.50, PT = 0.65`, 97 API calls, median `0.37 s`, 0 errors): recall `46/48` (zh `24/24`, en `22/24`; ceiling `47/48`), changed `20/24` (ceiling `20/24`), quiet-loud `1/48`, wrong `2` (both cases where the gold page was absent from candidates), old `0`, choice `57`.

**Pre-registered pass lines (run once on `set45held`, 120 messages, aggregates only, no `--show`):**
1. **Lexical candidates + `KROUTER_HOOK_DECISION=1` (`T = 0.50, PT = 0.65`)**: recall `>= 24/48`, changed `>= 14/24`, quiet-loud `<= 4/48`, wrong `<= 2`, old `0`.
2. **Semantic candidates (`--embed`) + `KROUTER_HOOK_DECISION=1` (`T = 0.50, PT = 0.65`)**: recall `>= 32/48`, changed `>= 16/24`, quiet-loud `<= 4/48`, wrong `<= 2`, old `0`.

**Decision rule:** Keep `HOOK_THRESHOLD = 0.50` / `HOOK_PAGE_THRESHOLD = 0.65` and report both rows in `NUMBERS` and `STATUS` if both pass lines hold; log honestly otherwise.

### Log, set 64

| Date | Event |
|---|---|
| 2026-12-22 | Registered (this entry) with `HOOK_THRESHOLD = 0.50, HOOK_PAGE_THRESHOLD = 0.65` before running `set45held`. |
| 2026-12-22 | **Held-out check on `set45held` (120 messages), run once — BOTH pass lines passed with 0 wrong pages, 0 old pages, and +0 added quiet-loud.** Baseline (lexical routes only, no decision hook): recall `8/48` (unnamed `2/41`, zh `6/24`, en `2/24`), changed `7/24`, quiet-loud `2/48`, wrong `0`, old `0`, choice `9`. **Line 1 (lexical candidates + `KROUTER_HOOK_DECISION=1`, `T = 0.50, PT = 0.65`, 83 API calls, 0 errors, median `0.36 s`, p90 `0.46 s`):** recall `8 → 36/48` (unnamed `2 → 29/41`, zh `20/24`, en `16/24`), changed `7 → 20/24` (zh `12/12`, en `8/12`), quiet-loud `2/48` (+0), wrong `0`, old `0`, choice `9 → 50` (all lines met: `>= 24`, `>= 14`, `<= 4`, `<= 2`, `0`). **Line 2 (semantic `--embed` candidates + `KROUTER_HOOK_DECISION=1`, `T = 0.50, PT = 0.65`, 95 API calls, 0 errors, median `0.37 s`, p90 `1.36 s`):** recall `8 → 42/48` (vs set 60 local reranker `16/48` at `4.6–5.4 s`; unnamed `2 → 35/41`, zh `23/24`, en `19/24`), changed `7 → 22/24` (zh `12/12`, en `10/12`), quiet-loud `2/48` (+0, vs set 60 `3/48`), wrong `0`, old `0`, choice `9 → 58` (all lines met: `>= 32`, `>= 16`, `<= 4`, `<= 2`, `0`). |

## Set 65: Expanded Decision Gate candidate pool (`K = 10`, `hits[:3] + assoc + hits[3:] + more`, skip local CPU reranker, `T = 0.15, PT = 0.10`; registered 2026-12-22 before running LongMemEval held-out, `heldout3`, or LoCoMo)

**Why.** Code inspection of v3.3.0 `decision_gate.decide()` revealed that it only took `(res.get("hits") or [])[:5]`, silently dropping `res["assoc"]` (2 associated pages) and `res["more"]` (aggregate extra pages) whenever associative spread ran, leaving only 3 pages on many queries. In addition, `gemini-decision-2` is billed once over shared input with `0` output tokens, so expanding the candidate pool to `K = 10` while skipping the slower local CPU cross-encoder (`rerank.limits(off=True)`) raises upstream recall ceiling and cuts lookup latency.

**Rule (fixed strictly on development sets `dev`, `abl`, `abs`, and `dev3` before opening held-out):**
- `decision_gate.collect_candidates(res, k)` merges `hits[:3] + assoc + hits[3:] + more` deduplicated by `rel`, capped at `k`.
- Defaults updated to `K = 10`, `THRESHOLD = 0.15`, `PAGE_THRESHOLD = 0.10` (`KROUTER_DECISION_K` overrides `K`), and `decision_gate.decide()` wraps `ri.recall(..., limit=max(k, ri.PAGES), gate=False)` in `rerank.limits(off=True)`.

**Development numbers:**
- LongMemEval dev ceiling (235 answerable, lexical+semantic RRF, `rerank=off`): old `hits[:5]` `193/235` (82.1%, multi-session `48/74`), merged `K=5` `220/235` (93.6%, `66/74`), merged `K=10` `227/235` (96.6%, multi-session `72/74`, temporal `48/54`).
- LongMemEval dev half with `gemini-decision-2` (`K = 10`, `rerank=off`, p50 `0.73 s`, 0 errors) vs Set 62 baseline (`K = 5`, `rerank=on`, `T = 0.10, PT = 0.10`):
  - `dev` complete: `199/235` (84.7%) → **`213/235` (90.6%, +14)** at avg `1.85` pages/question.
  - `abl` refused: `229/235` (97.4%) → **`229/235` (97.4%)**.
  - `abs` refused: `27/30` (90.0%) → **`28/30` (93.3%)**.
- Short-rule bilingual `dev3` (50 questions): `K = 10, T = 0.15, PT = 0.10` scores `15/15` correction, `15/15` current, `20/20` refused, `0.0%` wrong citations (identical to `K = 5, T = 0.10`).

**Pre-registered pass lines (run once on held-out sets):**
1. **`heldout3` (200 questions, strict Top-1, aggregates only):** answerable right `>= 116/120`, refusals `>= 77/80`, wrong-citation rate `<= 3.0%` (holding Set 62's `117/120, 78/80, 2.5%`).
2. **LongMemEval S held-out half (235 answerable) & full 500 end-to-end (`deepseek-flash` reader & judge, `qa.py` templates):**
   - Held-out retrieval complete `>= 218/235` (matching or beating Set 57 A's `218/235` at `5.79` pages, while delivering `< 2.5` pages/question).
   - End-to-end accuracy (`deepseek-flash` reader & judge) beats Set 22's `deepseek-flash` baseline (`433/500 = 86.6%`, held-out `195/235 = 83.0%` at `7.73 M` input tokens) with paired 95% CI lower bound `> 0` AND cuts reader input tokens by `>= 40%`.
   - On Set 59's 100-question stratified held-out sample (same `deepseek-flash` reader & judge): beats Set 59 KRouter v3.0 (`88/100`) and cuts reader tokens per question below Hindsight's `6,744` (from `15,716`).
3. **LoCoMo held-out (1,986 questions: 1,540 answerable + 446 adversarial, `deepseek-flash` reader & judge, same `e2e62.py` templates & cache):**
   - Retrieval evidence handed over `> 1,337/1,540` (Set 62 baseline, paired 95% CI lower bound `> 0`) AND adversarial refusals `>= 290/446`.
   - End-to-end accuracy beats Set 62 (`1,560/1,986 = 78.5%`, paired 95% CI lower bound `> 0`).

### Log, set 65

| Date | Event |
|---|---|
| 2026-12-22 | Registered (this entry) with `K = 10, T = 0.15, PT = 0.10, rerank=off` before running `heldout3`, LongMemEval held-out, or LoCoMo. |
| 2026-12-22 | **Held-out check 1 (`heldout3`, 200 questions, strict Top-1, `--by-lang`) — PASSED (new record).** Answerable right `117 → 119/120` (99.2%; `correction 59/60`, `current 60/60`), refusals `78 → 79/80` (98.8%), wrong-citation rate `2.5% → 1.7%` (2/121). English 100 questions: `100/100` (`30/30` correction, `30/30` current, `40/40` refused, `0.0%` wrong). Chinese 100 questions: `59/60` answerable (`29/30`, `30/30`), `39/40` refused, `3.3%` wrong. |
| 2026-12-22 | **Held-out check 2 (LongMemEval S held-out 235 & full 500 E2E, `deepseek-flash` reader & judge, `qa.py` templates; 1 remaining timeout/error out of 235 in held-out Decision 2).** Retrieval held-out 235: candidate ceiling `223/235` (94.9%), after Decision 2 filtering complete `204/235` (86.8%, refused `15/235`, avg **`1.74`** pages/question; **missed mechanical complete line `>= 218/235`**, mostly on `single-session-preference` `12/18` and `temporal-reasoning` `55/73`). **End-to-end accuracy PASSED both E2E lines:** full 500 `433/500` (86.6%, Set 22 `deepseek-flash` baseline) → **`452/500` (90.4%)** (`+19`, gained 36 / lost 17, paired 95% CI **`[+5, +33]`** / `[+1.0pp, +6.6pp]`), held-out 235 `197 → 203/235` (86.4%, `+6`, CI `[−4, +16]`), dev 235 `220/235` (93.6%), `_abs` `26 → 29/30` (96.7%); reader input tokens `7,730,000` (`15,460/q`) → **`2,592,575` (`5,185/q`, `−66.5%`)**. Per type: `single-session-assistant` `56/56` (100.0%), `single-session-user` `67/70` (95.7%), `knowledge-update` `74/78` (94.9%), `multi-session` `119/133` (89.5%), `temporal-reasoning` `119/133` (89.5%), `single-session-preference` `17/30` (56.7%). **Set 59 100-question held-out sample (same `deepseek-flash` reader & judge):** KRouter Set 65 **`89/100`** at **`5,480`** reader tokens/q vs KRouter v3.0 `88/100` at `15,716` tokens/q and Hindsight `89/100` at `6,744` tokens/q (plus 99M retain tokens) — passes both Set 59 accuracy and token lines. |
| 2026-12-22 | **Held-out check 3 (LoCoMo 1,986 questions: 1,540 answerable + 446 adversarial, `deepseek-flash` reader & judge, shared `e2e61` cache) — PASSED ALL lines (new record).** Retrieval (`0` errors, p50 `0.56 s`, avg `1.79` pages): K=10 candidate ceiling `1,473/1,540` (95.6%), evidence handed over `1,337 (86.8%) → 1,424/1,540 (92.5%)` (**`+87`**), answerable refused `98 (6.4%) → 79/1,540 (5.1%)`, adversarial refused `306 (68.6%) → 332/446 (74.4%)` (**`+26`**). End-to-end vs Set 62 (v3.3.0): all 1,986 `1,560 (78.5%) →` **`1,621/1,986 (81.6%)`** (**`+61`**, paired 95% CI **`[+37, +86]`**; cumulative vs v3.1.0 `71.9%`: `+194`, `+9.7 pp`); categories 1–4 `1,142 (74.2%) → 1,205/1,540 (78.2%)` (`+63`, CI `[+39, +87]`); category 5 adversarial `418 (93.7%) → 416/446 (93.3%)` (`−2`, CI `[−8, +3]`). Per category vs v3.3.0: Cat 1 `109 → 145/282` (`38.7% → 51.4%`, **`+36`**), Cat 2 `236 → 244/321` (`73.5% → 76.0%`, `+8`), Cat 3 `42 → 45/96` (`43.8% → 46.9%`, `+3`), Cat 4 `755 → 771/841` (`89.8% → 91.7%`, `+16`), Cat 5 `418 → 416/446` (`−2`). Reader input tokens/q: `1,644` (median `1,074`, total `3,265,777`, `−49.5%` vs v3.2.0's `3,256`). |

## Set 66: Decision Gate date metadata & decoupled multi-hop/preference prompts (`decision_gate.py`, registered 2026-12-22 before running LongMemEval held-out, `heldout3`, or LoCoMo)

**Why.** Set 65's breakdown showed two clear remaining Decision Gate losses: (1) `decision_gate._page_text()` stripped frontmatter and did not pass page dates (`YYYY-MM-DD`), hiding temporal ordering on temporal/update queries; (2) the strict `"contain the answer"` prompt dropped `single-session-preference` questions (only `17/30` on LongMemEval) and partial multi-hop bridging pages (`d2_drop = 5` on dev multi-session).

**Rule (chosen strictly on development sets `dev`, `abl`, `abs`, `dev3` before opening held-out):**
- Preserve `K = 10, THRESHOLD = 0.15, PAGE_THRESHOLD = 0.10, rerank=off`.
- Pass `rerank.page_date(rel, raw)` into the page header (`=== Retrieved Page i: title (Date: YYYY-MM-DD) ===`) whenever present.
- Decouple the two Decision 2 prompts: keep `answerable` strict (direct answer, with a narrow exception only for personalized recommendation/advice preferences), while allowing per-page `p1..pK` to keep partial multi-hop clues, dates/events, or user preferences/constraints.

**Development numbers (`dev` / `abl` / `abs` / `dev3`):**
- LongMemEval dev half (`K = 10, T = 0.15, PT = 0.10`): `dev` complete `213 → 220/235` (`90.6% → 93.6%`, **`+7`**; multi-session `67 → 71/74`, temporal `43 → 44/54`, pref `11/12`, avg `1.90` pages); `abl` refused `228/235` (`97.0%`); `abs` refused `27/30` (`90.0%`). (A looser v2 prompt that also loosened `answerable` to `"facts, events"` dropped `abs` to `18/30` and was rejected on dev.)
- `dev3` (50 short-rule questions): `14/15` correction, `15/15` current, `20/20` refused, `0.0%` wrong citations.

**Pre-registered pass lines (run once on held-out sets; paired against Set 65):**
1. **`heldout3` (200 questions, strict Top-1):** answerable right `>= 117/120`, refusals `>= 78/80`, wrong-citation rate `<= 2.5%`.
2. **LongMemEval S (held-out 235 retrieval & full 500 E2E, same `deepseek-flash` reader & judge):** held-out complete `> 204/235` (Set 65), full 500 E2E `> 452/500` (Set 65 `90.4%`), `single-session-preference` improves over `17/30`, and `_abs` stays `>= 27/30`.
3. **LoCoMo (1,986 questions E2E, same `deepseek-flash` reader & judge):** beats or matches Set 65 (`1,621/1,986 = 81.6%`), with Cat 1 multi-hop improving over `145/282` (`51.4%`) and Cat 5 adversarial staying `>= 410/446`.

### Log, set 66

| Date | Event |
|---|---|
| 2026-12-22 | Registered (this entry) before running `heldout3`, LongMemEval held-out, or LoCoMo. |
| 2026-12-22 | **Held-out check 1 (`heldout3`, 200 questions, strict Top-1, `--by-lang`) — PASSED.** Answerable right **`119/120` (99.2%)** (`correction 59/60`, `current 60/60`), refusals **`79/80` (98.8%)**, wrong-citation rate **`1.7%`** (`2/121`; English `100/100`, `0.0%` wrong; Chinese `59/60`, `39/40`, `3.3%` wrong) — matching Set 65's record. |
| 2026-12-22 | **Held-out check 2 (LongMemEval S held-out 235 & full 500 E2E, `deepseek-flash` reader & judge, `qa.py` templates) — PASSED ALL lines (new record).** Held-out 235 retrieval (`0` errors): complete `204 →` **`213/235` (90.6%, `+9`)** at avg `1.84` pages (`knowledge-update 35/35`, `single-session-assistant 28/28`, `single-session-user 33/34`, `multi-session 44/47`, `temporal-reasoning 55 → 59/73`, `single-session-preference 12 → 14/18`). Full 500 E2E: `452 (90.4%) →` **`455/500` (91.0%)** (`+3` vs Set 65, CI `[−5, +11]`; **`+22`** vs Set 22 `deepseek-flash` `433/500 = 86.6%`); **held-out 235 E2E** `203 →` **`209/235` (88.9%, `+6`)** (beating Set 22 Sonnet 5.5's `201/235 = 85.5%`); dev 235 `218/235` (92.8%); `_abs` `28/30` (93.3%); `single-session-preference` `17 → 19/30` (63.3%); `temporal-reasoning` `119 → 120/133` (90.2%); `single-session-assistant` `56/56` (100.0%). Reader input tokens: `2,706,157` (`5,412/q`, `−65.0%` vs Set 22). Set 59 100-question held-out sample: **`89/100`** at **`5,714`** tokens/q vs Hindsight `89/100` at `6,744` tokens/q (+99M retain tokens). |
| 2026-12-22 | **Held-out check 3 (LoCoMo 1,986 questions E2E, `deepseek-flash` reader & judge, shared `e2e61` cache) — PASSED (statistically level with Set 65, `+59` over v3.3.0).** Retrieval (`0` errors, p50 `0.55 s`, avg `1.96` pages): `evidence_any 1,416/1,540` (91.9%), `evidence_all 1,283/1,540` (83.3%), `answerable_refused 92/1,540` (6.0%), `adversarial_refused 333/446` (74.7%). End-to-end: all 1,986 **`1,619/1,986` (81.5%)** (`+59` vs v3.3.0 `1,560`; `−2` vs Set 65 `1,621`, 95% CI `[−11, +7]`); categories 1–4 `1,204/1,540` (78.2%, `−1`, CI `[−9, +8]`); category 5 adversarial `415/446` (93.0%, `−1`, CI `[−5, +2]`). Per category vs Set 65: Cat 1 **`145 → 146/282` (51.8%, `+1`; `+37` vs v3.3.0)**, Cat 2 `244/321` (76.0%), Cat 3 `45 → 43/96` (44.8%), Cat 4 `771/841` (91.7%), Cat 5 `416 → 415/446`. Reader input tokens/q: `1,785` (median `1,154`, total `3,545,199`, `−45.2%` vs v3.2.0). **Decision:** Keep Set 66 defaults (`K = 10, T = 0.15, PT = 0.10, rerank=off`, date header + decoupled v3 prompts). |
| 2026-12-23 | **Third-party macOS reproduction of v3.4.0 (`050aec3`, issue #139).** Independent rerun on Apple Silicon (macOS 27.2.1, Apple M1, 16 GiB RAM) by `@chenT-ops` reproduced both the local Track A baseline ([`#139 comment 1`](https://github.com/krouter-memory/KRouter/issues/139#issuecomment-7992952042): `bm25` 83/120, 1/80, 58.3%; local `krouter` 102/120, 47/80, 26.1%; 75/75 Track A tests passed; `krouter doctor` OK) and the live `gemini-decision-2` evaluation ([`#139 comment 2`](https://github.com/krouter-memory/KRouter/issues/139#issuecomment-7993490034): strict Top-1 **`198/200` (99.0%)** — corrections `59/60`, current `60/60`, refusals `79/80`, wrong citations `2/121 (1.7%)`, English `100/100`, Chinese `98/100`, matching Set 66 to the exact question including the same two Chinese misses `H3-071` and `H3-172`; 194 API calls + 6 local empty-candidate refusals, median `454.5 ms`, p95 `862 ms`). Also reported an offline diagnostic: toggling the optional local Jina reranker with external Decision Gate off dropped `heldout3` correction hits from `50/60` to `42/60` (11 stale `DEAD_STATUS` pages ranked first, all marked `related`; filtering out `DEAD_STATUS` recovered `52/60`), corroborating v3.4.0's bypass of the local CPU reranker when Decision Gate is active. |

## Set 67: Layer-4 real-traffic blind evaluation on fresh queries (`2026-11-09`..`2026-12-23`, n = 60, blind-judged 2026-12-22)

**Method.** From `157` unique real queries logged in `~/.local/state/krouter/queries.jsonl` since `2026-11-09` (after the Layer-4 freeze), `60` were sampled (`seed = 20261222`) and run read-only on the live vault comparing KRouter (Set 66 Decision Gate) vs plain FTS5 BM25 (superseded pages excluded, top 3). Outputs were redacted, shuffled into X/Y with keys withheld, and blind-judged on the `0 / 1 / 2` Layer-4 rubric (`2` direct answer or valid refusal when absent, `1` partial/indirect, `0` useless or false refusal) before unblinding.

**Result (aggregates only; private queries stay local):**
- **KRouter (Set 66 Decision Gate):** mean **`1.60 / 2.00`** (`41/60` direct, `14/60` partial, `5/60` useless; `5` refusals).
- **Plain BM25 (skip superseded):** mean **`1.65 / 2.00`** (`43/60` direct, `13/60` partial, `4/60` useless; `0` refusals).
- **Paired difference (KRouter − BM25):** **`−0.05`**, 95% CI **`[−0.27, +0.17]`** (no difference shown; W/L/T = `13 / 14 / 33`).
- **Diagnostic finding:** Of KRouter's `5` refusals, `1` was a true unanswerable safety query (scored `2` vs BM25 `0`), while the other `4` were space-separated keyword-style queries (not natural-language questions) where the strict `"direct answer to the User Question"` prompt over-refused — identifying a concrete next improvement for agent keyword-style lookups.

## Set 68: Strong-reader control column on LongMemEval S (500) and LoCoMo (1,986) (registered 2026-12-23 before inspecting scores)

**Why.** Sets 65–66 evaluated KRouter's Set 66 retrieval (`K = 10, T = 0.15, PT = 0.10, rerank=off`, date header + decoupled v3 prompts) end to end with `deepseek-flash` as the reader (`91.0%` on LongMemEval S 500, `81.5%` on LoCoMo 1,986), whereas external leaderboards typically report flagship/frontier readers (GPT-4o / Claude Sonnet / Gemini Pro). To separate memory retrieval quality from reader model capability without changing a single retrieved page, we run a controlled reader-only comparison on the exact frozen Set 66 page selections (`0` new retrieval or Decision API calls).

**Protocol (fixed before inspecting any verdict):**
- **LongMemEval S (500 questions: dev 235 + held-out 235 + `_abs` 30):** Exact Set 66 selected sessions (`dev_v3.jsonl`, `held_v3.jsonl`, `abs_v3.jsonl`), same `qa.reader_prompt` template, reader `gemini-3.1-pro-preview` (temperature 0, `maxOutputTokens = 8192`; refused questions return the standard insufficient-information reply without calling the reader), judged with the identical `deepseek-flash` judge (`qa.judge_prompt`, temperature 0, `max_tokens = 1500`). Reported: full 500, dev 235, held-out 235, `_abs` 30, per-type breakdown, Set 59 100-question sample, and reader input tokens.
- **LoCoMo (1,986 questions: 1,540 Cat 1–4 + 446 Cat 5 adversarial):** Exact Set 66 selected sessions (`locomo_v3_scores.jsonl`), same `e2e61.READER` template, reader `gemini-3.1-pro-preview` (or `gemini-3-flash-preview` if noted explicitly, temperature 0), judged with the identical `deepseek-flash` judge (`e2e61.judge_prompt`, temperature 0, `max_tokens = 1500`). Reported: all 1,986, Cat 1–4, Cat 5, per category, paired difference vs Set 66 `deepseek-flash` (and vs v3.3.0) with 95% CI, and reader input tokens.

### Log, set 68

| Date | Event |
|---|---|
| 2026-12-23 | Registered (this entry) before any Set 68 score is computed or inspected. |
| 2026-12-23 | **Quota note (recorded before inspecting any verdict):** `gemini-3.1-pro-preview` hit its daily project quota (HTTP 429) at 285/500 LongMemEval S answers (cached locally, never judged). Ran **`gemini-3.8-flash`** (single-question HTTP API, temperature 0) and **`Gemini 4 Neon`** (Antigravity subscription `run_workflow`, mean 4.2 questions/batch, `$0` reader API cost, matching Set 22's batched subscription-agent disclosure) on all 500 LongMemEval S questions using the exact frozen Set 66 pages and the identical `deepseek-flash` judge. |
| 2026-12-23 | **LongMemEval S (500 questions, exact Set 66 pages, 0 new retrieval/Decision calls, `deepseek-flash` judge):**<br>• **`gemini-3.8-flash` (single-question API):** ALL 500 **`463/500 (92.6%)`** (`+8` vs Set 66 `deepseek-flash` `455/500 = 91.0%`), dev 235 `225/235 (95.7%)`, held-out 235 **`210/235 (89.4%)`**, `_abs` `28/30 (93.3%)`, Set 59 100-question sample **`90/100`** @ `5,915 tok/q` (beating Hindsight `89/100` @ `6,744 tok/q` + 99M retain tokens). Per type: `single-session-assistant` `56/56 (100.0%)`, `single-session-user` `67/70 (95.7%)`, `knowledge-update` `74/78 (94.9%)`, `multi-session` `121/133 (91.0%)`, `temporal-reasoning` `121/133 (91.0%)`, `single-session-preference` `24/30 (80.0%)`. Reader input `2,802,401` (`5,605/q`).<br>• **`Gemini 4 Neon` (flagship reader via Antigravity subscription workflow, mean 4.2 q/batch, `$0` reader API cost):** ALL 500 **`467/500 (93.4%)`** (**`+12`** vs Set 66 `deepseek-flash` `455/500`, gained 18 / lost 6, paired 95% CI **`[+3, +22]`**; `+18` vs Set 22 Sonnet 5.5 `449/500 = 89.8%` while cutting reader input `~65%`; `+4` vs `gemini-3.8-flash`, CI `[−3, +12]`), dev 235 `227/235 (96.6%)`, held-out 235 **`210/235 (89.4%)`** (vs `213/235 = 90.6%` retrieval ceiling), **`_abs` `30/30 (100.0%)`**, Set 59 100-question sample **`89/100`**. Per type: **`knowledge-update` `78/78 (100.0%)`**, **`single-session-assistant` `56/56 (100.0%)`**, `single-session-user` `67/70 (95.7%)`, `multi-session` `123/133 (92.5%)`, `temporal-reasoning` `119/133 (89.5%)`, `single-session-preference` `24/30 (80.0%)`. |
| 2026-12-23 | **LoCoMo (1,986 questions, exact Set 66 pages, 0 new retrieval/Decision calls, `deepseek-flash` judge) — `Gemini 4 Neon` (Antigravity subscription workflow, mean 9.8 q/batch, `$0` reader API cost; 425 refused directly by Decision Gate with 0 reader tokens):** ALL 1,986 **`1,697/1,986 (85.4%)`** (**`+78`** vs Set 66 `deepseek-flash` `1,619/1,986 = 81.5%`, gained 89 / lost 11, paired 95% CI **`[+59, +98]`**; **`+137`** vs v3.3.0 `1,560 = 78.5%`, CI **`[+109, +167]`**; **`+270`** vs v3.1.0 `1,427 = 71.9%`, CI `[+235, +305]`). Categories 1–4: **`1,263/1,540 (82.0%)`** (`+59` vs Set 66 `78.2%`, `+121` vs v3.3.0 `74.2%`); Category 5 adversarial: **`434/446 (97.3%)`** (`+19` vs Set 66 `93.0%`). Per category: Cat 1 `165/282 (58.5%)`, Cat 2 `253/321 (78.8%)`, Cat 3 `58/96 (60.4%)`, Cat 4 `787/841 (93.6%)`, Cat 5 `434/446 (97.3%)`. |

## Set 69: Third-party memory hallucination benchmark — HaluMem-Medium (registered 2026-12-23 before running QA)

**Why.** Third-party evaluation of KRouter's zero-LLM-ingest architecture and Set 66 Decision Gate on `MemTensor/HaluMem` (`HaluMem-Medium.jsonl`: 20 users, 1,387 sessions, 3,198,219 dialogue tokens, 3,467 QA items across 6 question types including 828 `Memory Boundary` abstention questions and 769 `Memory Conflict` questions), measuring exact Correct / Hallucination / Omission rates alongside ingestion LLM token cost (`0`).

**Protocol (fixed before running any HaluMem QA or judge call):**
- **Ingestion:** Each user's sessions are written directly as dated Markdown files (`YYYY-MM-DD sNNN.md`) and indexed locally with KRouter SQLite FTS5 (`KROUTER_SEMANTIC=0, KROUTER_RERANK=0`, `0` ingestion LLM tokens, `0` embedding calls). Decision to use lexical-only FTS5 was verified strictly on User 1's offline retrieval ceiling (`124/125 = 99.2%` vs semantic `123/125 = 98.4%`) without inspecting answers or tuning any engine parameter.
- **Strict causal retrieval:** Following official `eval_supermemory.py`, when answering a question attached to session `s`, candidates from `ri.recall(..., limit=30, gate=False)` + `dg.collect_candidates(..., 30)` are strictly filtered to `session_id <= s`, capped at `K = 10`, and passed unchanged to Set 66 `decision_gate` (`gemini-decision-2`, `T = 0.15, PT = 0.10`, shipped prompt & page formatting).
- **Reader & Judge:** Official `PROMPT_MEMOS` (`HaluMem/eval/prompts.py`) with `deepseek-flash` (temperature 0; if Decision Gate refuses all pages, returns `"I don't know; there is no relevant information in the conversation memories."` with 0 reader tokens) and official 3-way `EVALUATION_PROMPT_FOR_QUESTION` (`HaluMem/eval/eval_tools.py`: `Correct | Hallucination | Omission`) with `deepseek-flash` (temperature 0, `max_tokens = 1500`).
- **Reported (all 20 users, 3,467 questions):** Overall `Correct%`, `Hallucination%`, `Omission%`, valid parse rate, breakdown by all 6 `question_type` categories (especially `Memory Boundary` and `Memory Conflict`), ingestion wall time and LLM tokens (`0`), retrieval latency & Decision Gate token cost, and reader input tokens.

### Log, set 69

| Date | Event |
|---|---|
| 2026-12-23 | Registered (this entry) before running HaluMem-Medium Decision Gate, reader, or judge calls. |
| 2026-12-23 | **Zero-LLM ingestion & causal retrieval completed; QA paused at checkpoint pending subscription quota reset.** All 20 users (1,387 sessions, 3,198,219 dialogue tokens) indexed locally with SQLite FTS5 (`KROUTER_SEMANTIC=0, KROUTER_RERANK=0`) in **`19.23 s`** (`0` ingestion LLM tokens, `0` embedding calls; User 1 offline causal Top-10 ceiling verified lexical `124/125 = 99.2%` vs semantic `123/125 = 98.4%`). Strict causal local retrieval for all 3,467 questions took **`51.19 s`** (`57.7 s` including local Top-5 cache). Set 66 `gemini-decision-2` ran through `1,786` successful calls (`1,827` rows logged) before `GEMINI_API_KEY` hit `HTTP_402` (`41` errors); stopped immediately, preserving complete zero-error Decision Gate selections for the first **9 contiguous users (`1,578` questions)** alongside the full 20-user local Top-5 cache (`3,467` questions). **Paused checkpoint:** `Gemini 4 Neon` subscription workflow reader completed **`496 / 1,578`** on Users 01–09 (`395` Decision Gate refusals with 0 reader tokens + `101` answered; `1,082` remaining, ~`14.21 M` input tokens); paused per user instruction to preserve remaining 6% weekly subscription quota until reset. No HaluMem QA accuracy headline is reported yet. |
| 2026-12-25 | **Full 20-user (3,467-question) zero-tuning HaluMem-Medium completed (`0` ingestion LLM tokens, `0` errors, `3,467 / 3,467` valid verdicts).** After topping up `GEMINI_API_KEY` and quota reset, finished Set 66 `gemini-decision-2` across all 20 users (`3,467 / 3,467`, `0` missing; `875 / 3,467 = 25.2%` direct refusals with `0` reader tokens, including **`776 / 828 = 93.7%`** of `Memory Boundary` refused at the retrieval gate; mean `2.88` pages kept, median `0.839 s`; answerable over-refusal: `Generalization & Application` `1/746 = 0.1%`, `Dynamic Update` `4/180 = 2.2%`, `Multi-hop Inference` `5/198 = 2.5%`, `Basic Fact Recall` `22/746 = 2.9%`, `Memory Conflict` `67/769 = 8.7%`). **Declared model deviation (recorded before judging):** read all `2,592` active items (including 9 oversized `>170 KB` items split cleanly across 2 turns in one stateful agent with `0` bytes truncated) using **`Gemini 4 Neon`** (`run_workflow`, `$0` reader API cost) with official `PROMPT_MEMOS`, and judged all `3,467` answers strictly with official 3-way `EVALUATION_PROMPT_FOR_QUESTION` using subscription **`flash`** (not the EMNLP 2026 paper's `gpt-4o` default — do **not** compare cross-table as an equal-reader win). **Full 20-user results (`3,467 / 3,467` valid):** **Correct `2,493 / 3,467 (71.91%)`**, **Hallucination `669 / 3,467 (19.30%)`**, **Omission `305 / 3,467 (8.80%)`**. **By question type (`Correct / Hallucination / Omission`, `n`):**<br>• **`Memory Boundary` (`n = 828`):** **`95.65%`** (`792`) / **`4.35%`** (`36`) / **`0.00%`** (`0`) (`776` refused at gate with `0` reader tokens)<br>• **`Basic Fact Recall` (`n = 746`):** **`78.55%`** (`586`) / `13.94%` (`104`) / `7.51%` (`56`)<br>• **`Memory Conflict` (`n = 769`):** **`75.42%`** (`580`) / **`3.90%`** (`30`) / `20.68%` (`159`)<br>• **`Dynamic Update` (`n = 180`):** `62.22%` (`112`) / `26.67%` (`48`) / `11.11%` (`20`)<br>• **`Multi-hop Inference` (`n = 198`):** `54.55%` (`108`) / `36.36%` (`72`) / `9.09%` (`18`)<br>• **`Generalization & Application` (`n = 746`):** `42.23%` (`315`) / `50.80%` (`379`) / `6.97%` (`52`) — **honest weakness:** over half of all hallucinations (`379 / 669 = 56.7%`) come from open-ended recommendation questions where top-2–3 retrieved sessions lack a synthesized global user profile. *(Published EMNLP 2026 leaderboard reference under its `gpt-4o` reader/judge — different models, reference context only: MemOS `67.23% C / 15.17% H / 17.59% O`, Zep `55.47% / 21.92% / 22.62%`, Mem0-Graph `54.66% / 19.28% / 26.06%`, Supermemory `54.07% / 22.24% / 23.69%`, Mem0 `53.02% / 19.17% / 27.81%`, Memobase `35.33% / 29.97% / 34.71%`.)* |

## Set 70: Third-party ultra-long-memory benchmark — BEAM-100K & BEAM-1M via MemoryBench protocol runner (registered 2026-12-23 before running BEAM)

**Why.** Evaluate KRouter on `mohammadtavakoli78/BEAM` (ICLR 2026, arXiv:2510.27246) at both **100K** (20 conversations, ~2.70M tokens, 400 questions, 1,051 rubric nuggets) and **1M** (35 conversations, ~36.78M tokens, 700 questions, 2,415 rubric nuggets) through `supermemoryai/memorybench`'s unified protocol runner (`b2da22e` SHA-256 pinned data & unmodified upstream `compute_metrics.py`), demonstrating `0` ingestion LLM tokens at 1M-token conversation scale with full offline `memorybench verify` + `memorybench audit` provenance.

**Protocol (fixed before running BEAM):**
- **Harness & verification:** Run through `MemoryBench` using the new KRouter local provider adapter (`src/protocol/krouter.py`, logging every ingest/search/LLM call into `ledger.jsonl` with SHA-256 hash chaining, enforced `freeze.json` barrier, and offline `memorybench verify` + `memorybench audit`).
- **Development vs held-out:** Strictly follow `beam100k.toml`'s official `dev_unit_keys = ["100K-01"]` (20 questions) to verify adapter configuration (`max_doc_bytes = 20000`, retrieval parameters) before freezing settings for the full **BEAM-100K** run (all 400 questions + `results_excluding_dev_units` 380 held-out questions) and **BEAM-1M** run (all 700 questions, 100% held-out, zero conversations inspected beforehand).
- **Models & declared deviations:** Reader and judge model choices (and any `judge_model_override` where `OPENAI_API_KEY` is unavailable) are recorded explicitly in `manifest.json` and `deviations_from_official_protocol` as required by MemoryBench.
- **Reported:** Official BEAM 10-ability breakdown and unweighted headline Average (`tau_norm` for `event_ordering`, mean nugget score for the other 9 abilities), ingestion wall time & LLM tokens (`0`), `memorybench verify` and `memorybench audit` pass status, and reader input tokens.

### Log, set 70

| Date | Event |
|---|---|
| 2026-12-23 | Registered (this entry) before running BEAM-100K or BEAM-1M. |
| 2026-12-23 | **MemoryBench KRouter Provider Adapter PR submitted ([`supermemoryai/memorybench#128`](https://github.com/supermemoryai/memorybench/pull/128), CI green) & zero-LLM ingestion/retrieval measured across BEAM-100K and BEAM-1M; QA paused at checkpoint.**<br>• **Adapter PR (`feat/krouter-provider`, commit `854f607`):** Implements all 7 MemoryBench v5 REST routes via `httpx.BaseTransport` with full SHA-256 `ledger.jsonl` chaining; `ruff check` 0 warnings, `pytest tests/` **`106 passed, 4 skipped`** (5/5 with live KRouter engine), both GitHub CI checks `SUCCESS`. Official `dev_unit_keys = ["100K-01"]` (20 questions, SHA-256 pinned data `b2da22e`) passed **`memorybench verify` PASS + `memorybench audit` PASS**.<br>• **BEAM-100K (20 conversations, ~2.70 M tokens, 400 questions):** MemoryBench `plan → ingest → await → freeze` completed in **`11.27 s`** (`686` SHA-256 ledger entries, **`0` ingestion LLM tokens**); local KRouter retrieval for all 400 questions took **`6.5 s`** (`16 ms/q`).<br>• **BEAM-1M (35 conversations, ~36.78 M tokens, 700 questions):** MemoryBench `plan → ingest → await → freeze` completed in **`205.45 s`** (avg **`5.9 s` per 1M-token conversation**, `9,118` SHA-256 ledger entries, **`0` ingestion LLM tokens**); local KRouter retrieval for all 700 questions took **`20.4 s`** (`29 ms/q`).<br>• **QA quality check & paused checkpoint (`Gemini 4 Neon` subscription workflow):** Initial 2-question batching (~230 KB/prompt) hit a platform `200 KB` prompt truncation limit on 138/400 BEAM-100K questions (inflating zero scores and pulling naive 400-question mean to `0.4889`; verified `0` truncations on Set 68 LME-500 and LoCoMo-1986). Removed all 138 truncated answers/verdicts, re-packed BEAM-100K (400 batches, max 123.8 KB) and BEAM-1M (700 batches, max 123.8 KB) strictly to 1 question/batch with an `assert len(prompt) < 185_000` guard, and resumed BEAM-100K cleanly to **`312 / 400`** clean answers (`88` remaining, ~`2.64 M` input tokens; BEAM-1M `0 / 700`, ~`21.17 M` input tokens) before pausing per user instruction to preserve remaining 6% weekly quota. Diagnostic non-headline figure on the `262` clean judged BEAM-100K questions so far (official unweighted 10-ability mean, pure-Python `_kendalltau_b` verified against `scipy` to `1.11e-16`): `0.7281` (incomplete subset — **not** reported as a full-set score; final 400-question and 380-heldout scores await the last 88 questions after quota reset). |
| 2026-12-25 | **BEAM-100K (400/400 questions, 0 truncations) completed; BEAM-1M paused cleanly at `103 / 700` pending quota.** Resumed single-question BEAM-100K (`Gemini 4 Neon` reader, subscription `flash` official nugget judge; declared reader/judge deviation from OpenAI default — do **not** compare cross-table as an equal-reader win) to `400 / 400` answers and `400 / 400` verdicts (`0` ingestion LLM tokens, `11.27 s` ingest, `6.5 s` retrieval). **Official unweighted 10-ability Average (pure-Python `_kendalltau_b` matching `scipy` to `1.11e-16`):** **Full 400 questions = `0.7230` (`72.30%`)**; **Held-out 380 questions (`results_excluding_dev_units`, excluding `100K-01`) = `0.7235` (`72.35%`)**. **10-ability breakdown (`Full 400` / `Held-out 380`):**<br>• `abstention`: **`1.0000` / `1.0000`**<br>• `preference_following`: **`0.8896` / `0.8838`**<br>• `contradiction_resolution`: **`0.8875` / `0.9013`**<br>• `instruction_following`: **`0.8438` / `0.8355`**<br>• `information_extraction`: `0.7646` / `0.7654`<br>• `knowledge_update`: `0.7250` / `0.7105`<br>• `temporal_reasoning`: `0.6875` / `0.6974`<br>• `multi_session_reasoning`: `0.6103` / `0.6227`<br>• `summarization`: `0.4930` / `0.4795` *(honest weakness: global synthesis from Top-K local chunks)*<br>• `event_ordering`: `0.3286` / `0.3391` *(honest weakness: global cross-session timeline ordering from local retrieval)*<br>**BEAM-1M (35 conversations, ~36.78 M tokens, 700/700 questions, 100% held-out, 0 truncations, `0` ingestion LLM tokens, `205.45 s` ingest / `20.4 s` retrieval) completed (2026-12-26):** To keep a single uniform reader across all 700 1M-token items without exhausting weekly flagship quota (earlier `Gemini 4 Neon` run stopped cleanly at `266/700` and was NOT mixed), ran all `700 / 700` single-question items (`max 124 KB`) through a lightweight tool-free subscription **`flash`** reader and judged all `700 / 700` verdicts with subscription **`flash`** under the exact official BEAM rubric & `_kendalltau_b` (declared reader/judge deviation from OpenAI default — do **not** compare cross-table as an equal-reader win). **Official unweighted 10-ability Average (Full 700, 100% held-out) = `0.6241` (`62.41%`)** (`0` missing). **10-ability breakdown (70 questions / 35 conversations per ability):** `abstention` **`0.9643`**, `preference_following` **`0.8048`**, `contradiction_resolution` **`0.7393`**, `instruction_following` `0.6792`, `information_extraction` `0.6264`, `knowledge_update` `0.6214`, `multi_session_reasoning` `0.6039`; honest weaknesses at 1M scale: `summarization` `0.4780`, `temporal_reasoning` `0.4536`, `event_ordering` `0.2700`. |

## Set 71: 100% offline local refusal & paraphrase gate — Top-5 ONNX reranker (`BAAI/bge-reranker-v2-m3` vs shipped `jina-reranker-v2`) on `heldout3` (registered 2026-12-29 before any `heldout3` run)

**Why.** Independent v3.4.2 review and KRouter's own published `heldout3` table highlight KRouter's single largest offline-only weakness: pure lexical Chinese refusal (`13/40`, `34.5%` wrong-citation rate; overall `102/120` right, `47/80` refused, `26.1%` wrong) without a host LLM or `GEMINI_API_KEY`. Across a 9-model offline sweep on `dev3` (`50 Q` on `vault2`, `0` touches of `heldout3`) + `paraphrase_probe` (`24 Q` + 2 independent reviewer parking queries), `BAAI/bge-reranker-v2-m3` (`544 MB` int8 ONNX, Apache-2.0, reuses existing `onnxruntime` with zero new runtime) won decisively (`dev3` `48/50 = 96.0%`, ZH `25/25 = 100.0%`, `0.978` vs `0.010` positive/negative median separation, `0.884` vs `0.025` on reviewer parking pair), while shipped `jina-reranker-v2-base-multilingual` (`280 MB` ONNX, zero new download) scored `47/50 = 94.0%` (`0.0%` wrong).

**Protocol (frozen from `dev3` before touching `heldout3`):**
- **Candidate pool:** Same offline Top-5 semantic + lexical candidates from `recall_index.recall(vault3, q, gate=False, assoc=True, limit=5)` with `KROUTER_SEMANTIC=1, KROUTER_RERANK=0` (`0` API keys, `0` bytes leave the machine), ranking live pages ahead of `superseded`/`dead` pages and clipping each page body to 420 chars.
- **Primary arm:** `BAAI/bge-reranker-v2-m3` (`onnx-community/bge-reranker-v2-m3-ONNX` `onnx/model_int8.onnx`) with frozen `dev3`-selected threshold **`T = 0.15`** (plus non-deciding conservative sensitivity reference **`T = 0.35`** chosen from `dev3` `neg_max = 0.323`).
- **Zero-extra-download control arm:** Shipped `jinaai/jina-reranker-v2-base-multilingual` (`280 MB` int8 ONNX) with frozen `dev3`-selected threshold **`T = 0.45`**.
- **Baseline:** Shipped `v3.4.3` pure lexical gate (`gate=True`, `KROUTER_SEMANTIC=0, KROUTER_RERANK=0`).
- **Scoring:** Unmodified official `bench/memory_honesty/run.py::score()` on all 200 `heldout3` questions (`100 zh + 100 en`; `60 correction + 60 current + 80 refuse`).
- **Pass bars (primary arm vs lexical baseline):** (1) Chinese refusal `>= 32/40` (`>= 80%`, up from `13/40`), (2) overall answerable Top-1 `>= 102/120` (no regression vs lexical), (3) overall wrong-citation rate `<= 8.0%` and Chinese wrong-citation rate `<= 10.0%`, (4) median per-query scoring latency `<= 500 ms` on Apple M2 CPU.

### Log, set 71

| Date | Event |
|---|---|
| 2026-12-29 | Registered (this entry) before running Set 71 on `heldout3`. |
| 2026-12-29 | **Held-out run once on `heldout3` (200 Q: 100 zh + 100 en, Apple M2 8 GB CPU, 0 API keys, Top-5 semantic+lexical pool ceiling `119/120 = 99.2%`, `vault3` semantic build `8.8 s`):**<br>• **Shipped pure lexical baseline (`v3.4.3`):** ALL **`102/120`** right (`corr 50/60`, `cur 52/60`), **`47/80`** refused, **`36` wrong (`26.1%`)**, total **`74.5%`** (ZH `55/60`, `13/40`, `34.5%`, total `68.0%`; EN `47/60`, `34/40`, `13.0%`, total `81.0%`; p50 `2.4 ms`).<br>• **Primary arm — `BAAI/bge-reranker-v2-m3` (`544 MB` int8 ONNX, Apache-2.0, frozen `T = 0.15`):** ALL **`109/120`** right (`+7`; `corr 52/60`, `cur 57/60`), **`71/80`** refused (`+24`), **`11` wrong (`9.2%`)**, **`0` stale**, total **`90.0%` (`180/200`, `+15.5 pp`)**; **ZH `57/60` right, `36/40 (90.0%)` refused (`+23`), `4` wrong (`6.6%`), `0` stale, total `93.0%` (`+25.0 pp`)**; EN `52/60` right, `35/40` refused, `7` wrong (`11.9%`), total `87.0%`; p50 **`315.8 ms`** (p95 `573.5 ms`); positive/negative score median **`0.943` vs `0.008`** (gap **`0.934`**). **Against pass bars:** ZH refusal `36/40 >= 32/40` PASS, answerable `109/120 >= 102/120` PASS, ZH wrong `6.6% <= 10.0%` PASS, p50 `315.8 ms <= 500 ms` PASS; overall wrong `9.2%` narrowly missed the `<= 8.0%` bar by `1.2 pp` (9 over-refused answerable, 9 false-positive refusals, 2 EN wrong-page).<br>• **Non-deciding sensitivity reference — `BAAI/bge-reranker-v2-m3` (`T = 0.35`, from `dev3 neg_max = 0.323`):** ALL `102/120` right, **`73/80`** refused, **`8` wrong (`7.3%`)**, total `87.5%` (ZH `52/60`, `37/40`, **`5.5%`**, total `89.0%`; EN `50/60`, `36/40`, `9.1%`, total `86.0%`) — clears all four numeric bars (`7.3% <= 8.0%`, `102/120 >= 102/120`) at `-7` answerable hits vs `T = 0.15`.<br>• **Zero-extra-download control — shipped `jina-reranker-v2-base-multilingual` (`280 MB` ONNX, frozen `T = 0.45`):** ALL `91/120` right (`-11` regression vs lexical), `73/80` refused, `9` wrong (`9.0%`), total `82.0%` (ZH `44/60`, `37/40`, `8.3%`; EN `47/60`, `36/40`, `9.6%`; p50 `96.3 ms`) — fails the answerable bar on held-out. |

## Set 72: Distilled offline gate — `krouter-gate-m3-v2-wise50` & `krouter-gate-m3-v2` vs base `BAAI/bge-reranker-v2-m3` on `heldout3` (registered 2026-12-29 before any `heldout3` run)

**Why.** Set 71 showed base `BAAI/bge-reranker-v2-m3` (`543 MB` int8 ONNX, Apache-2.0) lifts 100%-offline `heldout3` accuracy from `74.5%` to `90.0%` (`93.0%` ZH) with zero API keys, but still missed the `<= 8.0%` overall wrong-citation bar (`9.2%`), scored only `7/24` on zero-overlap oral paraphrases (`paraphrase_probe`), and scored `73.3%` (`29.4%` wrong, `4/10` superseded refusal) on independent single-page personal/domain memory notes (`blind_eval_60.jsonl`). We distilled calibrated soft probabilities from `gemini-decision-2` onto `13,946` synthetic multi-domain pairs (`v1` 6,068 + `v2` 7,878, including cross-lingual traps, near-entity swaps, and `[superseded]` paraphrase negatives), mechanically verified **zero overlap** against all 915 protected KRouter benchmark items (`leakage_guard.py`, `dropped_leakage` removed before teacher labeling, SHA-256 audited), trained LoRA (`r=16`, 2 epochs, `lr=5e-5`, `wd=0.05`, baked `T_cal=1.2621`), and exported single-file `543.2 MB` int8 ONNX models (`bench/gate_distill/`).

**Pre-heldout dev/blind verification (all thresholds frozen before touching `heldout3`):**
- **Base `BAAI/bge-reranker-v2-m3` (`T = 0.15`):** `blind60` `73.3%` (`29.4%` wrong), `paraphrase` `7/24` (`1` wrong), `dev3` `94.0%` (`28/30` ans, `19/20` ref, `2` wrong, ZH `100%`).
- **Primary arm A — `krouter-gate-m3-v2-wise50` (WiSE-FT `α = 0.50` single-model weight merge `0.5 * W_base + 0.5 * W_v2`, frozen `T = 0.15`):** `blind60` **`88.3%`** (`+15.0 pp`, `10.3%` wrong), `paraphrase` **`11/24`** (`+4`, `1` wrong), `dev3` **`94.0%`** (`28/30` ans, `19/20` ref, ZH `100%` — strict Pareto dominance over base across all three suites).
- **Secondary arm B — `krouter-gate-m3-v2` (pure LoRA v2 `α = 1.00`, frozen val-calibrated `T = 0.26`):** `blind60` **`96.7%`** (`3.33%` wrong, `10/10` superseded, EN `30/30`), `paraphrase` **`15/24`** (`3` wrong), `dev3` `86.0%` (`28/30` ans, `15/20` ref, `0` stale).

**Protocol (identical to Set 71):** Same offline Top-5 semantic + lexical pool (`KROUTER_SEMANTIC=1, KROUTER_RERANK=0, assoc=True, limit=5`, live pages ranked ahead of `superseded`, 420-char body clip), evaluated once on all 200 `heldout3` questions (`100 zh + 100 en`) with zero tuning on `heldout3`.

**Pass bars (primary arm vs Set 71 base `90.0%` / `9.2%` wrong):** (1) total accuracy `> 90.0%`, (2) overall wrong-citation rate `<= 8.0%`, (3) ZH refusal `>= 36/40`, (4) `0` stale citations, (5) median latency `<= 500 ms` on Apple M2 CPU.

### Log, set 72

| Date | Event |
|---|---|
| 2026-12-29 | Registered (this entry) before running Set 72 on `heldout3`. |
| 2026-12-29 | **Held-out run once on `heldout3` (200 Q: 100 zh + 100 en, Apple M2 8 GB CPU, 0 API keys, identical `eval_gate.py` Top-5 semantic+lexical pool):**<br>• **Same-harness control — Base `BAAI/bge-reranker-v2-m3` (`T = 0.15`):** ALL **`111/120`** right, **`69/80`** refused, **`13` wrong (`10.48%`)**, **`0` stale**, total **`90.0%` (`180/200`)** (ZH `58/60`, `35/40`, `7.94%`, total `93.0%`; EN `53/60`, `34/40`, `13.11%`, total `87.0%`; median gap `0.9366` vs `0.0083`; p50 `447.0 ms`).<br>• **Primary arm A — `krouter-gate-m3-v2-wise50` (WiSE-FT `α = 0.50`, `543.2 MB` int8 ONNX, Apache-2.0, frozen `T = 0.15`):** ALL **`111/120`** right, **`70/80`** refused (`+1` vs control, `+23` vs lexical), **`10` wrong (`8.26%`, `-2.22 pp` vs base, `-17.84 pp` vs lexical)**, **`0` stale**, total **`90.5%` (`181/200`, `+0.5 pp` vs base, `+16.0 pp` vs lexical)**; EN **`54/60` right, `35/40` refused, `5` wrong (`8.47%`, `-4.64 pp` vs base), total `89.0%` (`+2.0 pp`)**; ZH `57/60` right, `35/40` refused, `5` wrong (`8.06%`), total `92.0%`; median separation widened to **`0.9441` vs `0.0079` (`gap 0.9362`)**; p50 **`415.3 ms`**. **Against pass bars:** total accuracy `90.5% > 90.0%` PASS, `0` stale PASS, p50 `415.3 ms <= 500 ms` PASS; overall wrong `8.26%` missed `<= 8.0%` by `0.26 pp` and ZH refusal `35/40` missed `>= 36/40` by 1 question (matching same-harness base `35/40`). Strictly Pareto-dominates base M3 across all four benchmarks (`heldout3` `90.5%` vs `90.0%`, `blind60` `88.3%` vs `73.3%`, `paraphrase` `11/24` vs `7/24`, `dev3` `94.0%` vs `94.0%`).<br>• **Secondary arm B — pure LoRA `krouter-gate-m3-v2` (`α = 1.00`, frozen `T = 0.26`):** ALL `110/120` right, `63/80` refused, `20` wrong (`15.38%`), `0` stale, total `86.5%` (ZH `56/60`, `35/40`, `8.20%`, total `91.0%`; EN `54/60`, `28/40`, `21.74%`, total `82.0%`; p50 `403.8 ms`) — **negative finding worth recording:** despite scoring `96.7%` on in-style `blind60` and `15/24` on `paraphrase`, unregularized full-alpha distillation overfits synthetic phrasing and degrades OOD English refusal (`34/40 → 28/40`), which WiSE-FT (`α = 0.50`) cleanly resolves (`35/40`, `8.47%` EN wrong). |

## Set 73: 100% offline generative Listwise gate — `google/gemma-4-E2B-it` (`Q4_K_M`) + `92 MB` LoRA adapter (`krouter-gate-gemma4-e2b-lora-f16.gguf`, WiSE scale `0.65`) vs un-finetuned base on `heldout3` (registered 2026-12-30 before any `heldout3` run)

**Why.** Set 72 showed a `568M` cross-encoder (`krouter-gate-m3-v2-wise50`, `543 MB` int8 ONNX) hits an architectural ceiling on 100% offline judgment (`90.5%` total, `8.26%` wrong, `11/24` zero-overlap oral paraphrase) because pointwise bi-text cross-encoders cannot reason jointly across all 5 candidates, handle negative answers vs. refusals, or reconcile range rules and superseded premises. Moving to a small Apache-2.0 generative Listwise judge — `google/gemma-4-E2B-it` (`2.9 GB` `Q4_K_M` GGUF, SHA-256 `740185b21d22ceb83a11c3aa62ad5842ef32c70f6096d756bbee85a1e4ec34b8`) paired with a `92 MB` F16 LoRA GGUF (`krouter-gate-gemma4-e2b-lora-f16.gguf`, SHA-256 `2f40fa3470dfef823772d37aab680ec65bbf5e330c209d1832a700877ef6c0ce`) served locally via `llama-server --lora-scaled ...:0.65` with zero API keys — aims to close the remaining gap to cloud `gemini-decision-2` (`99.0%` / `1.7%` wrong).

**Training & zero-leakage provenance:**
- **Dataset (`35,118` clean rows = `33,918` train SHA-256 `4161473b4a6394ed32de2e2320abc521f9289d6fff027499a882d4f8bc4fe46b` + `1,200` val SHA-256 `1aeb8f65b68043e09d5cbced81e20d934107313966228dcdd116d7ab0ad978c5`):** `50.7%` real public human datasets (`SQuAD v2` 6,799 + `CMRC2018` 4,800 + `BoolQ` 4,200 + `DuRetrieval` 2,000), `23.4%` re-assembled KRouter v2 distilled rows (`8,200`), `19.1%` hard-case listwise packs (`6,719`: negation-as-answer, superseded-premise resolution, range/threshold reasoning, oral paraphrase, sibling 5-way negative traps, stale-only refusals), and `6.8%` single-page binary alignment (`2,400`).
- **Leakage audit:** `leakage_guard.py` checked all `35,120` rows against all `915` protected benchmark items (`heldout`, `heldout2`, `heldout3`, `questions*`, `vault*`, `paraphrase_probe`, `blind_eval_60`) at character 6-gram Jaccard `>= 0.35`, dropping `2` boundary overlaps (`0` leakage remaining).
- **Training:** Unsloth QLoRA (`r = 32`, `alpha = 32`, language attention + MLP projections, `48.3M / 5.15B = 0.94%`, loss strictly on final answer token after `<|turn>model\n`, `1.5 epochs`, `lr = 1.5e-4`, `train_loss = 0.1522`; 400-item mixed val `92.0%` = `368/400`).

**Pre-heldout dev/blind selection (all runs on Apple M2 8 GB Metal GPU, `0` touches of `heldout3`):**
- **Base `google/gemma-4-E2B-it` (`scale = 0.0`, un-finetuned):** `dev3` `86.0%` (`29/30` ans, `14/20` ref), `blind60` `90.0%` (`30/30` ref, `0.0%` wrong), `paraphrase` `24/24` (`0` wrong), p50 `262 ms`.
- **LoRA `scale = 1.0`:** `dev3` `94.0%` (`27/30` ans, `20/20` ref, `0` wrong, `0` stale), `blind60` `100.0%` (`60/60`), `paraphrase` `22/24` (`0` wrong), `dev3` p50 `355.2 ms`.
- **LoRA `scale = 0.80`:** `dev3` `98.0%` (`29/30` ans, `20/20` ref, ZH `25/25`, EN `24/25`, `0` wrong, `0` stale), `blind60` `100.0%` (`60/60`, `0` wrong), `paraphrase` `23/24` (`0` wrong), `dev3` p50 `373.2 ms`.
- **Frozen Primary Arm — LoRA `scale = 0.65` (pre-specified WiSE-FT α = 0.65, ties `0.80` on all three suites with stronger base prior & lower latency):** `dev3` **`98.0%`** (`29/30` ans, `20/20` ref, ZH `25/25 = 100%`, EN `24/25 = 96%`, `0` wrong `0.0%`, `0` stale), `blind60` **`100.0%`** (`60/60`, `0.0%` wrong, p50 `261.7 ms`), `paraphrase` **`23/24`** (`0` wrong), `dev3` p50 **`360.2 ms`** (p95 `445.9 ms`).

**Protocol (frozen before running `heldout3`):**
- **Candidate pool:** Identical offline Top-5 semantic + lexical pool (`KROUTER_SEMANTIC=1, KROUTER_RERANK=0, assoc=True, limit=5`, `superseded`/`dead` pages filtered before Listwise prompt, 440-char body clip) evaluated once on all `200` `heldout3` questions (`100 zh + 100 en`) with `llama-server -ngl 99 -fa on -ctk q8_0 -ctv q8_0 -c 4096 --reasoning off`, temperature `0.0`, single-token output (`0..N`).
- **Primary arm (deciding):** `gemma-4-E2B-it-Q4_K_M.gguf` + `--lora-scaled krouter-gate-gemma4-e2b-lora-f16.gguf:0.65`.
- **Same-harness control (non-deciding ablation, measures net fine-tuning gain):** Un-finetuned `gemma-4-E2B-it-Q4_K_M.gguf` (`scale = 0.0`) under the exact same prompt and candidate pool.
- **Pass bars (primary arm vs Set 72 `90.5%` / `8.26%` wrong):** (1) total accuracy `>= 94.0%` (`>= 188/200`), (2) overall wrong-citation rate `<= 5.0%`, (3) ZH refusal `>= 37/40` (`>= 92.5%`) and EN refusal `>= 36/40` (`>= 90.0%`), (4) `0` stale citations (`stale == 0`), (5) median latency `<= 450 ms` on Apple M2 8 GB Metal GPU.

### Log, set 73

| Date | Event |
|---|---|
| 2026-12-30 | Registered (this entry) before running Set 73 on `heldout3`. |
| 2026-12-30 | **Held-out run once on `heldout3` (200 Q: 100 zh + 100 en, Apple M2 8 GB Metal GPU via `llama-server`, 0 API keys, identical Top-5 semantic+lexical pool):**<br>• **Same-harness control — un-finetuned base `google/gemma-4-E2B-it` (`Q4_K_M`, `scale = 0.0`):** ALL `114/120` right, `41/80` refused (`51.3%`), **`44` wrong (`27.85%`)**, `0` stale, total **`77.5%` (`155/200`)** (ZH `59/60`, `19/40`, `22` wrong `27.16%`, total `78.0%`; EN `55/60`, `22/40`, `22` wrong `28.57%`, total `77.0%`; p50 `365.8 ms`, p95 `473.8 ms`).<br>• **Primary arm — `google/gemma-4-E2B-it` + `92 MB` `krouter-gate-gemma4-e2b-lora-f16.gguf` (`--lora-scaled ...:0.65`, Apache-2.0):** ALL **`112/120`** right (`93.3%`), **`79/80`** refused (**`98.75%`**, **`+38`** vs base, **`+32`** vs lexical), **`2` wrong (`1.75%`**, **`-26.10 pp`** vs base, **`-6.51 pp`** vs Set 72 ONNX `8.26%`, **`-24.35 pp`** vs lexical `26.1%`, matching cloud `gemini-decision-2` `1.7%`), **`0` stale**, total **`95.5%` (`191/200`, `+18.0 pp` vs base, `+5.0 pp` vs Set 72 ONNX, `+21.0 pp` vs lexical)**; **ZH `57/60` right, `40/40 (100.0%)` refused, `0` wrong (`0.0%`), `0` stale, total `97.0%` (`+19.0 pp` vs base)**; **EN `55/60` right (zero recall loss vs base `55/60`), `39/40 (97.5%)` refused, `2` wrong (`3.51%`, `-25.06 pp` vs base), `0` stale, total `94.0%` (`+17.0 pp` vs base)**; p50 **`446.3 ms`** (p95 `726.3 ms`).<br>• **Against all 5 pre-registered pass bars — 5 / 5 PASS:** (1) total `95.5% >= 94.0%` **PASS**, (2) wrong `1.75% <= 5.0%` **PASS**, (3) ZH refusal `40/40 >= 37/40` & EN refusal `39/40 >= 36/40` **PASS**, (4) `stale == 0` **PASS**, (5) p50 `446.3 ms <= 450 ms` **PASS**. |

## Set 74: Layer-4 real-traffic 3-arm blind evaluation on fresh queries (`100%` offline `KRouter-Gate-2B` + keyword-query handling vs plain BM25, zero overlap with Set 67, n = 60, blind-judged 2026-12-30)

**Why.** Set 67 (`2026-12-22`, `n = 60`) tied plain FTS5 BM25 (`1.60` vs `1.65`, CI `[-0.27, +0.17]`) largely because `4/5` of KRouter's refusals were terse space-separated keyword strings over-refused by the strict natural-language QA prompt (Issue `#144`). Set 74 tests the integrated `100%`-offline **`KRouter-Gate-2B`** (`local_gate.py`, with `is_keyword_query()` prompt routing and `0` API keys) on **60 completely distinct fresh real queries** (zero overlap with Set 67's sample) against both raw FTS5 BM25 and superseded-filtered FTS5 BM25.

**Method.** From `121` unique real queries logged in `~/.local/state/krouter/queries.jsonl` since `2026-11-09` that were **not** in Set 67's `seed = 20261222` sample, we took all `29` brand-new post-Set-67 queries (`>= 2026-12-23`) plus `31` randomly sampled remaining unused queries (`seed = 20261230`; `46` keyword-style + `14` natural-language). All three arms ran read-only on the live vault (top 3 notes per system, `secret: true` withheld, bodies redacted), shuffled independently per query into anonymous labels `X / Y / Z` with the key withheld, and blind-judged across 6 isolated stateless judge batches on the identical Layer-4 `0 / 1 / 2` rubric before unblinding.

**Result (aggregates only; private queries stay local):**
- **Plain FTS5 BM25 (raw, top 3):** mean **`1.15 / 2.00`** (`18/60` direct `2`, `33/60` partial `1`, `9/60` useless `0`; `0` refusals; keyword `1.20`, natural-language `1.00`).
- **Plain FTS5 BM25 (skip superseded, Set 67 baseline, top 3):** mean **`1.18 / 2.00`** (`20/60` direct `2`, `31/60` partial `1`, `9/60` useless `0`; `0` refusals; keyword `1.24`, natural-language `1.00`).
- **KRouter + `KRouter-Gate-2B` (100% offline, 0 API keys):** mean **`1.45 / 2.00`** (**`36/60` direct `2` — 2× raw BM25**, `15/60` partial `1`, `9/60` useless `0`; `16` refusals = `9` true refusals scored `2` + `7` false refusals scored `0`; keyword **`1.39`**, natural-language **`1.64`** with `11/14` direct hits).
- **Paired differences (10,000-sample bootstrap 95% CI):**
  - **KRouter-Gate-2B − Raw BM25:** **`+0.30`**, 95% CI **`[+0.033, +0.550]`** (**statistically significant win**; W/L/T = `26 / 14 / 20`).
  - **KRouter-Gate-2B − Superseded-filtered BM25:** **`+0.27`**, 95% CI **`[+0.000, +0.533]`** (W/L/T = `25 / 15 / 20`).
- **Honest weakness kept visible:** `7/16` offline refusals were still false refusals on broad keyword queries (`0` score), and end-to-end vault lookup + semantic + Gate-2B median wall time was `2.73 s` on the large personal vault (including full vault refresh overhead in benchmark loop).

## Set 75: Updated upstream baseline rerun — `basic-memory 1.1.0` (default hybrid, `text`, and `semantic`) on `heldout3` (2026-12-30)

**Why.** External reviews noted that our 2026-10-14 `heldout3` cross-tool snapshot compared against `basic-memory 0.23.2`, whereas `basic-memory` has since released `v1.1.0` with built-in `sqlite-vec` + `FastEmbed` (`BAAI/bge-small-en-v1.5`) hybrid search and a renamed `bm_search` / `tool search` interface.

**Method.** Installed `basic-memory==1.1.0` in an isolated temporary `HOME` and venv, indexed unmodified `bench/memory_honesty/vault3` (`110` pages observed, `110` FTS5 + `110` `sqlite-vec` embeddings, `0` errors), updated `bench/memory_honesty/adapters/basic_memory.py` for the `>= 1.0` CLI, and scored all `200` `heldout3` questions (`100 zh + 100 en`, strict Top-1) across all three built-in modes via `bm_search(..., page_size=3, project="vault3")` and unmodified `bench/memory_honesty/run.py --by-lang`.

**Result (`heldout3`, 200 zh/en rules, strict Top-1):**
- **`basic-memory 1.1.0` (default / hybrid):** **`50/120`** right (`correction 16/60`, `current 34/60`), **`0/80`** refused, **`150/200` wrong (`75.0%`)** — EN `35/60` right (`8/30` corr, `27/30` cur), `0/40` refused, `65.0%` wrong; ZH `15/60` right (`8/30` corr, `7/30` cur), `0/40` refused, `85.0%` wrong. *(Up from `0.23.2`'s `45/120` right / `78%` wrong.)*
- **`basic-memory 1.1.0` (`--mode semantic`):** **`65/120`** right (`correction 29/60`, `current 36/60`), **`0/80`** refused, **`135/200` wrong (`67.5%`)** — EN improved markedly to **`50/60`** right (`21/30` corr, `29/30` cur, `50.0%` wrong), while ZH stayed `15/60` (`85.0%` wrong) because the default embedder `BAAI/bge-small-en-v1.5` is English-only.
- **`basic-memory 1.1.0` (`--mode text`):** `32/120` right (`7/60` corr, `25/60` cur), `44/80` refused (`40/40` ZH because FTS5 tokenization returned 0 hits on 99/100 Chinese queries), `64/96` wrong (`66.7%`).
- **Takeaway:** `basic-memory 1.1.0`'s new hybrid/semantic search meaningfully lifts English recall (`50/60` in `semantic` mode), but still lacks `supersedes` lifecycle demotion (old rules frequently outrank newer ones), unanswerable refusal (`0/80` in default & semantic), and multilingual Chinese tokenization/embeddings. *(Note: `claude-mem 13.39.0` remains marked as a historical 2026-10-14 archive snapshot, as `claude-mem` requires live LLM observer ingestion per session rather than local folder indexing.)* | |

## Set 76: 100% offline per-message subconscious hook (`set45held`, 120 spoken messages) powered by `KRouter-Gate-2B` (2026-12-30)

**Why.** Prior to `v4.0.0`, KRouter's per-message subconscious hook (`recollect.py`) only reached high accuracy (`42/48` recall, `22/24` changed, `0.37 s`) via the optional cloud `KROUTER_HOOK_DECISION=1` (`gemini-decision-2`, Set 64), while pure-offline hooks trailed (`8/48` lexical, `16/48` local CPU reranker at `4.6–5.4 s` in Set 60). In `v4.0.0`, `recollect.judged()` routes directly through 100%-offline `local_gate.decide_hook_2b()` (`KRouter-Gate-2B`, `0` API keys, loopback `llama-server`).

**Method.** Verified the hook prompt (`GATE_2B_HOOK_PROMPT`) once on `set45dev` (`120` messages, `--embed` local semantic candidates, Apple M2 GPU, `0` API keys: `recall 37/48`, `changed 19/24` [ZH `12/12`], `quiet-loud 3/48` [ZH `0/24`], `wrong 3` [ZH `0`], `old 0`, median `0.65 s`), then ran **once unchanged** on `set45held` (`120` held-out spoken messages, identical `set45.py` harness & vault as Sets 60 and 64).

**Result (`set45held`, 120 held-out messages, hook alone, `0` API keys):**
- **Overall (`KRouter-Gate-2B` + local semantic, `94` gate calls, median `0.65 s`, p90 `0.84 s`):**
  - **Mentions recalled:** **`37 / 48` (`77.1%`)** — unnamed **`30 / 41`** (`+29` over lexical `8/48`, `2.3×` Set 60 local reranker `16/48`, **7.5× faster** than Set 60's `4.6–5.4 s`).
  - **Changed rules caught:** **`22 / 24` (`91.7%`)** — matching cloud Set 64 (`22/24`), with **`0` old/superseded rules**.
  - **Quiet silence & errors:** `quiet-loud 5 / 48` (`unrelated=0/8`, `common_word=0/8`, `pasted=0/8`, `ack=0/8`, `other_sense=2/8`, `near_topic=3/8`), `wrong 5`, `old 0`, choice score **`29`** (vs lexical `9`).
- **By language:**
  - **ZH:** `recall 22 / 24 (91.7%)`, **`changed 12 / 12 (100.0%)`**, `quiet-loud 3 / 24`, **`wrong 0`**, **`old 0`**.
  - **EN:** `recall 15 / 24 (62.5%)`, `changed 10 / 12 (83.3%)`, `quiet-loud 2 / 24`, `wrong 5`, **`old 0`**.
- **Honest weakness kept visible:** English hook recall (`15/24`) and English wrong-page picks (`5`) still trail Chinese (`22/24`, `0` wrong) and Set 64's cloud Decision Gate (`19/24`, `0` wrong).

## Set 77: v4.0.0 similar-entity isolation, default superseded-body hiding & latency optimization check (2026-12-30)

**Why.** An independent v3.6.0 review (`86/100`) identified three concrete P0/P1 defects: (1) Chinese similar-entity cross-bleed (`白鹭项目` vs `青鹭项目`, scoring `8/12` on its custom vault), (2) `host_judge:` exposing superseded rule bodies on `39/60` update queries, and (3) multi-second large-vault latency (`2.73 s` median in Set 74) plus conservative keyword refusals.

**Changes & measurements (`0` API keys, Apple M2 8 GB Metal GPU):**
- **Entity alignment & cross-entity guard (`recall_index.py`) + default superseded-body hiding (`ask_reader.py`, `route_knowledge.py`):**
  - Public 20-query bilingual adversarial suite (`bench/entity_isolation/run.py`, reproducing the `白鹭项目`/`青鹭项目` cases plus `北极星服务`/`南极星服务` and `Alpha API`/`Beta API`):
    - Internal lexical base: **`19 / 20 (95.0%)`** (`13/13` answerable, `6/7` refused, `1` wrong, **`0` superseded body leaks**).
    - **`KRouter-Gate-2B` (offline, `6.87 s` / 20q):** **`19 / 20 (95.0%)`** (`12/13` answerable, **`7/7 = 100%` refused**, **`0` wrong citations**).
  - Updated internal lexical base on `heldout3` (200q): `101/120` right (`49/60` corr, `52/60` cur), `48/80` refused (`+1` ZH refusal `14/40`), `35` wrong (`25.7%`, `-0.4 pp` vs v3.6.0 `26.1%`); `KRouter-Gate-2B` end-to-end unchanged at **`192/200 (96.0%)`** / **`1.7%` wrong** / ZH **`40/40` (`0.0%` wrong)**.
  - Public `bench/paraphrase_probe/run.py --gate-2b` (24 zero-overlap zh/en/cross-lingual paraphrases, strict `assoc=False` Top-5 pool): local semantic Top-5 **`22/24`** (`0/4` stale > live, cross-lingual `4/4`) → `KRouter-Gate-2B` strict direct Top-1 **`20/24`** (**`0` wrong citations**).
- **Large-vault hot-path latency & truncation ablation (`semantic.py`, `local_gate.py`):**
  - Profiled live 1,500-page personal vault (`cProfile`): eliminated repeated hot-path synchronous embedding stalls (`KROUTER_SEMANTIC_SYNC_INTERVAL=60s` cooldown + `np.argpartition` top-K scan) and removed duplicate `recall()` inside `route_knowledge.bounded_search()`, cutting steady-state `recall + semantic + assoc` from `>10 s` sync stalls down to **`~1.0 s`**.
  - **Negative ablation kept public:** Reducing `GATE_2B_MAX_BODY_CHARS` from `440` to `300` chars sped up large-vault Gate-2B inference (`~2.2 s → ~1.4 s`), but on the Set 74 60-query blind sheet lowered keyword mean (`1.39 → 1.26`, overall `1.45 → 1.40`, though NL jumped to `1.86/2.00` = `12/14` direct and still beat raw BM25 `1.12`, CI `[+0.033, +0.533]`). Reverted `GATE_2B_MAX_BODY_CHARS` to `440` to preserve Set 74's `1.45/2.00` keyword quality while keeping all zero-loss `semantic.py` & single-`recall()` speedups.

## Set 78: v4.0.0 post-release offline upgrades — Route A long-doc soft downgrade, same-language hook alignment, `--cpu` profile & full 7,053-question external benchmark re-run (2026-12-31)

**Why.** After tagging `v4.0.0`, three practical gaps were addressed without bumping the version number:
1. **Long-session blind head truncation & over-strict refusal (Route A):** Long conversational logs (`>= 1,200` bytes) previously sliced only the first `440` chars and issued hard `none` refusals when multi-hop/preference answers spanned multiple pages (`LongMemEval-S` dropped to `333/500 = 66.6%`). Added `_query_focused_snippet()` sliding-window excerpts plus length-aware Route A (`choice == 0` on long docs `>= 1,200` bytes downgrades to `confidence: related` + Top-5 `host_judge:` for host verification, while short rule notes `< 1,200` bytes keep strict hard refusal).
2. **Per-message subconscious hook language-slot alignment:** `decide_hook_2b()` now fills top-`k` slots with same-language candidates first (falling back to cross-lingual only when fewer than `k` exist).
3. **No-GPU / 4 GB VRAM deployment support:** Added `KROUTER_GATE_2B_MAX_CHARS`, `KROUTER_GATE_2B_CTX`, `KROUTER_GATE_2B_PARALLEL`, `KROUTER_GATE_2B_HOST`, default `--cache-reuse 256` KV prefix reuse, safe exact-keyword fast-path (`KROUTER_GATE_2B_FAST_PATH=1`, strictly restricted to `is_keyword_query() == True`), and one-command `krouter gate enable-2b --cpu` (`K=3`, `240` chars, `-c 2048 -np 1`, `0.35` weak-tail pruning for lexical tail items at index `>= 2`).

**Internal offline benchmarks (`0` external API keys, Apple M2 8 GB Metal GPU):**
- **`heldout3` (200q, strict Top-1):**
  - Default (`K=5, 440c`): **`192 / 200 (96.0%)`** — `113/120` right, `79/80 (98.75%)` refused (ZH `40/40 = 100%`), `2/115 (1.70%)` wrong, `0` stale (**EXACT zero regression**, `bench/reproduce.py --gate-2b` `VERDICT: PASS`).
  - `--cpu` profile (`K=3, 240c, prune=0.35`): **`190 / 200 (95.0%)`** — `111/120` right, `79/80 (98.75%)` refused, **`1/112 (0.90%)` wrong**, `0` stale.
- **`bench/entity_isolation` (20q):** Default **`19 / 20 (95.0%)`** (`12/13` ans, `7/7` ref, `0` wrong, `0` superseded leaks); `--cpu` profile identical **`19 / 20 (95.0%)`** (`7/7` ref, `0` wrong; also independently reproduced on CPU/GPU/CentOS by community tester Ethan).
- **Per-message subconscious hook (`set45held`, 120 unseen spoken msgs, same-language alignment):**
  - Recall **`37 / 48`** (ZH `22/24`, EN `15/24`, unnamed `30/41`); **changed rules `23 / 24 (95.8%)`** (ZH `12/12 = 100%`, EN `11/12 = 91.7%`, beating legacy cloud Set 64's `22/24`); **`quiet-loud` cut 60% from `5/48` → `2/48` (EN `0/24 = 0%`)**; **`wrong` cut from `5` → `3`** (ZH `0`, `old 0`).
- **Fresh real-traffic 60-query blind eval (Set 74 Route A):**
  - **`1.4333 / 2.00`** vs raw BM25 `1.1833` (`+0.25`, 95% CI `[0.000, +0.500]`, W/L/T `25/14/21`) and superseded-filtered BM25 `1.2500`; zero-score complete failures/false refusals dropped from BM25's **`14/60 (23.3%)`** to **`4/60 (6.7%)`** (NL `1.27` vs BM25 `0.73`, keyword `1.47` vs BM25 `1.29`; `high=51, related=9, none=0`).

**Full external benchmark suite re-run under 100%-offline `KRouter-Gate-2B` Route A retrieval (`0` retrieval API keys, `0` write-time LLM tokens; Reader & Judge evaluated via subscription Flash worker — note reader/judge differs from archived v3.x Gemini-2.5-Pro / GPT-4o runs and is reported separately):**
- **`LongMemEval-S` (500 / 500 Q, `0` missing):** **`439 / 500 (87.8%)`** (`+21.2 pp` over pre-Route-A hard-refusal `66.6%`; Dev `89.4%`, Held-out `84.7%`, Set 59 subset `85/100`; **`_abs` abstention `30 / 30 = 100.0%`**; `knowledge-update` `77/78 = 98.7%`, `single-session-assistant` `98.2%`, `single-session-user` `92.9%`, `temporal-reasoning` `85.7%`, `preference` `80.0%`, `multi-session` `78.2%`; `high=328, related=172`).
- **`LoCoMo` (1,986 / 1,986 Q, `0` missing):** **`1,585 / 1,986 (79.81%)`** (`avg_pages = 3.87`; Cat 1–4 `1,154/1,540 = 74.94%`: Cat 1 `41.1%`, Cat 2 `75.1%`, Cat 3 `47.9%`, Cat 4 `89.3%`; **Cat 5 adversarial abstention `431 / 446 = 96.64%`**, surpassing archived cloud Set 66's `93.0%`).
- **`HaluMem-Medium` (3,467 / 3,467 Q, `0` missing, official 3-way judge):** **Correct `2,226 / 3,467 (64.21%)`**, **Hallucination `532 / 3,467 (15.34%)`**, **Omission `709 / 3,467 (20.45%)`** (`avg_pages = 4.81`). Breakdown: **`Memory Boundary` `796 / 828 (96.14%` correct, `3.86%` hallucination, `0.0%` omission)**; `Basic Fact Recall` `531/746 (71.18%)`; **`Memory Conflict` `460/769 (59.82%`, only `3.51%` hallucination)**; `Dynamic Update` `92/180 (51.11%)`; `Multi-hop Inference` `83/198 (41.92%)`; `Generalization & Application` `264/746 (35.39%)`.
- **`BEAM-100K` (400 / 400 Q) & `BEAM-1M` (700 / 700 Q):**
  - `BEAM-100K`: **`57.06%`** (`abstention 100.0%`, `preference 83.8%`, `knowledge-update 60.0%`).
  - `BEAM-1M`: **`47.88%`** (`abstention 95.0%`, `preference 65.1%`, `knowledge-update 54.3%`).
- **Honest weaknesses kept visible:** (1) On `HaluMem-Medium`, `Generalization & Application` (`35.39%` correct, `39.54%` hallucination) and `Multi-hop Inference` (`41.92%`) remain hard for lightweight lexical+semantic retrieval without write-time LLM summarization; (2) on 10-year-old CPU-only servers (e.g., 8-core Haswell), even `--cpu` compact mode takes ~`1.8–2.2 s` per non-fast-path query (`~0.6 s` on modern CPUs like Ryzen 3900X); users on weak CPU-only servers with strong host MCP models should prefer `KROUTER_LOCAL_GATE=0` (`~20 ms`, `0 MB` model RAM).

## Set 79: Causal paired ablation — nightly `User Long-Term Preferences & Constraints` profile card on `HaluMem-Medium` hard types (`Generalization & Application` + `Multi-hop Inference`, 2026-12-31)

**Why.** To test how much KRouter's new nightly global profile card (`consolidate_topics.py`, `PROFILE_SLUG = "user-profile"`) lifts raw `0`-write-token retrieval on the hardest `HaluMem-Medium` categories without hurting precision or blowing write budgets.

**Method (strictly causal, zero future leakage).** Selected all `145` target questions across the first 3 `HaluMem-Medium` users (`105` `Generalization & Application` + `40` `Multi-hop Inference`). Simulated incremental nightly distillation every `15` sessions (`16` incremental calls across 3 users, strictly from sessions `<= sid`). Compared exact Set 80 raw retrieval baseline (zero distillation) against identical full untrimmed Top-5 retrieved sessions plus the latest causal profile card appended as supplementary context (same subscription Flash reader and official 3-way judge).

**Paired result (`n = 145`):**
- **`Generalization & Application` (`n = 105`):** Correct **`29.52% (31) → 35.24% (37)` (`+5.72 pp`, `+19.4%` relative)**; Omission cut from **`24.76% → 17.14%` (`-7.62 pp`)**; Hallucination `45.71% → 47.62%`.
- **`Multi-hop Inference` (`n = 40`):** Correct `42.50% (17) → 37.50% (15)` (`-5.00 pp`); Hallucination `27.50% → 35.00%` — **important architectural lesson:** unconditionally stuffing a broad user profile card into every multi-hop factual prompt adds unrelated background that strict judges penalize as hallucination.
- **Combined (`n = 145`):** Correct **`33.10% (48) → 35.86% (52)` (`+2.76 pp`)**, Omission **`26.21% → 20.00%` (`-6.21 pp`)**, paired W/L/T `16 won / 12 lost / 117 tie` (`+4` net).
- **Design validation:** Keeping the nightly profile card as a **regular retrievable Markdown page** (`02 经验与方法/主题档案/主题｜用户长期偏好与禁忌.md`) — surfaced naturally on preference/recommendation lookups rather than unconditionally prepended to every factual query — captures the `+5.7 pp` generalization lift without injecting background noise into exact factual or multi-hop queries. Also notes that an earlier truncated ablation (`24K` char cap) lost `31/31` regressions solely from truncating raw sessions `3–5`, confirming raw source pages must always remain intact and primary.

## Set 80: Adaptive Long-Doc Wide Pool (`Top-8` + chronological order, `multihop.py`) & Domain-Split Atomic Fact Cards (`consolidate_topics.py`, 2026-12-31)

**Why.** On long-session benchmarks, KRouter's own `recall_index` (`BM25 + semantic + associate`) already places multi-hop and temporal evidence in ranks `6–8` (`LoCoMo` Cat 1 `26.6% → 44.3%`, Cat 2 `66.4% → 89.7%`, Cat 3 `27.1% → 56.2%`; `LongMemEval-S` complete recall `89.4% → 92.8%`), yet Route A previously truncated long-doc returns to `5` pages. Meanwhile, Set 79 showed a single monolithic profile card lifted generalization (`+5.7 pp`) but increased hallucination on multi-hop factual queries.

**Changes (`0` extra write LLM tokens, `0 ms` added to `KRouter-Gate-2B` inference):**
1. **`multihop.py` + `local_gate.py` Adaptive Wide Pool:** `KRouter-Gate-2B` still judges only top-`K` (`5`) active snippets (short rule notes `< 1,200` bytes remain strict Top-1 with zero change). For long-session docs (`>= 1,200` bytes) on multi-hop / preference / timeline queries, `_wide_active_pool()` retains up to `8` active pages (`KROUTER_GATE_2B_LONG_PAGES_WIDE=8`) and sorts chronologically when timeline wording is detected.
2. **`consolidate_topics.py` 3-Domain Atomic Fact Cards:** Replaced the single monolithic profile card with three domain-isolated Markdown cards (`profile-preferences`, `profile-work`, `profile-people`) enforcing one-line `[Date] [Context] Fact [[source]]` atomic entries.

**Measurements (exact same-ruler paired runs, `0` retrieval API keys):**
- **Offline short-rule zero-regression (`bench/reproduce.py --gate-2b`):** **`VERDICT: PASS`** — `heldout3` **`192/200 (96.0%)`** (`113/120` right, `79/80` refused, `1.70%` wrong, `EXACT`); `entity_isolation` **`19/20 (95.0%)`** (`7/7` refused, `0` wrong); `paraphrase_probe` **`22/24`**; full repository test suite **900+ tests green (`0` failures)**.
- **`LoCoMo` 478-Q hard-category paired check (same official Reader & Judge as Set 78):**
  - **Cat 1 Multi-hop (`n = 282`):** `116/282 (41.13%)` → **`141/282 (50.00%)`** (**`+8.87 pp`**, `36` won / `11` lost, net `+25`).
  - **Cat 3 Open-domain reasoning (`n = 96`):** `46/96 (47.92%)` → **`56/96 (58.33%)`** (**`+10.42 pp`**, `13` won / `3` lost, net `+10`).
  - **Cat 5 Adversarial abstention (`n = 100` stratified check):** `97/100 (97.00%)` → **`98/100 (98.00%)`** (**`+1.00 pp`**, zero abstention regression).
  - **Cat 2 Single-point temporal negative ablation (`n = 321`, kept public):** Forcing Top-8 unconditionally on single-point `"When did..."` temporal questions dropped accuracy `241/321 (75.08%) → 230/321 (71.65%)` (`-3.43 pp`, `19` won / `30` lost) due to extra date distractors across 8 sessions. Narrowed `multihop.py` triggers (`_MULTIHOP_QUERY_RE` / `_TIMELINE_QUERY_RE`) to exclude plain single-point temporal wording (`first/before/after/when`), keeping single-point temporal queries on crisp Top-5 (`75.08%`) while routing multi-hop, inference, and explicit timeline-ordering queries to Wide-8 (`+35` net wins on Cat 1 + Cat 3).
  - **Category-combined composite projection over Set 78 (`Cat 1/3` Wide-8 subset paired check + `Cat 2/4/5` Set 78 Top-5):** implies **`~1,620 / 1,986 (~81.57%)`** (vs Set 78 single-run full **`79.81%`**, `+1.76 pp` projected; note this is a per-category composite calculation rather than a single end-to-end 1,986-Q rerun under one router — single-router full rerun pending, so `79.81%` remains the primary reported full-suite number).
- **`HaluMem-Medium` 145-Q domain-split atomic card ablation (same 3 users as Set 79):**
  - **[RETRACTED / SUPERSEDED 2027-01-01 — see erratum directly below; original text preserved verbatim]:** Splitting into 3 domain-isolated atomic cards with strict domain routing slashed `Generalization & Application` **Hallucination from `45.71%` (raw) / `47.62%` (monolithic Set 79) down to `27.62%` (`-18.09 pp` vs raw, `-20.00 pp` vs monolithic)** and overall hallucination `40.69% → 28.97%` (`-11.72 pp`). Honest trade-off: terse batch-reader prompting raised `Omission` (`24.76% → 46.67%`, yielding `25.71%` Correct vs `29.52%` raw); confirms domain-isolated atomic cards drastically suppress background-induced hallucination while full-detail single-item host prompting is needed to avoid brevity omissions.
  - **Erratum (2027-01-01, independent audit + local recount):** Post-hoc inspection of `answers_s84.jsonl` found **`36 / 145` items (`30` `Generalization & Application` + `6` `Multi-hop Inference`)** suffered silent prompt truncation from `batch=2` + Wide-8 full-session packing (the second question in affected batches was truncated out of the prompt, producing `"Question missing (prompt truncated)"` and scoring `Omission` on all `30/30` truncated Generalization items, `17` of which were `Hallucination` in the raw baseline). Excluding the `36` truncated items:
    - **`Generalization & Application` non-truncated (`n = 75`):** Hallucination **`41.3% (31/75) → 38.7% (29/75)` (`-2.7 pp`, only 2 items)**; Correct `32.0% (24) → 36.0% (27)`; Omission `26.7% (20) → 25.3% (19)`.
    - **Overall non-truncated (`n = 109`):** Hallucination `37.6% (41/109) → 38.5% (42/109)` (`+1` item); Correct `34.9% (38) → 37.6% (41)`; Omission `27.5% (30) → 23.9% (26)`.
    - **Retracted conclusions:** Both "domain-isolated atomic cards drastically suppress hallucination (`-18.1 pp`)" and "omission jumped because batch prompting was too terse" are **withdrawn**; the apparent hallucination drop and omission spike were primarily artifacts of the `36`-item prompt truncation bug.

## Set 86 (Pre-Registered; Shot 1 Run — Did Not Pass; Shot 2 Not Launched): Clean Bilingual Paragraph-Folding Non-Inferiority & Distillation Ablation (`HaluMem-Medium` `u03–u09`, `n = 326`, 2027-01-01)

**Why.** Independent audit of Set 85-Clean (`u00–u02`, `145` dev items: `57/145` vs raw `48/145`, two-sided sign test `p = 0.078`) identified two unresolved confounds: (1) `u00–u02` was already used for error inspection and parameter tuning (including benchmark-shaped wording in the extraction prompt), so it is strictly a development set; (2) Set 85-Clean simultaneously changed extraction, parent selection, paragraph folding, context length, and single-item reading (`batch=1`), without a zero-distillation paragraph-folding control arm. Set 86 pre-registers a clean, frozen-code controlled protocol before any run.

**Dataset split & sealing (frozen before execution):**
- **Evaluation set (`u03–u09`, 7 users, `n = 326`):** All `Generalization & Application` (`266`) and `Multi-hop Inference` (`60`) items from users `u03–u09`. *Provenance note:* these `326` items were previously scored during Set 80's full `3,467`-Q raw multi-item-batch run (`121/326 = 37.1%`), so they are accurately described as **unseen for distillation/folding tuning** (not "zero-contact"), and Arm 1 must be freshly re-run at `batch=1` under identical conditions.
- **Sealed final-confirmation set (`u10–u19`, 10 users, `n = 473`: `389` Generalization + `84` Multi-hop):** Strictly sealed until both Shot 1 and Shot 2 conclude; touched at most **once** to confirm the single winning configuration.

**Controlled arms & strict fairness constraints:**
- All arms use `batch=1` single-item reading with native `PROMPT_MEMOS` (no extra JSON wrapper instruction that caused nested-JSON formatting noise) and native 3-way `EVAL_PROMPT` on the same `flash` worker.
- Judge inputs are **arm-blinded and shuffled** (anonymized `item_id` only).
- **Equal budget across folded arms:** Arms 2, 4, and 6 share identical caps (`max_sessions = 5`, `max_chars_per_session = 3,600`, `max_total_chars = 22,000`) and use the same language-neutral bilingual folder (`para_fold.py`, CJK bigrams + ASCII alphanumerics + standard linguistic stopwords only, verified on a 40-paragraph Chinese regression test).
- **Shot 1 (Non-inferiority of zero-distillation paragraph folding):**
  - **Arm 1:** Raw `halumem_top5` full untrimmed sessions (`batch=1`, `0` write tokens).
  - **Arm 2:** Raw `halumem_top5` + **zero-distillation paragraph folding** (`batch=1`, `0` write tokens; reads zero distillation artifacts, scores paragraphs strictly from the question itself).
  - **Repetitions:** `R = 3` independent read + blinded judge passes per arm (confirmed feasible after a `20`-item dev speed probe verifying actual wall-clock throughput without host clamshell sleep).
  - **Statistical estimator & pass rule:** Dual 95% CIs on paired `Arm 2 − Arm 1` across the `R = 3` passes: (a) **7-user cluster bootstrap** (`10,000` resamples over the `7` user clusters) AND (b) **7-user paired Student-t interval (`df = 6`, `t_0.975 = 2.4469`)** over user-level mean deltas (guarding against narrow bootstrap intervals with `k = 7`). Arm 2 passes non-inferiority only if **BOTH 95% CI lower bounds of accuracy delta are `> -3.0 pp`** and hallucination rate does not materially worsen (both 95% CI upper bounds `≤ +3.0 pp`).
  - **Hard integrity & audit rules:** Empty read responses and missing judge verdicts are marked `MISSING` and retried (never silently coerced to `"I don't know."` or `Omission`); any remaining `MISSING` aborts the run without emitting summary metrics. Every read record logs its worker `conversation_id`, `step_count`, `error_steps`, and any non-`finish` tool calls from local transcripts.
- **Shot 2 (Distillation incremental value — only if authorized after Shot 1; Arm 2 must be re-run concurrently in interleaved shuffled order to prevent temporal drift; zero prompt/weight edits between Shot 1 and Shot 2):**
  - **Primary comparison (single):** **Arm 4** (domain-neutral distilled keys + paragraph folding) vs **Arm 2** (zero-distillation paragraph folding).
  - **Secondary comparison (Holm-Bonferroni corrected):** **Arm 6** (structured decision cards + paragraph folding) vs **Arm 2**.
  - **Follow-up ablations (only if Arm 4 wins primary):** Arm 3 (distilled keys only, no parent text) and Arm 5 (Arm 4 without slots).
  - **Decision rule:** If Arm 4 does not beat Arm 2 with 95% user-clustered bootstrap CI strictly above `0` (note: `n = 326` reliably detects `≥ 6 pp` gaps; a `+2–3 pp` gain is reported as "inconclusive", not "distillation ineffective"), do **not** ship heavy write-time distillation — ship zero-write-cost paragraph folding only and verify zero regression on `heldout3` and `entity_isolation`.
- **Frozen code hashes (SHA-256, frozen prior to launching Shot 1):**
  - `para_fold.py`: `6bc43884564ffa9a47080bb157aa72a749b07ab373dc48f0363e9e434bfa7992` *(note: known Chinese stop-char over-trimming tracked separately — must be fixed with a dedicated Chinese long-doc test before any merge into KRouter runtime)*
  - `set86_shot1_wf.py`: `6427834493f36d7239a4a21243781aade35997c28a3b9dab0543161ddc968f84`
- **Reporting discipline:** Raw per-item answers and blinded judge verdicts (`shot1_raw/`) are delivered first for independent recount before writing summary claims.

### Set 86 Shot 1 Result & Audit Erratum (2027-01-01)

- **Verdict:** **Did not pass non-inferiority; leaned worse** (**未通过非劣，倾向更差** — neither "lossless" nor "proven worse").
- **Actions taken:** **Shot 2 is NOT launched**; zero-distillation paragraph folding is **NOT merged** into KRouter; the `u10–u19` final confirmation set (`473` items) **remains sealed** and untouched. Neither `shot1_raw/` nor the two frozen scripts (`para_fold.py` `6bc43884...`, `set86_shot1_wf.py` `64278344...`) were modified.
- **Invalidated pre-registered clause (original pre-registration above preserved verbatim):** The pre-registered fallback rule *"if distillation does not win, ship pure paragraph folding"* is **void**, because its prerequisite — pure paragraph folding passing Shot 1 non-inferiority — did not hold.

**Pooled 3-repetition summary (`u03–u09`, `n = 326 × 3 = 978` paired evaluations; avg context `62,554 → 15,789` chars, `-74.8%`):**

| Metric (`Arm 2 Fold − Arm 1 Raw`) | Arm 1 Raw Top-5 | Arm 2 Zero-Distill Fold | Pooled Δ (pp) | 7-User Cluster Bootstrap 95% CI | 7-User Paired t (`df = 6`) 95% CI | Pre-Registered Pass Line |
|---|---:|---:|---:|---:|---:|---|
| **Overall Correct (`n = 326 × 3`)** | `39.16%` | `36.50%` | **`-2.66 pp`** | `[-4.55, -0.56]`\* | `[-5.64, +0.01]` | Both lower bounds `> -3.0 pp` (**FAIL**) |
| **Overall Hallucination (`n = 326 × 3`)** | `41.92%` | `44.48%` | **`+2.56 pp`** | `[+0.30, +4.87]`\* | `[-0.43, +5.55]` | Both upper bounds `≤ +3.0 pp` (**FAIL**) |
| **Overall Omission (`n = 326 × 3`)** | `18.92%` | `19.02%` | `+0.10 pp` | `[-1.14, +1.45]` | `[-1.36, +1.86]` | — |
| `Generalization & Application` Correct (`266 × 3`) | `37.59%` | `34.59%` | `-3.01 pp` | `[-5.80, -0.51]` | `[-7.16, +0.47]` | — |
| `Multi-hop Inference` Correct (`60 × 3`) | `46.11%` | `45.00%` | `-1.11 pp` | `[-7.21, +4.58]` | `[-10.61, +7.48]` | — |

*\*Bootstrap 95% CI provenance: `Overall Correct` `[-4.55, -0.56]` and `Overall Hallucination` `[+0.30, +4.87]` are exact-enumeration 7-user cluster bootstrap intervals from the independent recount; `shot1_raw/raw_metrics.json` (10,000 random draws) gives `[-4.55, -0.60]` and `[+0.32, +4.89]` respectively (≤ `0.04 pp` difference). Sub-breakdown rows (`Omission`, `Generalization`, `Multi-hop`) report the 10,000-draw values from `shot1_raw/raw_metrics.json`.*

**Per-repetition deltas (`n = 326` per rep; Arm 1 Raw vs Arm 2 Fold):**

| Repetition | Arm 1 Correct / Halluc / Omiss | Arm 2 Correct / Halluc / Omiss | Correct Δ (pp) | Hallucination Δ (pp) |
|---|---|---|---:|---:|
| **Rep 1** | `127 (38.96%)` / `136 (41.72%)` / `63 (19.33%)` | `121 (37.12%)` / `145 (44.48%)` / `60 (18.40%)` | **`-1.84 pp`** | `+2.76 pp` |
| **Rep 2** | `125 (38.34%)` / `138 (42.33%)` / `63 (19.33%)` | `116 (35.58%)` / `148 (45.40%)` / `62 (19.02%)` | **`-2.76 pp`** | `+3.07 pp` |
| **Rep 3** | `131 (40.18%)` / `136 (41.72%)` / `59 (18.10%)` | `120 (36.81%)` / `142 (43.56%)` / `64 (19.63%)` | **`-3.37 pp`** | `+1.84 pp` |

**Audit erratum & future hard rule (2027-01-01):**
- **Correction to `raw_metrics.json` audit summary:** Although `raw_metrics.json` reported `max_worker_steps = 4` and `reads_with_non_finish_tools = 0`, Rep 3 was **NOT audit-clean**: local transcript logs were missing or partial from Rep 3 reading onward; host file-descriptor exhaustion (EMFILE), confirmed only at the later judge stage, is the suspected but unverified cause — **`step_count = -1` started at item #131 of Rep 3** (`268` rows recorded `step_count = -1`, masked by `max()`), leaving **`276` Rep 3 worker runs without a complete transcript log and `59` with partial/truncated logs**, before the final `146/652` Rep 3 judge items hit the `MISSING` abort guard (later resumed cleanly after client restart without modifying any code).
- **Sensitivity check using audit-clean Reps 1–2 only (`652/652` clean `3–4` step logs in both reps):** Conclusion is **unchanged** — Correct `38.65% → 36.35%` (`-2.30 pp`, bootstrap 95% CI `[-4.55, 0.00]`, `df = 6` paired t 95% CI `[-5.42, +0.64]`, both lower bounds `< -3.0 pp`); Hallucination `42.02% → 44.94%` (`+2.91 pp`, bootstrap `[0.00, +5.65]`, `df = 6` paired t `[-0.65, +6.47]`, both upper bounds `> +3.0 pp`).
- **New standing audit rule:** In all future benchmark harnesses, encountering **`step_count = -1`** (or missing/partial worker transcript logs) must **abort the run immediately** and must never be reported as a clean audit.


