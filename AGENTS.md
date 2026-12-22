# Liuwuhuo.github.io 仓库契约（AGENTS.md）

本仓库为面向机器人与 AI 工程师的具身智能、数值控制优化、状态估计与前沿论文精读公开站（零外部 CDN 依赖），与 [`RoboLibrary`](/home/liuhongji/workspace/RoboLibrary) 构成**一体双仓**体系（`RoboLibrary` 负责收集、整理、索引与大体概括，本仓负责精读、深度解析与展示），统一遵守全局 [`/home/liuhongji/AGENTS.md`](/home/liuhongji/AGENTS.md)、[`/home/liuhongji/PROMPT.md`](/home/liuhongji/PROMPT.md) 与站内统一技能 [`.agents/skills/paper-deep-dive/SKILL.md`](.agents/skills/paper-deep-dive/SKILL.md)（含 [`.agents/skills/paper-deep-dive/references/archetypes.md`](.agents/skills/paper-deep-dive/references/archetypes.md) 与 [`robotics-rl-lens.md`](.agents/skills/paper-deep-dive/references/robotics-rl-lens.md)）。

> **Skill 单一真源约定**：`.agents/skills/paper-deep-dive/` 以 `/home/liuhongji/workspace/RoboLibrary/.agents/skills/paper-deep-dive/` 为唯一真源；修改技能规则时须先改 RoboLibrary 再单向同步至本仓，严禁双边分叉漂移。

## 1. 核心写作心法、双轨定位与五大文档原型
全站默认读者为**具备微积分、线性代数、概率统计、控制论与 C++/Python 基础的工程师**。写作坚持**“不是百科、不是降智科普，但也绝不写成晦涩难懂的公式墙”**：
- **保留顶尖技术博客与经典教科书的双重质感**：**由浅入深、由点到面**，先用真实工程痛点、**贴合底层物理/系统机制的精准比喻**与**带量纲的具体例子**建立直觉，再**一点点把公式、矩阵和源码引导出来**，让读者顺着问题链自然读懂、读透。
- **严禁降智伪科普与自夸腔**：禁用“从零读懂 / 零基础 / 小白 / 魔法 / 硬核 / 震撼 / 见证奇迹”等营销词与中文感叹号 `！`，同时严禁把“贯穿实例 / 最小底座 / 硬核剖析 / 工程落地”等幕后大纲词写进章节标题或导语。
- **五条“去 AI 味、提文笔”硬准则**：① **免责声明退回文末**（口径与非真机说明统一放文末《复现与核验边界》，正文禁止插入防御句或吐露脚本实现细节）；② **禁括号叠罗汉**（单句括号 `≤ 1` 处且 `≤ 20` 字，正文数字保留 2–3 位有效数字）；③ **消灭电报体碎短句**（禁止连续 3 句以上无因果连词的短句堆砌，写出起承转合）；④ **物理例子一贯到底**（导语物理系统贯穿公式与手算，严禁中途换壳后贴标签）；⑤ **先点破“为什么必然如此”，再给“怎么算”**（让公式成为解决核心矛盾的自然答案）。

每篇 `notes/<category>/<slug>.html` 在 `<head>` 声明 `<meta name="archetype" content="paper|monograph|survey|codebase|fieldnote" />`：

- **轨道 A · `monograph`（技术专题 · 教科书骨架 × 长文技术博客质感）**：
  - 强制采用 `<body class="tech-doc">`（禁止首屏 `.kpi-grid`）+ `<meta name="math-layout" content="progressive" />`（全篇 `≥ 4` 个 `.math-box`，下方紧跟 `.where-line`）。
  - 隐式遵循经典教科书的五段渐进推进：**问题演进与可折叠数学预备 → 带量纲具象物理系统建模 → 例子中的耦合机制与实测曲线拆解 → 同一套符号自然升维至 `ℝⁿ` 完整无跳步推导 → 数值稳定实现与方法拓展**；章节标题与过渡必须自然贴合学科内容。
- **轨道 B · `paper` / `survey` / `codebase` / `fieldnote`（论文与工程解读 · 可读且深度的工程评审报告）**：
  - 同样坚持由浅入深与直觉先行：先用具体场景/类比讲清核心瓶颈与破局思路，再展开闭环架构 SVG、系统状态维数契约、核心方程与同基准定量评测、源码 `@commit` 对账与红队失效边界。
  - `paper` 论文精读支持精华提炼主卡（`notes/<category>/<slug>.html`）与深度解读（`notes/<category>/<slug>-deep.html`，标注 `edition="deep"` 与 `parent-note`）配对，由 `build_index.py` 自动挂载至主页同一卡片。

## 2. 视觉统一、数学公式与门禁铁律（防复发不变量）
1. **统一排版与行内数学去噪**：全站统一复用 `assets/note.css` 与 `assets/note.js`（严禁单页内联 `<style>`、严禁外部 CDN），`:root` 统一浅色默认、`[data-theme="dark"]` 深色模式，所有内页 `<head>` 防闪屏脚本必须显式包含 `dark` 回退分支；`<code>` 仅用于代码/文件名/命令，行内数学由无边框学术样式呈现（`span.m` 或 `note.js` 自动识别的 `code.is-math`）。
2. **禁止悬空符号与免检后门**：
   - `audit_notes.py` **严禁** `math-layout="inline"` 等跳过符号校验的后门，仅允许 `progressive`（公式下紧跟紧凑 `.where-line`，`monograph` 强制）与 `paired`（`#sec-math` 内前置 `.contract-box` + 1:1 紧邻三列变量表）。
   - 首个 `<h2>` 必须以 `1.` 或 `0.` 开头；`<details class="fold">` 默认闭合；`<img>` 须使用站内相对路径并带 `alt`；正文、SVG 与表格严禁出现 `$...$`、`_{...}`、`^{...}`、Markdown `**bold**`、中文感叹号 `！` 与营销自夸词（全站 0 豁免）。
3. **同量纲真实比例图表与紧凑 `.num`**：同一组条形图必须同单位、真实线性比例；`.num`（`white-space: nowrap`）仅用于 `< 26` 字符的紧凑数字单元格。

## 3. 提交前强制自动化门禁与发布闭环
每次新增或修改页面后，必须依次完成：
```bash
# 1) 全站静态审计、索引重建与空白检查
python3 scripts/audit_notes.py
python3 scripts/build_index.py
git diff --check

# 2) 校验 Skill 与 RoboLibrary 真源零漂移
diff -rq -x __pycache__ /home/liuhongji/workspace/RoboLibrary/.agents/skills/paper-deep-dive .agents/skills/paper-deep-dive
```
- **双视口视觉核验**：用 `fetch_paper.py pack-standalone` 打包待检页面并在桌面（`1040px`）与手机（`390px`）双视口下通过 `html_preview` + `read_file` 确认排版、SVG 与 MathML 无异常。
- **发布收口与回流**：完成核验后及时按主题提交并推送，避免页面长期滞留未提交状态；上线后在 RoboLibrary 执行 `.venv/bin/python -m robolibrary sync --only papers_local` 完成索引回流。
