# Liuwuhuo.github.io 仓库契约（AGENTS.md）

本仓库为面向机器人与 AI 工程师的具身智能、数值控制优化、世界模型与前沿计算精读静态站（零外部 CDN 依赖），同时遵守全局 [`/home/liuhongji/AGENTS.md`](/home/liuhongji/AGENTS.md)、[`/home/liuhongji/PROMPT.md`](/home/liuhongji/PROMPT.md) 与站内统一技能 [`.agents/skills/paper-deep-dive/SKILL.md`](.agents/skills/paper-deep-dive/SKILL.md)（含 [`.agents/skills/paper-deep-dive/references/archetypes.md`](.agents/skills/paper-deep-dive/references/archetypes.md)）。

## 1. 五大文档原型与论文双版本体系（保持界面极简整洁）
每篇 `notes/<category>/<slug>.html` 在 `<head>` 声明 `<meta name="archetype" content="paper|monograph|survey|codebase|fieldnote" />`：
- **`paper`（论文「精华提炼 ↔ 深度解读」双版本配对）**：
  - **精华提炼（默认主卡 `notes/<category>/<slug>.html`）**：高信噪比、主线紧凑清爽；所有扩展谱系表、完整奖励/超参表与开源源码核验补遗一律放进**默认闭合**的 `<details class="fold">` 中。
  - **深度解读（配对深读页 `notes/<category>/<slug>-deep.html`）**：在 `<head>` 标注 `<meta name="edition" content="deep" />` 与 `<meta name="parent-note" content="notes/<category>/<slug>.html" />`；由 `build_index.py` 自动挂载到主卡底部 `深度解读 →` 按钮，不在主页制造重复卡片；面向跨方向工程师提供机制同构映射、低维数字矩阵算例（`.worked-box`）、逐式推导、原图精析与源码走读。
- **`monograph`（单点打穿的硬核技术专题 · 五段式专著章节范式）**：严禁单篇塞入十余种算法的百科罗列，统一采用 `<body class="tech-doc">` + `<meta name="math-layout" content="progressive" />` 与 **五段式结构**——**§1 背景脉络与最小数学底座（零闲置引理，配直跳 §2 锚点与折叠预备证明） → §2 贯穿基准实例定义 → §3 结合实例的硬核机制剖析 → §4 完整的理论推导（同一符号升维 `ℝⁿ`，正文主干不跳步完成严格证明） → §5 工程实现、应用与拓展路线（真机数值防坑 + C++/Python 实测基准 + 精炼拓展版图）**。
- **`survey`（路线横评与生态选型）**、**`codebase`（开源框架源码剖析）**、**`fieldnote`（工程排障复盘与技术随笔）**：按 `references/archetypes.md` 骨架组织。

## 2. 数学公式与可视化铁律（防复发不变量）
1. **前置契约必选**：凡含 `#sec-math` 的页面（`paper` 与 `monograph` 强制必选），首个公式前必须放置 `.contract-box`，明确自由度、控制频率、参考坐标系分工、拼接张量加法算式及参数下标约定。
2. **1:1 紧邻变量表，零悬空符号**：`#sec-math` 内每个 `.math-box` 后必须立即紧跟一张含「维度 / 取值」列的 `.table-wrap` 三列变量表，100% 覆盖该公式块内全部符号；递归式必须写明初值/终端边界条件。
3. **禁止内联样式漂移与原始 LaTeX 残留**：禁止在单篇 HTML 内写 `<style>`（统一复用 `assets/note.css`）；正文、SVG 与表格严禁出现 `$...$`、`_{...}`、`^{...}`。
4. **同量纲真实比例图表与紧凑 `.num`**：同一组条形图必须同单位、真实线性比例；`.num`（`white-space: nowrap`）仅用于 `< 26` 字符的紧凑数字单元格。

## 3. 提交前强制自动化门禁
每次新增或修改页面后，必须依次运行并通过：
```bash
python3 scripts/audit_notes.py
python3 scripts/build_index.py
git diff --check
```
