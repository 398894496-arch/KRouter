> **`main` 的当前状态（最新发布版 v4.0.0，2026-12-30）。** 一行安装拿到的是最新发布版；CHANGELOG.md 里
> 「Unreleased」下的改动只在 `main` 上。精简评估卡：
> [`docs/FOR-AGENTS.md`](https://github.com/krouter-memory/KRouter/blob/main/docs/FOR-AGENTS.md) ·
> 完整基准与负结果：[`docs/NUMBERS.zh.md`](https://github.com/krouter-memory/KRouter/blob/main/docs/NUMBERS.zh.md)。
> - **单一 100% 纯离线架构（`v4.0.0`，零 API Key、写入 `0` LLM Token）：** 本地纯 Markdown + Git +
>   SQLite FTS5 + 关系图 + 本地语义（`krouter semantic setup`）+ 一键托管 loopback **`KRouter-Gate-2B`**
>   （`krouter gate enable-2b`，基于 Apache-2.0 `google/gemma-4-E2B-it` + `92 MB` LoRA GGUF，WiSE-FT `scale=0.65`，
>   零字节出境）。v4.0 默认主路径彻底下线云端第三档，新增中英相似实体防串页，并在现行查询中默认隐藏 `status: superseded` 旧页正文。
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
> - **v4.0 相似实体隔离、纯离线钩子、口语改写与真实流量（第 74、76、77 套，全部 100% 纯离线）：**
>   **相似实体隔离与旧页隐藏（`bench/entity_isolation`，20 题中英对抗，第 77 套）：** `KRouter-Gate-2B` **`19/20（95.0%）`**、
>   **`7/7（100%）`** 跨实体拒答、**`0` 错引**、**`0` 失效旧页泄漏**（词法底座同样 `19/20`、`13/13` 可答全中、`0` 泄漏）。
>   **每轮纯离线钩子（`set45held`，120 句口语，第 76 套）：** **`37/48`** 提及（中文 `22/24`、未点名 `30/41`）、
>   **`22/24`** 改规（**中文 `12/12 = 100%`**）、**`0` 旧规**、中文 `0` 错页、中位 **`0.65 秒`**（比第 60 套本地重排快 7.5 倍；英文 `15/24`、5 错、安静误触发 `5/48`）。
>   **口语改写（`bench/paraphrase_probe`，24 题）：** 本地语义 Top-5 **`22/24`**（`0/4` 旧压新、跨语言 `4/4`）→
>   `KRouter-Gate-2B` 严格直出 **`20/24（0 错）`** *（扩展联想池 `23/24`，`0` 错）*。**新鲜真实流量双盲评测（第 74 套，60 题）：**
>   **`1.45 / 2.00`**（`36/60` 满分 = 裸 BM25 两倍）统计显著胜裸 BM25 **`1.15`**（**`+0.30`**，95% CI **`[+0.033, +0.550]`**），胜去旧页 BM25 `1.18`。
> - **独立复现、历史归档与稳定线：** 4 位独立评测者跨 Windows（`#125`）与 macOS（`#139`）；已归档的 v3.x 云端历史实验
>   （LongMemEval S、LoCoMo、BEAM-100K/1M、HaluMem-Medium，第 59–70 套）详见
>   [`docs/NUMBERS.zh.md`](https://github.com/krouter-memory/KRouter/blob/main/docs/NUMBERS.zh.md) 与
>   [`HELDOUT.md`](https://github.com/krouter-memory/KRouter/blob/main/bench/memory_honesty/HELDOUT.md)。一条命令自验：
>   `python3 bench/reproduce.py`（加 `--gate-2b` 复现完整 v4.0）。已进入 `v4.0.x` 稳定线（[`docs/STABILITY.md`](https://github.com/krouter-memory/KRouter/blob/main/docs/STABILITY.md)、[`CHANGELOG.md`](https://github.com/krouter-memory/KRouter/blob/main/CHANGELOG.md)）。
