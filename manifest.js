window.__NOTES_MANIFEST__ = {
  "generatedAt": "2026-12-04T04:04:02Z",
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
      "summary": "通过 CusADi + cuDSS 将全动力学非线性 MPC 并行化进 IsaacGym 训练闭环，以 MPC 作为物理先验、PPO 学习 10 维腿部残差动作，在极简奖励下实现抗冲击、盲走与 MIT Humanoid 真机部署。",
      "path": "notes/control/residual-mpc.html",
      "category": "MPC 与现代控制",
      "categorySlug": "control",
      "tags": [
        "Humanoid",
        "MPC",
        "RL",
        "Residual Policy",
        "CusADi",
        "Sim2Real"
      ],
      "arxiv": "2510.12717",
      "venue": "arXiv 2025 · MIT Biomimetic Robotics Lab",
      "date": "2026-12-04",
      "readMinutes": 6,
      "headings": [
        "1. 核心矛盾与第一性原理",
        "2. 完整方案流程图（100 Hz 闭环：训练期 vs 真机部署）",
        "3. 核心数学公式与逐变量维度表",
        "4. GPU 并行化与单步耗时拆解（Table II）",
        "5. 奖励设计与实现/消融细节（按需展开）",
        "6. 红队边界点评（工程落地视角）"
      ]
    }
  ]
}
;
