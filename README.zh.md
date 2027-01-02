# KRouter Memory

<p>
  <img src="docs/img/logo.svg" alt="KRouter Memory logo" width="44" align="left" style="margin-right: 12px;" />
  <strong>让你用的每个 AI 都记得你定过的事。记忆是你自己文件夹里的 Markdown。</strong><br/>
  <sub>by 菲戈传输 · 支持 Claude Code、Codex、Cursor、OpenCode、Claude Desktop 和其他本地 MCP 应用 · v4.0.3</sub>
</p>

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25678474.svg)](https://doi.org/10.5281/zenodo.25678474) [![KRouter Memory MCP server](https://glama.ai/mcp/servers/krouter-memory/KRouter/badges/score.svg)](https://glama.ai/mcp/servers/krouter-memory/KRouter) · [技术报告](docs/TECHNICAL-REPORT.md) · [给 AI 评估者](docs/FOR-AGENTS.md) · [`llms.txt`](llms.txt) · [English](README.md)

你在一个 AI 里定下的规则，换一个 AI 就没了；你改了主意，它还按旧的做；库里没有的事，它会编一个出处。KRouter 处理这三件事：

- **共用一份记忆。** 所有 AI 读写同一个 Markdown 文件夹。你可以用 Git 管理它，也可以用 Obsidian 打开。
- **改了就按新的来。** 旧规则会标为作废，默认不再拿出来，但仍然查得到。
- **没有就说没有。** 本地小模型先判断找到的笔记能不能回答问题，不能就拒答。

> **你：** 下午我要把剪藏原件挪到归档文件夹里。
>
> **agent：** 提醒一下：你的偏好页「02 经验与方法/Agent/用户偏好与工作约束.md」里写着不要移动剪藏原件。如果是想挪一份副本，告诉我，我们找个安全的做法。
>
> **你：** 楼里的咖啡机又坏了。
>
> **agent：** 这确实烦人。需要我帮你写条报修消息吗？

*（真实回复，Claude Sonnet 5.5，2026-11-10；[完整回执](docs/README-FULL.zh.md#krouter)。）*

![KRouter 演示：改规自动取代、给出处与拒答、纯 Markdown](docs/img/demo.gif)

## 准不准

| 测什么 | KRouter | 对照 |
|---|---:|---:|
| **自家题库**：200 道中英规则题，答对或正确拒答 | **192/200**（多次重跑为 188–192） | BM25 84/200 |
| **外部新题**：3 套共 36 题，第一次跑 | **21/36** | BM25 13/36 |
| **主动想起**：48 句提到旧决定的话，带出正确的页 | **37/48**（另 48 句不该插话的，误打扰 2 句） | 只用关键词 8/48 |

**请把外部新题的成绩看得比自家题库重。** 自家题库由 AI 生成，开发期间反复用过。外部新题由社区成员用 AI 出题，题量还小。按这些题暴露的问题修复后，重跑是 32/36，但那时已经看过题，不能再算盲测。[成绩细节](#成绩细节)

## 快速上手

```bash
# 1. 安装，并接入本机已有的 Claude Code / Codex / Cursor / Claude Desktop 等应用
curl -fsSL https://github.com/krouter-memory/KRouter/releases/latest/download/bootstrap.sh -o /tmp/krouter-install.sh && sh /tmp/krouter-install.sh

# 2. 开启本地语义检索和本地判断模型（下载约 3 GB，不需要 API Key）
~/.dsh-krouter/current/scripts/krouter semantic setup
~/.dsh-krouter/current/scripts/krouter gate enable-2b

# 3. 体检，并查第一条
~/.dsh-krouter/current/scripts/krouter doctor
~/.dsh-krouter/current/scripts/krouter search "我们之前 X 是怎么定的？"
```

安装器会修改这些应用的配置文件，改之前在旁边留一份 `*.krouter-bak`。

**第 2 步不要跳过。** 不装本地模型也能查，但只剩关键词检索：自家题库上的错误引用率从 1.7% 升到 25.7%，中文是 34.1%。

- **先试再装：** `uvx --from git+https://github.com/krouter-memory/KRouter krouter demo --lang zh`（临时沙盒）
- **Claude Desktop，不用命令行：** 下载并双击 [`KRouter.mcpb`](https://github.com/krouter-memory/KRouter/releases/latest/download/KRouter.mcpb)
- **让 AI 帮你装：** `请从 https://github.com/krouter-memory/KRouter 使用官方发布安装脚本帮我安装 KRouter，然后运行 krouter semantic setup、krouter gate enable-2b 和 krouter doctor。`

<details>
<summary><b>硬件要求，以及没有显卡时怎么办</b></summary>

- **默认：** 下载约 2.9 GB 的 `gemma-4-E2B-it-Q4_K_M.gguf` 和 92 MB 的 LoRA（SHA-256 校验），由本机 `llama-server` 运行，约占 2 GB 内存。macOS 先运行 `brew install llama.cpp`。Apple M2 上每次判断的中位时间是 446 ms。
- **没有显卡：** 运行 `krouter gate enable-2b --cpu`。一位社区用户在 4 核无显卡 Linux 上测得 190/200，错误引用率 5.7%。加上 `KROUTER_GATE_2B_VERIFY=1` 是 191/200、1.8%，耗时约翻倍（[#154](https://github.com/krouter-memory/KRouter/issues/154)）。
- **用局域网里的显卡机：** 客户端设置 `KROUTER_GATE_2B_URL` 和 `KROUTER_GATE_2B_ALLOW_REMOTE=1`。4 GB 显存的机器启动时加 `--host 0.0.0.0 --ctx 2048 --parallel 1`。这样问题和候选摘录会发到那台机器。
- **不用本地判断模型：** 设置 `KROUTER_LOCAL_GATE=0`，候选笔记交给你正在用的 AI 判断。

Windows 和其他安装方式见 [`docs/INSTALL.zh.md`](docs/INSTALL.zh.md)。

</details>

## 它怎么工作

1. **会话开始时**，给 AI 一份主题目录（最多 5,400 字），让它知道库里有什么。
2. **你每发一条消息**，KRouter 在本机找相关笔记。先比对别名、触发词和全文；没有直接命中，再做语义检索，由本地模型 `KRouter-Gate-2B` 选一页，或者一页都不选。
3. **找到了**，只给 AI 一句不超过 160 字的结论和文件路径。需要细节时，AI 自己打开原文。
4. **你改了决定**，KRouter 新建一页记录现在的说法。旧页很短就整页标为作废；旧页还写着别的事，就只在那一句下面加注。

`KRouter-Gate-2B` 只输出一个编号，不写答案，也不改你的笔记。第 2 步的逐条提醒目前只支持 Claude Code 和 Codex。Cursor 有会话开始时的目录和主动查询（[#78](https://github.com/krouter-memory/KRouter/issues/78)），其他 MCP 应用只有主动查询。

### 哪些数据会离开本机

- **不会：** 建索引、检索和判断都在本机完成，默认写入不调用大模型。
- **会：** 选中的结论和摘录会进入你正在用的 AI 的上下文。如果它是云端模型，这些内容就会发给它的服务商。
- **你同意后才会：** 夜间提炼会把当天的记录交给你选定的模型。

标为机密的页面不会发送，也不会引用。完整清单见 [`SECURITY.md`](SECURITY.md)。

## 适合谁

**适合：** 同时用几个 AI 编程工具、愿意用 Markdown 存记忆、能接受本地跑一个 2B 模型的个人。

**不适合：**

- 想要带手机端和编辑器的笔记应用。KRouter 没有这些，可以和 Obsidian 搭配。
- 需要团队权限、托管服务或 SLA。这是一个单人维护的早期项目，[团队同步](docs/TEAM.zh.md)仍是实验功能。

**已知弱点：**

- **相近但没写的事。** 笔记里有同类事物、却没有你问的那个细节时，它仍可能引用错页。外部新题首测的 28 次引用里错了 13 次。
- **问过去的规则。** 问"当时是怎么定的"曾多次答成现行规则或漏答。v4.0.3 已改进，但还没有新的盲测来确认。
- **英文的主动提醒。** 48 句里中文占一半，带出 22/24；英文只有 15/24（[#153](https://github.com/krouter-memory/KRouter/issues/153)）。
- **大库更慢。** 1,500 页以上的库，查一次约 1–2 秒。

## 成绩细节

### 外部新题

题目由社区成员用 AI 生成，出题时没看过源码和已有题库。下表都是第一次跑的成绩，要求第一条引用就是正确的页；该拒答的题，给出任何页都算错。

| 题目 | 版本 | KRouter | BM25 | KRouter 错误引用 |
|---|---|---:|---:|---:|
| [雾栈拟音馆](https://github.com/krouter-memory/KRouter/issues/154) | v4.0.2 | 6/12 | 3/12 | 5/10 |
| [豆灯社区拼布坊](https://github.com/krouter-memory/KRouter/issues/154) | `f194f64` | 9/12 | 5/12 | 2/7 |
| [拾穗书签站](https://github.com/krouter-memory/KRouter/pull/157) | `7e79c9e` | 6/12 | 5/12 | 6/11 |
| **合计** | | **21/36** | **13/36** | **13/28** |

第一套首测时，测试环境漏装了语义检索组件。另有 3 道题，判断模型已经拒答，但程序仍附上了"相关页面"；如果不把这 3 道算错，第一套是 9/12。

### 自家题库（`heldout3`，200 题）

| 谁跑的 | 环境 | 总分 | 错误引用 |
|---|---|---:|---:|
| 维护者，参考值 | Apple M2 | 192/200 | 2/115 |
| 维护者，索引建满后重跑（`7e79c9e`） | Apple M2 | 190/200 | 4/116 |
| 维护者，索引建满后重跑（v4.0.3） | Apple M2 | 192/200 | 2/115 |
| 社区，v4.0.2（[#155](https://github.com/krouter-memory/KRouter/issues/155)） | Apple M1 | 188–189/200 | 6/119、7/122 |
| 社区，v4.0.3（[#154](https://github.com/krouter-memory/KRouter/issues/154)） | 4 核 Linux，`--cpu` | 190/200 | 7/123 |
| 同上，开启二次核查 | 4 核 Linux，`--cpu` | 191/200 | 2/114 |

维护者后来发现，早先几次 192/200 是在语义索引没有启用的环境里跑出来的（[#155](https://github.com/krouter-memory/KRouter/issues/155)），所以这里给区间，不只给最高分。

### 其他测试

| 测试 | 结果 | 要知道的 |
|---|---|---|
| 主动想起（120 句） | 37/48 带出正确页；改过的规则 23/24；误打扰 2/48；中位 0.65 秒 | 这是按第一次结果调整后，在同一批句子上的第二次成绩。第一次是 37/48、22/24、5/48 |
| 维护者的真实查询（60 条，盲评，满分 2） | 第一次 1.45，BM25 1.15，差值 95% 区间 [+0.033, +0.550]。改版后 1.43，BM25 1.18，区间 [0.000, +0.500] | 平均分高于 BM25，但优势不算稳：改版后的区间下限正好是 0 |
| 相似名称（20 题） | 19/20；索引建满后 20/20 | 只用关键词也有 19/20 |
| 完全换说法（24 题） | 前五条含正确页 22/24；直接选对 20/24 | 只用关键词分别是 8/24、0/24 |
| 公开长对话测试（7,053 题） | LongMemEval-S 87.8%、LoCoMo 79.81%、HaluMem-Medium 64.21%、BEAM-100K 57.06%、BEAM-1M 47.88% | 检索在本机，答题和评分用云端模型，不是纯离线成绩 |

**关于预登记：** 多数实验在运行前登记了方法和通过标准。第 67 套和第 74–80 套没有标明事先登记。第 73 套（192/200 的来源）写明先登记后运行，但登记和结果在同一次提交里公开，无法从 Git 历史核实先后。

全部实验，包括失败和撤回的结论，见 [`HELDOUT.md`](bench/memory_honesty/HELDOUT.md)。与其他工具的对比和 v3.x 旧成绩见 [`docs/NUMBERS.zh.md`](docs/NUMBERS.zh.md) 与 [`docs/COMPARE-ALL.zh.md`](docs/COMPARE-ALL.zh.md)。模型的训练数据和脚本见 [`bench/gate_distill/gemma4_gate/`](bench/gate_distill/gemma4_gate/README.md)。

**想帮忙？** 最缺的是真人写的新题，5 道也有用：[#154](https://github.com/krouter-memory/KRouter/issues/154)。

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
python3 bench/reproduce.py --gate-2b --preindex  # 先建完语义索引再评分；成绩请连同索引状态一起报告
```

## 更多文档

[`docs/FOR-AGENTS.md`](docs/FOR-AGENTS.md) · [`llms.txt`](llms.txt) · [`docs/NUMBERS.zh.md`](docs/NUMBERS.zh.md) · [`docs/TECHNICAL-REPORT.md`](docs/TECHNICAL-REPORT.md) · [`docs/INSTALL.zh.md`](docs/INSTALL.zh.md) · [`docs/STABILITY.md`](docs/STABILITY.md) · [`docs/VERIFY.md`](docs/VERIFY.md) · [`docs/COMPARE-ALL.md`](docs/COMPARE-ALL.md) · [`CHANGELOG.md`](CHANGELOG.md) · [`SECURITY.md`](SECURITY.md) · [`MAINTAINERS.md`](MAINTAINERS.md) · [English](README.md) · MIT
