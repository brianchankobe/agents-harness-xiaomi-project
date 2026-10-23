---
name: harness-plan
description: "锁屏生态 AI 诊断 Harness 第 3 步 — 排查规划。基于问题定义与案例经验进行路径规划，输出 problem-plan.md 与 problem-task.md。触发词：harness-plan、排查规划、分析规划。（DSH 内置 /plan 占用原命令名，故本阶段命令为 /harness-plan）"
---

# /harness-plan

锁屏生态 AI 诊断 Harness 的第 3 步命令。

## 触发
- 用户已确认上一阶段（`/case-lookup`）的案例匹配产出，并主动调起本命令。

## 执行流程
1. **上下文识别**：识别上一阶段 `/case-lookup` 归档的问题工作目录（Workdir）及 `case-match-info.md`。
2. **知识加载**：
   - 必须调用加载 `/unified-diag` 的核心逻辑，理解问题分析与诊断的全流程规范。
   - 读取 `/problem-define` 的问题定义与 `/case-lookup` 的案例匹配结果。
3. **排查规划**：
   - **进入 plan mode**，基于问题定义与案例经验，调用诊断能力进行路径规划。
   - 输出排查计划表 (`problem-plan.md`)：涵盖分析假设与排查方向。
   - 输出任务执行表 (`problem-task.md`)：拆解具体的执行步骤。
4. **归档落盘**：
   - 在工作目录内创建 `task/` 子目录。
   - 将上述两份文档归档至该目录下，确保遵循奥卡姆剃刀原则，保持内容简洁有效。

## 门控
- 必须确认上一阶段 `/case-lookup` 产出已存在并获得用户审批。
- 本阶段产出由用户确认无误后，由**用户主动**输入 `/debug` 进入下一阶段。
- 严禁 AI 自动跨阶段执行。
