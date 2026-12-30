# Security

<!-- krouter-status:start (source: docs/STATUS.md; run scripts/sync_status.py) -->
> **Current status of `main` (latest release v3.6.0, 2026-12-30).** One-line installs get the latest release;
> anything under "Unreleased" in CHANGELOG.md is on `main` only. Concise agent evaluation card:
> [`docs/FOR-AGENTS.md`](https://github.com/krouter-memory/KRouter/blob/main/docs/FOR-AGENTS.md) ·
> Full tables & negative runs: [`docs/NUMBERS.md`](https://github.com/krouter-memory/KRouter/blob/main/docs/NUMBERS.md).
> - **Architecture & write cost:** Local-first plain Markdown + SQLite FTS5 + vault link graph (`0` write-time LLM tokens;
>   BEAM-1M ~36.8M tokens ingested in `205.5 s`, BEAM-100K `11.3 s`, HaluMem-Medium `19.2 s`; MemoryBench adapter PR
>   [`supermemoryai/memorybench#128`](https://github.com/supermemoryai/memorybench/pull/128) CI green). Zero-setup offline
>   mode is lexical FTS5 + link graph; add 100% offline local semantic recall (`krouter semantic setup`) and **`KRouter-Gate-2B`**
>   (`krouter gate fetch-2b`, `92 MB` Apache-2.0 LoRA GGUF fine-tuned from `google/gemma-4-E2B-it`, `0` API keys, loopback-only
>   `llama-server`) — or legacy CPU ONNX (`krouter gate fetch`) — for cloud-grade offline refusal and paraphrase recall. Optional
>   `GEMINI_API_KEY` adds sub-second `gemini-decision-2` read-time gating (`0` output tokens, `$0.10/1M` input, `0.37–0.55 s`
>   median, `secret: true` pages never sent, silent local fallback).
> - **Honest refusal (`heldout3`, 200 zh/en rules, strict Top-1, Sets 66, 73 & 75 — 3 clean engine tiers):**
>   **(1) Zero-setup offline lexical (0 LLM, 0 model download):** KRouter 26% wrong citations (`74.5%` total,
>   `47 of 80` refused, `102 of 120` right; EN `13.0%` wrong, ZH `34.5%` wrong) — vs plain BM25 (`58.3%` wrong, `1/80`,
>   `83/120`), `bm25-floor` (`21.2%` wrong at much lower recall: `67/120` right, `64/80` refused), and fresh 2026-12-30
>   **`basic-memory 1.1.0`** (`75.0%` wrong default hybrid, `0/80` refused, `50/120` right; `--mode semantic` `67.5%` wrong,
>   `65/120` right with EN `50/60`, Set 75). *(2026-10-14 stored archive baselines: default claude-mem 64% [`13.39.0`] and
>   basic-memory 78% [`0.23.2`], 72 and 45 right.)*
>   **(2) 100% offline `KRouter-Gate-2B` (`google/gemma-4-E2B-it` + `92 MB` LoRA `scale=0.65`, 0 API keys, Set 73 — 5/5 pre-registered bars PASS):**
>   **`95.5%` total (`191/200`, `+18.0 pp` vs un-finetuned base `155/200 = 77.5%`)**, **`1.75%` wrong (`2` errors, `-26.10 pp` vs base `27.85%`, matching cloud `gemini-decision-2` `1.7%`)**,
>   **`79 of 80` refused (`98.75%`; ZH `40/40 = 100.0%` with `0.0%` wrong, EN `39/40 = 97.5%` with `3.51%` wrong)**,
>   **`112 of 120` right**, `0` stale (`446 ms` p50 on Apple M2 GPU). Also `98.0%` (`0` wrong) on `dev3`, `100.0%` (`60/60`)
>   on `blind60`, and `23/24` (`0` wrong) on `paraphrase_probe`. *(Legacy CPU-only ONNX `krouter-gate-m3-v2-wise50`, Set 72: `90.5%` / `8.26%` wrong, 3/5 bars.)*
>   **(3) Optional cloud Decision Gate (`+ GEMINI_API_KEY`, Set 66):** **`99.0%` total**, **`1.7%` wrong**, **`79 of 80` refused**,
>   **`119 of 120` right** (EN `100/100` / `0.0%` wrong; ZH `98/100` / `3.3%` wrong). *(Set 55 host-LLM `host_judge:` numbers remain documented separately in `docs/NUMBERS.md`.)*
> - **Fresh real-traffic blind evaluation (Layer 4, Set 74, 2026-12-30 — 60 non-Set-67 queries, X/Y/Z shuffled blind judge):**
>   100% offline **KRouter + `KRouter-Gate-2B`** (with keyword-query prompt routing) scored **`1.45 / 2.00`** (**`36/60` direct hits = 2× raw BM25**; NL `1.64`, keyword `1.39`) vs raw FTS5 BM25 **`1.15 / 2.00`** (`+0.30`, 95% CI **`[+0.033, +0.550]`**, statistically significant win, W/L/T `26/14/20`) and superseded-filtered BM25 **`1.18 / 2.00`** (`+0.27`, CI `[0.000, +0.533]`, W/L/T `25/15/20`). *(Prior Set 67 tie `1.60` vs `1.65` with cloud QA prompt before keyword routing remains documented in `docs/NUMBERS.md`.)*
> - **Long-horizon benchmarks & offline paraphrase probe (Sets 57–70):**
>   **LongMemEval S (500 Q):** `455/500 (91.0%)` (`deepseek-flash`, reader input `−65%` to `5,412` tok/q; Set 59 `89/100`
>   vs Hindsight `89/100` same judge) and `463/500 (92.6%)` (`gemini-3.8-flash`, Set 59 `90/100`); offline Set 59 blind
>   judge `89/100` vs Hindsight `90/100` (CI `[−7, +5]`) at `0` vs `99M` write tokens; offline pure retrieval `218/235` vs
>   BM25 `202/235` (`+16`). **LoCoMo (1,986 Q):** `1,619/1,986 (81.5%)` with Decision Gate (`−45%` reader input) and
>   `1,484/1,986 (74.7%)` offline lexical anchor. **Zero-tuning external QA** (Gemini reader / `flash` judge, separate from
>   `gpt-4o` tables): **BEAM-100K** `72.30%` full / `72.35%` held-out (`abstention 100%`), **BEAM-1M** `62.41%`
>   (`abstention 96.4%`, `flash`/`flash`), **HaluMem-Medium** (3,467 Q) `71.91%` Correct (`Memory Boundary 95.65%`,
>   `Memory Conflict 75.42%` C / `3.90%` H). **Offline paraphrase probe (`bench/paraphrase_probe`, 24 zh/en/cross-lingual Q, 0 keys):**
>   lexical Top-5 `8/24` → local semantic `22/24` → **`KRouter-Gate-2B` `23/24` (`0` wrong)**. **Per-message hook (`set45held`):**
>   offline full chain ties Hindsight at ¼ prompt tokens; optional `KROUTER_HOOK_DECISION=1` recalls `42/48` mentions, `22/24` changed, `0` wrong, `+0` noise (`0.37 s`).
> - **Independent verification & stability:** 4 external evaluators across Windows (`#125`) & Apple Silicon macOS (`#139`,
>   `198/200` live Decision Gate, LoCoMo retrieval, LongMemEval retrieval). One-command offline check: `python3 bench/reproduce.py`
>   (add `--semantic` for paraphrase probe, `--gate-2b` to reproduce Set 73). On the `v3.6.x` stabilization line (`docs/STABILITY.md`,
>   `KROUTER_TAG` pinning/rollback); full release history in [`CHANGELOG.md`](https://github.com/krouter-memory/KRouter/blob/main/CHANGELOG.md)
>   and complete negative/boundary results in [`docs/NUMBERS.md`](https://github.com/krouter-memory/KRouter/blob/main/docs/NUMBERS.md).
<!-- krouter-status:end -->

KRouter reads and writes a personal knowledge vault and can hold model API keys, so this page says exactly
where data goes and how to report a problem.

## Where your data goes

| Data | Where it goes | When |
|---|---|---|
| Router queries and answers | Nowhere: a local SQLite cache under `~/.cache/krouter/` and a local query log under `~/.local/state/krouter/` | Every query (default with no key) |
| Redacted question and up to 10 non-secret candidate pages by default (configurable via `KROUTER_DECISION_K`, max 20; per-message hook sends up to 5 when `KROUTER_HOOK_DECISION=1`; no file paths; `secret: true` pages replaced by a placeholder) | Google Gemini Decisions API (`gemini-decision-2`, 0 output tokens) | Non-alias lookups, only when `GEMINI_API_KEY` is in `~/.dsh-krouter-keys.env` (or `KROUTER_DECISION_GATE=1`); `KROUTER_DECISION_GATE=0` disables and any error falls back locally |
| Yesterday's logs and sessions | The model lane you chose (a logged-in AI coding CLI, or an API key) | The nightly job, only if you turned it on |
| Your past Claude Code / Codex / Cursor agent sessions (questions and closing answers, redacted) | Pages in your vault, on this machine | At install and nightly, only after you said yes to the import (`import_sessions.py --consent`; `--revoke` stops it) |
| The same session excerpts | The model lane, to write "what was decided" | Only if you also said yes to distilling; the install says how many characters first |
| claude-mem's memory (`~/.claude-mem/claude-mem.db`, opened read-only) | Pages in your vault, on this machine | Only after you said yes (`import_claude_mem.py --consent`); nightly after that |
| One project's claude-mem decisions | The model lane, to sort what is still in force | Only with distilling on |
| This repository's recent distilled decisions, corrections first | The new Claude Code session's context (plugin `SessionStart` hook): up to 8 lines, each with its page. Only pages whose recorded repository path is this one; a folder name never matches | Only with the plugin, and after you said yes to importing; `KROUTER_INJECT=0` turns it off |
| Rule and topic pages, topic excerpts, unanswered queries (with, for each, up to 4 candidate pages' first 600 characters, redacted; never secret pages or `03 资料与证据`) | The same model lane | The nightly job, only if you turned it on |
| The whole vault, `.git` included, encrypted (AES-256, HMAC, test-restored) | The backup folders you named (`KROUTER_BACKUP_DIR`), and from there wherever their sync client takes it. The passphrase stays in the keys file and is never inside an archive | Nightly, only after `backup.py init --dir` |
| API keys | `~/.dsh-krouter-keys.env` (mode 600). Never the vault, never a prompt, never printed | — |
| Pages named or marked as secret (凭据 / 密钥 / 钥匙 / credential / secret / password, or `secret: true`) | Nowhere: never sent, never quoted | — |

`extras/host-daily-evolution/run.sh --dry-run` lists what the next nightly run would send, with token estimates,
and sends nothing. The one-line install asks before it installs the nightly job; without a yes it is not installed.

**What the nightly writer can see.** It depends on the lane, and the install prompt says which one you are choosing:

| Lane | Runs on this machine | Can read | Can write |
|---|---|---|---|
| **API key (recommended)** | Nothing: a direct API call | — (KRouter sends only what `--dry-run` lists) | — |
| `grok` | grok, in a kernel-enforced sandbox profile (`strict` + the router) | The vault, the router, system paths | The vault, KRouter's cache and state |
| `claude` | Claude Code, with tools allow-listed (`dontAsk`): read / edit / glob / grep inside the vault, run the router, nothing else | The vault (tool-level rule, no kernel sandbox). Up to 1.2.0 Glob and Grep were allowed without a path, and Grep could print lines from any file in the account, keys file included | The vault |
| Codex | Codex in its `workspace-write` sandbox. **Not picked on its own**: only when you name it (`KROUTER_WRITER`, `KROUTER_LEARN_CLI`) or set `KROUTER_ALLOW_CODEX=1` | **Your whole account**, keys file included | The vault |
| Others (opencode, kimi, pi, vibe, antigravity, cursor-agent) | The CLI with no confinement KRouter can set. **Never picked on its own**: only with `KROUTER_ALLOW_UNCONFINED=1` in the environment or the keys file | **Your whole account** | **Your whole account** |

The vault is where untrusted text arrives (clipped web pages, pasted chats), so a writer that can do more than
read and write the vault is one prompt injection away from acting as you. Prefer the API-key lane; if you use a CLI,
prefer grok or claude. A logged-in CLI KRouter cannot confine is skipped (a confined one further down the list is
used instead) and reported as `<kind>:unconfined` until you opt in; Codex the same way, as `codex:reads-account`. Before 0.12.0 the claude and grok writers ran with permission prompts skipped and no
sandbox — able to read and write anything in the account; an outside review pointed this out and a test confirmed
it (grok read a file outside the vault through both its file tool and its shell; under the new profile it cannot).

Text filters (`krouter_redact.py`) protect what KRouter itself prints and sends; they cannot filter what an agent
reads on its own — that is what the sandbox and the allow-list are for.

**Known limits of the text filter.** An unlabeled key that is pure hexadecimal is not masked (that is how notes record
commits and digests), nor a key split into short hyphenated groups. Put keys in `~/.dsh-krouter-keys.env`, or keep them
on a page whose name says what it is.

**Long-lived CLI token.** For the claude lane, `claude setup-token` issues a token for unattended use; put it in
`~/.dsh-krouter-keys.env` as `CLAUDE_CODE_OAUTH_TOKEN=…` (the file is mode 600, never in the vault). KRouter passes it
only to the `claude` process. It avoids the logout that happens when another program (a proxy, another machine) holds
the same keychain login and spends its single-use refresh token.

## What the install changes outside the vault

- `~/.agents/skills/krouter/` (the router), Cursor rules under `~/.cursor/rules/`.
- `~/.config/krouter/vault`: one line, the vault path, so agents and the MCP server find it.
- An MCP server named `krouter` registered with `claude` (user scope) and `codex` when they are installed:
  read-only, it runs the router and nothing else (`KROUTER_NO_MCP=1` skips it; `claude mcp remove krouter` and
  `codex mcp remove krouter` undo it).
- `~/.dsh-krouter-keys.env`: names the probe manages are updated in place; every other line is kept.
- The nightly job (launchd / systemd / cron / Windows task), only on your yes.

## Integrity of what you install

The one-line install downloads a tagged release, never `main`, and checks the package's SHA-256 against the release's
`SHA256SUMS` before unpacking (releases from v0.11.2 on; older tags fall back to the source archive and say so).
`KROUTER_TAG=vX.Y.Z` pins one release. If the release has a checksum file, a failed download or a mismatch stops the
install; a release without one installs only with `KROUTER_ALLOW_UNVERIFIED=1`.

What the checksum does and does not prove: it is published in the same release as the package, so it catches a
corrupted or truncated download, not a compromised repository or release. Releases after v1.0.3 also carry a GitHub
build-provenance attestation, signed by GitHub's workflow identity rather than stored next to the package: it says
which commit and which workflow built the file.

```bash
gh attestation verify dsh-krouter-X.Y.Z.tgz --repo krouter-memory/KRouter
```

Or compare the package with the tagged source yourself (`npm pack` on a checkout of the tag gives the same files).

## What static scanners flag

Capability scanners read the shipped code and list what it could do. dsh-xray rates the DeepSeek Harness plugin C3
("powerful capability combined with sensitive behavior"; its own page says levels are capability, not malice). All
three flags are in `extras/dsh/`, the optional DeepSeek Harness plugin; the core router, the MCP server and the
Claude Code plugin are not part of it.

| Flag | What it is | File |
|---|---|---|
| patches the dsh runtime | The plugin manifest DeepSeek Harness reads to register a plugin's tools: it inserts a `krouter` entry with read-only routes. It does not change DeepSeek Harness's own code | `extras/dsh/cordis.patch.yml` |
| command execution | The plugin spawns KRouter's router (`route_knowledge.sh`) with one of seven read-only routes; anything else is rejected before spawning | `extras/dsh/lib/route.js` |
| reads credential-class env vars | `keyPresent()` checks whether any usable key exists, in `*_API_KEY` variables or in the keys file whose *path* `KROUTER_KEYS_ENV` names, and returns yes or no; no value is printed, stored or sent | `extras/dsh/lib/index.js` |

## Reporting a vulnerability

Please do not open a public issue for a vulnerability. Use GitHub's private report:
**Security → Report a vulnerability** on this repository. Include what you ran, what you expected, and what happened.
You will get an answer within a week; fixes ship as a patch release with the finding credited in `CHANGELOG.md`.
