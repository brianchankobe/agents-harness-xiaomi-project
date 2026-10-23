---
name: problem-define
description: "锁屏生态 AI 诊断 Harness 第 1 步 — 问题定义。当用户给出 Bug/Issue/日志排查请求时触发，调用 issue-workdir-init 和 define-clear-problem 完成问题结构化。触发词：problem-define、问题定义、定义问题。"
---

# /problem-define

锁屏生态 AI 诊断 Harness 的第 1 步命令。

## 触发
- 用户给出 Bug / Issue / 日志排查请求时。
- 问题定义入口。调用 `define-clear-problem` skill 执行。

## 执行

通过 `skill` 工具加载 `issue-workdir-init`，入参 `"<用户输入>"`

通过 `skill` 工具加载 `define-clear-problem`，入参 `"<用户输入>"`

## 门控
- 本阶段产出由用户确认无误后，由**用户主动**输入 `/case-lookup` 进入下一阶段。
- 严禁 AI 自动跨阶段执行。
