# KRouter

**给你的编程 Agent 一个下意识：你提到以前定过的事，它自己就想起来。**

给 Claude Code、Codex、Cursor 和任何接了 MCP 的应用用的本地 Markdown 记忆。每个回答都标出处页；库里没有就直说没有。不要 API key，不要服务器，存东西和查东西都不调模型。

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

| | KRouter 3.0 | Hindsight（默认配置） |
|---|---|---|
| **下意识**：120 句口语消息，其中 48 句提到一条定过的规则（[第 57 套 B](bench/memory_honesty/HELDOUT.md#set-57-semantic-recall-and-passage-reranking-on-held-out-data--longmemevals-held-out-half-against-the-230-engine-and-bm25-at-the-same-page-count-and-set-45s-held-out-half-with-a-host-registered-2026-11-30-before-either-run)、[第 58 套](bench/memory_honesty/HELDOUT.md#set-58-hindsight-against-krouter-on-the-same-messages-host-and-vaults--pull-the-hook-and-the-host-decide-against-push-memories-injected-with-every-message-registered-2026-11-30-before-any-message-was-sent-to-hindsight)） | 说对规则 **47–48 / 48**；改过的规则 24 / 24；把旧规则当现行规则 **0** 次 | 一样：48 / 48、24 / 24、0 |
| 同一个宿主模型，每句话的输入 token | **3,265 – 4,445** | 13,611 – 14,511 |
| 48 句跟记忆无关的消息，被它插手了几句 | **13 – 14** | 48 |
| **LongMemEval**（Hindsight 自己报成绩的基准），100 道留出题，同一个读题模型，Claude Sonnet 5.5 盲判（[第 59 套](bench/memory_honesty/HELDOUT.md#set-59-longmemevals-held-out-half-answer-accuracy-krouter-against-hindsight-with-the-same-reader-and-judge-registered-2026-11-30-before-any-question-was-retained-retrieved-or-read-for-it)） | **89 / 100** | 90 / 100：没有分出差别，配对 95% 置信区间 [−7, +5] |
| 写入记忆时花的模型 token | **0** | 每段对话约 16,500（第 59 套共 9,900 万） |

怎么读：前几行的宿主模型是 `deepseek-flash`，评判回答的也是 `deepseek-flash`；第 59 套的读题模型是 `deepseek-flash`，答案由 Sonnet 和 `deepseek-flash` 各判了一遍，200 个判定里 198 个一致（第二个判分是 88 对 89）；它的准确率不能和任何公开的榜单比；第 45 套的消息不是真人写的（是 Claude 写的）；Hindsight 用的是它默认的英文嵌入模型，而这些消息一半是中文；在 LongMemEval 上，读题模型从 KRouter 交的页面里读的 token（每题 15,716）比从 Hindsight 的记忆里读的（6,744）多。LongMemEval 留出半上只看检索、不调模型（[第 57 套 A](bench/memory_honesty/HELDOUT.md#set-57-semantic-recall-and-passage-reranking-on-held-out-data--longmemevals-held-out-half-against-the-230-engine-and-bm25-at-the-same-page-count-and-set-45s-held-out-half-with-a-host-registered-2026-11-30-before-either-run)）：默认查询 235 题里 218 题把答案需要的会话交齐，给同样多会话的纯 BM25 是 202 题（+16，配对 95% 置信区间 [+6, +26]）；语义召回本身对 2.3 引擎（212）多 6 题 [−1, +13]，没过登记的线。同样页数下的答对率和 BM25 一样（[第 55 套](bench/memory_honesty/HELDOUT.md#set-55-the-round-after-the-outside-review-on-the-defaults-that-would-ship-as-23-registered-2026-11-28-before-any-of-its-runs)）；KRouter 多出来的，是顺着库里的关系带出相关页（[第 18 套](bench/memory_honesty/HELDOUT.md#set-18-does-following-the-vaults-own-connections-bring-the-whole-answer-registered-2026-11-10-before-the-associative-path-was-written-or-any-held-out-question-was-run)，见下文）。欢迎在你自己的机器上帮我们复核：[issue #125](https://github.com/398894496-arch/KRouter/issues/125)（已有三份第三方 Windows 独立复现逐题对齐 `heldout3` 本地基线，其中一份并零误差复现全部 200 题实时 `gemini-decision-2`，见 [`docs/NUMBERS.zh.md`](docs/NUMBERS.zh.md)）。

## 安装

```bash
curl -fsSL https://github.com/398894496-arch/KRouter/releases/latest/download/bootstrap.sh -o /tmp/krouter-install.sh && sh /tmp/krouter-install.sh
~/.dsh-krouter/current/scripts/krouter doctor                              # 给出结论：OK，或者缺什么、怎么修
~/.dsh-krouter/current/scripts/krouter search "我们之前 X 是怎么定的？"      # 问第一句
```

什么都不问，本机装了哪个 AI 应用就接哪个。已有的文件夹一个文件都不改，卸载不碰你的记忆。Windows、Claude Code 插件、`--minimal`、它会动哪些文件：见 [`docs/INSTALL.zh.md`](docs/INSTALL.zh.md)。

**3.0 新增，可选：语义召回。** 一条命令装上本地嵌入模型和重排模型（约 600 MB），从 HuggingFace 和 ModelScope 里挑快的那个下载，按 sha256 核对：

```bash
python3 ~/.agents/skills/krouter/scripts/semantic.py setup /你的/库/路径
```

之后钩子、查询和 MCP 服务都会自动用上它，换个说法问也能找到那一页。`semantic.py setup` 在 CI 上用 Linux、macOS、Windows 三个系统真实跑过：两个模型下载并核对，再用它们查一次。

**强烈推荐（3.4 全面升级）：Gemini Decision 2 拒答门与单页过滤。** 把 Google AI Studio 的 API key（[点此获取](https://aistudio.google.com/api-keys)）写入 `~/.dsh-krouter-keys.env`：

```bash
install -m 600 /dev/null ~/.dsh-krouter-keys.env && printf 'GEMINI_API_KEY=YOUR_KEY\n' >> ~/.dsh-krouter-keys.env
```

写入后查询会自动把最多 `K = 10` 页（合并直接命中与关联页并附带日期）走一次 `gemini-decision-2` 判定（0 输出 token，$0.10 / 百万输入 token），同时跳过慢速本地 CPU 重排（[第 65–66、68 套](bench/memory_honesty/HELDOUT.md)）：
- **`heldout3`（200 道中英短规则题，严格 Top-1）：** 错引率 **26.1% → 1.7%**（英文 **`0.0%`**、**`100/100`**），可答题命中 **102 → 119/120（99.2%）**，近邻拒答 **47 → 79/80（98.8%）**。
- **LongMemEval S（500 题）：** `deepseek-flash` 读题与裁判 **433（86.6%）→ 455/500（91.0%）**（留出半 **209/235 = 88.9%**，读题输入 **−65.0%** 至 `5,412` token/题；第 59 套 **89/100** @ `5,714` tok/题，低于 Hindsight 的 `6,744` + 9,900 万存库 token）。复用冻结选页的旗舰强模型读题对照（第 68 套）：**`Gemini 4 Neon`** 达 **467/500（93.4%）**（`_abs` `30/30`、`knowledge-update` `78/78`、`single-session-assistant` `56/56` 三项满分），**`gemini-3.8-flash`** 达 **463/500（92.6%）**（第 59 套 **90/100** @ `5,915` tok/题）。
- **LoCoMo（1,986 道留出题）：** `deepseek-flash` **74.7% → 81.5%**（**1,619/1,986**，第 1 类多跳 **38.7% → 51.8%**，读题输入 **−45.2%**）；旗舰强模型对照（`Gemini 4 Neon`，第 68 套）达 **1,697/1,986（85.4%）**（第 1–4 类 **82.0%**，第 5 类对抗 **97.3%**）。
- **可选每句下意识门控（`KROUTER_HOOK_DECISION=1`，第 64 套）：** 在 `set45held`（120 句留出半，钩子单独口径）上，口语提及召回 **8 → 36/48**（纯词法）或 **42/48**（叠加 `--embed`，对比 3.1 本地重排 `16/48` @ 4.6–5.4 秒），改主意 **22/24**，**0** 错页、**+0** 安静打扰，中位 **0.37 秒**。
- **100K–1M 超长对话零 LLM 入库（第 69–70 套，[`supermemoryai/memorybench#128`](https://github.com/supermemoryai/memorybench/pull/128)）：** BEAM-100K（`11.27 秒` 入库 / `6.5 秒` 检索）、BEAM-1M（约 3,678 万 token：`205.45 秒` 入库，每段百万 token 对话均值 **`5.9 秒`** / `20.4 秒` 检索）、HaluMem-Medium（320 万 token：`19.23 秒` 建库 / `51.19 秒` 因果检索）入库 LLM token 全部为 **`0`**。

未配 key、断网或接口报错时静默退回本地字面门控（`KROUTER_DECISION_GATE=0` 可随时关闭）。

**不用安装、不用 key，几秒钟亲眼看一遍：**

```bash
uvx --from git+https://github.com/398894496-arch/KRouter krouter demo --lang zh      # 或者在 clone 里：PYTHONPATH=sdk python3 -m krouter.cli demo --lang zh
```

## 它是怎么工作的

- **每条消息**：提问钩子在你本机查一下。消息点了某一页或明显对上某一页，或者装了语义检索后重排模型有把握这句话说的就是那一页（哪怕换了说法；3.1 新增，[第 60 套](bench/memory_honesty/HELDOUT.md)：留出消息上钩子自己带出的口语提及翻了一倍，没有错页），就把那一页交给 agent；没把握时只递几个页名，由 agent 自己决定要不要查；跟记忆无关的话，什么都不加。所以它的 token 只有"每句都塞记忆"那种做法的四分之一左右。
- **每个会话开始**：给 agent 一份"定过的事"的索引。
- **记录不用你操心**：每一轮对话结束时，钩子自动在本机记下这一轮，不调模型。夜里再用你同意过一次的模型，把这些记录提炼成页面：每一句都有出处，写成 `provisional`，可以审、可以回滚。不让 agent 在对话中随手往记忆里写，所以一个猜测不会变成规则。
- **改了主意，新答案取代旧答案**，而不是两个并存；旧页保留，标成已取代。
- **全部看得见**：记忆就是一个 Markdown 文件夹，用 [Obsidian](https://obsidian.md) 或任何编辑器都能打开；`krouter why` 和 `krouter view` 能看到它记了什么、为什么这样答。

## 联想到相关的一片

一次查询带回五页：三页是对上的，另外最多两页是你的库自己跟它们连着的：链接、取代关系、同一个会话、共同的少见词、经常被一起引用。这是在库自己的关系图上走一遍，不调模型，也不用另外维护一个图数据库。在 LongMemEval 的留出半上，同样各给五页，答案需要的会话全部带到的题，**KRouter 235 道里 210 道，纯 BM25 198 道；跨好几个会话的题，40 对 31**（[第 18 套](bench/memory_honesty/HELDOUT.md#set-18-does-following-the-vaults-own-connections-bring-the-whole-answer-registered-2026-11-10-before-the-associative-path-was-written-or-any-held-out-question-was-run)）。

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

## 它不会做什么

- 只有一个维护者、约 80 星、项目三个多月：这是采用它的主要风险。团队服务、Kubernetes 和 systemd 的配置没在真实集群上跑过。
- 在 LongMemEval 上，同样页数时答对率和 BM25 没有差别（第 55 套）；领先在交出哪些会话（235 题里 218 对 202，第 57 套 A），主要来自顺着库里的关系带出相关页（第 18 套）。语义召回本身在留出数据上对 2.3 引擎多 6 题，没过登记的线。
- 语义召回会让查询变慢：在 8GB 的 M2 上，常驻 MCP 服务里每次约 3.8 秒（不开时 0.2 秒），每条消息的钩子 4.6–5.4 秒（原来 1.2–1.9 秒，`KROUTER_HOOK_RERANKED=0` 回到原来的速度）；大库第一次算向量在 CPU 上要一个多小时。
- Cursor 上没有每条消息那一层。
- 多数测评是我们自己做的，先登记、可复现：已有三份独立的 Windows 复现零误差对齐了 `heldout3` 本地基线，其中一份并完整零误差复现了 200 题实时 `gemini-decision-2`（`117/120`、`78/80`、`2.5%`、`84,852/0` token，[issue #125](https://github.com/398894496-arch/KRouter/issues/125)，[`docs/NUMBERS.zh.md`](docs/NUMBERS.zh.md)）；LongMemEval 与 LoCoMo 仍欢迎第三方独立复现。

## 自己复现

每一套测评的脚本和命令都写在它的登记里；[`docs/VERIFY.md`](docs/VERIFY.md) 讲怎么重跑；[issue #125](https://github.com/398894496-arch/KRouter/issues/125) 收集外部结果。所有数字汇总在 [`docs/NUMBERS.zh.md`](docs/NUMBERS.zh.md)，现在测过什么、没测过什么见 [`docs/STATUS.zh.md`](docs/STATUS.zh.md)。

## 更多

[`docs/README-FULL.zh.md`](docs/README-FULL.zh.md)（2.3 的完整首页：以前所有的数字和限制说明）· [`docs/DETAILS.zh.md`](docs/DETAILS.zh.md) · [`docs/COMPARE-ALL.zh.md`](docs/COMPARE-ALL.zh.md) · [`docs/INSTALL.zh.md`](docs/INSTALL.zh.md) · [`CHANGELOG.md`](CHANGELOG.md) · [`SECURITY.md`](SECURITY.md) · [English](README.md) · MIT
