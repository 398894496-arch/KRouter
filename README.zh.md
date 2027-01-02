# KRouter Memory

<p>
  <img src="docs/img/logo.svg" alt="KRouter Memory logo" width="44" align="left" style="margin-right: 12px;" />
  <strong>给你所有个人 AI 的 100% 纯离线永久记忆——一份联邦共写的 Markdown + Git 总大脑。</strong><br/>
  <sub>by 菲戈传输 · 多 AI 联邦纯本地 Markdown 记忆层与 MCP 服务（支持 Claude Code、Codex、Cursor、OpenCode、Claude Desktop 及任意 MCP；可选直连 Obsidian）· 本地 1-token 门控判断器 <code>KRouter-Gate-2B</code>（<code>krouter-memory</code> v4.0.3）</sub>
</p>

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25678474.svg)](https://doi.org/10.5281/zenodo.25678474) [![KRouter Memory MCP server](https://glama.ai/mcp/servers/krouter-memory/KRouter/badges/score.svg)](https://glama.ai/mcp/servers/krouter-memory/KRouter) · [技术报告](docs/TECHNICAL-REPORT.md) · [给 AI 评估者](docs/FOR-AGENTS.md) · [`llms.txt`](llms.txt) · [English](README.md)

**KRouter v4.0** 是插在你自己纯 Markdown + Git 文件夹上的**个人 Agent 永久记忆层**与**多 AI 联邦总记忆库**（**Obsidian** 可直接打开同一文件夹当可视化/手机端搭档，不强绑也不替代编辑器），默认写入阶段严格消耗 **`0` 生成式 LLM Token**、全程 `0` API Key。

与普通 RAG 或云端记忆库不同，KRouter 把**「记忆门控」**与**「生成回答」**彻底拆开：本地 **`KRouter-Gate-2B`** 是一个 **1-token 门控判断器**（只吐 `0..n` 决定拒答、保持沉默或选中最相关的一页，**绝不生成回答、不改写你的笔记**）。每轮钩子只向宿主注入 `≤160` 字的一句话 `how` 结论与文件路径（绝不直接硬塞全文），真正按需读页（经 `krouter_ask` 或直接读文件）并生成答案的是你本来就在用的**宿主旗舰大模型**（Claude / GPT / Gemini）。

| 常见痛点 | 平台自带 / 云端记忆 | 裸 Markdown / 普通 RAG | **KRouter v4.0（100% 离线路由，0 API Key）** |
|---|---|---|---|
| **换 AI 失忆、数据锁死** | 锁在单一厂商，写入烧 Token | 文件归你，但跨 AI 各自为战 | **所有 AI 联邦共用纯 Markdown + Git**（Obsidian 可选直连，默认写入 **`0` 生成式 LLM Token**，每笔可 `git revert`） |
| **没提醒就忘规矩** | 靠手动查或每轮塞爆历史 | 全靠人手动 `@` 翻文件 | **事件驱动被动「下意识」唤醒**：`SessionStart` 主题地图 + `UserPromptSubmit` `~0.65 s` 静默门控 —— 单钩子层 **`37/48`**（中 `22/24`、英 `15/24`、改规 **`23/24`**、闲聊打扰 **`2/48`**）；历史 v2.3.0/v3.0 宿主全链路 **`47–48/48`**、**`24/24`** 改规、**`0`** 旧规（同台对 Hindsight 输入 token 仅 **¼**）\* |
| **改主意还按旧规干活** | 新旧观察并存打架 | 搜出多篇旧笔记混读 | **实时决策更新**：旧页自动标 `superseded`（多规则台账行内标注防误伤）并默认隐藏正文（**`0` 旧规泄漏**，知识更新 **`98.7%`**；查历史仍可回溯） |
| **库里没有却硬编出处** | 常强行拼凑或上云判断 | 永远硬塞 Top-K 片段 | **本地 2B 1-token 判断器诚实拒答 &amp; 防串页**：独立 Opus 生成双语留出集 **`96.0%` / 错引 `1.7%`**（中文拒答 **`100%`**），相似实体 **`19/20` 冷查 / `20/20` 预索引（`0` 错引）**；历史强宿主读候选 **`197/200`（`0%` 错引）** |

### 核心设计：「下意识」与 1-token 门控判断器是怎么工作的

*这里的「下意识」**不是后台偷偷跑大模型思考**，而是一套**事件驱动的被动记忆召回与筛选管线**，在宿主大模型开口前同步完成：*

```text
SessionStart ──▶ 注入编译好的 standing index（主题地图，≤5,400 字，仅列生效主题）
                 让宿主模型看到间接说法时，自己知道该去哪查 `krouter_ask`
UserPromptSubmit（每轮发消息，Claude Code & Codex）
  ├─ 剥离粘贴的代码/日志；识别“改成 B / 以后都这样”的纠错语气只记候选，绝不擅自改规则
  ├─ 快速机械命中：别名表 / 触发词 sidecar / 高置信 SQLite FTS5 ─▶ 最多注入 2 页
  └─ 未直中 ─▶ 本地语义 + 词法候选 ─▶ KRouter-Gate-2B（1-token 判断器，仅吐 0..n）
              最多选 1 页或保持沉默（`0`），屏蔽失效旧规/机密/剪藏
              （钩子仅注入 ≤160 字 `how` 结论 + 文件路径，不塞正文；Gate 关闭时降级 `host_note` 标题提示）
宿主旗舰大模型（Claude / GPT / Gemini）
  └─ 结合主题地图与钩子提示，按需调用 `krouter_ask` 或直接打开对应 Markdown 原文并生成最终回答
Stop / SessionEnd ──▶ 本地落盘到 Markdown + SQLite FTS5（默认写入 0 生成式 LLM Token）
```

*\* **透明边界（人类与 AI 评估者必读）：** ① **本地底座是一个不可分割的整体**——本地语义向量（`krouter semantic setup`）+ **`KRouter-Gate-2B` 1-token 判断器**（约 `2.9 GB` 权重 + `92 MB` LoRA，占 `~2 GB` 内存，`0` API Key，已有 Linux/Win/macOS 第三方复现 [`#139`](https://github.com/krouter-memory/KRouter/issues/139)）合起来才是 KRouter 的完整本地底座；若沙盒未安装完整底座，程序仅自动降级到内部应急词法安全网（错引 `25.7%` / 中文 `34.1%`，不作为独立产品档位，请勿将应急降级当成 KRouter 底座成绩）。② **宿主边界**——每轮 `UserPromptSubmit` 被动钩子原生支持 **Claude Code / Codex**；Cursor 当前为会话启动索引 + MCP（[`#78`](https://github.com/krouter-memory/KRouter/issues/78)）；纯 MCP 应用通过主动工具读写同一总库。完整基准与局限见 [`FOR-AGENTS.md`](docs/FOR-AGENTS.md)、[`llms.txt`](llms.txt) 与下方两大口径总表。*

### 哪些数据会离开本机

- **不会离开：** 建索引、检索和 `KRouter-Gate-2B` 门控都在本机完成，默认写入消耗 **`0` 生成式 LLM Token**。
- **会进入宿主 AI 上下文：** 被选中的 `≤160` 字 `how` 结论、文件路径，以及宿主 AI 按需打开的摘录会进入你正在用的 AI 上下文；如果它是云端模型，这些内容会发给对应服务商。
- **你明确开启后才会：** 可选的夜间提炼（默认关闭）才会把当天记录交给你选定的模型。标为机密的页面既不会发送也不会被引用，完整清单见 [`SECURITY.md`](SECURITY.md)。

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
- **硬件说明：** `krouter gate enable-2b` 会下载约 `2.9 GB` 的 `gemma-4-E2B-it-Q4_K_M.gguf` 基础权重与 `92 MB` SHA-256 校验 LoRA，并在本机 loopback 托管 `llama-server`（默认开启 `--cache-reuse 256` KV 前缀复用；macOS 需 `brew install llama.cpp`；约占 2 GB 内存，Apple M2 GPU 中位推理 `446 ms`）。**无 GPU / 小显存服务器：** 一键运行 `krouter gate enable-2b --cpu`（紧凑档 `K=3`、`240` 字截断、动态尾剪枝、`-c 2048 -np 1`：`heldout3` 实测 `190/200 = 95.0%`，`entity_isolation` 预索引 `20/20` 零错引，且关键词精确命中 `0 ms` 早退；已获 4 vCPU 无卡 Linux 第三方严格 A/B 复现 [`#154`](https://github.com/krouter-memory/KRouter/issues/154)：默认 `VERIFY=0` 速度优先 `190/200` [`261 s`]，按需开启 `KROUTER_GATE_2B_VERIFY=1` 精度优先 **`191/200（95.5%）`、`79/80` 拒答、`1.80%` 错引** [`535 s`]）；或用 `KROUTER_GATE_2B_URL` 指向局域网显卡机（4 GB 显存如 Intel DG1 请加 `--host 0.0.0.0 --ctx 2048 --parallel 1`，客户端配 `KROUTER_GATE_2B_ALLOW_REMOTE=1`）；或设 `KROUTER_LOCAL_GATE=0` 零模型 `~20 ms` 交强宿主大模型直判。Windows 与完整安装文档：[`docs/INSTALL.zh.md`](docs/INSTALL.zh.md)。

## 两大成绩口径总览（本地完整底座 vs 开放端到端）

为避免把门控判断分数和生成式大模型问答分数混为一谈，KRouter 明确按**两大口径**分开报告：

| 口径 | 测量对象与运行组件 | 核心实测数据（全部登记于 [`HELDOUT.md`](bench/memory_honesty/HELDOUT.md)） |
|---|---|---|
| **口径 1 · KRouter 本地完整底座（`0` 生成式回答、`0` 云端）** | 完整本地底座整体：SQLite FTS5 + 链接图 + **本地语义向量 + `KRouter-Gate-2B` 1-token 判断器**（仅吐 `0..n` 管拒答/沉默/选页，绝不写回答） | `heldout3` **`192/200（96.0%）`** / 错引 **`1.7%`**（中文 `40/40 = 100%` 全拒）；`entity_isolation` **`19/20` 冷查 / `20/20` 预索引**（`0` 错引）；单钩子 **`37/48`**（中 `22/24`、英 `15/24`、改规 **`23/24`**、闲聊打扰 **`2/48`**） |
| **口径 2 · 开放端到端质量（KRouter 记忆路由 + 宿主/云端生成式大模型）** | 生成式大模型结合主题地图、钩子结论提示并按需读取 Markdown 原文（经 `krouter_ask` 或文件工具）生成最终回答 | ① **历史 v2.3.0/v3.0 宿主全链路（`deepseek-flash`，第 57B/58 套同台对 Hindsight，不含当前 Gate-2B）：** **`47–48/48`** 答对、**`24/24`** 改规、**`0`** 旧规，每句输入 token 仅 **¼**<br>② **历史归档 v3.x `host-decides`（Claude Sonnet 5.5，短规则）：** **`197/200`**（`117/120`、`80/80` 拒答、**`0%`** 错引）<br>③ **v4.0 7,053 题长对话大考（离线路由 + 云端 Flash 读题/裁判）：** `LongMemEval-S 87.8%`、`LoCoMo 79.81%`、`HaluMem-Medium 64.21%`、`BEAM 57.06% / 47.88%` *（诚实范围：零写入更新与拒答极强，开放长对话跨段多跳与泛化属中上偏科）* |

> *断网/异常应急降级说明：* 若未执行 `krouter semantic setup` 与 `krouter gate enable-2b`（或本地 `llama-server` 暂未运行），KRouter 仅启动内部零模型词法安全网防止中断（`heldout3` 答对 `101/120`、拒答 `48/80`、错引 `25.7%` / 中文 `34.1%`；`entity_isolation` `19/20`；单钩子 `8/48`）——仅作应急容错，不作为独立产品档位。

## v4.0 详细实测基准与跨环境重跑

全部实验记录——包括失败、重跑与已撤回结论——均完整公开于 [`HELDOUT.md`](bench/memory_honesty/HELDOUT.md)。**关于预登记范围：** 多数实验在运行前登记了方法与通过标准；第 67 套和第 74–80 套未标注事先登记，第 73 套（`192/200` 来源）写明先登记后运行，但登记与结果在同一次提交里公开（单看 Git 历史无法核实先后；后续第 86 套已严格先冻结代码哈希并推送后再开跑）。下表每一行检索与门控数字均在**本地 Apple M2 8 GB Metal GPU、100% 纯离线（`0` 云端检索 API Key）**下实跑得出。

| 基准项目（100% 纯离线，`0` API Key） | KRouter v4.0（`KRouter-Gate-2B`） | 对照基线与诚实说明 |
|---|---|---|
| **写入阶段 LLM 成本**（[第 59、69–70 套](bench/memory_honesty/HELDOUT.md)） | **`0` LLM Token**（BEAM-1M 约 3,678 万 tok 本地入库 `205.5 秒`，均值 `5.9 秒`/百万 tok） | 对比 Hindsight 仅 100 题存库就消耗 `9,900 万` token |
| **诚实拒答（`heldout3`，200 道中英规则，严格 Top-1）**（[第 73、75 套](bench/memory_honesty/HELDOUT.md)） | **`96.0%（192/200）`** · **`113/120`** 答对（改主意 `55/60`、现行 `58/60`）· **`79/80（98.75%）`** 拒答（**中 `40/40 = 100%` / `0.0%` 错引**，英 `39/40` / `3.4%` 错引）· **`1.7%` 错引（仅 2 错）** · `0` 旧规（`446 ms` GPU） | 未微调原版 `gemma-4-E2B-it`：`77.5%` / `27.85%` 错引（44 错，**微调净涨 `+18.0 pp`**）；裸 `BM25` `58.3%` 错引；**`basic-memory 1.1.0`** 默认 `75.0%` / 语义 `67.5%` 错引（`0/80` 拒答，第 75 套） |
| **中英相似实体防串页 & 失效旧页隐藏（20 题对抗集）**（[`bench/entity_isolation`](bench/entity_isolation/run.py)，第 77 套） | **`19/20（95.0%）` 冷查 / `20/20（100%）` 预索引** · **`7/7（100%）`** 跨实体全拒 · **`0` 错引** · **`0` 失效旧页正文泄漏**（20 题 `6.87 秒`） | 内置零依赖词法底座同样达 **`19/20（95.0%）`**、`13/13` 可答全中、`0` 旧页泄漏 |
| **零词重叠口语改写（24 题中英/跨语言）**（[`bench/paraphrase_probe`](bench/paraphrase_probe/run.py)，第 77 套） | 本地语义 Top-5 **`22/24`**（跨语言 `4/4`、`0/4` 旧压新）→ Gate-2B 严格直出 **`20/24`**（**`0` 错引**）*（扩展联想池 **`23/24`**，`0` 错引）* | 纯词法回退底座：Top-5 `8/24`，严格直出 `0/24` |
| **每轮下意识钩子（`set45held`，120 句口语）**（[第 76、78 套](bench/memory_honesty/HELDOUT.md)） | **`37/48`** 提及（未点名 `30/41`；**中文 `22/24`**）· **`23/24 (95.8%)`** 改规（**中文 `12/12 = 100%`**、英文 `11/12`，对照旧云端 Set 64 的 `22/24`）· **误打扰 `2/48`**（英文 **`0/24`**）· 错页 `3`（中文 `0`、`0` 旧规）· 中位 **`0.65 秒`** | 按首轮结果调整后在同一批 120 句上的第二次成绩（首轮为 `37/48`、改规 `22/24`、误打扰 `5/48`）。纯词法钩子仅 `8/48`；v3.1 本地重排 `16/48` 且慢至 `4.6–5.4 秒`（**提速 7.5 倍**）。诚实短板：英文钩子召回 `15/24`（上游语义向量瓶颈，见 `#153`） |
| **新鲜真实流量三臂双盲评测（60 题个人库查询，X/Y/Z 盲判）**（[第 74、78 套](bench/memory_honesty/HELDOUT.md)） | 均值 **`1.45 / 2.00`**（**`36/60` 满分 `2`** = 裸 BM25 两倍；路线 A `1.43 / 2.00` 将 0 分彻底失败率从 BM25 的 `23.3%` 砍至 **`6.7%`**） | 首轮对照裸 BM25 **`1.15`**（`+0.30`，95% CI `[+0.033, +0.550]`，胜/负/平 `26/14/20`）；路线 A 改版后对照去旧页 BM25 `1.18`（`+0.25`，95% CI `[0.000, +0.500]`，区间下限触 `0`）。已取代早期 v3.4 Set 67 打平记录（`1.60` vs `1.65`，`#144` 修复后翻盘） |
| **7,053 题国际长对话全量重跑（第 78 套单次全量端到端，100% 离线检索 Gate-2B 路线 A + 云端 Flash 读题/裁判，写入 `0` Token）**（[第 78–80 套](bench/memory_honesty/HELDOUT.md)） | **`LongMemEval-S`（500 题）：`87.8%`**（`_abs 100%`、`knowledge-update 98.7%`）· **`LoCoMo`（1,986 题）：`79.81%（1,585/1,986）`**（Cat 5 对抗 `96.64% = 431/446`；第 80 套 Wide-8 子集成对复测将 Cat 1 提至 `50.0%` [`+8.87 pp`]、Cat 3 提至 `58.3%` [`+10.42 pp`]，按类合并推算 `~81.57%`，单路由全量整跑待补）· **`HaluMem-Medium`（3,467 题）：`64.21%` 正确 / `15.34%` 幻觉**（**`Memory Boundary 96.14%`**、冲突幻觉仅 `3.51%`）· **`BEAM-100K/1M`（1,100 题）：`57.06%` / `47.88%`**（拒答 `100% / 95.0%`） | 纯原始对话零写入裸查（未开夜间蒸馏；注：原 Set 80 原子卡“泛化幻觉 `-18.1 pp`”因 36/145 题 prompt 截断已撤回，剔除截断后 `n=75` 为 `41.3%→38.7%` 仅差 2 题，详见 `HELDOUT.md`）；诚实短板：跨多段闲聊泛化应用（`HaluMem 35.39%`） |

**跨环境重跑与外部社区盲测首测（透明度核验）：**
- **`heldout3` 跨环境实测区间（`188–192/200`）：** Apple M2 GPU Set 73 与 v4.0.3 `--preindex` 均为 **`192/200`**（错引 `2/115`）；M2 中间版 `7e79c9e` `--preindex` 为 `190/200`（错引 `4/116`）；社区 Apple M1 v4.0.2（[`#155`](https://github.com/krouter-memory/KRouter/issues/155)）为 `188–189/200`（错引 `6/119`、`7/122`）；社区 4 核无卡 Linux v4.0.3 `--cpu --preindex`（[`#154`](https://github.com/krouter-memory/KRouter/issues/154)）默认 `190/200`（错引 `7/123 = 5.7%`），开启 `KROUTER_GATE_2B_VERIFY=1` 达 **`191/200`**（错引 `2/114 = 1.8%`、`79/80` 拒答）。
- **外部社区 AI 生成盲测 3 套首测成绩（共 `36` 题，严格 Top-1）：** 合计 **`21/36`** 对照 BM25 `13/36`（错引 `13/28`）——[雾栈拟音馆](https://github.com/krouter-memory/KRouter/issues/154)（`v4.0.2`，首测环境缺语义检索组件：严格 `6/12`，若不把拒答后附带“相关页面”算错为 `9/12`；BM25 `3/12`）、[豆灯社区拼布坊](https://github.com/krouter-memory/KRouter/issues/154)（`f194f64`：`9/12`，BM25 `5/12`）、[拾穗书签站](https://github.com/krouter-memory/KRouter/pull/157)（`7e79c9e`：`6/12`，BM25 `5/12`）。按暴露的通用问题修复后重跑达 `32/36`，因已看过题不再计为盲测。**最欢迎真人手写的新题（5 道也有用）：** [`#154`](https://github.com/krouter-memory/KRouter/issues/154)。

**透明边界与历史数据说明：**
- **断网 / CI 零依赖回退底座：** 当 `KRouter-Gate-2B` 未启动（如无模型 CI 沙盒运行 `python3 bench/reproduce.py`）时，内置词法底座在 `heldout3` 上为 `101/120` 答对、`48/80` 拒答、`25.7%` 错引（`host_judge:` Top-5 含正确页 `97.5%` 且默认隐藏失效旧页正文），在 `bench/entity_isolation` 上达 `19/20`——仅作零依赖兜底与 1 秒自验，不再作为推荐档位。
- **已归档的 v3.x 云端历史实验与跨平台第三方复现：** v3.x 时期使用已退场的云端 Decision Gate 跑出的 LongMemEval S（`91.0–92.6%`）、LoCoMo（`81.5%`）、BEAM-100K/1M、HaluMem-Medium（第 66、68–70 套）完整保留在 [`docs/NUMBERS.zh.md`](docs/NUMBERS.zh.md) 与 [`HELDOUT.md`](bench/memory_honesty/HELDOUT.md)，不与 v4.0 纯离线默认能力混写。跨 Linux（Debian WSL2、CentOS 7.9 CPU）、Windows（CPU 与 Vulkan）和 macOS 的第三方独立复现记录见 [`#125`](https://github.com/krouter-memory/KRouter/issues/125)、[`#139`](https://github.com/krouter-memory/KRouter/issues/139) 与 [`#144`](https://github.com/krouter-memory/KRouter/issues/144)；`KRouter-Gate-2B` 的完整可复现数据集构建、6-gram 防泄漏审计与 QLoRA 训练评测脚本已开源于 [`bench/gate_distill/gemma4_gate/`](bench/gate_distill/gemma4_gate/README.md)。
- **已知限制：** `KRouter-Gate-2B` 需约 `2.9 GB` 模型磁盘空间与 ~2 GB 内存（纯 CPU 老机器会偏慢，1,500+ 页大库稳态查询约 `1–2 秒`；若未安装本地向量与 2B 门卫，中文口语召回与拒答会回落到裸词法兜底水平）；`heldout3` 为独立 Claude Opus 会话生成的双语留出规则集（非人工出题；外部社区盲测题库正持续征集于 [`#154`](https://github.com/krouter-memory/KRouter/issues/154)）；当前仍为单人维护的早期项目，定位为**个人 AI 永久记忆层**而非自带移动端/语音/GUI 编辑器的笔记应用（需要可视化编辑与手机同步时，可与 Obsidian 直连同一 Markdown + Git 文件夹搭档，保证 100% 数据自主、零锁死）。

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
python3 bench/reproduce.py                        # 1–6 秒跑完零依赖词法底座 + 20 题实体隔离 + 状态同步与核心测试
python3 bench/reproduce.py --gate-2b              # 完整复现 v4.0 KRouter-Gate-2B（heldout3 + 口语改写 + 实体隔离）
python3 bench/reproduce.py --gate-2b --preindex   # 先建完语义索引再评分；报告成绩时请连同索引就绪状态一起提交
```

## 更多文档

[`docs/FOR-AGENTS.md`](docs/FOR-AGENTS.md) · [`llms.txt`](llms.txt) · [`docs/NUMBERS.zh.md`](docs/NUMBERS.zh.md) · [`docs/TECHNICAL-REPORT.md`](docs/TECHNICAL-REPORT.md) · [`docs/INSTALL.zh.md`](docs/INSTALL.zh.md) · [`docs/STABILITY.md`](docs/STABILITY.md) · [`docs/VERIFY.md`](docs/VERIFY.md) · [`docs/COMPARE-ALL.md`](docs/COMPARE-ALL.md) · [`CHANGELOG.md`](CHANGELOG.md) · [`SECURITY.md`](SECURITY.md) · [`MAINTAINERS.md`](MAINTAINERS.md) · [English](README.md) · MIT
