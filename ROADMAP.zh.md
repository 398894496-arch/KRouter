# 路线图（v3.4.x 稳定期）

English: [`ROADMAP.md`](ROADMAP.md) · [稳定性与兼容承诺](docs/STABILITY.md) · [维护者说明](MAINTAINERS.md) · 回到 [README](README.zh.md)

从 **v3.4.0（2026-12-23）** 起，KRouter 主动放慢新功能发版节奏，把重心转到**稳定性、兼容性、独立复现与社区共同维护**。以下条目均不作日期承诺，只有正式发布并记入 [`CHANGELOG.md`](CHANGELOG.md) 后才会移入「已发布」。已知局限见 [README → 它不会做什么](README.zh.md#它不会做什么按模式说明已知限制)。

## 当前重点：v3.4.x 稳定与可信度周期

1. **v3.4.x 补丁纪律与可预测升级**
   - 改为两周一次或按需发布补丁版（`3.4.1+`），严守 [`docs/STABILITY.md`](docs/STABILITY.md) 中的 3.x 兼容契约与升级/回滚手册。
2. **修复两项已定位的 v3.4 质量短板（开放社区 PR）**
   - **Decision Gate 关键词串误拒（第 67 套）：** 避免对空格分隔的关键词串过度拒答，同时保住安全陷阱拒答（[#144](https://github.com/398894496-arch/KRouter/issues/144)，`help wanted` / `good first issue`）。
   - **纯离线本地重排 `DEAD_STATUS` 处理（`#139` 诊断）：** 防止可选本地 CPU 重排器把已取代旧页排到现行规则之前，同时保留历史查询能力（[#143](https://github.com/398894496-arch/KRouter/issues/143)，`help wanted` / `good first issue`）。
3. **补齐剩余验证与真实环境证据**
   - 额度重置后跑完 **BEAM-100K** 与 **HaluMem-Medium** 完整 QA 分数，推动上游 MemoryBench 适配 PR [`supermemoryai/memorybench#128`](https://github.com/supermemoryai/memorybench/pull/128) 合入。
   - 补测 **1 万页大库准确率**（目前速度已测至 5 万页，准确率最大测至第 56 套的 1,110 页），并重测 v3.4 `KROUTER_HOOK_DECISION=1` 叠加宿主的端到端对比。
   - 在 [`#139`](https://github.com/398894496-arch/KRouter/issues/139) 持续收集 **Linux** 及 **LoCoMo / LongMemEval S 端到端**第三方独立复现。
4. **降低单人维护风险与沉淀长期案例**
   - 发展至少一名共同维护者（标准见 [`MAINTAINERS.md`](MAINTAINERS.md)：合入 2 个行为 PR + 1 次有效评审）。
   - 在 GitHub Discussions（[`#145`](https://github.com/398894496-arch/KRouter/discussions/145)）收集 **3 个以上连续使用 30 天以上的公开真实配置案例**。

## 后续（稳定期之后）

- **千页以上大库的会话索引瘦身：** 压缩 1,000+ 活跃页时的会话索引 token 占用（第 56 套在 1,110 页时宿主输入 token 为 2.4 倍）。
- **一键分批回填全部历史：** 支持可断点续跑地导入并提炼早于默认 40 条的历史会话。
- **将 JS/TS 客户端发布到 npm**（Python `krouter-memory` 已在 PyPI，官方 MCP Registry 与 GHCR Docker 已上线）。
- **纯离线跨语言检索**（不依赖 Decision Gate 也能中英互查）。
- **会话结束自动触发学习**（不再依赖宿主 agent 主动调工具）。

## 已发布（v2.1 – v3.4.0）

- **v3.4.0（2026-12-23）：** 扩大版 Decision Gate（`K = 10`、透传页面日期、解耦多跳/偏好提示词、跳过本地 CPU 重排：`heldout3` 错引 `1.7%` / 英文 `0.0%`，LongMemEval S `91.0% / 93.4%` 且读题输入 `−65%`，LoCoMo `81.5% / 85.4%`），每句可选亚秒级钩子门控（`0.37 秒`、`42/48` 提及），Antigravity 导入与 `agy` 通道，BEAM-100K/1M 与 HaluMem-Medium 零 LLM 入库 + MemoryBench PR `#128`，跨 Win/macOS 4 位第三方覆盖三大基准独立复现（`#125`、`#139`）。
- **v3.3.0（2026-12-18）：** 可选 `gemini-decision-2` 拒答门与单页过滤，无 key/断网静默回退本地（第 62 套）。
- **v3.2.0（2026-12-14）：** 字面锚定保住全文最准页在前三（第 61 套），常驻查询进程闲置回收与内存上限，Cursor `exec-gate` 路径解析修复（`#126`）。
- **v3.0.0 – v3.1.0（2026-11-30）：** 可选本地语义召回与段落重排（`semantic.py setup`，Linux/macOS/Windows CI 实跑），与 Hindsight 同台留出实测（第 57–60 套）。
- **v2.1.0 – v2.3.0（2026-11-11 – 2026-11-28）：** 参考资料知识库分层（`krouter kb`）、PyPI `krouter-memory` Trusted Publishing、Windows Claude Code 插件钩子修复（`#103`）、默认宿主裁决（第 55 套）。
