# Maintainers, and what happens if there are none

KRouter has **one maintainer** ([398894496-arch](https://github.com/398894496-arch)). That is the main risk in
adopting it, so this page says what you keep if the project stops, and how it could continue without its author.

## What you keep if KRouter stops tomorrow

- **Your memory.** It is a folder of plain Markdown pages in a place you chose. Nothing in it needs KRouter to be read,
  searched or edited: Obsidian, any editor and `grep` work on it as they do today. `scripts/uninstall.sh` removes what
  the installer added and never touches the folder.
- **Everything that runs.** The router, the MCP server and the nightly job are standard-library Python 3.9+ under the
  MIT license. There is no hosted service, no account and no server of ours to switch off; a copy you installed keeps
  working with no network at all. Model calls, when you turned them on, go to the provider you chose with your own key
  or CLI.
- **The way to check it.** CI, the release workflow, `scripts/verify_clean.sh`, the benchmarks and their registered
  rules (`bench/memory_honesty/HELDOUT.md`) are all in this repository, so a fork can release and re-measure without
  asking anyone.

## How it continues without its author

- **Anyone can pin and fork.** `KROUTER_TAG=v3.4.0` (any tag) installs that release; a fork only has to change the
  repository URL in `scripts/install.sh` and `scripts/bootstrap.py`.
- **If the repository goes quiet** (no commit, release or reply to issues for 90 days), the maintainer intends to
  either hand the repository to a contributor who asks for it in an issue, or archive it with a pointer at the fork
  most people use. Until then a long-lived fork is welcome and will be linked from the README on request.
- **Becoming a maintainer.** Two merged pull requests that change behaviour (not only docs) and one useful review of
  someone else's: ask for write access in an issue and it will be offered. Releases and the benchmark rules then
  follow [`CONTRIBUTING.md`](CONTRIBUTING.md) like everyone else's changes.

## Active community verification & benchmark contributors

Independent cross-platform verification, blind test suites, and benchmark hardening have been generously contributed by community testers (listed alphabetically; no write privileges implied unless promoted via the path above):

- **[`@chenT-ops`](https://github.com/chenT-ops)** — Apple M1 `v4.0.2` Gate-2B reproduction, `--preindex` / index-readiness & `--strict-gate` harness rigor ([`#155`](https://github.com/krouter-memory/KRouter/issues/155)), and independent 12-question Chinese MCP blind vault ([`#156`](https://github.com/krouter-memory/KRouter/issues/156)).
- **[`@echoistprashant`](https://github.com/echoistprashant)** — Linux x86_64 reproduction ([`#139`](https://github.com/krouter-memory/KRouter/issues/139)), status-aware offline reranker PR ([`#152`](https://github.com/krouter-memory/KRouter/pull/152)), and broad-keyword ranking experiments ([`#144`](https://github.com/krouter-memory/KRouter/issues/144)).
- **[`@ethanfly`](https://github.com/ethanfly)** — CentOS 7.9 CPU, Windows CPU, and Windows RTX 3060 Ti Vulkan (`138 ms` median) offline `KRouter-Gate-2B` reproductions and Windows `--lora-scaled` drive-letter bug report ([`#139`](https://github.com/krouter-memory/KRouter/issues/139)).
- **[`@SunWithCloude`](https://github.com/SunWithCloude)** — First merged community-contributed bilingual blind suite (AI-generated under the contributor's direction, [`PR #157`](https://github.com/krouter-memory/KRouter/pull/157)), independent `#156` Linux blind run, and controlled 4-vCPU no-GPU Linux `v4.0.3` `--cpu` A/B verification (`191/200`, `79/80` refused, `1.80%` wrong, `20/20` entity isolation in [`#154`](https://github.com/krouter-memory/KRouter/issues/154)).

## How decisions are made

- In the open: an issue or a [discussion](https://github.com/krouter-memory/KRouter/discussions) first, then a pull
  request. A change to ranking or refusal ships with before-and-after numbers on the same run (`CONTRIBUTING.md`).
- Benchmark sets are registered before anything runs on them, and the result is reported whatever it shows
  ([`HELDOUT.md`](bench/memory_honesty/HELDOUT.md)).
- Security reports: [`SECURITY.md`](SECURITY.md).

---

# 维护者，以及没人维护时会怎样

KRouter 目前只有**一位维护者**。这是用它的最大风险，所以这一页写清楚：项目停了你还剩什么，以及没有作者时它怎么继续。

- **你的记忆还在**：它是你自己选的目录里的一堆纯 Markdown 页面，不靠 KRouter 也能读、能搜、能改。`scripts/uninstall.sh`
  只删安装脚本加的东西，从不碰这个目录。
- **能跑的都还能跑**：路由、MCP 服务、夜间任务都是只用标准库的 Python（MIT 许可）。没有托管服务、没有账号，也没有我们的服务器可以被关掉；已经装好的副本断网也照常工作。
- **验证的办法也在仓库里**：CI、发版流程、`scripts/verify_clean.sh`、评测和事先登记的规则都在这里，分叉出去也能自己发版、自己复测。
- **仓库连续 90 天没有提交、发版或回复 issue**：维护者打算把仓库交给在 issue 里提出接手的贡献者，或者归档并指向用的人最多的分叉。
- **成为维护者**：合并两个改了行为的 PR（不只是文档），再认真审过一个别人的 PR，在 issue 里提出来，就会给你写权限。

## 活跃社区评测与质量贡献者

感谢以下社区朋友在跨平台独立复现、盲测题库与评测严谨度上的重要贡献（按字母排序；仅作公开鸣谢，仓库写权限统一按上方“成为维护者”路径授予）：

- **[`@chenT-ops`](https://github.com/chenT-ops)**：Apple M1 `v4.0.2` 复现、推动 `--preindex` 索引就绪汇报与 `--strict-gate` 严格校验（[`#155`](https://github.com/krouter-memory/KRouter/issues/155)），以及发起独立 12 题中文 MCP 盲测（[`#156`](https://github.com/krouter-memory/KRouter/issues/156)）。
- **[`@echoistprashant`](https://github.com/echoistprashant)**：Linux x86_64 独立复现（[`#139`](https://github.com/krouter-memory/KRouter/issues/139)）、离线重排状态过滤 PR（[`#152`](https://github.com/krouter-memory/KRouter/pull/152)）与宽泛关键词排序实验（[`#144`](https://github.com/krouter-memory/KRouter/issues/144)）。
- **[`@ethanfly`](https://github.com/ethanfly)**：CentOS 7.9 CPU、Windows CPU 与 Windows RTX 3060 Ti Vulkan（中位 `138 ms`）离线 `Gate-2B` 复现，并定位 Windows `--lora-scaled` 盘符解析问题（[`#139`](https://github.com/krouter-memory/KRouter/issues/139)）。
- **[`@SunWithCloude`](https://github.com/SunWithCloude)**：贡献首个合入仓库的社区双语盲测套题（在贡献者指导下由 AI 生成，[`PR #157`](https://github.com/krouter-memory/KRouter/pull/157)）、完成 `#156` 无卡 Linux 盲测，以及完成 `v4.0.3` 4 vCPU 无 GPU Linux `--cpu` 严格控制变量 A/B 复现（`191/200`、`79/80` 拒答、`1.80%` 错引、`entity_isolation 20/20`，见 [`#154`](https://github.com/krouter-memory/KRouter/issues/154)）。
