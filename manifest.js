window.__NOTES_MANIFEST__ = {
  "generatedAt": "2026-12-04T07:06:09Z",
  "count": 1,
  "categories": {
    "locomotion": "人形运动控制",
    "control": "MPC 与现代控制",
    "rl": "强化学习与 Sim2Real",
    "motion": "动作先验与重定向",
    "manipulation": "操作与全身协同",
    "vla": "VLA 视觉语言动作",
    "world-model": "世界模型与 WAM",
    "notes": "方法论与随笔"
  },
  "notes": [
    {
      "title": "Residual MPC：RL 与 GPU 并行 MPC 融合的人形运动控制",
      "summary": "用 CusADi + cuDSS 将非线性 MPC 塞进 GPU 并行 RL 训练闭环，以 MPC 作物理先验、PPO 学习腿部残差动作，在极简 10 项奖励下兼顾模型预测规划与盲走抗冲击鲁棒性。",
      "path": "notes/control/residual-mpc.html",
      "category": "MPC 与现代控制",
      "categorySlug": "control",
      "tags": [
        "Humanoid",
        "MPC",
        "Residual RL",
        "CusADi",
        "cuDSS",
        "ADMM",
        "Sim2Real"
      ],
      "arxiv": "2510.12717",
      "venue": "arXiv 2025 · MIT",
      "date": "2026-12-04",
      "readMinutes": 9,
      "headings": [
        "1. 核心矛盾与第一性原理",
        "2. 完整方案流程图（100 Hz 闭环：训练期 vs 真机部署）",
        "3. 核心数学公式全解与逐变量维度表",
        "4. GPU 并行化与单步耗时拆解（Table II）",
        "5. 奖励设计与实现/消融细节（按需展开）",
        "6. 红队边界点评与证据溯源"
      ],
      "keywords": [
        "3.1 全动力学方程（原文 Eq. 3）",
        "3.2 浮基运动动力学 MPC 优化问题（原文 Eq. 4–5 & 20–21）",
        "3.3 GPU 并行 ADMM / KKT 线性求解器（原文 Eq. 16–19）",
        "f_KKT",
        "3.4 残差策略观测、三种融合策略（Eq. 22–25）与对抗度（Eq. 27）",
        "触地前呈强对抗调制（接近 −1）",
        "~348.5 ms (70.7%)",
        "81.75 ms (16.6%)",
        "51.11 ms (10.4%)",
        "10.65 ms (2.2%)",
        "f_init",
        "f_param",
        "f_Ruiz",
        "f_ADMM",
        "f_RNEA",
        "cuDSS fac",
        "cuDSS solve",
        "Total (N_QP = 25)",
        "492.82 ± 2.8",
        "算力平台",
        "观测空间",
        "o ∈ ℝ⁵⁴",
        "V_MPC",
        "为何只做腿部 10 DoF 残差",
        "对比基线",
        "MPC",
        "Residual",
        "End-to-End RL",
        "固定接触相位先验",
        "未覆盖上肢与视觉感知",
        "CusADi + cuDSS",
        "核验来源",
        "未披露/待源码确认项",
        "K_p, K_d"
      ]
    }
  ]
}
;
