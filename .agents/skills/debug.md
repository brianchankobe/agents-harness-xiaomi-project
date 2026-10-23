---
name: debug
description: "锁屏生态 AI 诊断 Harness 第 4 步 — 代码调试。整合 guided-diag 和 unified-diag 执行日志分析与插桩证据收集，输出 debug-evidence.md。触发词：debug、调试、代码调试。"
---

# /debug

锁屏生态 AI 诊断 Harness 的第 4 步命令。

## 触发
- 用户已确认上一阶段（`/harness-plan`）的排查计划产出，并主动调起本命令。

## 执行流程
1. **上下文识别**：识别问题工作目录（Workdir）及 `task/` 目录下的排查计划。
2. **调试执行**：
   - 整合调用 **`/guided-diag`** 进行交互式引导，确保调试过程有条不紊。
   - 深度利用 **`/unified-diag`** 的代码分析与运行时验证能力，执行日志分析与插桩证据收集。
3. **证据收集**：
   - 基于 `/karpathy-guidelines` 的“先假设、后验证”，通过日志、Trace 或代码检索获取确凿证据。
4. **产出生成**：
   - 输出调试证据文档 (`debug-evidence.md`) 并归档至 `debug/` 子目录。

## 门控
- 必须确认上一阶段 `/harness-plan` 产出已存在并获得用户审批。
- 本阶段产出由用户确认无误后，由**用户主动**输入 `/locate` 进入下一阶段。
- 严禁 AI 自动跨阶段执行。
