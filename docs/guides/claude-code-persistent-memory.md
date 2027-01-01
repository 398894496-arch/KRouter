---
title: How to Give Claude Code 100% Offline Persistent Memory (Plain Markdown + MCP)
description: Step-by-step guide to adding zero-API-key, zero-write-token persistent memory to Claude Code using plain Markdown in Git and KRouter v4.0.3.
---

# How to Give Claude Code 100% Offline Persistent Memory (Plain Markdown + MCP)

[Back to README](../../README.md) · [Obsidian + MCP Memory Guide](obsidian-agent-memory-mcp.md) · [Full Benchmarks](../NUMBERS.md)

Coding agents forget settled decisions every time you open a fresh session or compact context. Many memory tools solve this by uploading conversations to a cloud SaaS or burning millions of write-time LLM tokens to build an opaque vector database.

**KRouter Memory (`v4.0.3`, MIT)** takes the opposite approach for **Claude Code** (as well as Codex, Cursor, and Claude Desktop):

- **Plain Markdown in Git:** Every rule, preference, and project decision is a readable `.md` file you own permanently.
- **`0` write-time LLM tokens & `0` API keys:** Writing notes and indexing with SQLite FTS5 + link graph costs zero tokens and sends zero bytes off your machine.
- **Old rules actually retire (`supersedes`):** When you change a decision, KRouter marks the old page `status: superseded` and **hides superseded bodies by default** on current-rule queries so Claude Code never follows outdated instructions.
- **Honest refusal (`KRouter-Gate-2B`):** When your vault does not cover a question (or only covers a similarly named project), the local loopback 2B gate refuses cleanly instead of hallucinating a citation (`96.0%` accuracy / `1.70%` wrong citations on `heldout3`; `19/20`, `7/7` cross-entity refusals on `bench/entity_isolation`).

## 2-Minute Setup for Claude Code

```bash
# 1. Install KRouter (auto-configures Claude Code plugin hooks + MCP server; never overwrites existing files)
curl -fsSL https://github.com/krouter-memory/KRouter/releases/latest/download/bootstrap.sh -o /tmp/krouter-install.sh && sh /tmp/krouter-install.sh

# 2. Enable local semantic recall + managed offline KRouter-Gate-2B (0 API keys)
~/.dsh-krouter/current/scripts/krouter semantic setup
~/.dsh-krouter/current/scripts/krouter gate enable-2b
# No GPU or 4 GB VRAM server? Use the compact CPU profile instead:
# ~/.dsh-krouter/current/scripts/krouter gate enable-2b --cpu

# 3. Verify health
~/.dsh-krouter/current/scripts/krouter doctor
```

## How Claude Code Uses KRouter Automatically

1. **Session start + per-message offline hooks:** KRouter injects only relevant active rules when your prompt touches an existing decision — staying quiet on unrelated chat (`quiet-loud 2/48`, `23/24 = 95.8%` changed-rule capture on `set45held`).
2. **Explicit MCP tools:** Claude Code gets `krouter_ask`, `krouter_correct`, `krouter_learn`, `krouter_note`, and `krouter_status`. Saying *"from now on, always use X instead of Y"* calls `krouter_correct` immediately, superseding the old Markdown note in Git.
3. **Long notes (>2,000 chars):** Query-focused centering delivers the exact matching span to `KRouter-Gate-2B` even when the final decision sits in the last paragraph.

## Verify Offline Before Trusting It

Run the built-in reproduction harness in an isolated temporary directory (no keys, does not touch your vault):

```bash
git clone https://github.com/krouter-memory/KRouter && cd KRouter
python3 bench/reproduce.py              # 1–6s zero-model lexical baseline + entity isolation + unit tests
python3 bench/reproduce.py --gate-2b    # full offline KRouter-Gate-2B verification (192/200 = 96.0% on heldout3)
```

## When to Pick Something Else

Choose **Mem0**, **Hindsight**, or **Supermemory** if you need managed multi-tenant cloud SaaS with enterprise SLAs or server-side multi-modal extraction. Choose **KRouter** if you want local-first Markdown ownership, deterministic rule supersession, and zero ongoing API bills. See the full [ten-project comparison](../COMPARE-ALL.md).
