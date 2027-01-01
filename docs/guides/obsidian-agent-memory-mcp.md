---
title: Use Your Obsidian Vault as 100% Offline MCP Long-Term Memory for AI Coding Agents
description: Connect an existing Obsidian Markdown vault to Claude Code, Codex, Cursor, and Claude Desktop via KRouter MCP with clippings isolation, superseded-rule hiding, and zero cloud lock-in.
---

# Use Your Obsidian Vault as 100% Offline MCP Long-Term Memory for AI Coding Agents

[Back to README](../../README.md) · [Claude Code Memory Guide](claude-code-persistent-memory.md) · [中文总览](../../README.zh.md)

If you already maintain an **Obsidian** vault, you shouldn't have to duplicate your decisions into a proprietary SQLite store or third-party cloud just so **Claude Code, Codex, Cursor, or Claude Desktop** can remember them.

**KRouter Memory (`v4.0.3`, MIT)** mounts directly on top of your plain-Markdown Obsidian vault as a local stdio MCP server (`io.github.krouter-memory/krouter`):

- **Zero lock-in:** Your notes stay plain Markdown in Git/Obsidian. Deleting KRouter never touches a single `.md` file.
- **Clippings & reference docs stay separated:** Folders like `Clippings/` (or any path listed in `krouter-kb.txt`) are treated as read-only reference material (`knowledge_base:`) and **never** mistaken for your own personal rules (`memory: none` when only clippings match).
- **Generic Obsidian folders work out of the box:** Standard folders such as `rules/`, `decisions/`, `preferences/`, `policies/`, `standards/` (and Chinese `规则/`, `规范/`, `决策/`, `偏好/`) or frontmatter `type: rule|decision|preference` automatically receive rule-tier ranking weight without custom config.
- **Superseding old notes safely:** Updating a rule marks the old note `status: superseded` in YAML frontmatter (preserving full Git history) and hides its body by default on current-rule lookups, while still surfacing it when you explicitly ask about history.

## Connect Obsidian to Claude Desktop / Cursor / Codex / Claude Code

### Option A — Claude Desktop (No Terminal)
Download and double-click **[`KRouter.mcpb`](https://github.com/krouter-memory/KRouter/releases/latest/download/KRouter.mcpb)**, then point it at your Obsidian vault folder.

### Option B — CLI & MCP Config (Claude Code, Codex, Cursor, VS Code, Zed, Gemini CLI)
```bash
# 1. Install KRouter
curl -fsSL https://github.com/krouter-memory/KRouter/releases/latest/download/bootstrap.sh -o /tmp/krouter-install.sh && sh /tmp/krouter-install.sh

# 2. Point KRouter at your existing Obsidian vault and enable 100%-offline Gate-2B
~/.dsh-krouter/current/scripts/krouter semantic setup
~/.dsh-krouter/current/scripts/krouter gate enable-2b
~/.dsh-krouter/current/scripts/krouter doctor
```

Standard MCP server entry (official MCP Registry: `io.github.krouter-memory/krouter`):
```json
{
  "mcpServers": {
    "krouter": {
      "command": "python3",
      "args": ["/Users/you/.agents/skills/krouter/scripts/mcp_server.py"],
      "env": {
        "KROUTER_VAULT": "/path/to/your/ObsidianVault"
      }
    }
  }
}
```

## Honest Scope Boundary

KRouter is an **agent memory routing & governance layer** designed to sit *alongside* Obsidian — not a replacement for Obsidian's editor, graph UI, or mobile capture apps. Use Obsidian for reading, writing, and organizing; let KRouter serve that same vault accurately and honestly to every AI coding agent you use.
