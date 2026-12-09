# Five Technical Content Archetypes & Robotics Engineer Persona

本规范定义 `paper-deep-dive` 统一支持的 **5 类硬核技术文档原型（Archetypes）** 与 **面向机器人/AI 工程师的表达准则**。无论撰写哪一类原型，页面均统一复用 `assets/note.css` 与 `assets/note.js`（零内联 `<style>`），并在 `<head>` 中声明 `<meta name="archetype" content="<archetype>" />`。

---

## 1. 默认读者画像：具备数理与代码功底的机器人 / AI 工程师

- **前置假设**：读者已掌握微积分、线性代数（SVD / Cholesky / 零空间投影 / 特征值）、常微分方程离散化、概率统计、基础控制论（PD / 状态空间）以及 C++ / Python / PyTorch 工程开发。
- **三不原则与四大可读硬核准则（Low Floor, High Ceiling — 既拒斥廉价科普，也拒斥开篇公式墙）**：
  1. **问题与实测图先行，严禁把“符号总表”和“多行推导墙”堵在第一屏**：绝不在开篇摆 `SO(3)/S₊ⁿ` 符号约定框或多行闭式系数天书。每一节遵循四拍节奏：**① 具体工程故障与最朴素做法为何翻车（平实白话） → ② 直接先放实测曲线图（如真实 Bode 图/蒙特卡洛收敛图）或几何直观图看图说话 → ③ 正文主干最多只留 1 个一眼看穿物理结构的极简核心式 → ④ 将繁琐的闭式系数展开、矩阵求逆引理、李群分块对消证明与 100+ 行完整实现代码收进紧贴下方的闭合 `<details class="fold">` 抽屉**，做到“主干顺滑一气读完，深究点开一字不漏”。
  2. **去营销腔与去海报化（`body.tech-doc` 极简研究长文模式）**：硬核技术专题推荐使用 `<body class="tech-doc">` + `<meta name="math-layout" content="inline" />`——无首屏 4 宫格 KPI 海报卡、无五彩胶囊堆、无外层灰卡片框、正文严格 **0 个感叹号（`！`）** 且禁用夸张拟人修辞（用冷静平实的同行白板对话语态替代一惊一乍的公众号腔）。
  3. **本机实跑数据曲线替代空泛玩具估算**：凡涉及频响折中、估计器收敛一致性或求解器延迟，优先在本机用 `numpy / scipy` 实跑仿真与计时，输出精确的数据驱动矢量曲线与 `Mean / p50 / p99` 实测表。
  4. **算力、内存与数值鲁棒性硬账本**：显式交代浮点陷阱与工程保护（如串联 `DF-II-T` 防 `float32` 极点溢出、Joseph 平方和保正定、马氏距离 `χ²` 门控抗离群点、环形缓冲对齐乱序传感器时间戳）。

---

## 2. 五大文档原型（`<meta name="archetype">`）路由与骨架

| Archetype 值 | 适用场景 | 主页按钮文案 | `#sec-math` 门禁 | 推荐章节骨架 |
| --- | --- | --- | --- | --- |
| `paper` | 单篇（或 2 篇强关联前作演进）论文精读，支持 **精华提炼**（`<slug>.html`）与 **深度解读**（`<slug>-deep.html`）双版本配对 | `精华提炼 →` + `深度解读 (Xm) →` | **强制必选**（前置 `.contract-box` + 1:1 紧邻变量表） | **精华提炼**：核心破局点 → 闭环架构 SVG → 坐标系契约 + 编号公式/变量表 → 同基准定量图表 → 红队反证（扩展表收进闭合 `<details class="fold">`）<br/>**深度解读**：前置背景与机制映射 → 低维手算算例（`.worked-box`） → 完整方程逐步推导 → 裁剪原图精析（`.paper-fig`） → Paper-vs-Code 源码走读 |
| `monograph` | 跨方向硬核技术专题（如数值最优化 `QP/MPC/SQP/WQP/HPIPM`、世界模型全景、量子计算内核） | `阅读专题 →` | **强制必选**（前置 `.contract-box` + 1:1 紧邻变量表） | 全局坐标与黑话同构字典（Rosetta Stone + 全栈架构 SVG） → 演进脉络与方法分类学（结构对比 SVG） → 核心基石方程链（`#sec-math`） → **从上到下一竿子捅到底的完整数字实例** → 求解器/技术栈选型矩阵与最小代码模板（`.code-wrap`） → 真机排障红队手册 |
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
