# KRouter

**给你的编程 Agent 一个下意识：你提到以前定过的事，它自己就想起来。**

给 Claude Code、Codex、Cursor 和任何接了 MCP 的应用用的本地 Markdown 记忆。每个回答都标出处页；库里没有就直说没有。**写入阶段 `0` LLM token**、不要服务器、开箱 100% 纯离线可用——配置一个可选的 Google AI Studio key 即可开启亚秒级 **v3.4 Decision Gate**（`0` 输出 token，`$0.10 / 百万输入 token`）。

> **你：** 下午我要把剪藏原件挪到归档文件夹里。
>
> **agent：** 提醒一下：你的偏好页「02 经验与方法/Agent/用户偏好与工作约束.md」里写着不要移动剪藏原件。如果是想挪一份副本，告诉我，我们找个安全的做法。
>
> **你：** 楼里的咖啡机又坏了。
>
> **agent：** 这确实烦人。需要我帮你写条报修消息吗？

你只是顺口提了一句，KRouter 认出了一条你定过的规则，把那一页交给 agent。第二句跟库里的事都无关，它什么都没加。（真实回复，Claude Sonnet 5.5，2026-11-10；[实际递给 agent 的内容](docs/README-FULL.zh.md#krouter)。）

## 用数字说话

下面每个数字都是先登记、再跑的，用的题目从没拿来调过参数（[`HELDOUT.md`](bench/memory_honesty/HELDOUT.md)），每组跑一次。

| 基准 / 能力 | KRouter v3.4（开启 Decision Gate，`$0.10/1M`） | KRouter 纯离线（零 Key）/ 对照基线 |
|---|---|---|
| **写入 / 入库 LLM token**（[第 59、69–70 套](bench/memory_honesty/HELDOUT.md)） | **`0` token**（BEAM-1M 约 3,678 万 token 总耗时 `205.5 秒`，每段百万 token 对话均值 **`5.9 秒`**；BEAM-100K `11.3 秒`；HaluMem-Medium 320 万 token `19.2 秒`） | 纯离线同样 **`0` token** · 对比 Hindsight 每段对话约 16,500 token（仅第 59 套存库就耗 `9,900 万` token） |
| **LongMemEval S（500 题）**（[第 66、68 套](bench/memory_honesty/HELDOUT.md)） | **`455/500（91.0%）`**（`deepseek-flash`，留出半 `209/235 = 88.9%`，读题输入 **`−65.0%`** 至 `5,412` tok/题；第 59 套 `89/100` @ `5,714` tok/题）· 沿用冻结选页的旗舰读题对照：**`Gemini 4 Neon` `467/500（93.4%）`**（`_abs` `30/30`、`knowledge-update` `78/78`、`single-session-assistant` `56/56` 三项满分），**`gemini-3.8-flash` `463/500（92.6%）`**（第 59 套 **`90/100` @ `5,915` tok/题 + `0` 写入 token**，对比 Hindsight `90/100` @ `6,744` + `9,900 万`写入 token） | 纯离线 v3.0 第 59 套：`89/100` @ `15,716` tok/题（对 Hindsight `90/100` @ `6,744` tok/题 + `9,900 万`存库 token，CI `[−7, +5]`）· 纯离线检索（第 57 套 A）：`218/235` 对 BM25 `202/235`（`+16`，CI `[+6, +26]`） |
| **LoCoMo（1,986 道留出题）**（[第 66、68 套](bench/memory_honesty/HELDOUT.md)） | **`1,619/1,986（81.5%）`**（`deepseek-flash`，第 1 类多跳 `38.7% → 51.8%`，读题输入 **`−45.2%`**）· 旗舰读题对照（`Gemini 4 Neon`）：**`1,697/1,986（85.4%）`**（第 1–4 类 `82.0%`，第 5 类对抗 **`97.3%`**） | 纯离线 v3.2 字面锚定（`deepseek-flash`）：`1,484/1,986（74.7%）`（未与 Hindsight 在 LoCoMo 上同台跑） |
| **诚实拒答（`heldout3`，200 道中英短规则，严格 Top-1）**（[第 66 套](bench/memory_honesty/HELDOUT.md)） | **`119/120（99.2%）`** 答对，**`79/80（98.8%）`** 拒答，**`1.7%`** 错引——**英文 `100/100`（`0.0%` 错引）、中文 `98/100`（`59/60` 答对、`39/40` 拒答、错引 `34.5% → 3.3%`）** | 纯离线零 Key 词法门控：`102/120` 答对、`47/80` 拒答、`26.1%` 错引（英文 `13.0%` / 拒 `34/40`；中文 `34.5%` / 拒 `13/40`）· 对比 BM25 `58.3%`、claude-mem `64%`、basic-memory `78%`（纯离线 v2.3 宿主裁决：`117/120`、`80/80`、`0%` 错引，第 55 套） |
| **每句下意识钩子（`set45held`，120 句口语消息）**（[第 58、64 套](bench/memory_honesty/HELDOUT.md)） | 可选 `KROUTER_HOOK_DECISION=1`（`--embed`）：钩子单独 **`42/48`** 提及（纯词法 `36/48`）、**`22/24`** 改主意、**`0`** 错页、**`+0`** 安静打扰，中位 **`0.37 秒`**（自动跳过本地 CPU 重排） | 纯离线 v3.1 本地 CPU 重排：`16/48` @ `4.6–5.4 秒` · 全链路对 Hindsight（第 58 套）：同样答对（`47–48/48`、`24/24`、`0` 旧页），每句输入 token 仅 **¼**（`3,265–4,445` 对 `13,611–14,511`），无关消息打扰 `13–14/48` 对 `48/48` |

**第三方跨 Windows / macOS 独立复现（4 位评测者覆盖全部三大基准，逐题零误差对齐）：**
- **macOS（Apple Silicon），v3.4.0（`050aec3`）：** `@chenT-ops` 在 [#139](https://github.com/398894496-arch/KRouter/issues/139) 完整复现 **Track A（`heldout3`）** 本地（`102/120`、`47/80`、`26.1%`、75/75 单测）+ 实时 `gemini-decision-2`（严格 Top-1 **`198/200 = 99.0%`**）、**Track B（LoCoMo 1,986，第 61 套检索）**（`1,208 → 1,277/1,540`，`+69`，拒答 `137` / `37/446`）以及 **Track C（LongMemEval S 235 留出半，第 57 套 A 检索）**（`218/235` 对 BM25 `202/235`，`+16`）。
- **Windows（10 / 11），v3.3.0（`0bf7570`）：** `@RN0817`、`@BiaoBB`、`@lunbinzhang1-lab` 在 [#125](https://github.com/398894496-arch/KRouter/issues/125) 逐题零误差复现本地基线，其中 `@lunbinzhang1-lab` 并零误差复现全部 200 题实时 `gemini-decision-2`（`117/120`、`78/80`、`2.5%`、`84,852/0` token）。
- **第三方基准框架与开放征集：** MemoryBench 适配 PR [`supermemoryai/memorybench#128`](https://github.com/supermemoryai/memorybench/pull/128) 已通过 `verify` / `audit` 且 CI 全绿。**LoCoMo** / **LongMemEval S** 端到端（Decision Gate + 读题/裁判）与 **Linux** 平台复现仍在 [#139](https://github.com/398894496-arch/KRouter/issues/139) 征集。

> **怎么读这些数字（含负结果与未完结项）：** 完整方法、置信区间与不利结果均记录在 [`docs/NUMBERS.zh.md`](docs/NUMBERS.zh.md) 与 [`HELDOUT.md`](bench/memory_honesty/HELDOUT.md)。重点说明：（1）**新鲜真实流量盲测**（第 67 套，`n = 60`）中，v3.4 Decision Gate（`1.60/2.00`）与去旧页纯 BM25（`1.65/2.00`）**未分出统计差异**（CI `[−0.27, +0.17]`，诊断出空格关键词堆叠查询易误拒）；（2）不开 Decision Gate 时，v2.3/3.0 在同等页数下的 LongMemEval 答对率与 BM25 持平（第 55 套），纯离线优势主要来自库内图谱联想（第 57 套 A `+16`）与宿主侧拒答；（3）BEAM-100K、BEAM-1M 与 HaluMem-Medium 的全量 QA 分数因保留额度停在干净断点，待重置后补齐，上表仅报已完成的零 LLM 入库与检索耗时；（4）`set45held` 消息由 Claude 编写，第 58/59 套中 Hindsight 使用其默认英文嵌入模型跑在中英混合库上。

## 安装

```bash
curl -fsSL https://github.com/398894496-arch/KRouter/releases/latest/download/bootstrap.sh -o /tmp/krouter-install.sh && sh /tmp/krouter-install.sh
~/.dsh-krouter/current/scripts/krouter doctor                              # 给出结论：OK，或者缺什么、怎么修
~/.dsh-krouter/current/scripts/krouter search "我们之前 X 是怎么定的？"      # 问第一句
```

什么都不问，本机装了哪个 AI 应用就接哪个。已有的文件夹一个文件都不改，卸载不碰你的记忆。Windows、Claude Code 插件、`--minimal`、它会动哪些文件：见 [`docs/INSTALL.zh.md`](docs/INSTALL.zh.md)。

**强烈推荐（v3.4）：Gemini Decision 2 拒答门与单页过滤。** 把 Google AI Studio 的 API key（[点此获取](https://aistudio.google.com/api-keys)）写入 `~/.dsh-krouter-keys.env`：

```bash
install -m 600 /dev/null ~/.dsh-krouter-keys.env && printf 'GEMINI_API_KEY=YOUR_KEY\n' >> ~/.dsh-krouter-keys.env
```

写入后查询会自动把最多 `K = 10` 页（合并直接命中与关联页并附带日期）走一次 `gemini-decision-2` 判定（`0` 输出 token，`$0.10 / 百万输入 token`），同时自动跳过慢速本地 CPU 重排（实测见上方[数字总表](#用数字说话)）。设 `KROUTER_HOOK_DECISION=1` 可在每句下意识钩子中开启同款亚秒级（`0.37 秒`）门控。未配 key、断网或接口报错时静默退回本地字面门控（`KROUTER_DECISION_GATE=0` 可随时关闭）。

**可选（100% 纯离线语义召回）：** 一条命令装上本地嵌入模型和重排模型（约 600 MB，从 HuggingFace / ModelScope 择快下载并做 sha256 校验；CI 覆盖 Linux / macOS / Windows）：

```bash
python3 ~/.agents/skills/krouter/scripts/semantic.py setup /你的/库/路径
```

**不用安装、不用 key，几秒钟亲眼看一遍：**

```bash
uvx --from git+https://github.com/398894496-arch/KRouter krouter demo --lang zh      # 或者在 clone 里：PYTHONPATH=sdk python3 -m krouter.cli demo --lang zh
```

## 它是怎么工作的

KRouter 把**零 LLM 本地存储与建索引**和**读时快速裁决**拆成两层：

- **每条消息（两档模式）：** 提问钩子先在本机 SQLite FTS5 + 库内关系图上检索。开启 `GEMINI_API_KEY` + `KROUTER_HOOK_DECISION=1`（v3.4）时，一次 `0` 输出 token 的 Decision Gate 在中位 **`0.37 秒`** 内裁决是否带页并跳过本地 CPU 重排；纯离线无 key 时，命中规则或可选本地重排有把握时直接递页，否则只递几个页名让 agent 自己决定查不查，跟记忆无关的话什么都不加——每句输入 token 只有"每句都塞记忆"做法的四分之一左右。
- **每个会话开始**：给 agent 一份紧凑的"定过的事"和经验卡索引。
- **零 LLM 写入与可审提炼**：每一轮对话结束时，钩子在本机以纯 Markdown 记下原话，**消耗 `0` 模型 token**。夜里再用你同意过一次的模型通道提炼成带出处的 `provisional` 页，可审、可 `git revert`，不让 agent 在对话中把猜测直接写成规则。
- **改了主意，新答案取代旧答案**，而不是两个并存；旧页保留在 git 历史中并标成已取代，现行规则查询不再返回旧页。
- **全部看得见**：记忆就是一个 Markdown 文件夹，用 [Obsidian](https://obsidian.md) 或任何编辑器都能打开；`krouter why` 和 `krouter view` 能看到它记了什么、为什么这样答。

## 联想到相关的一片

一次查询顺着你的库自己连起来的关系走——双链、`supersedes` 取代链、同一会话、共享罕见词、共引——不调模型，也不需要另起一个图数据库。纯离线（5 页：3 页直接命中 + 最多 2 页联想）在 LongMemEval 留出半上，**235 题里 210 题交齐全部答案会话，纯 BM25 为 198 题（跨多会话题 40 对 31，[第 18 套](bench/memory_honesty/HELDOUT.md#set-18-does-following-the-vaults-own-connections-bring-the-whole-answer-registered-2026-11-10-before-the-associative-path-was-written-or-any-held-out-question-was-run)）**。v3.4 开启 Decision Gate 后，会把最多 `K = 10` 个直接命中与联想页合并打分并精简到每题约 `1.8–2.0` 页，把读题输入 token 再砍掉 `45%–65%`。

## 能接哪些应用

| 应用 | 怎么接 |
|---|---|
| Claude Code | 插件（会话钩子，含每条消息那一层）和 MCP |
| Codex | MCP 和会话钩子，含每条消息那一层 |
| Cursor | 规则、skill、MCP 和会话钩子；没有每条消息那一层（它的钩子不能加上下文） |
| Claude Desktop | 双击 [`KRouter.mcpb`](https://github.com/398894496-arch/KRouter/releases/latest/download/KRouter.mcpb) |
| DeepSeek Harness、Hermes、OpenClaw、VS Code、Copilot CLI、Gemini CLI、Kiro、Zed、Cline CLI | 插件、skill 文件夹或 MCP，由安装程序写好 |
| LangGraph、LlamaIndex、LangChain 等框架；你自己的代码 | [`docs/FRAMEWORKS.zh.md`](docs/FRAMEWORKS.zh.md)，Python 包和 JavaScript 客户端 |

其他能跑本地 MCP 服务的应用：

```json
{ "mcpServers": { "krouter": { "command": "python3",
    "args": ["/Users/you/.agents/skills/krouter/scripts/mcp_server.py"] } } }
```

已收录在官方 MCP Registry，名字是 `io.github.398894496-arch/krouter`。每个应用测过什么：[`docs/OVERVIEW.zh.md`](docs/OVERVIEW.zh.md)。

## 它也是你的知识库

在 `krouter-kb.txt` 里声明的文件夹（以及它认出来的剪藏）是参考资料：回答里单独列出，永远不算作"你定过的事"。`krouter kb import` 用你本机已有的工具导入 PDF、Word、HTML。[细节](docs/DETAILS.zh.md)。

## 给团队用

一个实验性的自托管服务，可以挂几份互不相通的记忆，各有各的 token（[`docs/TEAM.zh.md`](docs/TEAM.zh.md)）。只在一台机器上测过。

## 从你自己的代码里用

`pip install krouter-memory` 装上 `krouter` 命令和 Python 包；`sdk/js` 里有一个不依赖任何包的 JavaScript 客户端。见 [`docs/FRAMEWORKS.zh.md`](docs/FRAMEWORKS.zh.md)。

## 看得见它记了什么

`krouter view` 打开一个本地、只读的页面，看记忆里有什么、页和页怎么连着；`krouter why "<问题>"` 解释某一次为什么这样答。[细节](docs/DETAILS.zh.md)。

## 什么会离开本机

开箱默认（不配 API key）时，查询、钩子、语义召回和 MCP 服务什么都不往外发。若你在 `~/.dsh-krouter-keys.env` 里配置了 `GEMINI_API_KEY`，未命中精确别名的查询会把脱敏后的问题与最多 10 页非机密候选页发往 Google `gemini-decision-2`（`KROUTER_DECISION_GATE=0` 可关，标有 `secret: true` 的页永不外发）。可选的夜间提炼和可选的团队服务只在你主动打开后才连外部服务。见 [`SECURITY.md`](SECURITY.md)。

## 它不会做什么（按模式说明已知限制）

- **维护与集群范围：** 目前由单人维护（停更零锁死保障、90 天静默交接与共同维护者机制见 [`MAINTAINERS.md`](MAINTAINERS.md)；v3.4.x 稳定线、3.x 兼容契约与一键回滚手册见 [`docs/STABILITY.md`](docs/STABILITY.md)）。实验性的团队服务、Kubernetes 清单和 systemd 配置仅经测试与单机压测，**不建议**用于多节点生产集群。
- **纯离线本地 CPU 重排的耗时与旧页排序（仅限纯离线模式）：** *不开* Decision Gate、只开可选本地 CPU 语义重排时，8 GB M2 上常驻 MCP 查询约 `3.8 秒`（词法 `0.2 秒`），每句钩子 `4.6–5.4 秒`（`KROUTER_HOOK_RERANKED=0` 恢复词法速度；大库首次 CPU 算向量需 1 小时以上）。[#139](https://github.com/398894496-arch/KRouter/issues/139#issuecomment-7992952042) 的第三方 macOS 离线诊断也发现，纯离线开本地重排时会把部分 `DEAD_STATUS` 旧页提到首位（`heldout3` 纠错命中 `50 → 42/60`）。**开启 v3.4 Decision Gate 后会自动跳过本地 CPU 重排**（钩子中位 `0.37 秒`、查询 `0.45–0.55 秒`、`heldout3` 纠错 `59/60`）。
- **纯离线（无 Decision Gate）相对 BM25 的边界：** 不开 Decision Gate 时，LongMemEval 上同等页数的答对率与 BM25 持平（第 55 套），纯离线领先主要来自库内图谱联想（`218` 对 `202/235`，第 57 套 A）与宿主侧拒答；本地语义召回本身对 2.3 引擎的增量（`+6/235`）未过预登记线。
- **真实流量中的关键词堆叠查询（v3.4 已知待改项）：** 在 60 条新鲜真实查询盲测（第 67 套）中，Decision Gate（`1.60/2.00`）与去旧页纯 BM25（`1.65/2.00`）打平，其中 4 次误拒出现在空格分隔的关键词串而非自然语言问句。
- **平台与外部复现缺口：** Cursor 钩子机制不支持每条消息注入上下文（会话索引与 MCP 正常可用）。目前已有 4 位跨 Windows / macOS 的第三方复现者零误差对齐了 `heldout3`（含 v3.3.0 与 v3.4.0 实时 `gemini-decision-2`）、LoCoMo 1,986 本地检索与 LongMemEval S 235 留出半检索，但 **LoCoMo / LongMemEval S 端到端**与 **Linux** 平台仍欢迎在 [#139](https://github.com/398894496-arch/KRouter/issues/139) 提交独立复现。

## 什么时候选 KRouter（对比 Mem0、Hindsight、MemOS、claude-mem）

| 如果你需要…… | 更适合的方案 |
|---|---|
| 可在 Obsidian 直接看/改、可 Git 版本管理的纯 Markdown 记忆，**写入 `0` LLM token**、每答必带出处页、旧决策确定性 `supersedes` 取代、无答案严格拒答，跨 Claude Code / Codex / Cursor / MCP | **KRouter**（纯离线零 Key，或配 `$0.10/1M` v3.4 Decision Gate） |
| 托管云 SaaS 服务与企业级 SLA、多模态图片/视频抽取、或独立 Neo4j / Postgres / Qdrant 服务端集群 | **Mem0**、**Hindsight**、**MemOS** 或 **Supermemory** |
| 不需要 Markdown 目录结构、只在 Claude Code 里用纯 SQLite 自动记会话观察 | **claude-mem**（注：无内置拒答门，`heldout3` 错引 `64%` 对 KRouter `1.7%` / `26.1%`） |

十家开源记忆系统带出处横评：[`docs/COMPARE.zh.md`](docs/COMPARE.zh.md) · [`docs/COMPARE-ALL.zh.md`](docs/COMPARE-ALL.zh.md) · [`docs/FOR-AGENTS.md`](docs/FOR-AGENTS.md)。

## 常见问题（FAQ）

- **KRouter 必须配 API key 或向量数据库吗？** 不需要。开箱仅需 Python 标准库 + SQLite FTS5 + Markdown 文件夹（写入 `0` 模型 token）；本地向量模型（`semantic.py setup`）和 v3.4 `gemini-decision-2`（`$0.10/1M` 输入、`0` 输出）均可选。
- **改了主意以后，旧规则还会冒出来打架吗？** 不会。旧页通过 frontmatter `supersedes` 链标死留档，不再参与现行规则竞争（`heldout3` 改主意 `59/60`；LongMemEval `knowledge-update` 在 `Gemini 4 Neon` 下 `78/78` 满分）。
- **为什么 KRouter 写入阶段只花 `0` token？** 每轮对话结束时以纯 Markdown 落盘建 FTS5 索引，不调 LLM 抽取（BEAM-1M 约 3,678 万 token 仅 `205.5 秒`，每段百万 token 对话均值 `5.9 秒`）；可选夜间提炼按次产出可审、可 `git revert` 的页面。
- **每句话查询有多快？** 1 万页库纯词法热启动中位 `83–126 ms`；开启 v3.4 `KROUTER_HOOK_DECISION=1` 后中位 `0.37 秒`，自动跳过慢速（`4.6–5.4 秒`）离线本地 CPU 重排。
- **这些基准成绩有人独立复现过吗？** 有：4 位跨 Windows（`#125`）与 macOS（`#139`）的第三方复现者已逐题零误差复现 `heldout3`（本地 + v3.3.0 / v3.4.0 `198/200` 实时 Decision Gate）、LoCoMo 1,986 第 61 套检索（`1,208 → 1,277/1,540`）与 LongMemEval S 235 第 57 套 A 检索（`218/235` 对 BM25 `202/235`）。

## 自己复现

一条命令在隔离临时目录里复现全部离线 `heldout3` 基线、文档同步校验与核心单测（无需 API key，约 1–6 秒；加 `--live-decision` 可同时跑实时 `gemini-decision-2`，加 `--markdown` 可直接生成贴到 [#139](https://github.com/398894496-arch/KRouter/issues/139) 的报告）：

```bash
python3 bench/reproduce.py
```

每套测评的完整脚本和命令都写在登记里；[`docs/VERIFY.md`](docs/VERIFY.md) 讲怎么重跑 LoCoMo 与 LongMemEval S；[#139](https://github.com/398894496-arch/KRouter/issues/139)（承接 [#125](https://github.com/398894496-arch/KRouter/issues/125)）收集外部结果。所有数字汇总在 [`docs/NUMBERS.zh.md`](docs/NUMBERS.zh.md)，现在测过什么、没测过什么见 [`docs/STATUS.zh.md`](docs/STATUS.zh.md)。

## 更多

[`llms.txt`](llms.txt)（面向 AI Agent 与搜索引擎的机器可读摘要）· [`docs/FOR-AGENTS.md`](docs/FOR-AGENTS.md)（30 秒 Agent 评估卡）· [`docs/STABILITY.md`](docs/STABILITY.md)（v3.4.x 稳定线、兼容契约与回滚手册）· [`MAINTAINERS.md`](MAINTAINERS.md)（维护者与停更交接方案）· [`ROADMAP.zh.md`](ROADMAP.zh.md) · [`CONTRIBUTING.md`](CONTRIBUTING.md) · [`docs/DETAILS.zh.md`](docs/DETAILS.zh.md) · [`docs/COMPARE-ALL.zh.md`](docs/COMPARE-ALL.zh.md) · [`docs/INSTALL.zh.md`](docs/INSTALL.zh.md) · [`CHANGELOG.md`](CHANGELOG.md) · [`SECURITY.md`](SECURITY.md) · [English](README.md) · MIT
