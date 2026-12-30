> **`main` 的当前状态（最新发布版 v3.5.0，2026-12-29）。** 一行安装拿到的是最新发布版；CHANGELOG.md 里
> 「Unreleased」下的改动只在 `main` 上。精简评估卡：
> [`docs/FOR-AGENTS.md`](https://github.com/krouter-memory/KRouter/blob/main/docs/FOR-AGENTS.md) ·
> 完整基准与负结果：[`docs/NUMBERS.zh.md`](https://github.com/krouter-memory/KRouter/blob/main/docs/NUMBERS.zh.md)。
> - **架构与写入成本：** 本地优先纯 Markdown + SQLite FTS5 + 库内关系图（写入阶段 `0` LLM token；BEAM-1M 约 3,678 万
>   token 本地入库 `205.5 秒`、BEAM-100K `11.3 秒`、HaluMem-Medium `19.2 秒`；MemoryBench PR
>   [`supermemoryai/memorybench#128`](https://github.com/supermemoryai/memorybench/pull/128) CI 全绿）。零配置纯离线模式
>   走词法 FTS5 + 关系图；叠加纯离线本地语义（`krouter semantic setup`）与可选 100% 离线 ONNX 拒答门控
>   （`krouter gate fetch`，`543 MB` int8 `krouter-gate-m3-v2-wise50`，Apache-2.0，零 API key）可在无任何外部接口下
>   获得强拒答与换说法召回。可选 `GEMINI_API_KEY` 启用亚秒级 `gemini-decision-2` 读时门控（`0` 输出 token、`$0.10/1M`
>   输入、中位 `0.37–0.55 秒`、`secret: true` 永不外发、断网或报错静默回退本地）。
> - **诚实拒答（`heldout3`，200 道中英短规则，严格 Top-1，第 66、72 套——三档纯净引擎阶梯）：**
>   **(1) 零配置纯词法下界（0 模型、0 下载）：** KRouter 引错 26%（总准 `74.5%`、80 道无答案拒答 47 道、120 道答对 102 道；
>   英 `13.0%`、中 `34.5%`）——同台对比普通 BM25（`58.3%`、`83/120`、`1/80`）、`bm25-floor`（错引 `21.2%` 但答对骤降至
>   `67/120`、拒答 `64/80`）。*（仅留作 2026-10-14 历史快照，对手现已升级至 v17+ / v1.0+、不代表当前水平：默认 claude-mem
>   引错 64% [`13.39.0`]、basic-memory 78% [`0.23.2`]，分别答对 72 和 45 道。）*
>   **(2) 100% 纯离线本地 ONNX 门控（`krouter semantic setup` + `krouter gate fetch`，零 API key，第 72 套）：**
>   总准 **`90.5%（181/200，对比未微调原版 bge-reranker-v2-m3 为 180/200 = 90.0%）`**、错引 **`8.26%`**、拒答 **`70/80`**
>   （中文 `35/40`）、答对 **`111/120`**、`0` 旧规（Apple M2 CPU 中位 `415 ms`）。**第 72 套预登记过关线：5 项过 3 差 2**
>   （总准 `> 90.0%`、`0` 旧规、`<= 500 ms` 通过；总错引 `8.26%` 差 `0.26 pp` 未达 `<= 8.0%`，中文拒答 `35/40` 差 1 题未达
>   `>= 36/40`）。蒸馏 + WiSE-FT 融合的实质收益不在 `heldout3` 总分，而在专修原版的业务短板：含 `[superseded]` 旧规的个人笔记
>   （`blind60` **`73.3% → 88.3%`**、错引 **`29.4% → 10.3%`**）、零词重叠口语改写（`paraphrase` **`7/24 → 11/24`**）与
>   `heldout3` 英文错引（**`13.11% → 8.47%`**），同时规避纯 LoRA 域外过拟合。
>   **(3) 可选云端 Decision Gate（`+ GEMINI_API_KEY`，第 66 套）：** 总准 **`99.0%`**、错引 **`1.7%`**、拒答 **`79/80`**、
>   答对 **`119/120`**（英文 `100/100` / `0.0%`；中文 `98/100` / `3.3%`）。*（第 55 套依赖宿主模型的端到端 `host_judge:`
>   结果单列于 `docs/NUMBERS.zh.md`，不计入引擎自身档位。）*
> - **长程基准与纯离线换说法微基准（第 57–70 套）：**
>   **LongMemEval S（500 题）：** `455/500（91.0%）`（`deepseek-flash`，读题输入 `−65%` 至 `5,412` tok/题；第 59 套 `89/100`
>   对同裁判 Hindsight `89/100`）与 `463/500（92.6%）`（`gemini-3.8-flash`，第 59 套 `90/100`）；纯离线第 59 套盲判
>   `89/100` 对 Hindsight `90/100`（CI `[−7, +5]`），写入 `0` 对 `9,900 万` token；纯离线检索 `218/235` 对 BM25 `202/235`
>   （`+16`）。**LoCoMo（1,986 题）：** 开启 Decision Gate `1,619/1,986（81.5%）`（读题输入 `−45%`），纯离线字面锚定
>   `1,484/1,986（74.7%）`。**零调参外部基准**（Gemini 读题 / `flash` 裁判，与 `gpt-4o` 表口径独立）：**BEAM-100K** 全量
>   `72.30%` / 留出 `72.35%`（`abstention 100%`）、**BEAM-1M** `62.41%`（`abstention 96.4%`，`flash`/`flash`）、
>   **HaluMem-Medium**（3,467 题）`71.91%` 正确（`Memory Boundary 95.65%`、`Memory Conflict 75.42%` 正确 / `3.90%` 幻觉）。
>   **纯离线换说法微基准（`bench/paraphrase_probe`，24 道避词中英/跨语言题，0 API key）：** 纯字面 Top-5 候选池 `8/24`（Top-1 `7/24`）
>   → 开启本地语义后 **`22/24`**（Top-1 `16/24`，旧页压新页 `0/4`）。**每句下意识钩子（`set45held`）：** 纯离线全链路准确率与
>   Hindsight 持平、输入 token 仅 ¼；可选 `KROUTER_HOOK_DECISION=1` 召回 `42/48` 提及、`22/24` 改主意、`0` 错页、`+0` 打扰（中位 `0.37 秒`）。
> - **第三方复现与稳定线：** 4 位独立评测者跨 Windows（`#125`）与 Apple Silicon macOS（`#139`，`198/200` 实时 Decision Gate、
>   LoCoMo 检索、LongMemEval 检索）逐题复现；一条命令本地自验 `python3 bench/reproduce.py`（加 `--semantic` 跑离线换说法对比）。
>   已进入 `v3.5.x` 稳定线（`docs/STABILITY.md`，支持 `KROUTER_TAG` 锁版本与回滚）；完整版本史见
>   [`CHANGELOG.md`](https://github.com/krouter-memory/KRouter/blob/main/CHANGELOG.md)，完整负结果与边界（含第 67 套真实流量
>   盲测与去旧页 BM25 持平、强读题消融及单机实验性团队服务说明）见
>   [`docs/NUMBERS.zh.md`](https://github.com/krouter-memory/KRouter/blob/main/docs/NUMBERS.zh.md)。
