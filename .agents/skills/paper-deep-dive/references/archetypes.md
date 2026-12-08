# Five Technical Content Archetypes & Robotics Engineer Persona

本规范定义 `paper-deep-dive` 统一支持的 **5 类硬核技术文档原型（Archetypes）** 与 **面向机器人/AI 工程师的表达准则**。无论撰写哪一类原型，页面均统一复用 `assets/note.css` 与 `assets/note.js`（零内联 `<style>`），并在 `<head>` 中声明 `<meta name="archetype" content="<archetype>" />`。

---

## 1. 默认读者画像：具备数理与代码功底的机器人 / AI 工程师

- **前置假设**：读者已掌握微积分、线性代数（SVD / Cholesky / 零空间投影 / 特征值）、常微分方程离散化、概率统计、基础控制论（PD / 状态空间）以及 C++ / Python / PyTorch 工程开发。
- **三不原则与三大增效手段**：
  1. **祛魅跨子领域黑话，但不降智成零数学科普**：不要花篇幅解释什么是矩阵乘法或导数；而是用**同构映射表（Rosetta Stone）**把新领域的术语瞬间锚定到工程师熟悉的线性代数、优化或系统概念上（如把 `Condensing` 映射为“用线性状态转移方程消去中间状态 `Δx_k` 后的 Schur 补降维”）。
  2. **低维数字矩阵算例（Minimal Numerical Walkthrough）**：对关键算子或跨层链路（如 `2×2` `DenseQP` 状态凝聚、`WQP vs HQP` 零空间力矩分配、3 状态后继特征不动点、FSQ 直通梯度），用一组真实数字算到底，检验边界激活与量纲耦合。
  3. **算力、内存与实时性硬账本**：始终显式交代维度加法算式（如 `93 = 29+29+3+3+29`）、渐近复杂度（`O(N n_x³)` vs `O(N³ n_u³)`）、缓存/分解复用机制（如 `BLASFEO` L1/L2 Panel、单次 `LDLᵀ` 复用）以及端侧耗时预算（`< 1 ms` @ 1 kHz）。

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
