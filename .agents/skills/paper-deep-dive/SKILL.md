---
name: paper-deep-dive
description: 面向机器人与 AI 工程师的硬核论文解析与技术专题写作技能：统一支持五类文档原型——paper（论文「精华提炼 ↔ 深度解读」双版本）、monograph（跨方向深度技术专题，含一例贯通数值推演）、survey（路线横评与生态选型）、codebase（开源框架源码剖析）与 fieldnote（工程排障复盘与技术随笔）。内置 fetch_paper.py 自动拉取 arXiv TeX/PDF/GitHub 源码与裁剪 WebP 原图，结合原生 MathML + 1:1 零悬空变量表、闭环架构 SVG、Paper-vs-Code 审计与静态/双视口 QA 门禁。
---

# Paper & Technical Deep Dive（一手源 · 源码对账 · 五原型统一技术写作）

当用户要求「解析某篇论文」「撰写某方向技术专题（如 QP/MPC/世界模型）」「横评技术路线」「剖析开源仓库源码」或「沉淀工程排障随笔」时，按本流程执行，确保**一手 TeX/PDF/源码有据可查、跨领域黑话数学同构祛魅、公式符号 100% 零悬空、界面极简整洁**。

按需加载同目录参考规范（`<SKILL_DIR>` 为本 `SKILL.md` 所在目录）：
- **[references/archetypes.md](./references/archetypes.md)**：**五大文档原型（`paper` / `monograph` / `survey` / `codebase` / `fieldnote`）路由表**、**机器人工程师读者画像准则**与 `.code-wrap` 代码块规范。
- **[references/robotics-rl-lens.md](./references/robotics-rl-lens.md)**：五大具身子方向（Humanoid WBC / RL & Flow / MPC & QP / World Models / VLA）必查参数清单、**Paper-vs-Code 交叉审计协议**与**四层证据边界规范**。

---

## Step 0 · 读者校准与五原型路由（Archetype Routing）

1. **默认读者画像**：**具备微积分、线性代数、控制论/优化与代码基础的机器人/AI 工程师**（不做零数学降智科普，严禁使用“零基础/小白”标签；用**数学/系统同构映射表**消除跨方向黑话壁垒，用**低维真实数字矩阵算例**打通全链路直觉，并算清复杂度、内存布局与端侧毫秒级预算）。
2. **选定 `<meta name="archetype" content="...">`**（详见 [references/archetypes.md](./references/archetypes.md)）：
   - `paper`：单篇（或两篇强演进）论文解析，支持 **精华提炼**（`notes/<cat>/<slug>.html`）与 **深度解读**（`notes/<cat>/<slug>-deep.html`）双版本一键互跳；
   - `monograph`：跨方向硬核技术专题（如实时最优化 `QP / SQP / MPC / WQP / HPIPM`、世界模型、量子计算），**必须包含一个从上到下一竿子捅到底的数值验证实例**；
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
- **单篇 `paper` 聚焦原则**：单篇精读默认只深挖本文，定量对比直接提炼原论文自身 Main + Ablation 表的同基准数据（Apple-to-Apple）；多方案横向对比使用 `survey` 或 `monograph` 原型。

---

## Step 2 · 三遍精读、数值验算与源码对账

结合 [references/robotics-rl-lens.md](./references/robotics-rl-lens.md) 完成深度核查：
1. **核心矛盾与机制同构**：抓准前人方法失效的具体物理/数值瓶颈与最小破局设计；跨方向专题先建立「跨流派黑话 ↔ 线性代数/控制语义」对照字典。
2. **完整方程、张量拆解与 Python 数值验算**：
   - 所有组合张量必须写出精确加法算式（如 `93 = 29 + 29 + 3 + 3 + 29`，严禁抛魔术数字）；
   - 凡包含手算数字算例（`.worked-box`）的页面，**落盘前必须先用 `python3 -c` 实跑矩阵/方程验算**，确保每一个中间矩阵、逆矩阵、约束激活解与误差数字 100% 精确自洽。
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

- 裁剪后**必须用 `read_file` 检查 `.webp`**，确认标题、坐标轴、图例无截断；在 HTML 中使用 `<figure class="paper-fig"><img src="../../assets/figs/<slug>/xxx.webp" alt="..." loading="lazy" /><figcaption>...</figcaption></figure>` 嵌入。

---

## Step 4 · 输出模式与站点组件规范

对话文本中**严禁输出原始 `$...$` / `$$...$$` / `_{...}` / `^{...}` LaTeX 源码**；行内符号统一使用清晰 Unicode（`τ`、`q̇`、`q̈`、`Jᵀ W J ⪰ 0`、`ΔU`、`ℝ`）。

### 模式 A · 对话内联紧凑卡片（`html_preview` → `html_render`）
用于对话内快速答复：遵循宿主主题 CSS 变量（`--card`、`--foreground`、`--muted-foreground`、`--border`、`--primary`），不设 `html`/`body` 背景色或 `vh` 高度。

### 模式 B · 静态精读站归档页（`<SITE_ROOT>/notes/<category>/<slug>.html`）
统一复用 `../../assets/note.css` 与 `../../assets/note.js`（**禁止页内内联 `<style>`**），`<head>` 包含防闪屏主题脚本与完整 `<meta>` 标签（`note-title`、`description`、`category`、`archetype`、`tags`、`date`、`arxiv`、`venue`）：

1. **论文双版本分层体系（`archetype="paper"`）**：
   - **精华提炼（`notes/<category>/<slug>.html`）**：高信噪比、主线极简清爽；扩展前作表、完整奖励/超参表、源码核验补遗及附加原图一律收进**默认闭合**的 `<details class="fold">`。
   - **深度解读（`notes/<category>/<slug>-deep.html`）**：`<head>` 标注 `<meta name="edition" content="deep" />` 与 `<meta name="parent-note" content="notes/<category>/<slug>.html" />`（`build_index.py` 自动挂载至主页同一卡片底部 `深度解读 →` 按钮，两页顶栏 `深度解读 →` / `← 切换至精华提炼` 双向互跳）；提供跨方向背景机制映射、低维数字算例（`.worked-box`）、张量内存条（`.mem-strip`）、原图精析与源码逐文件走读。
2. **专题 / 横评 / 源码 / 随笔单页体系（`monograph` / `survey` / `codebase` / `fieldnote`）**：按 [references/archetypes.md](./references/archetypes.md) 对应章节骨架组织，主页卡片自动渲染类型专属入口按钮。
3. **一键打包单文件离线 HTML（用于离线分享或沙箱 `html_preview`）**：
   ```bash
   python3 "<SKILL_DIR>/scripts/fetch_paper.py" pack-standalone \
     --html "<SITE_ROOT>/notes/<category>/<slug>.html" \
     --out "/tmp/preview_<slug>.html"
   ```

### 核心视觉与公式防复发铁律
- **工程级闭环 / 结构 SVG**：顶部配 `.diag-legend` 图例，虚线框划分子阶段，节点采用左对齐 + 大写等宽 Eyebrow（`.t-k` / `.t-h` / `.t-s`），标明频率、维度与耗时，箭头零穿框零穿字。
- **前置契约 + 1:1 零悬空变量表**：凡包含 `#sec-math` 的页面（`paper` 与 `monograph` 强制必选），首个 `.math-box` 前必须放置 `.contract-box`；`#sec-math` 内每个 `.math-box` 前配 `.eq-bridge`，下方**必须立即紧跟**一张含「维度 / 取值」列的 `.table-wrap` 三列变量表，100% 覆盖该公式块全部 `<mi>` 符号，递归式写明初值/终端边界。
- **同量纲真实比例条形图**：同一面板 `.bar-row` 必须同单位、真实线性比例，标明评测基准口径。
- **红队失效边界与四层证据溯源**：至少 3–5 条带定量阈值或明确失效机理的真机/工程陷阱，并在页尾闭合 `<details class="fold">` 交代「论文实证 / 作者宣称 / 源码实证 / 审稿推论」边界。

---

## Step 5 · 强制静态门禁与双视口视觉核验（Mandatory QA Gate）

每次新增或修改页面后，必须依次通过以下门禁方可提交或交付：

1. **全站零悬空符号审计 + 索引重建 + 空白检查**：
   ```bash
   python3 "<SITE_ROOT>/scripts/audit_notes.py"
   python3 "<SITE_ROOT>/scripts/build_index.py"
   git -C "<SITE_ROOT>" diff --check
   ```
2. **双视口渲染截图肉眼核查（`pack-standalone` → `html_preview` → `read_file`）**：
   - 先用 `pack-standalone` 打包待检页面至 `/tmp/preview_<slug>.html`，在桌面（`1040px`）与手机（`390px`）双视口下调用 `html_preview` 并用 `read_file` 检视截图：确认控制台零报错、SVG 无越界穿字、MathML 矩阵/分式完整、`.code-block` 与表格无挤压、移动端自适应正常，核验完毕清理 `/tmp/preview_*.html`。
