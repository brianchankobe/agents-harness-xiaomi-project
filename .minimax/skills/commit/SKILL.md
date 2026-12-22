---
name: commit
description: "锁屏生态 AI 诊断 Harness 提交阶段：调用全局 commit-helper 技能完成 Gerrit 提交与质量门控。触发词：commit、提交代码。"
---

# /commit

锁屏生态 AI 诊断 Harness 的代码提交阶段命令。

## 触发
- 用户确认代码改动及评审结论后，主动调起本命令执行 Gerrit 提交。

## 执行流程
1. **调起提交**：直接调用全局技能 **`/commit-helper`**。
2. **规范执行**：严格执行 `commit-helper` 定义的提交工作流，包括 Commit Message 生成、Bugfix Checklist 校验及自测结果上报。
3. **产出生成**：记录生成的 Commit 详情及关联的 Change-Id。

## 门控
- 提交能力必须来自全局 `/commit-helper` 技能，严禁绕过其定义的质量门控（如 Bugfix Methodology）。
- 提交完成后，由**用户主动**输入 `/harness-learn` 进入最终的知识沉淀阶段。
