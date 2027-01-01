# KRouter Memory

<!-- mcp-name: io.github.krouter-memory/krouter -->

<p>
  <img src="docs/img/logo.svg" alt="KRouter Memory logo" width="44" align="left" style="margin-right: 12px;" />
  <strong>Your coding agent's 100% offline subconscious: zero API keys, zero cloud, plain Markdown in Git.</strong><br/>
  <sub>by 菲戈传输 · Local-only plain-Markdown memory &amp; MCP server powered by <code>KRouter-Gate-2B</code> (<code>krouter-memory</code> v4.0.2)</sub>
</p>

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25678474.svg)](https://doi.org/10.5281/zenodo.25678474) [![KRouter Memory MCP server](https://glama.ai/mcp/servers/krouter-memory/KRouter/badges/score.svg)](https://glama.ai/mcp/servers/krouter-memory/KRouter) · [Technical Report](docs/TECHNICAL-REPORT.md) · [中文](README.zh.md)

**KRouter v4.0** is a single-architecture, **100% offline, zero-API-key** persistent memory and MCP server for **Claude Code, Codex, Cursor, Claude Desktop, and any MCP app**. Every memory is plain Markdown you own in Git/Obsidian; every answer cites its active source page; superseded rules are retired and hidden from current lookups; when your vault has nothing, KRouter refuses cleanly instead of guessing.

- **Zero API keys, zero cloud, zero write-time LLM tokens:** Turns are stored locally as plain Markdown + SQLite FTS5 + vault link graph (`0` write-time LLM tokens — BEAM-1M's 36.8M tokens ingest locally in `205.5 s`), and read-time judgment runs strictly on local loopback via **`KRouter-Gate-2B`** (`google/gemma-4-E2B-it` + `92 MB` Apache-2.0 LoRA GGUF, WiSE-FT `scale=0.65`).
- **Cloud-grade refusal & bilingual accuracy — 100% offline:** On `heldout3` (200 zh/en rules, strict Top-1), `KRouter-Gate-2B` hits **`96.0%` (`192/200`)**, **`1.7%` wrong citations (`2` errors)**, **`79/80` refusals** (**Chinese `40/40 = 100%` with `0.0%` wrong citations**), and **`0` stale rules** — with `0` bytes leaving your machine.
- **Entity isolation & superseded-body hiding (new in v4.0):** Similar entities (`白鹭项目` vs `青鹭项目`, `Alpha API` vs `Beta API`) stay strictly isolated (`19/20 = 95.0%`, `7/7` cross-entity refusals, `0` wrong citations), and `status: superseded` rule bodies are hidden by default on current-rule queries so weak host models never misread retired rules.
- **One-command managed daemon & transparent verification:** Enable the full offline stack in one line (`krouter gate enable-2b`), check health with `krouter doctor`, and verify offline baselines locally in seconds (`python3 bench/reproduce.py --gate-2b`).

> **You:** Going to move the clippings originals into the archive folder this afternoon.
>
> **Agent:** That note says not to move the Clippings originals (from your "User preferences" page under 02 Methods/Agent), so I'd hold off. If you meant a copy, tell me and we can sort out a safe way.
>
> **You:** The coffee machine on our floor is broken again.
>
> **Agent:** Sorry to hear that. I can help you draft a quick message to facilities if you'd like.

*(Real replies, Claude Sonnet 5.5, 2026-11-10; [full receipt](docs/README-FULL.md#krouter).)*

![KRouter demo — write & supersede, cite & refuse, plain Markdown](docs/img/demo.gif)

## Quick start

```bash
# 1. Install KRouter (auto-connects Claude Code, Codex, Cursor, Claude Desktop & MCP; never overwrites files)
curl -fsSL https://github.com/krouter-memory/KRouter/releases/latest/download/bootstrap.sh -o /tmp/krouter-install.sh && sh /tmp/krouter-install.sh

# 2. Enable the 100% offline engine (local semantic recall + managed KRouter-Gate-2B daemon, 0 API keys)
~/.dsh-krouter/current/scripts/krouter semantic setup
~/.dsh-krouter/current/scripts/krouter gate enable-2b

# 3. Verify health & run your first lookup
~/.dsh-krouter/current/scripts/krouter doctor
~/.dsh-krouter/current/scripts/krouter search "what did we decide about X?"
```

- **No terminal (Claude Desktop):** Download and double-click [`KRouter.mcpb`](https://github.com/krouter-memory/KRouter/releases/latest/download/KRouter.mcpb).
- **Try in 3 seconds (throwaway sandbox, nothing installed):** `uvx --from git+https://github.com/krouter-memory/KRouter krouter demo`
- **Let your coding agent install it:** Paste `Install KRouter from https://github.com/krouter-memory/KRouter using its release installer, then run krouter semantic setup, krouter gate enable-2b, and krouter doctor.`
- **Hardware note:** `krouter gate enable-2b` downloads the `~2.9 GB` `gemma-4-E2B-it-Q4_K_M.gguf` base model + `92 MB` SHA-256-verified LoRA GGUF and manages a loopback-only `llama-server` with KV prefix cache reuse (`--cache-reuse 256`; `brew install llama.cpp` on macOS; ~2 GB RAM, ~`446 ms` p50 on Apple M2 GPU). **No-GPU / small-VRAM servers:** run `krouter gate enable-2b --cpu` (compact `K=3`, `240`-char excerpts, weak-tail pruning, `-c 2048 -np 1`: `190/200 = 95.0%` & `0.90%` wrong on `heldout3`, `19/20` & `0` wrong on `entity_isolation`, plus `0 ms` keyword fast-path), point `KROUTER_GATE_2B_URL` to a LAN GPU host (`--host 0.0.0.0 --ctx 2048 --parallel 1` fits `4 GB` GPUs like Intel DG1, client sets `KROUTER_GATE_2B_ALLOW_REMOTE=1`), or set `KROUTER_LOCAL_GATE=0` for zero-model `~20 ms` host-LLM judging. Full install & Windows guide: [`docs/INSTALL.md`](docs/INSTALL.md).

## How the 3 layers work together (2B local gate + host LLM)

In real MCP usage, `KRouter-Gate-2B` never answers the user alone — it acts as a fast, offline **front-door guard** in front of the flagship model you already pay for (Claude Opus/Sonnet, GPT, Gemini):

```text
Your Markdown vault (1,500+ notes, plain Git/Obsidian, 0 write tokens)
   │  Layer 1 · Mechanical recall (~10 ms, 0 LLM tokens)
   ▼  SQLite FTS5 + link graph + local Jina embeddings -> Top-5 candidates
   │  Layer 2 · KRouter-Gate-2B (~0.4 s, 100% offline loopback, 1-token output)
   ▼  Outputs `0` (refuse) or `1..5` (pick) -> blocks ~95% off-topic/neighbor noise & hides superseded bodies
   │  Layer 3 · Your host flagship LLM (Claude / GPT / Gemini via MCP)
   ▼  Rewrites colloquial queries, reads the 1-3 cited Markdown notes in full, verifies edge-case details, & answers
```

- **How to read the two benchmark tiers below:** Small-vault rule & blind suites (`heldout3`, `entity_isolation`, `paraphrase_probe`, `set45held`, `#154` community blind vaults) test **Layers 1 + 2 bare (no host LLM)** so results stay 100% offline, zero-cost, and directly comparable to `BM25` / `basic-memory`. Long-chat suites (`LongMemEval-S`, `LoCoMo`, `HaluMem-Medium`, `BEAM-100K/1M`) test **end-to-end Layers 1 + 2 + 3** (offline KRouter retrieval + reader model), matching how Mem0 / Hindsight / Supermemory are evaluated.

## v4.0 benchmarks (100% offline, zero API keys, pre-registered)

All 80 experimental sets are pre-registered in [`HELDOUT.md`](bench/memory_honesty/HELDOUT.md). Every score in the table below was measured **100% offline on local hardware (Apple M2 8 GB Metal GPU, `0` cloud retrieval API keys)**.

| Benchmark (100% offline, `0` API keys) | KRouter v4.0 (`KRouter-Gate-2B`) | Baselines / Notes |
|---|---|---|
| **Write-time LLM cost** ([sets 59, 69–70](bench/memory_honesty/HELDOUT.md)) | **`0` LLM tokens** (BEAM-1M ~36.8M tok ingests locally in `205.5 s`, `5.9 s`/1M chat) | vs Hindsight `99M` retain tokens on 100 LongMemEval Q alone |
| **Honest refusal (`heldout3`, 200 zh/en rules, strict Top-1)** ([sets 73, 75](bench/memory_honesty/HELDOUT.md)) | **`96.0%` (`192/200`)** · **`113/120`** right (`55/60` changed, `58/60` current) · **`79/80 (98.75%)`** refused (**ZH `40/40 = 100%` / `0.0%` wrong**, EN `39/40` / `3.4%` wrong) · **`1.7%` wrong (`2/115`)** · `0` stale (`446 ms` GPU) | Un-finetuned `gemma-4-E2B-it`: `77.5%` / `27.85%` wrong (`44` errors, **`+18.0 pp`** fine-tuning lift); `BM25` `58.3%` wrong; **`basic-memory 1.1.0`** `75.0%` default / `67.5%` semantic (`0/80` refused, Set 75) |
| **Similar-entity isolation & superseded-body hiding (20 bilingual Q)** ([`bench/entity_isolation`](bench/entity_isolation/run.py), Set 77) | **`19/20 (95.0%)`** · **`7/7 (100%)`** cross-entity refusals · **`0` wrong citations** · **`0` superseded body leaks** (`6.87 s` / 20 Q) | Internal lexical fallback also achieves **`19/20 (95.0%)`**, `13/13` answerable, `0` superseded leaks |
| **Zero-overlap oral paraphrases (24 zh/en/cross-lingual Q)** ([`bench/paraphrase_probe`](bench/paraphrase_probe/run.py), Set 77) | Local semantic Top-5 **`22/24`** (cross-lingual `4/4`, `0/4` stale > live) → Gate-2B strict Top-1 **`20/24`** (**`0` wrong**) *(extended assoc pool: **`23/24`**, `0` wrong)* | Pure lexical fallback: Top-5 `8/24`, strict Top-1 `0/24` |
| **Per-message subconscious hook (`set45held`, 120 spoken msgs)** ([sets 76, 78](bench/memory_honesty/HELDOUT.md)) | **`37/48`** mentions (unnamed `30/41`; **ZH `22/24`**) · **`23/24 (95.8%)`** changed rules (**ZH `12/12 = 100%`**, EN `11/12`, vs legacy cloud Set 64's `22/24`) · **`quiet-loud 2/48`** (EN **`0/24`**) · `wrong 3` (ZH `0`, `0` old) · **`0.65 s`** median | Lexical hook alone: `8/48`; v3.1 local CPU reranker: `16/48` at `4.6–5.4 s` (**7.5× slower**). Honest weakness: EN hook recall `15/24` (upstream embedding bottleneck, tracked in `#153`) |
| **Fresh real-traffic blind evaluation (60 vault queries, X/Y/Z blind judge)** ([sets 74, 78](bench/memory_honesty/HELDOUT.md)) | Mean **`1.45 / 2.00`** (**`36/60` direct `2`** = 2× raw BM25; Route A `1.43 / 2.00` cuts `0`-score failures from BM25's `23.3%` to **`6.7%`**) | Raw BM25 **`1.15`** (**`+0.30`**, 95% CI **`[+0.033, +0.550]`**, statistically significant win, W/L/T `26/14/20`); superseded-filtered BM25 `1.18` (`+0.27`). Supersedes early v3.4 Set 67 tie (`1.60` vs `1.65`) after fixing `#144` |
| **Full 7,053-Q external long-chat suite (Set 78 single-run end-to-end, 100%-offline Gate-2B Route A + Flash reader/judge, `0` write tokens)** ([sets 78–80](bench/memory_honesty/HELDOUT.md)) | **`LongMemEval-S` (500q):** **`87.8%`** (`_abs 100%`, `knowledge-update 98.7%`) · **`LoCoMo` (1,986q):** **`79.81% (1,585/1,986)`** (Cat 5 adversarial `96.64% = 431/446`; Set 80 paired Wide-8 subset check lifted Cat 1 `+8.87 pp` to `50.0%` and Cat 3 `+10.42 pp` to `58.3%`, implying `~81.57%` composite — full single-router rerun pending) · **`HaluMem-Medium` (3,467q):** **`64.21%` C / `15.34%` H** (**`Memory Boundary 96.14%`**, `Memory Conflict 3.51%` H) · **`BEAM-100K/1M` (1,100q):** **`57.06%` / `47.88%`** (`abstention 100% / 95.0%`) | Raw `0`-write-token retrieval (nightly distillation off; domain-split atomic fact cards cut `HaluMem` generalization hallucination `-18.1 pp` in Set 80); honest weakness on cross-chat extrapolation (`HaluMem Generalization 35.39%`) |

**Transparent scope & historical archive notes:**
- **Air-gapped / CI lexical fallback:** When `KRouter-Gate-2B` is not running (e.g., `python3 bench/reproduce.py` in a 1-second sandbox without model downloads), the built-in lexical core scores `101/120` right, `48/80` refused, `25.7%` wrong on `heldout3` (with `host_judge:` surfacing the right page in Top-5 for `97.5%` of answerable queries and hiding superseded rule bodies by default) and `19/20` on `bench/entity_isolation`.
- **Archived v3.x cloud Decision Gate runs & independent reproductions:** Earlier v3.x runs using the now-retired cloud Decision Gate (`LongMemEval S 91.0–92.6%`, `LoCoMo 81.5%`, `BEAM-100K/1M`, `HaluMem-Medium`, Set 66/68/69/70) are preserved transparently in [`docs/NUMBERS.md`](docs/NUMBERS.md) and [`HELDOUT.md`](bench/memory_honesty/HELDOUT.md) — never blended into v4.0 offline defaults. Independent cross-platform reproductions across Linux (Debian WSL2, CentOS 7.9 CPU), Windows (CPU & Vulkan), and macOS are logged in [`#125`](https://github.com/krouter-memory/KRouter/issues/125), [`#139`](https://github.com/krouter-memory/KRouter/issues/139), and [`#144`](https://github.com/krouter-memory/KRouter/issues/144); the complete reproducible `KRouter-Gate-2B` dataset builder, 6-gram leakage firewall, and QLoRA training/eval scripts live in [`bench/gate_distill/gemma4_gate/`](bench/gate_distill/gemma4_gate/README.md).
- **Known limits:** Requires ~2.9 GB model storage + ~2 GB RAM for `KRouter-Gate-2B` (slower on CPU-only laptops; `~1–2 s` steady-state lookup on 1,500+ page vaults; without local embeddings + Gate-2B, Chinese paraphrase recall and refusal drop sharply to lexical-fallback levels); `heldout3` is maintainer-authored (community-authored blind test cases are being collected in [`#154`](https://github.com/krouter-memory/KRouter/issues/154)); solo-maintained early project focused on coding-agent decision memory rather than a full consumer GUI/mobile second brain (plain Markdown in Git guarantees zero lock-in).

## Works with

| App | How it connects |
|---|---|
| **Claude Code** | Plugin (per-message & session hooks) + MCP |
| **Codex** | MCP + per-message & session hooks |
| **Cursor** | Rule, skill, MCP & session hooks |
| **OpenCode** | Local stdio MCP (`opencode.json`, V1 & V2) + Agent Skill (`pip install krouter-memory`) |
| **Claude Desktop** | Double-click [`KRouter.mcpb`](https://github.com/krouter-memory/KRouter/releases/latest/download/KRouter.mcpb) |
| **Any local MCP client** | Official MCP Registry `io.github.krouter-memory/krouter` (VS Code, Copilot CLI, Gemini CLI, Zed, Kiro, Cline CLI, DeepSeek Harness, Hermes, OpenClaw) |

```json
{ "mcpServers": { "krouter": { "command": "python3",
    "args": ["/Users/you/.agents/skills/krouter/scripts/mcp_server.py"] } } }
```

**OpenCode (`opencode.json`, V1 & V2):** install via `pip install krouter-memory` (or the release installer above) and add KRouter as a local stdio MCP server:

```json
{
  "$schema": "https://opencode.ai/config.json",
  "mcp": {
    "krouter": {
      "type": "local",
      "command": ["krouter", "mcp"],
      "enabled": true
    }
  }
}
```

*SDKs & extensions:* Python (`pip install krouter-memory`), JS/TS SDK & 7 agent frameworks ([`docs/FRAMEWORKS.md`](docs/FRAMEWORKS.md)) · Self-hosted team sync preview ([`docs/TEAM.md`](docs/TEAM.md), Experimental).

## Reproduce in one command

```bash
python3 bench/reproduce.py                # 1–6s offline lexical core + 20q entity isolation + sync & core tests
python3 bench/reproduce.py --gate-2b      # full v4.0 KRouter-Gate-2B verification (heldout3 + paraphrase + entity isolation)
```

## More

[`Claude Code Memory Guide`](docs/guides/claude-code-persistent-memory.md) · [`Obsidian + MCP Guide`](docs/guides/obsidian-agent-memory-mcp.md) · [`docs/FOR-AGENTS.md`](docs/FOR-AGENTS.md) · [`llms.txt`](llms.txt) · [`docs/NUMBERS.md`](docs/NUMBERS.md) · [`docs/TECHNICAL-REPORT.md`](docs/TECHNICAL-REPORT.md) · [`docs/INSTALL.md`](docs/INSTALL.md) · [`docs/STABILITY.md`](docs/STABILITY.md) · [`docs/VERIFY.md`](docs/VERIFY.md) · [`docs/COMPARE-ALL.md`](docs/COMPARE-ALL.md) · [`CHANGELOG.md`](CHANGELOG.md) · [`SECURITY.md`](SECURITY.md) · [`MAINTAINERS.md`](MAINTAINERS.md) · [中文](README.zh.md) · MIT
