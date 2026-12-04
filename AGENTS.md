# Liuwuhuo.github.io 仓库契约（AGENTS.md）

本仓库为个人具身智能与机器人控制论文精读静态站（零外部 CDN 依赖），同时遵守全局 [`/home/liuhongji/AGENTS.md`](/home/liuhongji/AGENTS.md)、[`/home/liuhongji/PROMPT.md`](/home/liuhongji/PROMPT.md) 与站内技能 [`.agents/skills/paper-deep-dive/SKILL.md`](.agents/skills/paper-deep-dive/SKILL.md)。

## 1. 双版本分层体系（保持界面极简整洁）
- **专家速查版（默认主卡 `notes/<category>/<slug>.html`）**：高信噪比、主线紧凑清爽；所有扩展谱系表、完整奖励/超参表与开源源码核验补遗一律放进**默认闭合**的 `<details class="fold">` 中。
- **零基础全栈精讲版（配对深读页 `notes/<category>/<slug>-deep.html`）**：在 `<head>` 标注 `<meta name="edition" content="deep" />` 与 `<meta name="parent-note" content="notes/<category>/<slug>.html" />`；由 `build_index.py` 自动挂载到主卡底部 `零基础精讲 →` 按钮，不在主页制造重复卡片；面向未接触该方向的读者提供前置概念图解、逐式推导、具体数值算例与源码走读。

## 2. 数学公式与可视化铁律（防复发不变量）
1. **前置契约必选**：`#sec-math` 首个公式前必须放置 `.contract-box`，明确机器人自由度、控制频率、参考坐标系分工、拼接张量加法算式及参数下标约定。
2. **1:1 紧邻变量表，零悬空符号**：`#sec-math` 内每个 `.math-box` 后必须立即紧跟一张含「维度 / 取值」列的 `.table-wrap` 三列变量表，覆盖该公式块内全部符号；递归式必须写明初值/终端边界条件。
3. **禁止内联样式漂移与原始 LaTeX 残留**：禁止在单篇 HTML 内写 `<style>`（统一复用 `assets/note.css`）；正文、SVG 与表格严禁出现 `$...$`、`_{...}`、`^{...}`。
4. **同量纲真实比例图表**：单篇精读默认仅提炼原论文自身对比表与消融数据；同一组条形图必须同单位、真实比例，严禁混排不同量纲或手绘假曲线。

## 3. 提交前强制自动化门禁
每次新增或修改页面后，必须依次运行并通过：
```bash
python3 scripts/audit_notes.py
python3 scripts/build_index.py
git diff --check
```
