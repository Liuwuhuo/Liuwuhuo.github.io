# Liuwuhuo.github.io 仓库契约（AGENTS.md）

本仓库为面向机器人与 AI 工程师的具身智能、数值控制优化、状态估计与前沿论文精读静态站（零外部 CDN 依赖），同时遵守全局 [`/home/liuhongji/AGENTS.md`](/home/liuhongji/AGENTS.md)、[`/home/liuhongji/PROMPT.md`](/home/liuhongji/PROMPT.md) 与站内统一技能 [`.agents/skills/paper-deep-dive/SKILL.md`](.agents/skills/paper-deep-dive/SKILL.md)（含 [`.agents/skills/paper-deep-dive/references/archetypes.md`](.agents/skills/paper-deep-dive/references/archetypes.md)）。

## 1. 双轨内容定位与五大文档原型
全站默认读者为**具备微积分、线性代数、概率统计、控制论与 C++/Python 基础的工程师**，严禁面向外行的降智科普（“从零读懂 / 零基础 / 魔法 / 感叹号煽情”）。每篇 `notes/<category>/<slug>.html` 在 `<head>` 声明 `<meta name="archetype" content="paper|monograph|survey|codebase|fieldnote" />`：

- **轨道 A · `monograph`（技术专题 · 教科书骨架 × 长文技术博客质感）**：
  - 统一采用 `<body class="tech-doc">` + `<meta name="math-layout" content="progressive" />`。
  - 骨架遵循经典教科书的五段推进逻辑：**问题演进与可折叠数学预备 → 具体带量纲物理系统建模 → 内部耦合机制与数据曲线解析 → 一般 `ℝⁿ` 系统完整无跳步推导 → 数值实现与算法拓展**；行文保持顶尖技术博客的叙事张力与可读性（用真实工程失效现象与几何/频域直觉引人入胜，而非科普比喻）。
  - **严禁**将“贯穿实例 / 硬核剖析 / 最小底座 / 工程落地”等元结构词或“硬核 / 震撼”等自夸词写进标题或导语，章节命名与过渡须自然连贯。
- **轨道 B · `paper` / `survey` / `codebase` / `fieldnote`（论文与工程解读 · 专业工程评审报告）**：
  - 偏向专业、克制、高信息密度与决策导向：直击核心物理/算力瓶颈、闭环架构 SVG、系统状态维数契约、核心方程与同基准定量评测、源码 `@commit` 对账与红队失效边界。
  - `paper` 论文精读支持主卡（`notes/<category>/<slug>.html`）与深度解读（`notes/<category>/<slug>-deep.html`，标注 `edition="deep"` 与 `parent-note`）配对，由 `build_index.py` 自动挂载至主页同一卡片。

## 2. 视觉统一、数学公式与门禁铁律（防复发不变量）
1. **统一排版与行内数学去噪**：全站统一复用 `assets/note.css` 与 `assets/note.js`（严禁单页内联 `<style>`），`:root` 统一浅色默认、`[data-theme="dark"]` 深色模式，所有内页 `<head>` 防闪屏脚本必须显式包含 `dark` 回退分支；`<code>` 仅用于代码/文件名/命令，行内数学由无边框学术样式呈现（`span.m` 或 `note.js` 自动识别的 `code.is-math`）。
2. **禁止悬空符号与免检后门**：
   - `audit_notes.py` **严禁** `math-layout="inline"` 等跳过符号校验的后门，仅允许 `progressive`（公式下紧跟紧凑 `.where-line`，`monograph` 强制）与 `paired`（`#sec-math` 内前置 `.contract-box` + 1:1 紧邻三列变量表）。
   - 正文、SVG 与表格严禁出现 `$...$`、`_{...}`、`^{...}` 或中文感叹号 `！` 与营销自夸词（当前仅 `notes/quantum/quantum-computing-guide.html` 与 `notes/world-model/world-models-guide.html` 登记在 `DEFERRED_STYLE_NOTES` 待后续按教科书博客范式重写）。
3. **同量纲真实比例图表与紧凑 `.num`**：同一组条形图必须同单位、真实线性比例；`.num`（`white-space: nowrap`）仅用于 `< 26` 字符的紧凑数字单元格。

## 3. 提交前强制自动化门禁
每次新增或修改页面后，必须依次运行并通过：
```bash
python3 scripts/audit_notes.py
python3 scripts/build_index.py
git diff --check
```
