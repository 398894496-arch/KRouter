# KRouter

[![KRouter MCP server](https://glama.ai/mcp/servers/398894496-arch/KRouter/badges/score.svg)](https://glama.ai/mcp/servers/398894496-arch/KRouter) · [技术报告（英文完整版 `v3.4.1`）](docs/TECHNICAL-REPORT.md) · [English](README.md)
[![Indexed on TensorBlock MCP Index](https://mcp-index.tensorblock.co/v1/servers/github-398894496-arch-krouter-788c46a6/badge.svg)](https://www.tensorblock.co/mcp/servers/github-398894496-arch-krouter-788c46a6)


**给你的编程 Agent 一个下意识：你提到以前定过的事，它自己就想起来。**

面向 Claude Code、Codex、Cursor、Claude Desktop 和任何 MCP 应用的本地纯 Markdown 记忆。每个回答都标出处页；库里没有就直说没有。**写入阶段 `0` LLM token**、不要服务器、开箱 100% 纯离线可用——配置可选 Google AI Studio key 即可开启亚秒级 **v3.4 Decision Gate**（`0` 输出 token，`$0.10 / 百万输入 token`）。

> **你：** 下午我要把剪藏原件挪到归档文件夹里。
>
> **agent：** 提醒一下：你的偏好页「02 经验与方法/Agent/用户偏好与工作约束.md」里写着不要移动剪藏原件。如果是想挪一份副本，告诉我，我们找个安全的做法。
>
> **你：** 楼里的咖啡机又坏了。
>
> **agent：** 这确实烦人。需要我帮你写条报修消息吗？

你只是顺口提了一句，KRouter 认出了一条你定过的规则并递给 agent；第二句跟记忆无关，什么都没注入。（真实回复，Claude Sonnet 5.5，2026-11-10；[完整回执](docs/README-FULL.zh.md#krouter)。）

![KRouter v3.4.1 三幕演示：改规自动取代、精准溯源与拒答、纯 Markdown 零锁死](docs/img/demo.gif)

## 快速上手（选最顺手的方式）

- **零命令行（Claude Desktop）：** 下载双击 [`KRouter.mcpb`](https://github.com/398894496-arch/KRouter/releases/latest/download/KRouter.mcpb)。
- **让 AI 自己帮你装（Claude Code / Codex / Cursor）：** 直接复制下面这句话发给你的 Agent：
  `请从 https://github.com/398894496-arch/KRouter 使用官方发布安装脚本帮我安装 KRouter，装完后运行 krouter doctor 检查。`
- **3 秒免装试玩（不装任何东西、不用 API key）：**
  ```bash
  uvx --from git+https://github.com/398894496-arch/KRouter krouter demo --lang zh
  ```
- **终端一行安装（macOS / Linux）：**
  ```bash
  curl -fsSL https://github.com/398894496-arch/KRouter/releases/latest/download/bootstrap.sh -o /tmp/krouter-install.sh && sh /tmp/krouter-install.sh
  ~/.dsh-krouter/current/scripts/krouter doctor
  ~/.dsh-krouter/current/scripts/krouter search "我们之前 X 是怎么定的？"
  ```

本机装了哪个 AI 应用就自动接哪个，永不覆盖已有文件，卸载不碰你的记忆库。Windows、Claude Code 插件、`--minimal` 与改动清单：[`docs/INSTALL.zh.md`](docs/INSTALL.zh.md)。

**强烈推荐（v3.4）：开启 Decision Gate（`$0.10 / 百万输入 token`，`0` 输出 token）。**
把 [Google AI Studio key](https://aistudio.google.com/api-keys) 写入 `~/.dsh-krouter-keys.env`：

```bash
install -m 600 /dev/null ~/.dsh-krouter-keys.env && printf 'GEMINI_API_KEY=YOUR_KEY\n' >> ~/.dsh-krouter-keys.env
```

查询会自动对最多 `K = 10` 页（直接命中 + 图谱联想 + 日期）跑一次亚秒级 `gemini-decision-2` 裁决（`0.45–0.55 秒`），同时跳过本地 CPU 重排。设 `KROUTER_HOOK_DECISION=1` 可在每句钩子中开启同款 `0.37 秒` 门控。未配 key、断网或报错时静默回退纯离线模式（`KROUTER_DECISION_GATE=0` 可随时关闭）。可选纯离线本地语义召回（约 600 MB，sha256 校验）：`python3 ~/.agents/skills/krouter/scripts/semantic.py setup /你的/库/路径`。

## v3.4 基准实测（跑前预登记）

以下每组测评均在运行前预登记于 [`HELDOUT.md`](bench/memory_honesty/HELDOUT.md)（单次运行）。其中第 66 套是在查看第 65 套失分诊断后于同一 LongMemEval / LoCoMo 留出集上的跨版本迭代；严格零调参的全新第三方外部基准（BEAM-100K/1M、HaluMem-Medium）记录于第 69–70 套。完整表与置信区间：[`docs/NUMBERS.zh.md`](docs/NUMBERS.zh.md)。

| 基准 / 能力 | v3.4 开启 Decision Gate（`$0.10/1M`） | 纯离线（零 Key）/ 对照基线 |
|---|---|---|
| **写入阶段 LLM 成本**（[第 59、69–70 套](bench/memory_honesty/HELDOUT.md)） | **`0` token**（BEAM-1M 约 3,678 万 tok 仅 `205.5 秒`，均值 `5.9 秒`/百万 tok 对话；BEAM-100K `11.3 秒`；HaluMem-Medium `19.2 秒`） | 纯离线同样 **`0` token** · 对比 Hindsight 仅第 59 套存库就耗 `9,900 万` token |
| **LongMemEval S（500 题）**（[第 66、68 套](bench/memory_honesty/HELDOUT.md)） | 单题 API（`deepseek-flash` 裁判）：**`455/500（91.0%）`**（`deepseek-flash`，读题输入 **`−65%`** 至 `5,412` tok/题；第 59 套 `89/100` 对同裁判 Hindsight `89/100`）· **`463/500（92.6%）`**（`gemini-3.8-flash`，第 59 套 **`90/100`** 对 Hindsight `89/100`）*（冻结选页批读上限对照：`Gemini 4 Neon` `467/500 = 93.4%`，不宜跨框架硬比）* | 纯离线 v3.0 第 59 套（Sonnet 5.5 盲判）：`89/100` 对 Hindsight `90/100`（CI `[−7, +5]`；`deepseek-flash` 裁判下为 `88` 对 `89`）· 纯离线检索（第 57 套 A）：`218/235` 对 BM25 `202/235`（`+16`） |
| **LoCoMo（1,986 题）**（[第 66、68 套](bench/memory_honesty/HELDOUT.md)） | **`1,619/1,986（81.5%）`**（`deepseek-flash`，第 1 类多跳 `38.7% → 51.8%`，读题输入 **`−45%`**）*（冻结选页批读上限对照：`Gemini 4 Neon` `1,697/1,986 = 85.4%`，对抗 `97.3%`）* | 纯离线 v3.2 字面锚定（`deepseek-flash`）：`1,484/1,986（74.7%）` |
| **诚实拒答（`heldout3`，200 道中英短规则，严格 Top-1）**（[第 66 套](bench/memory_honesty/HELDOUT.md)） | **`119/120（99.2%）`** 答对，**`79/80（98.8%）`** 拒答，**`1.7%`** 错引——**英文 `100/100`（`0.0%` 错引）、中文 `98/100`（`39/40` 拒答、错引 `34.5% → 3.3%`）** | 纯离线词法门控：`102/120` 答对、`47/80` 拒答、`26.1%` 错引（对比 BM25 `58.3%`、claude-mem `64%`、basic-memory `78%`；纯离线 v2.3 宿主裁决：`117/120`、`80/80`、`0%` 错引） |
| **BEAM-100K（400 题）& BEAM-1M（700 题，100% 留出，零调参）**（[第 70 套](bench/memory_honesty/HELDOUT.md)） | **BEAM-100K：** 全量 **`72.30%`** / 留出 **`72.35%`**（`abstention` **`100%`**，`Gemini 4 Neon`/`flash`）· **BEAM-1M：** **`62.41%`**（`abstention` **`96.4%`**、`preference` `80.5%`、`contradiction` `73.9%`；轻量 `flash`/`flash`；短板 `event_ordering` `27–33%`、`summarization` `48–49%`；不与 `gpt-4o` 表硬比） | 写入 `0` token（100K `11.3 秒`/`6.5 秒`；1M 约 3,678 万 tok `205.5 秒`/`20.4 秒`）；`100K-01` `memorybench verify` + `audit` 双通过 |
| **HaluMem-Medium（全量 20 用户 / 3,467 题，零调参）**（[第 69 套](bench/memory_honesty/HELDOUT.md)） | **`71.91%` 正确 / `19.30%` 幻觉 / `8.80%` 遗漏**——**`Memory Boundary` `95.65%`**（`93.7%` 检索层 0 读题 token 直拒）、**`Memory Conflict` `75.42%` 正确 / `3.90%` 幻觉** *（短板 `Generalization` `42.23%` 正确 / `50.80%` 幻觉；`Gemini 4 Neon` / `flash`，不与 `gpt-4o` 表硬比）* | 写入 `0` token（本地 FTS5 建库 `19.2 秒`、因果检索 `51.2 秒`） |
| **每句下意识钩子（`set45held`，120 句口语）**（[第 58、64 套](bench/memory_honesty/HELDOUT.md)） | `KROUTER_HOOK_DECISION=1`（`--embed`）：**`42/48`** 提及、**`22/24`** 改主意、`0` 错页、`+0` 安静打扰，中位 **`0.37 秒`** | 全链路对 Hindsight（第 58 套）：准确率持平（`47–48/48`、`24/24`、`0` 旧页），每句输入 token 仅 **¼**（`3,265–4,445` 对 `13,611–14,511`），无关打扰 `13–14/48` 对 `48/48` |

**第三方跨 Windows / macOS 独立复现（4 位评测者，逐题零误差对齐）：**
- **macOS Apple Silicon，v3.4.0（`050aec3`，[#139](https://github.com/398894496-arch/KRouter/issues/139)）：** `@chenT-ops` 复现 `heldout3` 本地 + 实时 `gemini-decision-2`（**`198/200 = 99.0%`** 严格 Top-1）、LoCoMo 1,986 第 61 套检索（`1,208 → 1,277/1,540`）与 LongMemEval S 235 第 57 套 A 检索（`218/235` 对 BM25 `202/235`）。
- **Windows 10/11，v3.3.0（`0bf7570`，[#125](https://github.com/398894496-arch/KRouter/issues/125)）：** `@RN0817`、`@BiaoBB`、`@lunbinzhang1-lab` 逐题对齐本地基线；`@lunbinzhang1-lab` 并对齐全部 200 题实时 `gemini-decision-2`（`117/120`、`78/80`、`2.5%`）。
- **开放征集：** MemoryBench PR [`supermemoryai/memorybench#128`](https://github.com/supermemoryai/memorybench/pull/128) CI 全绿；LoCoMo / LongMemEval S 端到端与 Linux 复现仍在 [#139](https://github.com/398894496-arch/KRouter/issues/139) 开放。

> **负结果与未完结项（前置披露）：**（1）**新鲜真实流量盲测**（第 67 套，`n = 60`）：v3.4 Decision Gate（`1.60/2.00`）与去旧页 BM25（`1.65/2.00`）无显著差异（CI `[−0.27, +0.17]`，4 次空格关键词堆叠误拒）；（2）不开 Decision Gate 时，同等页数下 LongMemEval 答对率与 BM25 持平（第 55 套）；（3）**BEAM-100K**、**BEAM-1M**（700 题 100% 留出，`flash` 读题）与 **HaluMem-Medium**（3,467 题）全量 QA 使用订阅 Gemini 读题 + `flash` 裁判（与上游 `gpt-4o` 表口径不同，不跨表硬比），并如实暴露全局综合短板（`Generalization 42.2%`、`summarization 47.8%–49.3%`、1M `temporal_reasoning 45.4%`、`event_ordering 27.0%–32.9%`）；（4）`set45held` 与 `heldout3` 题目由 AI 生成，第 58/59 套中 Hindsight 用默认英文嵌入跑在中英混合库上。

## 它是怎么工作的

KRouter 把**零 LLM 本地存储与索引**和**读时快速裁决**拆成两层：

- **零 LLM 写入路径：** 每轮对话结束本地落盘纯 Markdown（`0` 模型 token），用 SQLite FTS5 + 库内关系图（`supersedes`、双链、同会话、共引）建索引。可选夜间提炼需你明确同意，产出可审、可 `git revert` 的 `provisional` 页。
- **读时快速裁决：** 1 万页库纯词法热启动中位 `83–126 ms`。配置 `GEMINI_API_KEY` 后，v3.4 Decision Gate 在 `0.37–0.55 秒` 内裁决最多 `K = 10` 页；纯离线无 key 时，词法不确定则通过 `host_judge:` 交由宿主模型核对段落，无候选时直接硬拒答 `memory: none`。
- **新结论取代旧结论：** 改主意时旧页在 frontmatter 与 git 中标为 `superseded`，不再与现行规则竞争。
- **全透明 + 知识库分离：** 用 [Obsidian](https://obsidian.md) 或任意编辑器直接读写；`krouter view` 和 `krouter why "<问题>"` 解释每次检索依据。`krouter-kb.txt` 声明目录（及 `krouter kb import` 导入的 PDF/Word/HTML）单列在 `knowledge_base:` 下作为参考资料。

## 能接哪些应用

| 应用 | 接入方式 |
|---|---|
| **Claude Code** | 插件（每句与会话钩子）+ MCP |
| **Codex** | MCP + 每句与会话钩子 |
| **Cursor** | 规则、skill、MCP 与会话钩子（Cursor 钩子 API 不支持每句注入） |
| **Claude Desktop** | 双击 [`KRouter.mcpb`](https://github.com/398894496-arch/KRouter/releases/latest/download/KRouter.mcpb) |
| **DeepSeek Harness、Hermes、OpenClaw、VS Code、Copilot CLI、Gemini CLI、Kiro、Zed、Cline CLI** | 插件、skill 目录或 MCP（安装脚本自动配置） |
| **Python / JS / LangGraph / LlamaIndex / 7 大框架** | `pip install krouter-memory`、`sdk/js`、[`docs/FRAMEWORKS.zh.md`](docs/FRAMEWORKS.zh.md) |

其他支持本地 stdio MCP 的应用（官方 MCP Registry 名称 `io.github.398894496-arch/krouter`）：

```json
{ "mcpServers": { "krouter": { "command": "python3",
    "args": ["/Users/you/.agents/skills/krouter/scripts/mcp_server.py"] } } }
```

## 隐私与已知限制

- **什么会离开本机：** 默认纯离线模式 **0 字节外发**。写入 `GEMINI_API_KEY` 后，非精确别名查询会把脱敏问题与最多 10 页非机密候选发往 `gemini-decision-2`（`secret: true` 永不外发；`KROUTER_DECISION_GATE=0` 可随时关闭）。详见 [`SECURITY.md`](SECURITY.md)。
- **维护与稳定线：** 单人维护；3.x 兼容契约、v3.4.x 双周维护节奏、锁版本/回滚（`KROUTER_TAG`）及 90 天交接方案见 [`docs/STABILITY.md`](docs/STABILITY.md) 与 [`MAINTAINERS.md`](MAINTAINERS.md)。自托管团队 HTTP 服务（[`docs/TEAM.zh.md`](docs/TEAM.zh.md)）当前为**实验性**（仅单机压测）。
- **纯离线本地 CPU 重排说明：** 可选的纯离线本地 CPU 重排（开启 Decision Gate 时自动跳过）在 8 GB 笔记本上耗时偏高且偶有将 `DEAD_STATUS` 旧页排首位的问题（`#139`，追踪于 `#143`；完整耗时见 [`docs/NUMBERS.zh.md`](docs/NUMBERS.zh.md)）。

## 什么时候选 KRouter

| 如果你需要…… | 更适合的方案 |
|---|---|
| 可在 Obsidian 直接读写、可 Git 管理、写入 `0` LLM token、强溯源、旧决策确定性取代且敢拒答的跨端记忆 | **KRouter**（纯离线零 Key，或配 `$0.10/1M` v3.4 Decision Gate） |
| 托管云 SaaS 与企业级 SLA、多模态抽取，或独立 Neo4j / Postgres / Qdrant 服务端集群 | **Mem0**、**Hindsight**、**MemOS** 或 **Supermemory** |
| 不需要 Markdown 目录、只在 Claude Code 中纯 SQLite 自动记观察 | **claude-mem**（无内置拒答门，`heldout3` 错引 `64%` 对 KRouter `1.7%` / `26.1%`） |

十家开源记忆系统带出处横评：[`docs/COMPARE.zh.md`](docs/COMPARE.zh.md) · [`docs/COMPARE-ALL.zh.md`](docs/COMPARE-ALL.zh.md) · [`docs/FOR-AGENTS.md`](docs/FOR-AGENTS.md)。

## 一条命令自己复现

在隔离临时目录中复现全部离线 `heldout3` 基线、状态同步与核心单测（约 1–6 秒，无需 API key；加 `--live-decision` 或 `--markdown` 生成 [#139](https://github.com/398894496-arch/KRouter/issues/139) 报告）：

```bash
python3 bench/reproduce.py
```

## 更多

[`docs/TECHNICAL-REPORT.md`](docs/TECHNICAL-REPORT.md) · [`llms.txt`](llms.txt) · [`docs/FOR-AGENTS.md`](docs/FOR-AGENTS.md) · [`docs/NUMBERS.zh.md`](docs/NUMBERS.zh.md) · [`docs/STATUS.zh.md`](docs/STATUS.zh.md) · [`docs/STABILITY.md`](docs/STABILITY.md) · [`MAINTAINERS.md`](MAINTAINERS.md) · [`ROADMAP.zh.md`](ROADMAP.zh.md) · [`CONTRIBUTING.md`](CONTRIBUTING.md) · [`docs/VERIFY.md`](docs/VERIFY.md) · [`docs/DETAILS.zh.md`](docs/DETAILS.zh.md) · [`docs/INSTALL.zh.md`](docs/INSTALL.zh.md) · [`CHANGELOG.md`](CHANGELOG.md) · [`SECURITY.md`](SECURITY.md) · [Glama MCP](https://glama.ai/mcp/servers/398894496-arch/KRouter) · [English](README.md) · MIT
