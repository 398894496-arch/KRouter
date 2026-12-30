> **`main` 的当前状态（最新发布版 v3.6.0，2026-12-30）。** 一行安装拿到的是最新发布版；CHANGELOG.md 里
> 「Unreleased」下的改动只在 `main` 上。精简评估卡：
> [`docs/FOR-AGENTS.md`](https://github.com/krouter-memory/KRouter/blob/main/docs/FOR-AGENTS.md) ·
> 完整基准与负结果：[`docs/NUMBERS.zh.md`](https://github.com/krouter-memory/KRouter/blob/main/docs/NUMBERS.zh.md)。
> - **架构与写入成本：** 本地优先纯 Markdown + SQLite FTS5 + 库内关系图（写入阶段 `0` LLM token；BEAM-1M 约 3,678 万
>   token 本地入库 `205.5 秒`、BEAM-100K `11.3 秒`、HaluMem-Medium `19.2 秒`；MemoryBench PR
>   [`supermemoryai/memorybench#128`](https://github.com/supermemoryai/memorybench/pull/128) CI 全绿）。零配置纯离线模式
>   走词法 FTS5 + 关系图；叠加纯离线本地语义（`krouter semantic setup`）与 **`KRouter-Gate-2B`**（`krouter gate fetch-2b`，
>   基于 Apache-2.0 `google/gemma-4-E2B-it` 微调的 `92 MB` LoRA GGUF，仅连本机 loopback `llama-server`，零 API key）
>   ——或轻量纯 CPU ONNX 门控（`krouter gate fetch`）——即可在完全离线状态下达到云端级拒答与改写召回。可选 `GEMINI_API_KEY`
>   启用亚秒级 `gemini-decision-2` 读时门控（`0` 输出 token、`$0.10/1M` 输入、中位 `0.37–0.55 秒`、`secret: true` 永不外发、静默回退本地）。
> - **诚实拒答（`heldout3`，200 道中英短规则，严格 Top-1，第 66、73、75 套——三档纯净引擎阶梯）：**
>   **(1) 零配置纯词法下界（0 模型、0 下载）：** KRouter 引错 26%（总准 `74.5%`、80 道无答案拒答 47 道、120 道答对 102 道；
>   英 `13.0%`、中 `34.5%`）——同台对比普通 BM25（`58.3%`、`83/120`、`1/80`）、`bm25-floor`（错引 `21.2%` 但答对骤降至
>   `67/120`、`64/80` 拒答）以及 2026-12-30 最新实测的 **`basic-memory 1.1.0`**（默认混合检索错引 `75.0%`、`0/80` 拒答、`50/120` 答对；
>   `--mode semantic` 错引 `67.5%`、`65/120` 答对、英文 `50/60`，第 75 套）。*（2026-10-14 归档历史基线：默认 claude-mem 引错 64%
>   [`13.39.0`]、basic-memory 78% [`0.23.2`]，分别答对 72 和 45 道。）*
>   **(2) 100% 纯离线 `KRouter-Gate-2B`（`google/gemma-4-E2B-it` + `92 MB` LoRA `scale=0.65`，零 API key，第 73 套——5 条预登记过关线 5/5 全通杀）：**
>   总准 **`95.5%（191/200，相对未微调原版底座 155/200 = 77.5% 净涨 +18.0 pp）`**、错引 **`1.75%（仅 2 错，较原版 27.85% 暴降 -26.10 pp，直接追平云端 gemini-decision-2 的 1.7%）`**、
>   拒答 **`79/80（98.75%；中文 40/40 = 100.0% 满分拒答且 0.0% 错引，英文 39/40 = 97.5% / 3.51% 错引）`**、
>   答对 **`112/120`**、`0` 旧规（Apple M2 GPU 中位 `446 ms`）。同时在 `dev3` 达 `98.0%`（`0` 错）、`blind60` 达 `100.0%`（`60/60` 满分）、
>   `paraphrase_probe` 达 `23/24`（`0` 错）。*（纯 CPU 兼容旧档 `krouter-gate-m3-v2-wise50` 第 72 套：`90.5%` / `8.26%` 错引，5 条过 3 差 2。）*
>   **(3) 可选云端 Decision Gate（`+ GEMINI_API_KEY`，第 66 套）：** 总准 **`99.0%`**、错引 **`1.7%`**、拒答 **`79/80`**、
>   答对 **`119/120`**（英文 `100/100` / `0.0%`；中文 `98/100` / `3.3%`）。*（第 55 套依赖宿主模型的端到端 `host_judge:` 结果单列于 `docs/NUMBERS.zh.md`。）*
> - **新鲜真实流量三臂双盲评测（第 4 层，第 74 套，2026-12-30——60 条与第 67 套零重叠的真实查询，X/Y/Z 盲洗牌裁判）：**
>   100% 纯离线 **KRouter + `KRouter-Gate-2B`**（开启关键词查询提示词分流）均值 **`1.45 / 2.00`**（**`36/60` 直接 2 分满分 = 裸 BM25 的 2 倍**；自然语言 `1.64`、关键词 `1.39`），
>   相对裸 FTS5 BM25 **`1.15 / 2.00`** 净胜 **`+0.30`**（95% CI **`[+0.033, +0.550]`**，**统计显著完胜**，胜/负/平 `26/14/20`），
>   相对去旧页 BM25 **`1.18 / 2.00`** 净胜 **`+0.27`**（CI `[0.000, +0.533]`，胜/负/平 `25/15/20`）。*（此前第 67 套未加关键词路由时与去旧页 BM25 打平的 `1.60` vs `1.65` 仍完整保留于 `docs/NUMBERS.zh.md`。）*
> - **长程基准与纯离线换说法微基准（第 57–70 套）：**
>   **LongMemEval S（500 题）：** `455/500（91.0%）`（`deepseek-flash`，读题输入 `−65%` 至 `5,412` tok/题；第 59 套 `89/100`
>   对同裁判 Hindsight `89/100`）与 `463/500（92.6%）`（`gemini-3.8-flash`，第 59 套 `90/100`）；纯离线第 59 套盲判
>   `89/100` 对 Hindsight `90/100`（CI `[−7, +5]`），写入 `0` 对 `9,900 万` token；纯离线检索 `218/235` 对 BM25 `202/235`
>   （`+16`）。**LoCoMo（1,986 题）：** 开启 Decision Gate `1,619/1,986（81.5%）`（读题输入 `−45%`），纯离线字面锚定
>   `1,484/1,986（74.7%）`。**零调参外部基准**（Gemini 读题 / `flash` 裁判，与 `gpt-4o` 表口径独立）：**BEAM-100K** 全量
>   `72.30%` / 留出 `72.35%`（`abstention 100%`）、**BEAM-1M** `62.41%`（`abstention 96.4%`，`flash`/`flash`）、
>   **HaluMem-Medium**（3,467 题）`71.91%` 正确（`Memory Boundary 95.65%`、`Memory Conflict 75.42%` 正确 / `3.90%` 幻觉）。
>   **纯离线换说法微基准（`bench/paraphrase_probe`，24 道避词中英/跨语言题，0 API key）：** 纯字面 Top-5 `8/24` → 本地语义 `22/24` →
>   **`KRouter-Gate-2B` `23/24`（`0` 错引）**。**每句下意识钩子（`set45held`）：** 纯离线全链路准确率与 Hindsight 持平、输入 token 仅 ¼；
>   可选 `KROUTER_HOOK_DECISION=1` 召回 `42/48` 提及、`22/24` 改主意、`0` 错页、`+0` 打扰（中位 `0.37 秒`）。
> - **第三方复现与稳定线：** 4 位独立评测者跨 Windows（`#125`）与 Apple Silicon macOS（`#139`，`198/200` 实时 Decision Gate、
>   LoCoMo 检索、LongMemEval 检索）逐题复现；一条命令本地自验 `python3 bench/reproduce.py`（加 `--semantic` 跑离线换说法，加 `--gate-2b` 复现第 73 套）。
>   已进入 `v3.6.x` 稳定线（`docs/STABILITY.md`，支持 `KROUTER_TAG` 锁版本与回滚）；完整版本史见
>   [`CHANGELOG.md`](https://github.com/krouter-memory/KRouter/blob/main/CHANGELOG.md)，完整负结果与边界见
>   [`docs/NUMBERS.zh.md`](https://github.com/krouter-memory/KRouter/blob/main/docs/NUMBERS.zh.md)。
