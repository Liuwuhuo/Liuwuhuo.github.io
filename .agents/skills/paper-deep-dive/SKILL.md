---
name: paper-deep-dive
description: 面向机器人与 AI 工程师的深度论文解析与技术专题写作技能（Liuwuhuo.github.io 精读站专用，RoboLibrary 为真源）：坚持「由浅入深、由点到面、精准类比+具象例子、逐步引导出公式与源码」，统一支持五类文档原型——paper（论文「精华提炼 ↔ 深度解读」双版本）、monograph（教科书骨架×技术博客质感的深度专题）、survey（路线横评与生态选型）、codebase（开源框架源码剖析）与 fieldnote（工程排障复盘与技术随笔）。内置 fetch_paper.py 自动拉取 arXiv TeX/PDF/GitHub 源码与裁剪 WebP 原图，结合原生 MathML + 零悬空符号校验、闭环架构 SVG、Paper-vs-Code 审计与静态/双视口 QA 门禁。
---

# Paper & Technical Deep Dive（一手源 · 由浅入深 · 源码对账 · 五原型统一精读）

本技能是**一体双仓**中的下游精读规范（真源位于 `RoboLibrary/.agents/skills/paper-deep-dive/`，同步至 `Liuwuhuo.github.io/.agents/skills/paper-deep-dive/`）。当需要「精读某篇论文」「撰写技术专题（如滤波/优化/MPC/PPO/世界模型）」「横评技术路线」「剖析开源仓库源码」或「沉淀工程排障复盘」并发布至 `Liuwuhuo.github.io` 时，按本流程执行。

按需加载同目录参考规范（`<SKILL_DIR>` 为本 `SKILL.md` 所在目录）：
- **[references/archetypes.md](./references/archetypes.md)**：**五大文档原型（`paper` / `monograph` / `survey` / `codebase` / `fieldnote`）路由表**、**“教科书骨架 × 博客可读性”写作准则**与 `.code-wrap` 代码块规范。
- **[references/robotics-rl-lens.md](./references/robotics-rl-lens.md)**：六大具身子方向（Humanoid WBC & S0/S1/S2 / RL & Flow / MPC & QP / World Models / VLA / RUA & ROMA & WAM）必查参数清单、**Paper-vs-Code 交叉审计协议**与**四层证据边界规范**。

---

## Step 0 · 写作心法、读者校准与五原型路由

1. **核心表达心法（拒斥两极化：既不做降智科普，也绝不写成干瘪天书）**：
   - **目标读者**：具备微积分、线性代数、概率统计、控制/优化与 C++/Python 基础的机器人与 AI 工程师。
   - **保留顶尖技术博客与经典教科书的双重质感**：
     - **由浅入深、由点到面**：永远先从具体现象、工程痛点或一个摸得着的小例子切入，再一步步把问题推广到一般形式与 `ℝⁿ` 理论，**严禁开篇无铺垫空降公式墙或定理堆砌**；
     - **用精准类比和具象例子搭梯子**：鼓励使用贴合底层物理/系统机制的精准比喻与低维真实数字例子（先建立直觉，再“一点点引导出”公式与矩阵，让读者顺着问题链自己推导出结论）；
     - **禁的是廉价煽情与伪科普**：严禁“零基础/小白/从零读懂/魔法/震撼/硬核/见证奇迹”等营销自夸词与中文感叹号 `！`，也严禁把“贯穿实例 / 最小底座 / 工程落地”这类幕后大纲词直接印进章节标题。
   - **五条“去 AI 味、提文笔”硬准则（正文字字过关）**：
     1. **免责声明退回文末**：硬件型号、预热次数、离散采样步数、非真机声明等口径统一收口文末《复现与核验边界》，**正文严禁插入“脚本只检测了……”“这里的数字只用于手算”“一次试算不能保证……”等审稿防御句**；
     2. **禁括号叠罗汉**：单句括号 `≤ 1` 处且 `≤ 20` 字；正文引用仿真数字保留 2–3 位有效数字，高精度小数留给表格与脚本日志；
     3. **消灭电报体碎短句**：禁止连续 3 句以上无因果连词的短句堆砌，长句讲因果链、短句下判断刀，保留真实工程师写长文的呼吸感；
     4. **物理例子一贯到底**：导语引出的物理系统必须在公式与手算里从头用到尾，严禁中途换无量纲外壳再强行贴标签；
     5. **先点破“为什么必然如此”，再给“怎么算”**：先抛出核心矛盾或反直觉现象，让公式成为水到渠成的答案，而非机械解题步骤播报。
2. **选定 `<meta name="archetype" content="...">`**（详见 [references/archetypes.md](./references/archetypes.md)）：
   - `paper`：单篇（或两篇强演进）论文精读，支持 **精华提炼**（`notes/<cat>/<slug>.html`）与 **深度解读**（`notes/<cat>/<slug>-deep.html`）双版本一键互跳；
   - `monograph`：单点打穿的深度技术专题（如线性卡尔曼滤波、凸二次规划 `QP`、从 `LQR` 到 `MPC`、`PPO / rsl_rl`、世界模型），采用 `<body class="tech-doc">` + `<meta name="math-layout" content="progressive" />`，**由一个带量纲具体例子贯通到一般推导与实测代码**；
   - `survey`：赛道多方案横评、开源生态追踪与选型决策树；
   - `codebase`：开源求解器/仿真器/控制栈的架构、内存布局与热路径源码剖析；
   - `fieldnote`：真机排障复盘、Sim2Real 实验对比与工程随笔。

---

## Step 1 · 自动获取一手源（`fetch_paper.py`）

解析论文或开源项目时，严禁仅凭二手短摘要写作。用内置脚本一键拉取 **arXiv TeX 源码包（优先读 `merged_source.tex`）+ PDF + 项目主页 + 浅克隆官方 GitHub 仓库**（对含大体积 LFS 媒体的仓库可用 `git clone --depth 1 --filter=blob:none --no-checkout` 秒级读取源码）：

```bash
python3 "<SKILL_DIR>/scripts/fetch_paper.py" fetch \
  --input "<arxiv_id_or_url_or_homepage_or_local_pdf>" \
  --out "/tmp/paper-read/<slug>" \
  --clone-repo
```

- **阅读优先级**：① `merged_source.tex`（精确公式、符号、附录超参表） → ② `paper.pdf`（配合 `render-pages` + `read_file` 查看原图坐标轴/图例） → ③ `<out>/repo`（核实真实张量维数与未写入论文的工程 Trick） → ④ 项目主页。
- **同名缩写强制一手消歧**：遇到撞车缩写（如 Amazon-FAR 的 `Ora/ROMA` vs NTU S-Lab 的 `RoMA`）必须先核对源码仓、作者机构与 arXiv ID 并在文首显式消歧。
- **单篇 `paper` 聚焦原则**：单篇精读默认只深挖本文，定量对比直接提炼原论文自身 Main + Ablation 表的同基准数据（Apple-to-Apple）；多方案横向对比使用 `survey` 或 `monograph` 原型。

---

## Step 2 · 三遍精读、数值验算与源码对账

结合 [references/robotics-rl-lens.md](./references/robotics-rl-lens.md) 完成深度核查：
1. **核心矛盾与直觉阶梯**：抓准前人方法失效的具体物理/数值瓶颈与最小破局设计；跨方向内容先用「跨流派术语 ↔ 线性代数/控制直觉」建立映射，确保读者不用查词典就能顺畅跟进。
2. **完整方程、张量拆解与 Python 数值验算**：
   - 所有组合张量必须写出精确加法算式（如 `93 = 29 + 29 + 3 + 3 + 29`，严禁抛魔术数字）；
   - 凡包含手算数字算例（`.worked-box`）或实测曲线的页面，**落盘前必须先用 `python3` / `C++` 实跑验算**，确保每一个中间矩阵、逆矩阵、约束激活解与误差数字 100% 精确自洽。
3. **实验拐点、红方反证与 Paper-vs-Code 审计**：
   - 提取同基准对比表（标明 `↑`/`↓`、仅对 `< 26` 字符的紧凑数字单元格加 `.num`、最优值加 `.best`）；
   - 若存在开源仓库，核查入口配置、核心算子与训练/控制主循环，输出 **「源码走读导航表」** 与 **「Paper vs. Code Diff & 隐藏工程 Trick 表」**（标注 `@commit`）。

---

## Step 3 · 按需裁剪原论文高清真图（轻量 `.webp`）

针对手绘 SVG 无法替代的原论文视觉证据（如连续收敛曲线、多维误差分布、真机高动态连拍帧），精选 **2–4 张原图** 裁为轻量 `.webp`（单张 `30–70 KB`）：

```bash
# 1) 渲染候选 PDF 页为 PNG 并用 read_file 确认 bbox
python3 "<SKILL_DIR>/scripts/fetch_paper.py" render-pages \
  --pdf "/tmp/paper-read/<slug>/paper.pdf" --pages "2,6,8" --dpi 150 --out "/tmp/paper-read/<slug>/pages"

# 2) 按归一化坐标 x0,y0,x1,y1 裁剪并压成 .webp 落盘至站点 assets/figs/<slug>/
python3 "<SKILL_DIR>/scripts/fetch_paper.py" crop-pdf \
  --pdf "/tmp/paper-read/<slug>/paper.pdf" --page 6 --bbox "0.05,0.06,0.95,0.38" \
  --dpi 240 --out "<SITE_ROOT>/assets/figs/<slug>/fig3_scaling.webp"
```

- 裁剪后**必须用 `read_file` 检查 `.webp`**，确认标题、坐标轴、图例无截断；在 HTML 中使用相对路径 `<figure class="paper-fig"><img src="../../assets/figs/<slug>/xxx.webp" alt="..." loading="lazy" /><figcaption>...</figcaption></figure>` 嵌入（严禁 `/tmp/`、`file://` 或外链 URL，且必须带 `alt`）。

---

## Step 4 · 输出模式与站点组件规范

对话文本中**严禁输出原始 `$...$` / `$$...$$` / `_{...}` / `^{...}` LaTeX 源码**；行内符号统一使用清晰 Unicode（`τ`、`q̇`、`q̈`、`Jᵀ W J ⪰ 0`、`ΔU`、`ℝ`）。

### 模式 A · 对话内联紧凑卡片（`html_preview` → `html_render`）
用于对话内快速答复：遵循宿主主题 CSS 变量（`--card`、`--foreground`、`--muted-foreground`、`--border`、`--primary`），不设 `html`/`body` 背景色或 `vh` 高度。

### 模式 B · 静态精读站归档页（`<SITE_ROOT>/notes/<category>/<slug>.html`）
统一复用 `../../assets/note.css` 与 `../../assets/note.js`（**禁止页内内联 `<style>`、禁止外部 CDN**），`<head>` 包含带显式 `dark` 回退分支的防闪屏主题脚本与完整 `<meta>` 标签（`note-title`、`description`、`category`、`archetype`、`tags`、`date`、`arxiv`、`venue`）：

1. **论文双版本分层体系（`archetype="paper"`）**：
   - **精华提炼（`notes/<category>/<slug>.html`）**：高信噪比、由浅入深讲清核心问题与方法主干；扩展前作表、完整奖励/超参表、源码核验补遗及附加原图一律收进**默认闭合**的 `<details class="fold">`（严禁加 `open` 属性）。
   - **深度解读（`notes/<category>/<slug>-deep.html`）**：`<head>` 标注 `<meta name="edition" content="deep" />` 与 `<meta name="parent-note" content="notes/<category>/<slug>.html" />`（`build_index.py` 自动挂载至主页同一卡片底部 `深度解读 →` 按钮，两页顶栏双向互跳）；提供跨方向背景直觉与精准类比、低维数字算例（`.worked-box`）、张量内存条（`.mem-strip`）、原图精析与源码逐文件走读。
2. **专题 / 横评 / 源码 / 随笔单页体系（`monograph` / `survey` / `codebase` / `fieldnote`）**：按 [references/archetypes.md](./references/archetypes.md) 对应骨架组织，`monograph` 强制使用 `<body class="tech-doc">`（禁止首屏 `.kpi-grid`）与 `<meta name="math-layout" content="progressive" />`。
3. **一键打包单文件离线 HTML（用于离线分享或沙箱 `html_preview`）**：
   ```bash
   python3 "<SKILL_DIR>/scripts/fetch_paper.py" pack-standalone \
     --html "<SITE_ROOT>/notes/<category>/<slug>.html" \
     --out "/tmp/preview_<slug>.html"
   ```

### 核心视觉与公式门禁速查（对齐 `audit_notes.py` 0 豁免红线）
- **标题与目录**：首个 `<h2>` 必须以 `1.` 或 `0.` 开头；`<aside class="toc">` 全部 `#anchor` 有效；正文禁止残余 Markdown `**bold**`、原始 `$...$` / `_{...}` / `^{...}`、中文感叹号 `！` 与禁用营销词（`从零读懂 / 神来之笔 / 拍案叫绝 / 一文打通 / 零基础 / 小白 / 硬核 / 见证奇迹`）。
- **双轨公式零悬空规则（仅允许 `progressive` 或 `paired`）**：
  - `monograph` 强制 `math-layout="progressive"`：全篇至少 4 个 `.math-box`，每个公式块下方紧跟紧凑 `.where-line` 交代新符号与维度，100% 覆盖 `<mi>`；繁琐代数证明可放入默认闭合 `<details class="fold">`；
  - `paper`（及使用 `#sec-math` 的页面）采用 `math-layout="paired"`（默认）：`#sec-math` 内首个 `.math-box` 前放 `.contract-box`，此后严格 1:1 交替 `.math-box` → `.table-wrap`（含「维度 / 取值」列），100% 覆盖 `<mi>`。
- **工程级闭环 / 结构 SVG**：顶部配 `.diag-legend` 图例，虚线框划分子阶段，节点左对齐 + 大写等宽 Eyebrow（`.t-k` / `.t-h` / `.t-s`），标明频率、维度与耗时，箭头零穿框零穿字。
- **同量纲真实比例条形图**：同一面板 `.bar-row` 必须同单位、真实线性比例，标明评测基准口径。
- **红队失效边界与四层证据溯源**：至少 3–5 条带定量阈值或明确失效机理的真机/工程陷阱，并在页尾闭合 `<details class="fold">` 交代「论文实证 / 作者宣称 / 源码实证 / 审稿推论」边界。

---

## Step 5 · 强制静态门禁、双视口核验与 RoboLibrary 回流

每次新增或修改页面后，必须依次通过以下闭环方可提交或交付：

1. **全站零悬空符号审计 + 索引重建 + 空白检查**：
   ```bash
   python3 "<SITE_ROOT>/scripts/audit_notes.py"
   python3 "<SITE_ROOT>/scripts/build_index.py"
   git -C "<SITE_ROOT>" diff --check
   ```
2. **双视口渲染截图肉眼核查（`pack-standalone` → `html_preview` → `read_file`）**：
   - 先用 `pack-standalone` 打包待检页面至 `/tmp/preview_<slug>.html`，在桌面（`1040px`）与手机（`390px`）双视口下调用 `html_preview` 并用 `read_file` 检视截图：确认控制台零报错、SVG 无越界穿字、MathML 矩阵/分式完整、`.code-block` 与表格无挤压、移动端自适应正常，核验完毕清理 `/tmp/preview_*.html`。
3. **回流索引至 RoboLibrary**：新页面归档至 `Liuwuhuo.github.io` 后，在 RoboLibrary 执行 `.venv/bin/python -m robolibrary sync --only papers_local`，确保双仓检索一致。
