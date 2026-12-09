# Five Technical Content Archetypes & Robotics Engineer Persona

本规范定义 `paper-deep-dive` 统一支持的 **5 类硬核技术文档原型（Archetypes）** 与 **面向机器人/AI 工程师的表达准则**。无论撰写哪一类原型，页面均统一复用 `assets/note.css` 与 `assets/note.js`（零内联 `<style>`），并在 `<head>` 中声明 `<meta name="archetype" content="<archetype>" />`。

---

## 1. 默认读者画像：具备数理与代码功底的机器人 / AI 工程师

- **前置假设**：读者已掌握微积分、线性代数（SVD / Cholesky / 零空间投影 / 特征值）、常微分方程离散化、概率统计、基础控制论（PD / 状态空间）以及 C++ / Python / PyTorch 工程开发。
- **三不原则与五大可读硬核准则（Low Floor, High Ceiling — 既拒斥廉价科普，也拒斥无铺垫空降公式墙）**：
  1. **单篇聚焦铁律（One Monograph, One Core Mechanism）**：严禁把十几种算法硬塞进同一篇造成“百科综述病”；大方向按模块化系列拆卷（基石卷 → 进阶扩展卷），单篇只把一个核心机制从物理直觉到完整定理再到 C++ 工程落地彻底打穿。
  2. **五段式专著章节叙事（隐式骨架原则：严禁把元结构词写进标题）**：技术专题（`monograph`）在背后遵循工科专著的五部分推进逻辑——**① 问题背景与可折叠数学预备（~10%，自然切入问题演进，将本章必用的 2–3 条预备数学工具收进可按需展开的折叠块） → ② 具体物理问题建模（~13%，自然引入一个带真实量纲的 2–3 维具体系统） → ③ 机制解析（~30%，在具体系统的矩阵与曲线上拆解耦合与边界） → ④ 一般系统的完整推导（~30%，沿用同一套符号升维至 `ℝⁿ`，正文主干不跳步完成证明） → ⑤ 数值实现与方法拓展（~17%，浮点稳定性、编译级基准与拓展谱系）**。**铁律**：五段式仅作隐式叙事脉络，**严禁在文章标题、导语或 `<h2>/<h3>` 标题中照搬“背景底座 / 贯穿实例 / 硬核剖析 / 工程落地 / 五段式”等元标签或“硬核 / 震撼 / 见证奇迹”等自夸词**，所有标题必须采用贴合具体学科内容的自然专业命名，段落衔接自然连贯、不打破第四面墙。
  3. **去营销腔与渐进式紧凑符号契约（`body.tech-doc` + `math-layout="progressive"`）**：技术专题统一使用 `<body class="tech-doc">` + `<meta name="math-layout" content="progressive" />`——无首屏 4 宫格 KPI 海报卡、正文严格 **0 个感叹号（`！`）**、禁用科普营销词；每个 `.math-box` 下方配紧凑 `.where-line` 行内符号与维度说明（拒绝用半屏巨型三列表截断推导视线，同时由 `audit_notes.py` 强制执行 100% 符号零悬空校验）。
  4. **本机实跑数据曲线与编译级基准替代空泛玩具估算**：凡涉及频响折中、估计器收敛一致性或求解器延迟，优先在本机用 `C++17 (-O3)` 与 `numpy / scipy` 实跑仿真与计时，输出精确的数据驱动矢量曲线与 `Mean / p50 / p99` 实测表。
  5. **算力、内存与数值鲁棒性硬账本**：显式交代浮点陷阱与工程保护（如串联 `DF-II-T` 防 `float32` 极点溢出、Joseph 平方和保正定、马氏距离 `χ²` 门控抗离群点、环形缓冲对齐乱序传感器时间戳）。

---

## 2. 五大文档原型（`<meta name="archetype">`）路由与骨架

| Archetype 值 | 适用场景 | 主页按钮文案 | `#sec-math` 门禁 | 推荐章节骨架 |
| --- | --- | --- | --- | --- |
| `paper` | 单篇（或 2 篇强关联前作演进）论文精读，支持 **精华提炼**（`<slug>.html`）与 **深度解读**（`<slug>-deep.html`）双版本配对 | `精华提炼 →` + `深度解读 (Xm) →` | **强制必选**（前置 `.contract-box` + 1:1 紧邻变量表） | **精华提炼**：核心破局点 → 闭环架构 SVG → 坐标系契约 + 编号公式/变量表 → 同基准定量图表 → 红队反证（扩展表收进闭合 `<details class="fold">`）<br/>**深度解读**：前置背景与机制映射 → 低维手算算例（`.worked-box`） → 完整方程逐步推导 → 裁剪原图精析（`.paper-fig`） → Paper-vs-Code 源码走读 |
| `monograph` | 单点打穿的硬核技术专著章节（如线性卡尔曼滤波、凸二次规划 `QP`、从 `LQR` 到 `MPC`、李群 `InEKF`） | `阅读专题 →` | **强制必选**（推荐 `math-layout="progressive"` 渐进零悬空校验，或 `#sec-math` 1:1 校验） | **五段式专著骨架**：§1 背景脉络与最小数学底座（零闲置引理，配直跳 §2 锚点与折叠预备证明） → §2 贯穿基准实例定义（带量纲低维靶子） → §3 结合实例的硬核机制剖析（矩阵内部耦合与实测图） → **§4 完整的理论推导（同一套符号升维 `ℝⁿ`，正文主干不跳步严格证明）** → §5 工程实现、应用与拓展路线（真机防坑 + 编译级代码 + 精炼拓展版图） |
| `survey` | 某细分赛道的路线横评、开源生态谱系与技术选型指南（如人形运动跟踪×世界模型横评、Awesome 生态追踪） | `查看横评 →` | 按需可选（若含 `#sec-math` 则同样执行 1:1 变量表校验） | 赛道核心矛盾与代际演进 SVG → 技术流派分类坐标 → 多维度 Apple-to-Apple 横评大表与同量纲条形图 → 硬件/数据/开源成熟度审计 → 工程选型决策树与未解死穴 |
| `codebase` | 开源框架、求解器或机器人软件栈的源码深度剖析（如 `HPIPM`、`acados`、`IsaacLab`、`GR00T-WBC`、`Pinocchio`） | `源码剖析 →` | 按需可选（若含核心算子 `#sec-math` 则执行 1:1 校验） | 系统分层与线程/进程通信架构 SVG → 核心数据结构与内存布局（`.mem-strip`） → 热路径调用链与源码逐文件导航表（标注 `@commit`） → 关键算子代码切片（`pre.code-block`）与性能优化 Trick → 二次开发扩展点与常见踩坑 |
| `fieldnote` | 真机部署排障复盘、Sim2Real 调参实验笔记、架构权衡随笔 | `阅读随笔 →` | 按需可选（若含 `#sec-math` 则执行 1:1 校验） | 故障现象/工程命题与环境基线 → 信号链路与复现定位 → 根因数学/物理机制剖析 → 修复前后 Diff（`.diff-del` / `.diff-add`）与实测指标对比 → 可复用检查清单（Checklist） |

---

## 3. 代码块与 Diff 标准组件（`assets/note.css` 原生支持）

在 `monograph`、`codebase`、`fieldnote` 及 `paper` 深度解读中展示多行工程代码或补丁时，统一使用以下零外部依赖 HTML 结构（注意代码标识符避免写成 `_{...}` 或 `^{...}` 以免触发残余 LaTeX 静态门禁）：

```html
<div class="code-wrap">
  <div class="code-head">
    <span>acados_nmpc_rti.py · Gauss-Newton + Partial Condensing HPIPM</span>
    <span>Python / acados</span>
  </div>
  <pre class="code-block"><code>ocp.solver_options.qp_solver = "PARTIAL_CONDENSING_HPIPM"
ocp.solver_options.qp_solver_cond_N = 5
ocp.solver_options.hessian_approx = "GAUSS_NEWTON"
ocp.solver_options.nlp_solver_type = "SQP_RTI"</code></pre>
</div>
```
