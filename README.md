# Liuwuhuo.github.io

个人具身智能与机器人控制论文精读库（零外部依赖静态站）。

## 设计原则
- **高信噪比筛选**：只收录经过人工筛选并深度精读的重点论文，与本地全量采集库 [RoboLibrary](https://github.com/Liuwuhuo/RoboLibrary) 保持边界隔离。
- **单文件自包含精读页**：每篇笔记位于 `notes/<category>/<slug>.html`，使用浏览器原生 MathML 渲染公式、内联 SVG 绘制完整方案流程图，并附带逐变量维度表、可折叠实验/奖励细节与红队边界点评。
- **零框架自动索引**：运行 `python3 scripts/build_index.py` 自动扫描 `notes/**/*.html` 中的 `<meta>` 标签与 `<h2>` 章节，生成 `manifest.json` 与 `manifest.js`。

## 本地预览与更新
```bash
python3 scripts/build_index.py
python3 -m http.server 8080
```
推送到 GitHub `Liuwuhuo/Liuwuhuo.github.io` 的 `main` 分支后，GitHub Actions 会自动构建并部署到 GitHub Pages。
