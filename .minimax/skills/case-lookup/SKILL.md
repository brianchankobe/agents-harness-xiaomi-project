---
name: case-lookup
description: "锁屏生态 AI 诊断 Harness 第 2 步：调用 unified-diag 的 Layer 1 知识路由做历史案例匹配，产出 case-match-info.md。触发词：case-lookup、案例匹配。"
---

# /case-lookup

锁屏生态 AI 诊断 Harness 的第 2 步命令。

## 触发
- 用户已确认上一阶段（`/problem-define`）的结构化文档产出，并主动调起本命令。

## 执行流程
1. **上下文识别**：识别上一阶段 `/problem-define` 创建的问题工作目录（Workdir）。
2. **目录创建**：在工作目录下创建 `case/` 子目录，用于存放案例查询相关产出。
3. **知识检索**：
   - 调用 `/unified-diag` 并强制执行 **`Layer 1 知识路由`** 模块。
   - 基于 `/problem-define` 的识别结果，在历史案例库中自动执行关键词检索与同类异常匹配。
4. **产出生成**：
   - 输出案例匹配结果文档 (`case-match-info.md`)：包含命中案例片段、复用要点及针对本问题的排查建议。
5. **归档落盘**：
   - 将 `case-match-info.md` 归档至工作目录中，确保内容遵循奥卡姆剃刀原则。

## 门控
- 必须确认上一阶段 `/problem-define` 产出已存在并获得用户审批。
- 本阶段产出由用户确认无误后，由**用户主动**输入 `/harness-plan` 进入下一阶段。
- 严禁 AI 自动跨阶段执行。
