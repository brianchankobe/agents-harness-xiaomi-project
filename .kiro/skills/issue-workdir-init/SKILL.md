---
name: issue-workdir-init
description: "问题工作目录初始化 — 在 issue-mgmt/issues 下按输入中的 IssueKey（如 ISS-xxx/BUGOS2-xxx）或本地时间创建目录，并准备 attachments 子目录。问题排查开始前使用。"
---

# /issue-workdir-init

## 目标

为一次问题排查创建唯一的工作目录，用于后续阶段统一落盘：日志、录屏、截图、临时文档等。

## 输入

`<用户输入>`（可能包含 IssueKey、描述、日志、链接等）

## 输出

- `workdir`: 本次问题工作目录（相对路径形如 `issue-mgmt/issues/<name>/`）

## 流程

1. 从输入中提取 IssueKey
   - 优先匹配：`ISS-` 或 `BUGOS2-` 开头的连续非空白串
   - 找不到则使用：`LOCAL-YYYYMMDD-HHMMSS`
2. 创建工作目录与最小附件目录结构
   - `issue-mgmt/issues/<name>/attachments/bugreport/`
   - `issue-mgmt/issues/<name>/attachments/screenshot/`
   - `issue-mgmt/issues/<name>/attachments/video/`
3. 打印 `workdir` 并在后续阶段复用该路径作为落盘根目录
