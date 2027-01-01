> **`main` 的当前状态（最新发布版 v4.0.3，2027-01-01）。** 一行安装拿到的是最新发布版；CHANGELOG.md 里
> 「Unreleased」下的改动只在 `main` 上。精简评估卡：
> [`docs/FOR-AGENTS.md`](https://github.com/krouter-memory/KRouter/blob/main/docs/FOR-AGENTS.md) ·
> 完整基准与负结果：[`docs/NUMBERS.zh.md`](https://github.com/krouter-memory/KRouter/blob/main/docs/NUMBERS.zh.md)。
> - **单一 100% 纯离线架构（`v4.0.3`，零 API Key、写入 `0` LLM Token）：** 本地纯 Markdown + Git +
>   SQLite FTS5 + 关系图 + 本地语义（`krouter semantic setup`）+ 一键托管 loopback **`KRouter-Gate-2B`**
>   （`krouter gate enable-2b`，无 GPU 服务器支持 `--cpu` 紧凑档，4 GB 小显存支持 `--ctx 2048 --parallel 1`；基于 Apache-2.0
>   `google/gemma-4-E2B-it` + `92 MB` LoRA GGUF，WiSE-FT `scale=0.65`，零字节出境，完整训练/评测脚本已开源于
>   `bench/gate_distill/gemma4_gate/`）。v4.0.3 加固多规则台账页行内取代保护、个人 stdio 并发写入零重复 `run_id`、`krouter mcp`
>   本地语义自动激活、万页库热查延迟与自动化日志队列隔离、现行问句历史正则收窄、Windows Claude 插件 MCP 启动器（`#103`）与 JSON-RPC 容错。
> - **诚实拒答（`heldout3`，200 道中英短规则，严格 Top-1，第 73、75、77 套）：**
>   **v4.0 纯离线主引擎（`KRouter-Gate-2B`，零 API Key，第 73 套——5/5 预登记过关线全通杀）：**
>   端到端 **`96.0%（192/200`；裸框架 `95.5% / 191/200`，较未微调原版 `155/200 = 77.5%` 净涨 `+18.0 pp`）**、
>   错引 **`1.7%（2/115`，原版 44 错）**、拒答 **`79/80（98.75%`；中文 `40/40 = 100.0%` / `0.0%` 错引，英文 `39/40` / `3.4%` 错引）**、
>   答对 **`113/120`**（改主意 `55/60`、现行 `58/60`）、`0` 旧规（Apple M2 GPU 中位 `446 ms`）。
>   **内置零依赖词法回退底座（无模型 / 断网 CI 沙盒）：** KRouter 引错 26%（`25.7%`、80 道无答案拒答 48 道、120 道答对 101 道；
>   英 `13.0%`、中 `34.1%`）——对比裸 BM25（`58.3%`、`83/120`、`1/80`）、`bm25-floor`（`21.2%`、`67/120`、`64/80`）与
>   2026-12-30 最新实测 **`basic-memory 1.1.0`**（默认混合 `75.0%` 错引、`0/80` 拒答、`50/120` 答对；`--mode semantic`
>   `67.5%` 错引、`65/120` 答对，第 75 套）。*（2026-10-14 归档历史基线：默认 claude-mem 引错 64% [`13.39.0`]、
>   basic-memory 78% [`0.23.2`]，分别答对 72 和 45 道。）*
> - **v4.0.3 相似实体隔离、纯离线钩子、7,053 题全量外部基准与真实流量（第 74、76–80 套，全部 100% 纯离线检索）：**
>   **相似实体隔离与旧页隐藏（`bench/entity_isolation`，20 题中英对抗，第 77 套）：** `KRouter-Gate-2B` **`19/20（95.0%）` 冷查 / `20/20（100%）` 预索引**、
>   **`7/7（100%）`** 跨实体拒答、**`0` 错引**、**`0` 失效旧页泄漏**（`--cpu` 紧凑档一致；词法底座同样 `19/20`、`13/13` 可答全中、`0` 泄漏）。
>   **每轮纯离线钩子（`set45held`，120 句口语，第 76、78 套）：** **`37/48`** 提及（中文 `22/24`、未点名 `30/41`）、
>   **`23/24（95.8%）`** 改规（**中文 `12/12 = 100%`**、英文 `11/12`，对照旧云端第 64 套 `22/24`）、**安静打扰 `2/48`**（英 `0/24`）、
>   **`0` 旧规**、中文 `0` 错页、中位 **`0.65 秒`**。
>   **7,053 题全量外部长对话基准（第 78 套单次全量端到端，100% 离线检索 Gate-2B Route A + 云端 Flash 读题/裁判，写入 `0` Token）：**
>   **`LoCoMo`（1,986 题）：`79.81%（1,585/1,986）`**（Cat 5 对抗 `96.64% = 431/446`；第 80 套 Wide-8 成对子集复测将 Cat 1 提至 `50.0%` [`+8.87 pp`]、Cat 3 提至 `58.3%` [`+10.42 pp`]，按类合并推算 `~81.57%`，单路由全量 1,986 题整跑待补）；
>   **`LongMemEval-S`（500 题）：`87.8%`**（`_abs 100%`、`knowledge-update 98.7%`）；
>   **`HaluMem-Medium`（3,467 题）：`64.21%` 正确 / `15.34%` 幻觉**（`Memory Boundary 96.14%`、`Memory Conflict` 幻觉仅 `3.51%`）；
>   **`BEAM-100K/1M`（1,100 题）：`57.06%` / `47.88%`**（拒答 `100%` / `95.0%`）。
>   **新鲜真实流量双盲评测（第 74、78 套，60 题）：** **`1.45 / 2.00`** 统计显著胜裸 BM25 **`1.15`**（**`+0.30`**，95% CI **`[+0.033, +0.550]`**；Route A 将 0 分失败从 `23.3%` 降至 `6.7%`）。
> - **独立复现、历史归档与稳定线：** `heldout3` 为独立 Claude Opus 会话生成的双语留出规则集（非人工出题），已补充跨 Linux/Windows/macOS 本地栈第三方独立复现
>   （`#125`、`#139`、`#144`、`#154`，含 Debian WSL2、CentOS 7.9 CPU、4 核无卡 Linux `v4.0.3`、Windows CPU 与 Vulkan 实测纯离线 `KRouter-Gate-2B`）及社区盲测征集
>   （`#154`、`#156`、`PR #157`）；已归档的 v3.x 云端历史实验（LongMemEval S、LoCoMo、BEAM-100K/1M、HaluMem-Medium，第 59–70 套）详见
>   [`docs/NUMBERS.zh.md`](https://github.com/krouter-memory/KRouter/blob/main/docs/NUMBERS.zh.md) 与
>   [`HELDOUT.md`](https://github.com/krouter-memory/KRouter/blob/main/bench/memory_honesty/HELDOUT.md)。一条命令自验：
>   `python3 bench/reproduce.py`（加 `--gate-2b` 复现完整 v4.0）。已进入 `v4.0.x` 稳定线（[`docs/STABILITY.md`](https://github.com/krouter-memory/KRouter/blob/main/docs/STABILITY.md)、[`CHANGELOG.md`](https://github.com/krouter-memory/KRouter/blob/main/CHANGELOG.md)）。
