---
name: paper-deep-dive
description: 深度解析机器人/强化学习/具身智能/控制/VLA/世界模型论文与开源项目：通过 fetch_paper.py 自动拉取 arXiv TeX 源码 + PDF + 开源仓库并裁剪高清原图（轻量 WebP），结合三遍精读法、前置坐标系契约、原生 MathML 公式 + 1:1 零悬空变量表、工程闭环 SVG、Paper-vs-Code 交叉审计与红队量化点评，支持对话内紧凑卡片（模式 A）及 Liuwuhuo.github.io「专家速查版 ↔ 零基础全栈精讲版」双版本归档（模式 B，可一键打包离线单文件）。
---

# Paper Deep Dive（一手源 · 源码对账 · 可视化论文深度解析）

当用户要求「解析 / 详细阐述 / 拆解 / 精读某篇论文或算法方案」时，严格按本五步流程执行，确保**一手 TeX/PDF/源码有据可查、逻辑链路闭环、公式符号 100% 零悬空、界面极简整洁**，并无缝沉淀至个人精读站（`Liuwuhuo.github.io`）与本地知识库（`RoboLibrary`）。

按需查阅同目录配套领域透镜：
- **[references/robotics-rl-lens.md](./references/robotics-rl-lens.md)**：五大具身子方向（Humanoid WBC / RL & Flow / MPC & QP / World Models / VLA）必查参数清单、**Paper-vs-Code 交叉审计表**与**四层证据边界规范**。

---

## Step 1 · 自动获取全部一手源（`fetch_paper.py`）

严禁仅凭二手短摘要写作。先检索本地 `RoboLibrary` 缓存，并用内置工具一键拉取 **arXiv TeX 源码包（优先读 `merged_source.tex`，公式与附录表格 100% 零乱码）+ PDF + 项目主页 + 浅克隆官方 GitHub 仓库**：

```bash
python3 /home/liuhongji/workspace/RoboLibrary/.agents/skills/paper-deep-dive/scripts/fetch_paper.py fetch \
  --input "<arxiv_id_or_url_or_homepage_or_local_pdf>" \
  --out "/tmp/paper-read/<slug>" \
  --clone-repo
```

- **阅读优先级**：① `merged_source.tex`（精确公式、符号、附录超参表） → ② `paper.pdf`（配合 `render-pages` + `read_file` 肉眼看原图坐标轴/图例） → ③ `<out>/repo`（核实真实张量维数与未写入论文的工程 Trick） → ④ 项目主页（真机演示任务与附加说明）。
- **聚焦单篇，不强拉外部论文凑横评**：默认单篇精读只深挖本文，**性能与消融对比直接提炼原论文自身 Main + Ablation 表的同基准数据（Apple-to-Apple）**；仅当用户显式点名对比 2–3 篇紧密关联工作时才做双篇对决，严禁 10+ 篇浅层点名综述。

---

## Step 2 · 三遍精读与源码对账（Three-Pass Reading）

结合 [references/robotics-rl-lens.md](./references/robotics-rl-lens.md) 对应子透镜完成三遍核查：
1. **第一遍（核心矛盾与最小增量）**：抓准前人方法失效的具体物理/数学瓶颈与本文的最小核心破局设计；如需交代前作脉络，仅提炼 4–6 行前作机制定位小表放入闭合折叠块，禁止写文献综述流水账。
2. **第二遍（方法、完整方程与张量拆解）**：通读正文与全部附录，提取所有真实编号方程；**所有组合张量必须写出精确加法算式**（如 `93 = 29 + 29 + 3 + 3 + 29`、`2,135 = 930 + 64 + 1,140 + 1`，严禁抛魔术数字）；量化训练算力（`GPU-h`）与端侧单步延迟（`ms` + 硬件型号）。
3. **第三遍（实验拐点、红方反证与 Paper-vs-Code 审计）**：
   - 提取同基准对比表（标明 `↑`/`↓`、`.num` 等宽对齐、`.best` 高亮）；
   - 若 `<out>/repo` 存在，核查入口配置、环境观测/奖励与训练器，整理 **「源码走读地图」** 与 **「Paper vs. Code Diff & 隐藏工程 Trick 表」**（注明仓库 `@commit`）；未公开的超参或代码缺口一律显式标注“原文未披露 / 未开源”，严禁臆造。

---

## Step 3 · 精选并裁剪关键原论文真图（轻量 `.webp`）

针对手绘 SVG 无法替代的原论文视觉证据（如连续训练收敛曲线、多维误差分布图、真机高动态动作连拍帧），按需精选 **2–4 张高信息量原图** 裁出并压缩为轻量 `.webp`（单张通常 `30–70 KB`，避免 Base64 撑爆 Git 仓库）：

```bash
# 1) 渲染候选 PDF 页为 PNG，用 read_file 肉眼确认原图精确位置
python3 /home/liuhongji/workspace/RoboLibrary/.agents/skills/paper-deep-dive/scripts/fetch_paper.py render-pages \
  --pdf "/tmp/paper-read/<slug>/paper.pdf" --pages "2,6,8" --dpi 150 --out "/tmp/paper-read/<slug>/pages"

# 2) 按归一化坐标 x0,y0,x1,y1 裁剪并压成轻量 .webp 落盘至 github.io 静态资源目录
python3 /home/liuhongji/workspace/RoboLibrary/.agents/skills/paper-deep-dive/scripts/fetch_paper.py crop-pdf \
  --pdf "/tmp/paper-read/<slug>/paper.pdf" --page 6 --bbox "0.05,0.06,0.95,0.38" \
  --dpi 240 --out "/home/liuhongji/workspace/Liuwuhuo.github.io/assets/figs/<slug>/fig3_scaling.webp"
```

- 裁剪后**必须用 `read_file` 打开 `.webp` 核查**：确认标题、坐标轴、图例完整无截断。
- 在笔记中使用 `<figure class="paper-fig"><img src="../../assets/figs/<slug>/xxx.webp" alt="..." loading="lazy" /><figcaption>...</figcaption></figure>` 紧贴对应分析段落（速查版若为保持首屏极简，可将原图组收纳进默认闭合的 `<details class="fold">`，零基础全栈精讲版直接图文并茂展示）。

---

## Step 4 · 双模式与双版本输出规范

对话文本中**严禁直接输出原始 `$...$` / `$$...$$` LaTeX 源码**；行内简单符号使用规范 Unicode（`τ`、`q̇`、`q̈`、`J_b(q)ᵀ F`、`≤`、`ℝ¹⁰`）。

### 模式 A · 对话内联紧凑卡片（`html_preview` → `html_render`）
默认用于对话快速答复：遵循 T3 Code `html_render` 约束（使用 `:root` 主题变量 `--card`、`--foreground`、`--muted-foreground`、`--border`、`--primary`、`--chart-1..6`，不设 `html`/`body` 背景色、外边框、横幅或 `vh`/`height:100%`），包含下述五大核心模块。

### 模式 B · `Liuwuhuo.github.io` 精读归档页（支持双版本配对 + 一键离线打包）
统一复用 `../../assets/note.css` 与 `../../assets/note.js`（**禁止页内重复内联 `<style>`**），`<head>` 含防闪屏（anti-FOUC）主题初始化脚本与标准 `<meta>` 标签（`note-title`、`description`、`category`、`tags`、`date`、`arxiv`、`venue`）：

1. **专家速查版（`notes/<category>/<slug>.html`）**：保持主界面极简清爽——主线仅放核心矛盾、工程闭环 SVG、前置契约 + 1:1 公式/变量表、同基准定量图表与红队点评；前作谱系表（`Table 1` 级 4–6 行）、完整奖励/超参表、Paper-vs-Code 补遗及附加原图一律收进**默认闭合**的 `<details class="fold">`。
2. **零基础全栈精讲版（`notes/<category>/<slug>-deep.html`，当用户要求超详细/小白可读/完整工程拆解时配对生成）**：
   - `<head>` 额外添加 `<meta name="edition" content="deep" />` 与 `<meta name="parent-note" content="notes/<category>/<slug>.html" />`（`build_index.py` 自动挂载至主页同一张卡片底部 `零基础精讲 →` 按钮，两页顶栏一键互跳，不污染主页卡片数）；
   - 包含第 0 章零基础前置背景地图（欠驱动物理、PD 控制直觉、参考系 SVG 图解）、具象类比框（`.intuition-box`）、带真实数字的手算玩具算例（`.worked-box`）、张量内存布局条（`.mem-strip`）、嵌入裁剪原图（`.paper-fig`）与源码逐文件走读表。
3. **一键打包单文件离线报告（按需导出）**：若用户需要单独发给他人一个 100% 自包含的单文件 `.html`（内联 CSS/JS 与全部图片 Base64），运行：
   ```bash
   python3 /home/liuhongji/workspace/RoboLibrary/.agents/skills/paper-deep-dive/scripts/fetch_paper.py pack-standalone \
     --html "/home/liuhongji/workspace/Liuwuhuo.github.io/notes/<category>/<slug>.html" \
     --out "/tmp/<slug>_standalone.html"
   ```

### 五大核心内容模块要求（模式 A 与模式 B 共用）
- **模块 1 · 工程级闭环架构图（内联 SVG）**：顶部配 3–4 色 `.diag-legend` 图例，虚线框划分子阶段，节点采用左对齐 + 大写等宽 Eyebrow 标签（`.t-k` / `.t-h` / `.t-s`），标明控制频率、张量维数、单步耗时，并画出完整状态反馈/训练梯度闭环（箭头严禁穿框穿字）。
- **模块 2 · 前置坐标系与状态契约（`.contract-box`）**：在 `#sec-math` 首个公式前标明自由度、控制频率层级、参考坐标系（世界系 / 航向系 / 骨盆局部系）、组合张量加法拆解及参数符号分工。
- **模块 3 · 原文真实编号 MathML 公式 + 1:1 紧邻三列变量表（零悬空铁律）**：`#sec-math` 内每个 `.math-box` 前配一句话式间因果衔接（`.eq-bridge`），下方**必须立即紧跟**一张 `.table-wrap` 三列变量表（`变量 MathML | 维度 / 取值 | 物理含义与设计要点`），100% 覆盖该块全部符号，递归式写明初值/终端边界；正文、SVG 与表格严禁残留 `$...$`、`_{...}`、`^{...}`。
- **模块 4 · 原文同基准定量表与同量纲真实比例条形图**：同一面板条形图必须同单位、真实线性比例，严禁混排不同量纲或手绘假曲线。
- **模块 5 · 红队量化反证与四层证据边界（联动 `PROMPT.md` P6）**：至少 3 条带真实数字或明确失效边界的硬伤，并在页尾闭合折叠块按「论文实证 / 作者宣称 / 源码实证 / 审稿推论」交代核验边界。

---

## Step 5 · 强制静态门禁与双视口视觉核验（Mandatory QA Gate）

每次新增或修改页面后，必须依次通过以下全部门禁方可交付或推送：

1. **全站零悬空符号与静态门禁 + 索引更新**：
   ```bash
   python3 /home/liuhongji/workspace/Liuwuhuo.github.io/scripts/audit_notes.py
   python3 /home/liuhongji/workspace/Liuwuhuo.github.io/scripts/build_index.py
   git -C /home/liuhongji/workspace/Liuwuhuo.github.io diff --check
   ```
2. **双视口渲染截图肉眼核查（`html_preview` + `read_file`）**：
   - 独立页必须完成桌面（`1040px`）与手机（`390px`）双视口预览并用 `read_file` 检查截图：确认控制台零报错、SVG 无越界穿字、MathML 矩阵/分式完整、嵌入 `.webp` 原图清晰无裁切、窄屏顶栏与宽表横向滚动正常；
   - 对话内联卡片（模式 A）严格使用 `html_preview` 返回的 `contentHeight` 调用 `html_render`，且不在聊天文字中重复复述卡片内容。
