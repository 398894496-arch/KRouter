# Stability, Compatibility & Upgrade Policy (v4.0.x)

[中文见下方](#稳定性兼容性与升级回滚承诺v40x) · [README](../README.md) · [MAINTAINERS](../MAINTAINERS.md) · [ROADMAP](../ROADMAP.md)

KRouter stores your long-term memory — breaking formats or surprising users on upgrade costs trust faster than any
missing feature. **v4.0.0 (2026-12-30)** is a deliberate major architectural simplification: KRouter consolidates onto a
**single 100%-offline, zero-API-key architecture (`KRouter-Gate-2B`)** while keeping **100% read/write compatibility**
with all existing v3.x plain-Markdown vaults, frontmatter, and MCP tool signatures.

## 1. Release cadence & support line

- **v4.0.x stable line:** Maintenance focus stays on **bi-weekly or on-demand patch releases**
  (`4.0.1`, `4.0.2`, …) for bug fixes, security fixes, documentation, and pre-registered quality improvements.
- **No surprise breaking changes in 4.x:** Breaking changes to the stable surface below require a **major version bump**
  (`5.0.0`), an explicit migration note in [`CHANGELOG.md`](../CHANGELOG.md), and preserved read compatibility for
  existing Markdown vaults.
- **Pin a version anytime:** The one-line installer always fetches a tagged release (never `main`). Production users
  can lock any tag via `KROUTER_TAG=v4.0.0` (or roll back to `KROUTER_TAG=v3.6.0` if they still rely on the removed cloud Decision Gate).

## 2. Stable contract in 4.x (will not break without a major release)

| Surface | Guaranteed stable in 4.x | Notes |
|---|---|---|
| **Vault data & Markdown format** | Plain Markdown files in your folder; frontmatter keys `status`, `supersedes`, `secret: true`, `source`, `date` | Your notes remain 100% readable/editable with Obsidian, `git`, or `grep` without KRouter. Re-indexing never mutates your Markdown files. |
| **Zone & reference config** | `krouter-kb.txt`, `90 系统文件/canonical_sources.psv` (and English equivalents) | Upgrades preserve existing user tables and never overwrite an existing vault. |
| **MCP server tool surface** | Read & write MCP tool names and core arguments: `krouter_ask`, `krouter_status`, `krouter_topics`, `krouter_skill`, `krouter_correct`, `krouter_learn`, `krouter_note` | Additive optional fields may be introduced in minor releases; existing callers stay compatible. |
| **Receipt & CLI contract** | Receipt lines (`memory: direct/related/none`, `recall_confidence`, `recall:`, `canonical_match`, `host_action`, `knowledge_base:`), `krouter` subcommands (`search`, `doctor`, `why`, `view`, `kb`), `KROUTER_*` env switches | Every ranking or refusal change ships with pre-registered before/after benchmarks ([`CONTRIBUTING.md`](../CONTRIBUTING.md)). |
| **Cache & state isolation** | SQLite FTS5 index and optional local embeddings live outside your vault (`~/.cache/krouter` / `KROUTER_CACHE_DIR`) | Completely disposable and rebuildable; deleting cache never loses a single note. |

## 3. Experimental surface (explicitly outside the 4.x stability promise)

These components work and have tests, but may change in minor releases and are **not** recommended as mission-critical
production dependencies yet:

- **Self-hosted multi-vault team server (`mcp_server.py --http`)** and its Docker / Kubernetes / systemd templates:
  tested under single-host load only; **not** yet validated on a multi-node production cluster.
- **Unconfined CLI writer lanes** (`KROUTER_ALLOW_UNCONFINED=1`): opt-in only, outside the sandboxed lanes (`api-key`,
  `grok`, `claude`, `codex`).
- **Benchmark adapters for external tools** (`bench/memory_honesty/adapters/`).

## 4. Safe upgrade, rollback & zero-lock-in exit runbook

Your vault is plain Markdown — **we strongly recommend keeping your vault in Git** before any upgrade.

```bash
# 1) Snapshot your vault before upgrading (recommended)
git -C /path/to/your/vault status && git -C /path/to/your/vault add -A && git -C /path/to/your/vault commit -m "chore: snapshot before KRouter upgrade"

# 2) Upgrade to a specific pinned release (never tracks main)
KROUTER_TAG=v4.0.0 sh -c 'curl -fsSL https://github.com/krouter-memory/KRouter/releases/download/$KROUTER_TAG/bootstrap.sh -o /tmp/krouter-install.sh && sh /tmp/krouter-install.sh'
~/.dsh-krouter/current/scripts/krouter doctor

# 3) Roll back to any earlier release tag in one command (your vault files are untouched)
KROUTER_TAG=v3.6.0 sh -c 'curl -fsSL https://github.com/krouter-memory/KRouter/releases/download/$KROUTER_TAG/bootstrap.sh -o /tmp/krouter-install.sh && sh /tmp/krouter-install.sh'

# 4) Rebuild caches cleanly without touching a single note (if an index ever looks stale)
rm -rf "${KROUTER_CACHE_DIR:-$HOME/.cache/krouter}" && ~/.dsh-krouter/current/scripts/krouter doctor

# 5) Clean uninstall (removes hooks, timers, and router; never touches your Markdown vault)
sh ~/.dsh-krouter/current/scripts/uninstall.sh --dry-run
sh ~/.dsh-krouter/current/scripts/uninstall.sh
```

Windows PowerShell equivalent for pinning/rollback:

```powershell
$env:KROUTER_TAG = "v4.0.0"
irm "https://github.com/krouter-memory/KRouter/releases/download/$env:KROUTER_TAG/bootstrap.ps1" | iex
```

---

# 稳定性、兼容性与升级回滚承诺（v4.0.x）

[English above](#stability-compatibility--upgrade-policy-v40x) · [中文 README](../README.zh.md) · [维护者说明](../MAINTAINERS.md) · [路线图](../ROADMAP.md)

记忆是用户的长期资产：升级弄坏格式或无预警改行为，比少一个功能伤信任得多。**v4.0.0（2026-12-30）** 是一次清晰的主版本架构收口：全线聚焦为**单一 100% 纯离线、零 API Key 的 `KRouter-Gate-2B` 架构**，同时 100% 保持对所有 v3.x 纯 Markdown 记忆库、frontmatter 与 MCP 工具签名的零破坏读写兼容。

## 1. 发版节奏与稳定线

- **v4.0.x 稳定分支纪律**：改为**两周一次或按需发布补丁版**（`4.0.1`、`4.0.2`…），优先承接 bug 修复、安全修复、文档对齐与经预登记验证的质量改进。
- **4.x 绝不静默破兼容**：对下方稳定面的任何破坏性变更都必须升主版本（`5.0.0`），在 [`CHANGELOG.md`](../CHANGELOG.md) 提供迁移步骤，并保持对旧 Markdown 库的读取兼容。
- **随时锁版本**：一行安装脚本只拉正式 tag（绝不拉 `main`）；生产环境建议通过 `KROUTER_TAG=v4.0.0` 锁定版本（若仍需旧版云端第三档，可随时锁 `KROUTER_TAG=v3.6.0`）。

## 2. 4.x 稳定兼容面（主版本升级前不破坏）

| 维度 | 4.x 承诺稳定 | 说明 |
|---|---|---|
| **记忆库与 Markdown 格式** | 纯 Markdown 文件与 frontmatter 字段：`status`、`supersedes`、`secret: true`、`source`、`date` | 脱离 KRouter 仍可用 Obsidian、`git`、`grep` 100% 读写；重建索引永不改动用户正文。 |
| **分区与别名配置** | `krouter-kb.txt`、`90 系统文件/canonical_sources.psv`（及英文对应路径） | 升级保留用户已有配置，绝不覆盖已有知识库文件。 |
| **MCP 工具契约** | 工具名与核心参数：`krouter_ask`、`krouter_status`、`krouter_topics`、`krouter_skill`、`krouter_correct`、`krouter_learn`、`krouter_note` | 小版本仅允许向后兼容的新增可选字段。 |
| **回执与 CLI 契约** | 回执关键行（`memory: direct/related/none`、`recall_confidence`、`recall:`、`canonical_match`、`host_action`、`knowledge_base:`）、`krouter` 子命令与 `KROUTER_*` 开关 | 任何排序或拒答改动都附预登记的前后同台实测（[`CONTRIBUTING.md`](../CONTRIBUTING.md)）。 |
| **缓存与状态隔离** | SQLite FTS5 索引与可选本地向量存在库外（`~/.cache/krouter` / `KROUTER_CACHE_DIR`） | 随时可清空重建，删缓存不丢任何一条记忆。 |

## 3. 明确标为 Experimental（实验性）的边界

以下能力可运行且有测试，但**不在 4.x 稳定承诺内**，不建议直接作为多节点生产核心依赖：
- **自托管多库团队服务（`mcp_server.py --http`）** 及 Docker / Kubernetes / systemd 清单（仅单机压测，未跑多节点真实集群）。
- **非受限 CLI 写入通道**（`KROUTER_ALLOW_UNCONFINED=1`，默认关闭）。
- **外部工具基准适配器**（`bench/memory_honesty/adapters/`）。

## 4. 安全升级、回滚与零锁死退出步骤

强烈建议把记忆库纳入 Git 管理；升级或回滚命令见上方英文代码块（核心要点：`KROUTER_TAG=v4.0.0` 锁版本安装、`KROUTER_TAG=v3.6.0` 一条命令回退、`rm -rf ~/.cache/krouter` 无损重建缓存、`uninstall.sh` 卸载永不碰你的 Markdown 目录）。
