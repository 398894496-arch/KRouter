# 路线图

English: [`ROADMAP.md`](ROADMAP.md) · 回到 [README](README.zh.md)

下一步打算做的事，不分先后，不写日期：这里没有一条是承诺，一条只有在发布、并且 [`CHANGELOG.md`](CHANGELOG.md) 里写明之后才会划掉。现在还做不到的，写在 README 的[它不会做什么](README.zh.md#它不会做什么)里。

- **改进拒答的判据。** 问的是记忆里某件事的近邻时，它还是会作答。拒答门槛分析过两次，没有找到能胜过它的规则：第 14 套在 LongMemEval 上，第 37 套在 LongMemEval、LoCoMo 和自家各组上试了 216 条覆盖类规则，可答题最多掉 1 个百分点时最好的只多拒 3 道（[`NUMBERS.zh.md`](docs/NUMBERS.zh.md)）；需要另一类信号。
- **参加一场公开的同台评测。** 加入别人组织的对比，用不是我们出的题。
- **装完一键回填全部历史。** 一条命令把全部历史导进来、分批提炼，而不是默认只做最新的 40 个。
- **会话结束时学习。** 由会话结束的钩子触发学习这一步，不再依赖 agent 自己去调用工具（真实会话里它几乎不调）。
- **跨语言查找。** 用一种语言提问，查到用另一种语言写的页。
- **可选的本地语义层。** 本地向量检索测过，没有上线（[`DENSE-OPTIN.md`](docs/DENSE-OPTIN.md)）；问题是能不能加上它而不丢掉拒答。
- **发到 npm。** 发布 JavaScript 客户端（Python 包从 2.2.1 起已在 PyPI，包名 `krouter-memory`）。
- **Windows 手工实测：一行安装和应用。** 插件钩子已在一台真的 Windows 11 上跑过（2.2.0）；一行安装和接应用还没在实机上跑过。
- **大库上省 token。** 1110 页时新默认仍能想起 48 次提及里的 43 次（第 56 套），但每句话宿主的输入 token 是原来的 2.4 倍：会话索引列出了全部页名。

## 已完成

- **PyPI**（2.2.1）：`pip install krouter-memory`，每次发版用 Trusted Publishing 自动上传。
- **交给宿主判断**（2.3.0）：查询的前五页及最相关的段落、钩子的候选页名交给宿主模型，默认开（第 55 套）。
- **Windows 插件钩子**（2.2.0）：找真能跑的 Python，不再撞商店空壳；在真 Windows 11 上跑过。
- **把知识库做成明确的一层**（2.1.0）：`krouter kb add` 声明参考资料文件夹，回执单列 `knowledge_base:`、不影响置信度，只有资料对得上时第一行写 `memory: none`；`krouter kb suggest` 建议，`krouter kb import` 导入 PDF、Word、HTML（[`CHANGELOG.md`](CHANGELOG.md)）。
