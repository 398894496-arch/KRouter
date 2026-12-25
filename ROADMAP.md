# Roadmap (v3.4.x Stabilization Phase)

中文：[`ROADMAP.zh.md`](ROADMAP.zh.md) · [Stability & Compatibility](docs/STABILITY.md) · [Maintainers](MAINTAINERS.md) · back to the [README](README.md)

From **v3.4.0 (2026-12-23)**, KRouter intentionally slows down new-feature releases to focus on **reliability,
compatibility, independent verification, and community co-maintenance**. No item below is a date promise; items move to
**Shipped** only after release and [`CHANGELOG.md`](CHANGELOG.md) documentation. Known limits live in
[README → What it does not do](README.md#what-it-does-not-do-known-limits-by-mode).

## Current focus: v3.4.x stabilization & trust

1. **v3.4.x patch discipline & zero-surprise upgrades**
   - Bi-weekly or on-demand patch releases (`3.4.1+`), adhering to the 3.x compatibility contract and rollback runbook in [`docs/STABILITY.md`](docs/STABILITY.md).
2. **Fix the two verified v3.4 quality gaps (open for community PRs)**
   - **Decision Gate keyword-query over-refusal (Set 67):** Avoid over-refusing space-separated keyword strings while preserving safety-trap refusals ([#144](https://github.com/398894496-arch/KRouter/issues/144), `help wanted` / `good first issue`).
   - **Offline local reranker `DEAD_STATUS` handling (`#139` diagnostic):** Prevent the optional offline local cross-encoder from promoting superseded pages ahead of live rules while keeping history queries working ([#143](https://github.com/398894496-arch/KRouter/issues/143), `help wanted` / `good first issue`).
3. **Complete remaining verification & real-world evidence**
   - Finish full QA runs for **BEAM-100K** and **HaluMem-Medium** (currently paused at clean checkpoints awaiting quota reset) and land upstream MemoryBench adapter PR [`supermemoryai/memorybench#128`](https://github.com/supermemoryai/memorybench/pull/128).
   - Add a **10,000-page accuracy** benchmark (latency is already measured to 50,000 pages; accuracy is currently measured up to 1,110 pages in Set 56) and rerun the **hook + host end-to-end** comparison with v3.4 `KROUTER_HOOK_DECISION=1`.
   - Collect **Linux** and **end-to-end LoCoMo / LongMemEval S** third-party reproductions in [`#139`](https://github.com/398894496-arch/KRouter/issues/139).
4. **Reduce bus factor & document long-term usage**
   - Onboard at least one co-maintainer ([`MAINTAINERS.md`](MAINTAINERS.md) criteria: 2 merged behaviour PRs + 1 review).
   - Collect **3+ public long-term (30+ day) real-world user setups** in GitHub Discussions ([`#145`](https://github.com/398894496-arch/KRouter/discussions/145)).

## Later (after stabilization)

- **Compact session index for 1,000+ page vaults:** Cut prompt-token overhead when a vault grows past 1,000 active pages (Set 56 showed 2.4x host input tokens at 1,110 pages).
- **One-command batched history backfill:** Import and distill older sessions beyond the default 40 in resumable batches.
- **Publish JS/TS client to npm** (Python `krouter-memory` is already on PyPI; official MCP Registry & GHCR Docker are live).
- **Cross-language lookup** (query in English, hit Chinese notes and vice versa without requiring Decision Gate).
- **Session-end automatic learning trigger** (remove dependence on the host agent invoking a tool explicitly).

## Shipped (v2.1 – v3.4.0)

- **v3.4.0 (2026-12-23):** Expanded Decision Gate (`K = 10`, date headers, decoupled multi-hop/preference prompts, skips local CPU reranker: `heldout3` `1.7%` wrong / EN `0.0%`, LongMemEval S `91.0% / 93.4%` with `−65%` reader tokens, LoCoMo `81.5% / 85.4%`), opt-in sub-second per-message hook gate (`0.37 s`, `42/48` mentions), Antigravity import & `agy` lane, zero-LLM BEAM-100K/1M & HaluMem-Medium ingestion + MemoryBench PR `#128`, 4 independent Win/macOS reproductions across all 3 benchmarks (`#125`, `#139`).
- **v3.3.0 (2026-12-18):** Optional `gemini-decision-2` refusal gate & per-page filter with silent offline fallback (Set 62).
- **v3.2.0 (2026-12-14):** Lexical anchor keeping best full-text hit in Top-3 (Set 61), resident worker idle reaping & memory cap, Cursor `exec-gate` path resolution fix (`#126`).
- **v3.0.0 – v3.1.0 (2026-11-30):** Optional local semantic recall & reranking (`semantic.py setup`, CI across Linux/macOS/Windows), Hindsight head-to-head benchmarks (Sets 57–60).
- **v2.1.0 – v2.3.0 (2026-11-11 – 2026-11-28):** Knowledge-base separation layer (`krouter kb`), PyPI `krouter-memory` Trusted Publishing, Windows Claude Code plugin hook fix (`#103`), host-decided lookup defaults (Set 55).
