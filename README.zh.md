# KRouter Memory

<p>
  <img src="docs/img/logo.svg" alt="KRouter Memory logo" width="44" align="left" style="margin-right: 12px;" />
  <strong>给你所有个人 AI 的 100% 纯离线永久记忆——一份联邦共写的 Markdown + Git 总大脑。</strong><br/>
  <sub>by 菲戈传输 · 多 AI 联邦纯本地 Markdown 记忆层与 MCP 服务（支持 Claude Code、Codex、Cursor、OpenCode、Claude Desktop 及任意 MCP；可选直连 Obsidian）· 本地 <code>KRouter-Gate-2B</code> 驱动（<code>krouter-memory</code> v4.0.3）</sub>
</p>

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25678474.svg)](https://doi.org/10.5281/zenodo.25678474) [![KRouter Memory MCP server](https://glama.ai/mcp/servers/krouter-memory/KRouter/badges/score.svg)](https://glama.ai/mcp/servers/krouter-memory/KRouter) · [技术报告](docs/TECHNICAL-REPORT.md) · [给 AI 评估者](docs/FOR-AGENTS.md) · [`llms.txt`](llms.txt) · [English](README.md)

**KRouter v4.0** 是插在你自己纯 Markdown + Git 文件夹上的**个人 Agent 永久记忆层**与**多 AI 联邦总记忆库**（**Obsidian** 可直接打开同一文件夹当可视化/手机端搭档，不强绑也不替代编辑器）。写入严格 `0` LLM Token、全程 `0` API Key；为防止多 AI 共用总库越用越脏，它在本地离线做好三件事：**被动下意识唤醒**、**实时决策更新（隐藏旧规）**、**本地 2B 诚实拒答**。

| 常见痛点 | 平台自带 / 云端记忆 | 裸 Markdown / 普通 RAG | **KRouter v4.0（100% 离线，0 API Key）** |
|---|---|---|---|
| **换 AI 失忆、数据锁死** | 锁在单一厂商，写入烧 Token | 文件归你，但跨 AI 各自为战 | **所有 AI 联邦共用纯 Markdown + Git**（Obsidian 可选直连，写入 **`0` LLM Token**，每笔可 `git revert`） |
| **没提醒就忘规矩** | 靠手动查或每轮塞爆历史 | 全靠人手动 `@` 翻文件 | **被动下意识唤醒**：开口前本地 `~0.65 s` 静默扫库，提及 **`37/48`**（中 `22/24`、英 `15/24`）、改规 **`23/24`**、闲聊打扰仅 **`2/48`**\* |
| **改主意还按旧规干活** | 新旧观察并存打架 | 搜出多篇旧笔记混读 | **实时决策更新**：旧页自动标 `superseded` 并默认隐藏正文（**`0` 旧规泄漏**，知识更新 **`98.7%`**；查历史仍可回溯） |
| **库里没有却硬编出处** | 常强行拼凑或上云判断 | 永远硬塞 Top-K 片段 | **本地 2B 诚实拒答 &amp; 防串页**：自建双语规则 **`96.0%` / 错引 `1.7%`**（中文拒答 **`100%`**），相似实体 **`19/20` 冷查 / `20/20` 预索引（`0` 错引）** |

*\* **透明边界（人类与 AI 评估者必读）：** ① **档位区分**——完整口语召回与拒答来自一键开启的本地语义 + `KRouter-Gate-2B`（约 `2.9 GB` / `~2 GB` 内存 / `0` API Key，已有 Linux/Win/macOS 第三方复现 [`#139`](https://github.com/krouter-memory/KRouter/issues/139)）；**未装模型时仅为零依赖词法兜底**（错引 `25.7%` / 中文 `34.1%`，中文同义词召回弱，请勿把裸词法当完整版成绩）。② **宿主边界**——每轮被动唤醒原生支持 **Claude Code / Codex**；Cursor 当前为会话启动索引 + MCP（[`#78`](https://github.com/krouter-memory/KRouter/issues/78)）；纯 MCP 应用通过主动工具读写同一总库。完整预登记基准与局限见 [`FOR-AGENTS.md`](docs/FOR-AGENTS.md)、[`llms.txt`](llms.txt) 与下方实测表。*

> **你：** 下午我要把剪藏原件挪到归档文件夹里。
>
> **agent：** 提醒一下：你的偏好页「02 经验与方法/Agent/用户偏好与工作约束.md」里写着不要移动剪藏原件。如果是想挪一份副本，告诉我，我们找个安全的做法。
>
> **你：** 楼里的咖啡机又坏了。
>
> **agent：** 这确实烦人。需要我帮你写条报修消息吗？

*（真实回复，Claude Sonnet 5.5，2026-11-10；[完整回执](docs/README-FULL.zh.md#krouter)。）*

![KRouter 演示：改规自动取代、精准溯源与拒答、纯 Markdown 零锁死](docs/img/demo.gif)

## 快速上手

```bash
# 1. 一行安装 KRouter（自动接入 Claude Code / Codex / Cursor / Claude Desktop / MCP，永不覆盖已有文件）
curl -fsSL https://github.com/krouter-memory/KRouter/releases/latest/download/bootstrap.sh -o /tmp/krouter-install.sh && sh /tmp/krouter-install.sh

# 2. 一行开启 100% 纯离线完整引擎（本地语义 + 自动托管 KRouter-Gate-2B，零 API Key）
~/.dsh-krouter/current/scripts/krouter semantic setup
~/.dsh-krouter/current/scripts/krouter gate enable-2b

# 3. 一键体检并跑第一条查询
~/.dsh-krouter/current/scripts/krouter doctor
~/.dsh-krouter/current/scripts/krouter search "我们之前 X 是怎么定的？"
```

- **零命令行（Claude Desktop）：** 下载双击 [`KRouter.mcpb`](https://github.com/krouter-memory/KRouter/releases/latest/download/KRouter.mcpb)。
- **3 秒免装试玩（临时沙盒，零安装）：** `uvx --from git+https://github.com/krouter-memory/KRouter krouter demo --lang zh`
- **让你的 AI 帮你装：** 发给它：`请从 https://github.com/krouter-memory/KRouter 使用官方发布安装脚本帮我安装 KRouter，然后运行 krouter semantic setup、krouter gate enable-2b 和 krouter doctor。`
- **硬件说明：** `krouter gate enable-2b` 会下载约 `2.9 GB` 的 `gemma-4-E2B-it-Q4_K_M.gguf` 基础权重与 `92 MB` SHA-256 校验 LoRA，并在本机 loopback 托管 `llama-server`（默认开启 `--cache-reuse 256` KV 前缀复用；macOS 需 `brew install llama.cpp`；约占 2 GB 内存，Apple M2 GPU 中位推理 `446 ms`）。**无 GPU / 小显存服务器：** 一键运行 `krouter gate enable-2b --cpu`（紧凑档 `K=3`、`240` 字截断、动态尾剪枝、`-c 2048 -np 1`：`heldout3` 实测 `190/200 = 95.0%`、错引 `0.90%`，`entity_isolation` `19/20` 零错引，且关键词精确命中 `0 ms` 早退）；或用 `KROUTER_GATE_2B_URL` 指向局域网显卡机（4 GB 显存如 Intel DG1 请加 `--host 0.0.0.0 --ctx 2048 --parallel 1`，客户端配 `KROUTER_GATE_2B_ALLOW_REMOTE=1`）；或设 `KROUTER_LOCAL_GATE=0` 零模型 `~20 ms` 交强宿主大模型直判。Windows 与完整安装文档：[`docs/INSTALL.zh.md`](docs/INSTALL.zh.md)。

## 三层接力架构：2B 本地门卫 + 宿主旗舰大模型

真实通过 MCP 日常使用时，KRouter **不是让 2B 模型单打独斗**，而是「2B 本地保安 + 宿主旗舰大脑」三层接力——既省上下文与 API 费，又保留旗舰模型的精读与兜底能力：

```text
你的 Markdown 知识库（1,500+ 页纯文本，Git/Obsidian 自主可控，写入 0 Token）
   │  第 1 层 · 机械粗筛（~10 ms，0 LLM Token）
   ▼  SQLite FTS5 + 库内关系图 + 本地 Jina 向量 -> 捞出 Top-5 候选页
   │  第 2 层 · KRouter-Gate-2B 本地门卫（~0.4 秒，100% 离线，仅吐 1 个数字）
   ▼  只做 0（拒答）或 1..5（选页）裁决 -> 挡掉 95%+ 无关闲聊与近邻噪音，默认隐藏失效旧规
   │  第 3 层 · 你已订阅的宿主旗舰大模型（Claude / GPT / Gemini，通过 MCP 衔接）
   ▼  自然改写口语查询、精读递进来的 1~3 页原文、核对极细边界并给出最终回答
```

- **两张成绩单如何区分：** 短规则与盲测基准（`heldout3`、`entity_isolation`、`paraphrase_probe`、`set45held` 与社区盲测 [`#154`](https://github.com/krouter-memory/KRouter/issues/154)）测的是 **第 1+2 层纯底座裸分（不借宿主旗舰，100% 离线零成本）**，与裸 `BM25` / `basic-memory` 同起跑线对比；长对话大考（`LongMemEval-S`、`LoCoMo`、`HaluMem-Medium`、`BEAM-100K/1M`）测的是 **第 1+2+3 层端到端（离线 KRouter 检索 + 阅读器模型）**，与 Mem0 / Hindsight / Supermemory 采用同一评测口径。

## v4.0 实测基准（100% 纯离线、零 API Key、跑前预登记）

全部 80 套实验均在运行前预登记于 [`HELDOUT.md`](bench/memory_honesty/HELDOUT.md)。下表每一行检索与门控数字均在**本地 Apple M2 8 GB Metal GPU、100% 纯离线（`0` 云端检索 API Key）**下实跑得出。

| 基准项目（100% 纯离线，`0` API Key） | KRouter v4.0（`KRouter-Gate-2B`） | 对照基线与诚实说明 |
|---|---|---|
| **写入阶段 LLM 成本**（[第 59、69–70 套](bench/memory_honesty/HELDOUT.md)） | **`0` LLM Token**（BEAM-1M 约 3,678 万 tok 本地入库 `205.5 秒`，均值 `5.9 秒`/百万 tok） | 对比 Hindsight 仅 100 题存库就消耗 `9,900 万` token |
| **诚实拒答（`heldout3`，200 道中英规则，严格 Top-1）**（[第 73、75 套](bench/memory_honesty/HELDOUT.md)） | **`96.0%（192/200）`** · **`113/120`** 答对（改主意 `55/60`、现行 `58/60`）· **`79/80（98.75%）`** 拒答（**中 `40/40 = 100%` / `0.0%` 错引**，英 `39/40` / `3.4%` 错引）· **`1.7%` 错引（仅 2 错）** · `0` 旧规（`446 ms` GPU） | 未微调原版 `gemma-4-E2B-it`：`77.5%` / `27.85%` 错引（44 错，**微调净涨 `+18.0 pp`**）；裸 `BM25` `58.3%` 错引；**`basic-memory 1.1.0`** 默认 `75.0%` / 语义 `67.5%` 错引（`0/80` 拒答，第 75 套） |
| **中英相似实体防串页 & 失效旧页隐藏（20 题对抗集）**（[`bench/entity_isolation`](bench/entity_isolation/run.py)，第 77 套） | **`19/20（95.0%）` 冷查 / `20/20（100%）` 预索引** · **`7/7（100%）`** 跨实体全拒 · **`0` 错引** · **`0` 失效旧页正文泄漏**（20 题 `6.87 秒`） | 内置零依赖词法底座同样达 **`19/20（95.0%）`**、`13/13` 可答全中、`0` 旧页泄漏 |
| **零词重叠口语改写（24 题中英/跨语言）**（[`bench/paraphrase_probe`](bench/paraphrase_probe/run.py)，第 77 套） | 本地语义 Top-5 **`22/24`**（跨语言 `4/4`、`0/4` 旧压新）→ Gate-2B 严格直出 **`20/24`**（**`0` 错引**）*（扩展联想池 **`23/24`**，`0` 错引）* | 纯词法回退底座：Top-5 `8/24`，严格直出 `0/24` |
| **每轮下意识钩子（`set45held`，120 句口语）**（[第 76、78 套](bench/memory_honesty/HELDOUT.md)） | **`37/48`** 提及（未点名 `30/41`；**中文 `22/24`**）· **`23/24 (95.8%)`** 改规（**中文 `12/12 = 100%`**、英文 `11/12`，对照旧云端 Set 64 的 `22/24`）· **误打扰 `2/48`**（英文 **`0/24`**）· 错页 `3`（中文 `0`、`0` 旧规）· 中位 **`0.65 秒`** | 纯词法钩子仅 `8/48`；v3.1 本地重排 `16/48` 且慢至 `4.6–5.4 秒`（**提速 7.5 倍**）。诚实短板：英文钩子召回 `15/24`（上游语义向量瓶颈，见 `#153`） |
| **新鲜真实流量三臂双盲评测（60 题个人库查询，X/Y/Z 盲判）**（[第 74、78 套](bench/memory_honesty/HELDOUT.md)） | 均值 **`1.45 / 2.00`**（**`36/60` 满分 `2`** = 裸 BM25 两倍；路线 A `1.43 / 2.00` 将 0 分彻底失败率从 BM25 的 `23.3%` 砍至 **`6.7%`**） | 裸 BM25 **`1.15`**（**`+0.30`**，95% CI **`[+0.033, +0.550]`**，**统计显著完胜**，胜/负/平 `26/14/20`）；去旧页 BM25 `1.18`（`+0.27`）。已取代早期 v3.4 Set 67 打平记录（`1.60` vs `1.65`，`#144` 修复后翻盘） |
| **7,053 题国际长对话全量重跑（第 78 套单次全量端到端，100% 离线检索 Gate-2B 路线 A + 云端 Flash 读题/裁判，写入 `0` Token）**（[第 78–80 套](bench/memory_honesty/HELDOUT.md)） | **`LongMemEval-S`（500 题）：`87.8%`**（`_abs 100%`、`knowledge-update 98.7%`）· **`LoCoMo`（1,986 题）：`79.81%（1,585/1,986）`**（Cat 5 对抗 `96.64% = 431/446`；第 80 套 Wide-8 子集成对复测将 Cat 1 提至 `50.0%` [`+8.87 pp`]、Cat 3 提至 `58.3%` [`+10.42 pp`]，按类合并推算 `~81.57%`，单路由全量整跑待补）· **`HaluMem-Medium`（3,467 题）：`64.21%` 正确 / `15.34%` 幻觉**（**`Memory Boundary 96.14%`**、冲突幻觉仅 `3.51%`）· **`BEAM-100K/1M`（1,100 题）：`57.06%` / `47.88%`**（拒答 `100% / 95.0%`） | 纯原始对话零写入裸查（未开夜间蒸馏；Set 80 分域原子事实卡将 `HaluMem` 泛化幻觉砍降 `-18.1 pp`，代价为正确率 `29.5%→25.7%`、遗漏率 `24.8%→46.7%`）；诚实短板：跨多段闲聊泛化应用（`HaluMem 35.39%`） |

**透明边界与历史数据说明：**
- **断网 / CI 零依赖回退底座：** 当 `KRouter-Gate-2B` 未启动（如无模型 CI 沙盒运行 `python3 bench/reproduce.py`）时，内置词法底座在 `heldout3` 上为 `101/120` 答对、`48/80` 拒答、`25.7%` 错引（`host_judge:` Top-5 含正确页 `97.5%` 且默认隐藏失效旧页正文），在 `bench/entity_isolation` 上达 `19/20`——仅作零依赖兜底与 1 秒自验，不再作为推荐档位。
- **已归档的 v3.x 云端历史实验与跨平台第三方复现：** v3.x 时期使用已退场的云端 Decision Gate 跑出的 LongMemEval S（`91.0–92.6%`）、LoCoMo（`81.5%`）、BEAM-100K/1M、HaluMem-Medium（第 66、68–70 套）完整保留在 [`docs/NUMBERS.zh.md`](docs/NUMBERS.zh.md) 与 [`HELDOUT.md`](bench/memory_honesty/HELDOUT.md)，不与 v4.0 纯离线默认能力混写。跨 Linux（Debian WSL2、CentOS 7.9 CPU）、Windows（CPU 与 Vulkan）和 macOS 的第三方独立复现记录见 [`#125`](https://github.com/krouter-memory/KRouter/issues/125)、[`#139`](https://github.com/krouter-memory/KRouter/issues/139) 与 [`#144`](https://github.com/krouter-memory/KRouter/issues/144)；`KRouter-Gate-2B` 的完整可复现数据集构建、6-gram 防泄漏审计与 QLoRA 训练评测脚本已开源于 [`bench/gate_distill/gemma4_gate/`](bench/gate_distill/gemma4_gate/README.md)。
- **已知限制：** `KRouter-Gate-2B` 需约 `2.9 GB` 模型磁盘空间与 ~2 GB 内存（纯 CPU 老机器会偏慢，1,500+ 页大库稳态查询约 `1–2 秒`；若未安装本地向量与 2B 门卫，中文口语召回与拒答会回落到裸词法兜底水平）；`heldout3` 为维护者自建规则集（外部社区盲测题库正持续征集于 [`#154`](https://github.com/krouter-memory/KRouter/issues/154)）；当前仍为单人维护的早期项目，定位为**个人 AI 永久记忆层**而非自带移动端/语音/GUI 编辑器的笔记应用（需要可视化编辑与手机同步时，可与 Obsidian 直连同一 Markdown + Git 文件夹搭档，保证 100% 数据自主、零锁死）。

## 能接哪些应用

| 应用 | 接入方式 |
|---|---|
| **Claude Code** | 原生插件（每句钩子 + 会话钩子）+ MCP |
| **Codex** | MCP + 每句与会话钩子 |
| **Cursor** | 规则、Skill、MCP 与会话钩子 |
| **OpenCode** | 本地 stdio MCP（`opencode.json`，兼容 V1 & V2）+ Agent Skill（`pip install krouter-memory`） |
| **Claude Desktop** | 双击 [`KRouter.mcpb`](https://github.com/krouter-memory/KRouter/releases/latest/download/KRouter.mcpb) |
| **任意本地 MCP 客户端** | 官方 MCP Registry `io.github.krouter-memory/krouter`（VS Code、Copilot CLI、Gemini CLI、Zed、Kiro、Cline CLI、DeepSeek Harness、Hermes、OpenClaw） |

```json
{ "mcpServers": { "krouter": { "command": "python3",
    "args": ["/Users/you/.agents/skills/krouter/scripts/mcp_server.py"] } } }
```

**OpenCode（`opencode.json`，兼容 V1 & V2）：** 先运行 `pip install krouter-memory`（或上方官方安装脚本），再将 KRouter 添加为本地 stdio MCP 服务：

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

*SDK 与扩展：* Python（`pip install krouter-memory`）、JS/TS SDK 与 7 大 Agent 框架（[`docs/FRAMEWORKS.md`](docs/FRAMEWORKS.md)）· 自托管团队服务预览（[`docs/TEAM.zh.md`](docs/TEAM.zh.md)，实验性）。

## 一条命令本地复现

```bash
python3 bench/reproduce.py                # 1–6 秒跑完零依赖词法底座 + 20 题实体隔离 + 状态同步与核心测试
python3 bench/reproduce.py --gate-2b      # 完整复现 v4.0 KRouter-Gate-2B（heldout3 + 口语改写 + 实体隔离）
```

## 更多文档

[`docs/FOR-AGENTS.md`](docs/FOR-AGENTS.md) · [`llms.txt`](llms.txt) · [`docs/NUMBERS.zh.md`](docs/NUMBERS.zh.md) · [`docs/TECHNICAL-REPORT.md`](docs/TECHNICAL-REPORT.md) · [`docs/INSTALL.zh.md`](docs/INSTALL.zh.md) · [`docs/STABILITY.md`](docs/STABILITY.md) · [`docs/VERIFY.md`](docs/VERIFY.md) · [`docs/COMPARE-ALL.md`](docs/COMPARE-ALL.md) · [`CHANGELOG.md`](CHANGELOG.md) · [`SECURITY.md`](SECURITY.md) · [`MAINTAINERS.md`](MAINTAINERS.md) · [English](README.md) · MIT
