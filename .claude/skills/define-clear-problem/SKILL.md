---
name: define-clear-problem
description: 问题定义阶段 — 调用 /unified-diag 执行 Layer 0 到 Layer 0.5，通过多轮交互补全问题信息并确认分析方向，输出问题结构化文档。当用户触发 /define-clear-problem 时使用。输入：JIRA号、IPD编号、自然语言描述、日志文本、截图路径。
---

# /define-clear-problem

## 做什么

调用 `/unified-diag`，执行 **Layer 0 → gap_check → Layer 0.5** 三步，到 Layer 0.5 结束后停止，不进入后续分析层。
复用上一环节已初始化的问题工作目录，在 Layer 0 识别出问题信息与可获取材料后，完成输入材料落盘。

## 执行节奏

### Step 1: 调用 /unified-diag 执行 Layer 0 + 输入材料落盘 + 加载图片识别规则

先调用 `/unified-diag` 执行 Layer 0，识别：
- `ProblemContext`（输入类型识别结果）
- `IssueContext`（jira/ipd 时才有）
- 问题向量
- 本次输入中可获取的原始材料

再执行输入材料落盘与规则加载：
- **输入材料落盘**：将 Layer 0 已识别且可获取的日志、录屏、截图及其他原始附件，落入已初始化的问题工作目录。按材料类型归档，远端材料先取回本地。
- **加载图片识别规则**：调用 `/unified-diag` 加载输入图片识别规则。

拿到输出：
- `ProblemContext`
- `IssueContext`
- 问题向量
- 已落盘的输入材料集合（如有）
- 图片识别规则加载状态（如有）

**展示给用户，等确认。**

### Step 2: 调用 /unified-diag 执行 gap_check

**注意**：若涉及图片识别，本阶段及后续所有阶段均需保持对“图片识别规则”的感知。

拿到输出：评估表格（PASS / BLOCKED）。

- BLOCKED → 列缺失项，等用户补充后重跑，循环直到 PASS

**等用户确认。**

### Step 3: 调用 /unified-diag 执行 Layer 0.5

拿到输出：问题类型 + 分析第一步决策 + 信息检查 + 结论。

- 有缺口 → 追问用户，最多 2 轮

**等用户确认。**

## 退出

三步产出汇总，用户确认"信息完整、方向正确"后，执行输出文档落盘：将问题结构化文档保存至已初始化的问题工作目录。
