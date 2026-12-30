# KRouter Memory

<p>
  <img src="docs/img/logo.svg" alt="KRouter Memory logo" width="44" align="left" style="margin-right: 12px;" />
  <strong>给你的编程 Agent 一个下意识：你提到以前定过的事，它自己就想起来。</strong><br/>
  <sub>by 菲戈传输 · 本地优先、纯 Markdown 长期记忆系统与 MCP 服务（<code>krouter-memory</code>）</sub>
</p>

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25678474.svg)](https://doi.org/10.5281/zenodo.25678474) [![KRouter Memory MCP server](https://glama.ai/mcp/servers/krouter-memory/KRouter/badges/score.svg)](https://glama.ai/mcp/servers/krouter-memory/KRouter) · [技术报告（英文完整版 `v3.4.1`）](docs/TECHNICAL-REPORT.md) · [English](README.md)

面向 **Claude Code、Codex、Cursor、Claude Desktop 及任意 MCP 应用**的本地优先、纯 Markdown 长期记忆系统。每个回答都标明出处页；库里没有就诚实拒答，绝不瞎编。

- **写入阶段 `0` LLM Token：** 每轮对话本地落盘纯 Markdown + SQLite FTS5 + 库内关系图（写入零模型调用——BEAM-1M 约 3,678 万 token 仅需 `205.5 秒` 本地入库，对比 Hindsight 仅 100 题存库就消耗 `9,900 万` token）。
- **100% 本地存储、三档清晰阶梯：** 不要 API key、不要服务器，所有记忆都是可用 Obsidian / Git 直接管理的纯 Markdown。**(1) 零配置纯离线词法 FTS5**（`heldout3` `74.5%`、`26.1%` 错引）→ **(2) 100% 纯离线 `KRouter-Gate-2B`**（基于 `google/gemma-4-E2B-it` 微调的 `92 MB` Apache-2.0 LoRA GGUF，仍为 `0` API key：**`95.5%`**、**`1.75%` 错引**、中文拒答 **`40/40` / `0.0%` 错引**，相对未微调底座净涨 **`+18.0 pp`**，第 73 套 5/5 过关线全过）→ **(3) 可选云端 Decision Gate**（`+ GEMINI_API_KEY`，`$0.10/1M` 输入：**`99.0%`**、**`1.7%` 错引**，第 66 套）。
- **确定性 `supersedes` 取代机制：** 改主意时自动把旧页在 frontmatter 和 Git 中标为 `superseded`，彻底避免新旧规则同时召回互相打架。
- **跑前预登记 + 第三方独立复现：** 75 套跑前预登记实验（`HELDOUT.md`），已由 4 位独立评测者跨 Windows 与 macOS 逐题复现，一条命令即可本地自验（`python3 bench/reproduce.py`）。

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

- **零命令行（Claude Desktop）：** 下载双击 [`KRouter.mcpb`](https://github.com/krouter-memory/KRouter/releases/latest/download/KRouter.mcpb)。
- **让 AI 自己帮你装（Claude Code / Codex / Cursor）：** 直接复制下面这句话发给你的 Agent：
  `请从 https://github.com/krouter-memory/KRouter 使用官方发布安装脚本帮我安装 KRouter，装完后运行 krouter doctor 检查。`
- **3 秒免装试玩（不装任何东西、不用 API key）：**
  ```bash
  uvx --from git+https://github.com/krouter-memory/KRouter krouter demo --lang zh
  ```
- **终端一行安装（macOS / Linux）：**
  ```bash
  curl -fsSL https://github.com/krouter-memory/KRouter/releases/latest/download/bootstrap.sh -o /tmp/krouter-install.sh && sh /tmp/krouter-install.sh
  ~/.dsh-krouter/current/scripts/krouter doctor
  ~/.dsh-krouter/current/scripts/krouter search "我们之前 X 是怎么定的？"
  ```

本机装了哪个 AI 应用就自动接哪个，永不覆盖已有文件，卸载不碰你的记忆库。Windows、Claude Code 插件、`--minimal` 与改动清单：[`docs/INSTALL.zh.md`](docs/INSTALL.zh.md)。

**推荐离线增强——100% 纯离线 `KRouter-Gate-2B`（`0` API key，错引率直接打平云端）：**
零配置纯离线模式只走词法 FTS5（`heldout3` `74.5%` / `26.1%` 错引；换说法 `8/24`）。叠加本地语义（`krouter semantic setup`）与 **`KRouter-Gate-2B`**——基于开源 Apache-2.0 `google/gemma-4-E2B-it` 用 `35,118` 条零泄漏多页/单页数据微调的 `92 MB` LoRA GGUF（WiSE-FT 融合力度 `0.65`，仅连本机 loopback `llama-server`）。在 `heldout3`（第 73 套，200 道中英题，Apple M2 GPU，零 API key）上，**`KRouter-Gate-2B`** 达到 **`95.5%（191/200，相对未微调原版底座 155/200 = 77.5% 净涨 +18.0 pp）`**、**`1.75%` 错引（仅 2 错，原版 44 错，直接追平云端 `gemini-decision-2` 的 `1.7%`）**、**中文拒答 `40/40（100%）` 且 `0.0%` 错引**、**英文拒答 `39/40`**、`0` 旧规，零词重叠口语改写 **`23/24（0 错）`**，**5 条预登记过关线 5/5 全部通杀**（中位 `446 ms`）。*（纯 CPU 无 GGUF 服务环境仍可使用兼容旧档 `543 MB` int8 ONNX `krouter gate fetch`：`90.5%` / `8.26%` 错引，第 72 套。）*

```bash
~/.dsh-krouter/current/scripts/krouter semantic setup
~/.dsh-krouter/current/scripts/krouter gate fetch-2b
~/.dsh-krouter/current/scripts/krouter gate serve-2b --base /path/to/gemma-4-E2B-it-Q4_K_M.gguf
export KROUTER_GATE_2B_URL=http://127.0.0.1:18080
```

**可选云端增强——亚秒级 Decision Gate（`0` 输出 token，`$0.10 / 百万输入 token`）：**
如果你还需要每句钩子亚秒级响应（中位 `0.37 秒`）、再砍 45%–65% 读题输入 token，或在较弱宿主模型与中文近邻场景下同样保持稳定的拒答表现，把 [Google AI Studio key](https://aistudio.google.com/api-keys) 写入 `~/.dsh-krouter-keys.env` 即可自动启用：

```bash
(umask 077 && touch ~/.dsh-krouter-keys.env) && chmod 600 ~/.dsh-krouter-keys.env && printf 'GEMINI_API_KEY=YOUR_KEY\n' >> ~/.dsh-krouter-keys.env
```

开启后每次查询对最多 `K = 10` 页带日期候选跑一次亚秒级 `gemini-decision-2` 裁决（`0.45–0.55 秒`；设 `KROUTER_HOOK_DECISION=1` 可用于每句钩子）。未配 key、断网或报错时静默回退本地模式（`KROUTER_DECISION_GATE=0` 可随时关闭）。

## v3.6 基准实测（跑前预登记）

以下每组测评均在运行前预登记于 [`HELDOUT.md`](bench/memory_honesty/HELDOUT.md)（主表**严格只列 KRouter 引擎自身三档：零配置纯词法、100% 离线 `KRouter-Gate-2B`、可选云端 Decision Gate**；依赖宿主模型的端到端 `host_judge:` 第 55 套、旧版纯 CPU ONNX 第 72 套、置信区间与全部负结果详见 [`docs/NUMBERS.zh.md`](docs/NUMBERS.zh.md) 与 [`docs/TECHNICAL-REPORT.md`](docs/TECHNICAL-REPORT.md)）。

| 基准 / 能力 | 纯本地离线（零 LLM、零 Key） | 可选云端 Decision Gate（`+ GEMINI_API_KEY`，`$0.10/1M`） |
|---|---|---|
| **写入阶段 LLM 成本**（[第 59、69–70 套](bench/memory_honesty/HELDOUT.md)） | **`0` token**（BEAM-1M 约 3,678 万 tok 仅 `205.5 秒`，均值 `5.9 秒`/百万 tok 对话；BEAM-100K `11.3 秒`；HaluMem-Medium `19.2 秒`），对比 Hindsight 仅第 59 套存库就耗 `9,900 万` token | **`0` token**（Decision Gate 仅在读时触发） |
| **诚实拒答（`heldout3`，200 道中英短规则，严格 Top-1）**（[第 66、73、75 套](bench/memory_honesty/HELDOUT.md)） | **第 1 档 · 零配置纯词法：** `102/120` 答对、`47/80` 拒答、`26.1%` 错引（总准 `74.5%`；中 `13/40` / `34.5%`）· **第 2 档 · 离线 `KRouter-Gate-2B`（`gemma-4-E2B-it` + `92 MB` LoRA `scale=0.65`，0 Key，第 73 套——5/5 过关线全通杀）：** **`112/120`** 答对、**`79/80（98.75%）`** 拒答（**中 `40/40 = 100%` / `0.0%` 错引**、**英 `39/40` / `3.51%` 错引**）、**`1.75%`** 错引（仅 2 错）、`0` 旧规、总准 **`95.5%`（`191/200`，较未微调原版 `77.5%` / 44 错净涨 `+18.0 pp`）**（M2 GPU `446 ms`；`dev3 98.0%`、`blind60 100.0%`、`paraphrase 23/24`）· **基线：** `BM25` `58.3%`、`bm25-floor` `21.2%`（`67/120`）、**`basic-memory 1.1.0`** 默认 `75.0%` / 语义 `67.5%`（`0/80` 拒答，第 75 套） | **第 3 档 · 云端 Decision Gate（第 66 套）：** **`119/120（99.2%）`** 答对、**`79/80（98.8%）`** 拒答、**`1.7%`** 错引（**英 `100/100` / `0.0%`**、**中 `98/100` / `3.3%`**） |
| **新鲜真实流量三臂双盲评测（第 4 层，60 题）**（[第 74 套](bench/memory_honesty/HELDOUT.md)，与第 67 套零重叠，X/Y/Z 盲判） | **100% 纯离线 `KRouter + KRouter-Gate-2B`：** 均值 **`1.45 / 2.00`**（**`36/60` 满分 2 分** = 裸 BM25 的 2 倍；自然语言 `1.64`、关键词 `1.39`），对裸 BM25 **`1.15`** 净胜 **`+0.30`**（95% CI **`[+0.033, +0.550]`**，胜/负/平 `26/14/20`），对去旧页 BM25 **`1.18`** 净胜 **`+0.27`**（CI `[0.000, +0.533]`） | 此前第 67 套（未加关键词路由前）：`1.60` 对去旧页 BM25 `1.65`（持平，CI `[−0.27, +0.17]`） |
| **纯离线换说法微基准**（[`bench/paraphrase_probe`](bench/paraphrase_probe/run.py)，24 道避词中英/跨语言题，0 API key） | **纯词法（0 配置）：** Top-5 `8/24`（旧压新 `1/4`）· **+ 本地语义：** Top-5 **`22/24`**（旧压新 `0/4`）· **+ `KRouter-Gate-2B`：** **`23/24`**（**`0` 错引**） | 候选池直接送入 Decision Gate（本地自验：`python3 bench/reproduce.py --semantic --gate-2b`） |
| **LongMemEval S（500 题）**（[第 57、59、66、68 套](bench/memory_honesty/HELDOUT.md)） | 纯检索（第 57 套 A，本地语义 + 重排）：**`218/235`** 对 BM25 `202/235`（`+16`）· **第 59 套同台盲判**（同读题、Sonnet 5.5 盲判）：**`89/100`** 对 Hindsight `90/100`（CI `[−7, +5]`），写入 `0` 对 `9,900 万` token | Decision Gate + 单题 API（`deepseek-flash` 裁判）：**`455/500（91.0%）`**（`deepseek-flash`，读题输入 **`−65%`** 至 `5,412` tok/题；第 59 套 `89/100` 对 Hindsight `89/100`）· **`463/500（92.6%）`**（`gemini-3.8-flash`，第 59 套 **`90/100`**）** |
| **LoCoMo（1,986 题）**（[第 61、66 套](bench/memory_honesty/HELDOUT.md)） | 纯离线字面锚定 + `deepseek-flash` 读题：**`1,484/1,986（74.7%）`** | Decision Gate + `deepseek-flash`：**`1,619/1,986（81.5%）`**（第 1 类多跳 `38.7% → 51.8%`，读题输入 **`−45%`**） |
| **零调参外部基准：BEAM-100K/1M & HaluMem-Medium**（[第 69–70 套](bench/memory_honesty/HELDOUT.md)） | 全程写入 `0` token（400 题 BEAM-100K、700 题 100% 留出 BEAM-1M、3,467 题 HaluMem-Medium）；MemoryBench PR [`supermemoryai/memorybench#128`](https://github.com/supermemoryai/memorybench/pull/128) CI 全绿 | **BEAM-100K：** 全量 **`72.30%`** / 留出 **`72.35%`**（`abstention 100%`）· **BEAM-1M：** **`62.41%`**（`abstention 96.4%`，`flash`/`flash`）· **HaluMem-Medium：** **`71.91%`** 正确（`Memory Boundary 95.65%`、`Memory Conflict 75.42%` 正确 / `3.90%` 幻觉）* |
| **每句下意识钩子（`set45held`，120 句口语）**（[第 58、64 套](bench/memory_honesty/HELDOUT.md)） | 纯词法钩子单独：`8/48` 提及（加本地重排：`16/48`）。叠加宿主常驻索引全链路对 Hindsight（第 58 套）：准确率持平（`47–48/48`、`24/24`、`0` 旧页），输入 token 仅 **¼**（`3,265–4,445` 对 `13,611–14,511`），无关打扰 `13–14/48` 对 `48/48` | `KROUTER_HOOK_DECISION=1`（`--embed`）：**`42/48`** 提及、**`22/24`** 改主意、**`0` 错页**、`+0` 安静打扰，中位 **`0.37 秒`** |

*\*BEAM-100K/1M 与 HaluMem-Medium 全量 QA 使用 Gemini 读题 + `flash` 裁判，与上游 `gpt-4o` 表口径独立。\*\*跨项目 LongMemEval 公开总分（如 Mem0 / Hindsight 博客数字）因读题模型与裁判模型不同不可直接横比；仅第 59 套同读题、同裁判 100 题（`89–90/100` 对 Hindsight `89–90/100`）为直接同台对比。*

**第三方跨 Windows / macOS 独立复现（4 位评测者，逐题零误差对齐）：**
- **macOS Apple Silicon，v3.4.0（`050aec3`，[#139](https://github.com/krouter-memory/KRouter/issues/139)）：** `@chenT-ops` 复现 `heldout3` 本地 + 实时 `gemini-decision-2`（**`198/200 = 99.0%`** 严格 Top-1）、LoCoMo 1,986 第 61 套检索（`1,208 → 1,277/1,540`）与 LongMemEval S 235 第 57 套 A 检索（`218/235` 对 BM25 `202/235`）。
- **Windows 10/11，v3.3.0（`0bf7570`，[#125](https://github.com/krouter-memory/KRouter/issues/125)）：** `@RN0817`、`@BiaoBB`、`@lunbinzhang1-lab` 逐题对齐本地基线；`@lunbinzhang1-lab` 并对齐全部 200 题实时 `gemini-decision-2`（`117/120`、`78/80`、`2.5%`）。

**适用范围与评测透明说明：** KRouter 专注于个人编程 Agent 的事实记忆、规则取代与诚实拒答，定位并非云端托管 SaaS、多模态抽取或长文档全局总结。全部 75 套预登记实验——包括早期第 67 套真实盲测未显优势、第 72 套旧版 ONNX 5 条过关线过 3 差 2 与纯 LoRA 过拟合、第 74 套真实离线 16 次拒答中仍有 7 次保守误拒、短板类目（`event_ordering`、`Generalization`）及各硬件耗时——均完整公开于 [`docs/NUMBERS.zh.md`](docs/NUMBERS.zh.md) 与 [`docs/TECHNICAL-REPORT.md`](docs/TECHNICAL-REPORT.md)。

## 它是怎么工作的

KRouter 把**零 LLM 本地存储与索引**和**读时快速裁决**拆成两层：

- **零 LLM 写入路径：** 每轮对话结束本地落盘纯 Markdown（`0` 模型 token），用 SQLite FTS5 + 库内关系图（`supersedes`、双链、同会话、共引）建索引。可选夜间提炼需你明确同意，产出可审、可 `git revert` 的 `provisional` 页。
- **三档读时裁决：** 1 万页库零配置纯词法热启动中位 `83–126 ms`。安装离线语义 + **`KRouter-Gate-2B`**（`krouter gate fetch-2b`，本机 loopback `llama-server`）后，在本地约 `446 ms` 内以 `1.75%` 云端级错引率裁决 Top-5 活页且零 API key（纯 CPU 环境可用兼容旧档 `krouter gate fetch` `415 ms`）。配置可选 `GEMINI_API_KEY` 后，Decision Gate 在 `0.37–0.55 秒` 内前置裁决最多 `K = 10` 页。
- **新结论取代旧结论：** 改主意时旧页在 frontmatter 与 Git 中标为 `superseded`，不再与现行规则竞争。
- **全透明 + 知识库分离：** 用 [Obsidian](https://obsidian.md) 或任意编辑器直接读写；`krouter view` 和 `krouter why "<问题>"` 解释每次检索依据。`krouter-kb.txt` 声明目录（含导入的 PDF/Word/HTML）单列在 `knowledge_base:` 下作为参考资料。

## 能接哪些应用

| 应用 | 接入方式 |
|---|---|
| **Claude Code** | 插件（每句与会话钩子）+ MCP |
| **Codex** | MCP + 每句与会话钩子 |
| **Cursor** | 规则、skill、MCP 与会话钩子 |
| **Claude Desktop** | 双击 [`KRouter.mcpb`](https://github.com/krouter-memory/KRouter/releases/latest/download/KRouter.mcpb) |
| **任意本地 MCP 应用** | 官方 MCP Registry `io.github.krouter-memory/krouter`（VS Code、Copilot CLI、Gemini CLI、Zed、Kiro、Cline CLI、DeepSeek Harness、Hermes、OpenClaw） |

```json
{ "mcpServers": { "krouter": { "command": "python3",
    "args": ["/Users/you/.agents/skills/krouter/scripts/mcp_server.py"] } } }
```

*进阶与扩展：* Python（`pip install krouter-memory`）、JS/TS SDK 与 7 大 Agent 框架（[`docs/FRAMEWORKS.zh.md`](docs/FRAMEWORKS.zh.md)）· 自托管团队同步预览版（[`docs/TEAM.zh.md`](docs/TEAM.zh.md)，实验性）。

## 隐私、稳定性与零锁死

- **默认 0 字节外发：** 开箱纯离线模式不发起任何外部网络请求。启用可选 Decision Gate 后，仅发送脱敏问题与最多 10 页非机密候选（`secret: true` 永不外发；`KROUTER_DECISION_GATE=0` 随时关闭）。详见 [`SECURITY.md`](SECURITY.md)。
- **3.x 稳定契约与零锁死：** KRouter 已进入 `v3.6.x` 稳定维护线，按双周或按需发补丁，覆盖 Linux/macOS/Windows CI，支持 `KROUTER_TAG` 锁版本与一键回滚，并公开 90 天交接方案（[`docs/STABILITY.md`](docs/STABILITY.md)、[`MAINTAINERS.md`](MAINTAINERS.md)）。由于所有记忆均为你本地 Git 目录中的纯 Markdown，即使未来不再更新，你的全部数据也 100% 永久归你所有。

## 什么时候选 KRouter

| 如果你需要…… | 更适合的方案 |
|---|---|
| 可在 Obsidian 直接读写、可 Git 管理、写入 `0` LLM token、强溯源、旧决策确定性取代且诚实拒答的个人跨端记忆 | **KRouter**（100% 纯离线零 Key，或叠加可选 `$0.10/1M` Decision Gate） |
| 托管云 SaaS 与企业级 SLA、多模态抽取，或独立 Neo4j / Postgres / Qdrant 服务端集群 | **Mem0**、**Hindsight**、**MemOS** 或 **Supermemory** |
| 不需要 Markdown 目录、只在编程工具里纯 SQLite 自动记观察，且看重成熟大社区 | **claude-mem**（社区规模大、开箱自动观察记录；现役能力请直接查阅其 `v17+` 最新版——`docs/NUMBERS.zh.md` 中保留的 2026-10-14 `v13.39` 快照仅作历史档案） |

十家开源记忆系统带出处横评（外部项目保留 2026-11-11 历史快照）：[`docs/COMPARE.zh.md`](docs/COMPARE.zh.md) · [`docs/COMPARE-ALL.zh.md`](docs/COMPARE-ALL.zh.md) · [`docs/FOR-AGENTS.md`](docs/FOR-AGENTS.md)。

## 一条命令自己复现

在隔离临时目录中复现全部离线 `heldout3` 基线（`bm25`、`bm25-floor`、`krouter`）、状态同步与核心单测（约 1–6 秒，无需 API key；加 `--semantic` 可对比纯词法与纯离线本地语义的换说法召回，加 `--live-decision` 或 `--markdown` 生成 [#139](https://github.com/krouter-memory/KRouter/issues/139) 报告）：

```bash
python3 bench/reproduce.py
python3 bench/reproduce.py --semantic   # 对比纯词法 vs 100% 离线本地语义的换说法召回
```

## 更多

[`docs/TECHNICAL-REPORT.md`](docs/TECHNICAL-REPORT.md) · [`llms.txt`](llms.txt) · [`docs/FOR-AGENTS.md`](docs/FOR-AGENTS.md) · [`docs/NUMBERS.zh.md`](docs/NUMBERS.zh.md) · [`docs/STATUS.zh.md`](docs/STATUS.zh.md) · [`docs/STABILITY.md`](docs/STABILITY.md) · [`MAINTAINERS.md`](MAINTAINERS.md) · [`ROADMAP.zh.md`](ROADMAP.zh.md) · [`CONTRIBUTING.md`](CONTRIBUTING.md) · [`docs/VERIFY.md`](docs/VERIFY.md) · [`docs/DETAILS.zh.md`](docs/DETAILS.zh.md) · [`docs/INSTALL.zh.md`](docs/INSTALL.zh.md) · [`CHANGELOG.md`](CHANGELOG.md) · [`SECURITY.md`](SECURITY.md) · [Glama MCP](https://glama.ai/mcp/servers/krouter-memory/KRouter) · [English](README.md) · MIT
