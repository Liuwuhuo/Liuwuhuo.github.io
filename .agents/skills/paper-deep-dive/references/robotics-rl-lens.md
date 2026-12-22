# Robotics / RL / Control / VLA / World-Model / RUA-WAM Domain Lens & Code Audit

在执行 `paper-deep-dive` 三遍精读（Step 2）与撰写精读页时，按论文所属的 1–2 个核心子方向加载对应必查指标清单，并在存在开源仓库时强制执行 **Paper-vs-Code 交叉审计**。

---

## 1. 六大具身子方向必查透镜（Domain Sub-Lenses）

### A. 人形全身控制、System 0 底座与硬件-控制协同（Humanoid WBC / System 0 / Actuator Co-Design）
- **平台与构型参数**：机身总重、自由度切分（如 `29-DoF` 腿/腰/臂/腕 + 浮基 `6-DoF`）、接触点建模（足尖/足跟点接触 vs 多连杆全身接触）。
- **控制频率、执行器与动力学耦合**：策略频率（如 `50 Hz / 100 Hz`） vs 仿真物理子步 / 实机 PD 频率（如 `200–1000 Hz`）；动作空间物理语义（归一化目标位置偏移 `q_sp = α a_t + q_0`、力矩前馈或残差力矩）、逐关节 `K_p, K_d`；若涉及执行器参数分配（如 `actorob`），核查电机质量/惯量与减速比 `g` 对反射惯量 `I·g²` 和电学损耗的闭环耦合。
- **System 0/1/2 三层接口契约**（如 SuperSONIC / HoloMotion-2）：明确 System 0 全身底座接收何种指令/意图 Token（运动参考帧、目标点、稀疏 VR 跟踪或潜在意图向量）、是否依赖深度图/高度栅格、S1→S0 异步频率解耦方式与掉帧兜底策略。
- **坐标参考系解耦**：明确哪些量在**世界系**（评测 MPJPE、根漂移）、**航向系（Yaw-only）**（线速度指令）、**骨盆局部系**（重力投影、局部速度/角速度，防万向锁奇异）。
- **数据管线、重置与 Sim2Real 桥接**：重定向（Retargeting）与脏数据过滤规则、RSI/按回报分桶重置、域随机化项与数值区间、真机状态估计依赖（纯本体 IMU+编码器 vs LIO/动捕里程计）。

### B. 强化学习、模仿蒸馏与生成式策略（RL / Distillation / Diffusion & Flow）
- **梯度性质与方差机制**：零阶似然比（PPO/GRPO） vs 一阶路径导数（BPTT/SAC-SVG） vs 行为克隆/DAgger/流匹配蒸馏；Critic 是否使用特权非对称观测、多时间尺度双 Critic 折扣因子（如 `γ_fast` vs `γ_slow`）、有无目标网络 EMA。
- **工程实现差异**：GPU 原生大规模并行框架（如 `rsl_rl` 4096-env 显存闭环） vs CPU/NumPy 框架（如 SB3）的数据流与超参差异（超时 bootstrap、KL 自适应学习率）。
- **生成式解码开销**：扩散/流匹配积分步数（如 `K=5 Euler`）、推理期噪声采样策略（确定性均值 vs 每步独立采样导致的 Jerk 抖动）、MoE 总参数 vs 单步激活参数与路由缓存机制。

### C. 模型预测控制与数值求解器（MPC / Trajectory Optimization / QP）
- **动力学简化层级**：全动力学 vs 浮基 6 行欠驱动运动动力学（Kinodynamic） vs 质心动力学（Centroidal / SRBD） vs 倒立摆（LIPM）。
- **优化规模与求解热路径**：预测视界步数 `T`、步长 `Δt_i`、总决策变量维数 `n_p` 与约束行数 `n_c`；线性化频率（单步 RTI/SQP）、预条件器（如 Ruiz 平衡）、稀疏分解后端（cuDSS / OSQP / HPIPM）及编译耗时 vs 单步推理耗时。

### D. 可微世界模型与物理先验代理（World Models / Differentiable Physics）
- **随机源与状态表征**：确定性动力学 vs 随机潜空间（RSSM/VAE）；纯黑盒 MLP vs 嵌入闭式拉格朗日质量矩阵 `M(q)` + 接触力预测；训练自回归窗口 `k` vs 策略想象展开视界 `H`（防长视界梯度爆炸与模型利用 Model Exploitation 的截断/存活权重机制）。
- **各预测头真实分工**：严查状态头、奖励头、观测头、终止头各自是**神经网络拟合**还是**可微解析公式计算**，以及多通道物理量纲归一化准则（如 Bryson `1/σ²` 或 Symlog）。

### E. 视觉语言动作模型（VLA / Visuomotor Manipulation）
- **快慢系统接口**：System 2 视觉语言主干频率与输入分辨率/帧数 vs System 1/0 动作头频率、动作块长度（Action Chunking `H`）与滚动时域融合（Temporal Ensembling）。
- **跨本体与真实评测严谨度**：真机评测总回合数、初始位姿随机化范围、光照/背景干扰测试，警惕“挑拣演示视频（Cherry-picked Demos）但缺失败归因统计”。

### F. 具身智能体与实时全模态/世界动作模型（RUA / ROMA / WAM）
- **范式定位与同名消歧**：明确区分传统微调型 VLA、视频-动作联合模型 WAM（如 UVA / OpenWAM）、实时全模态动作模型 ROMA（如 Amazon-FAR `Ora`，须与 NTU S-Lab `RoMA` 等同名缩写一手源码消歧）以及机器人使用智能体 RUA（通用 VLM / Coding Agent 接管 System 2）。
- **S2↔S1 接口协议与控制粒度**：核查上层输出是**工具调用 / MCP 技能原语 / 可执行代码**还是**连续动作块 / 潜在意图 Token**；明确下层需要什么级别的原子技能库或 System 0 控制器才能闭环接住。
- **延迟、上下文与算力硬账本**：单步端到端延迟（TTFT / Action Latency）、长上下文管理（如 KV Eviction 窗口策略）、Token 消耗与部署显存门槛（云端 API 依赖 vs 端侧离线可运行性）。
- **失效边界审查**：重点审计高频视觉-力觉紧耦合任务、难以原子化描述的灵巧操作、模型幻觉与安全围栏（Guardrails）及断网/延迟抖动下的安全回退机制。

---

## 2. 开源代码交叉审计协议（Paper-vs-Code Cross-Audit）

凡 `fetch_paper.py --clone-repo` 拉取到官方或高保真开源仓库时，必须检索入口配置、环境观测/奖励定义与训练器代码，并在笔记中输出（精华提炼版放入默认闭合 `<details class="fold">`，深度解读版或 `codebase` 原型独立成节）：

1. **源码走读导航表**：`阅读顺序 | 源码文件路径 | 核心类/函数 | 对应论文章节与看点`（标注精确 `commit SHA`）。
2. **Paper vs. Code Diff & 隐藏工程 Trick 表**：
   - 论文公式写了但代码实际简化的地方（如省略某损失项、改用解析头）；
   - 论文未提但决定训练成败的代码级细节（如梯度双层裁剪、`stop-gradient` 位置、CUDA Graph 原地归一化、ONNX 导出时的 `term-major ↔ frame-major` 张量转置、真实 PD 刚度计算公式）。

---

## 3. 四层证据边界规范（4-Tier Evidence Boundaries）

在红方反证点评与页尾「证据溯源与核验边界」中，严格区分四类证据层级，严禁混为一谈：
- **论文实测证据（Paper Direct Evidence）**：原文表格/曲线明确测出的同基准对比与消融数字（标明 `Table X / Fig. Y / §Z`）；
- **作者单方宣称（Author Claim）**：正文口头声称但缺乏受控消融、多种子误差棒或未见测试集支撑的结论（红方重点审视对象）；
- **源码实证（Code Evidence `@commit`）**：从公开仓库核实到的精确张量维数、超参与未写入论文的实现机制；
- **审稿人推论（Reviewer Inference）**：基于第一性原理对物理饱和极限、OOD 地形/接触失效边界做的工程外推评估。
