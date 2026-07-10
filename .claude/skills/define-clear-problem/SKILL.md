---
name: define-clear-problem
description: 问题定义阶段 — 调用 /unified-diag 执行 Layer 0 到 Layer 0.5，通过多轮交互补全问题信息并确认分析方向，输出问题结构化文档。当用户触发 /define-clear-problem 时使用。输入：JIRA号、IPD编号、自然语言描述、日志文本、截图路径。
---

# /define-clear-problem

## 做什么

调用 `/unified-diag`，执行 **Layer 0 → gap_check → Layer 0.5** 三步，到 Layer 0.5 结束后停止，不进入后续分析层。

## 执行节奏

### Step 1: 调用 /unified-diag，执行 Layer 0

拿到输出：
- `ProblemContext`（输入类型识别结果）
- `IssueContext`（jira/ipd 时才有）
- 问题向量

**展示给用户，等确认。**

### Step 2: 执行 gap_check

拿到输出：评估表格（PASS / BLOCKED）。

- BLOCKED → 列缺失项，等用户补充后重跑，循环直到 PASS

**等用户确认。**

### Step 3: 执行 Layer 0.5

拿到输出：问题类型 + 分析第一步决策 + 信息检查 + 结论。

- 有缺口 → 追问用户，最多 2 轮

**等用户确认。**

## 退出

三步产出汇总，用户确认"信息完整、方向正确"后，输出问题结构化文档。
