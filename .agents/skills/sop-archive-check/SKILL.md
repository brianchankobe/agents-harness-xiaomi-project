---
name: sop-archive-check
description: "检查问题工作目录是否已归档结构化文档，未归档则自动归档。Use when /problem-define completes and user confirms direction."
---

# Archive Check

## Quick Decision Tree

```
/problem-define 完成？
    │
    └── 是 → 检查 {workdir}/problem-context.md 存在？
                │
                ├── 存在 → 完成
                │
                └── 不存在 → 生成归档文档
```

## Standard Workflow

### Step 1: 检查归档文件

```bash
ls {workdir}/problem-context.md
```

- 存在 → 结束
- 不存在 → Step 2

### Step 2: 生成归档文档

创建 `{workdir}/problem-context.md`，包含：

1. **基本信息** — IssueKey、标题、状态、优先级、报告人、指派人、项目、研发模块、复现概率、机型/版本、问题时间
2. **问题描述** — 复现步骤、预期结果、实际结果、是否可恢复
3. **补充说明** — exVerificationConclusionDesc 完整内容
4. **附件清单** — 文件名、大小、fdsId
5. **gap_check 评估** — 维度1字段完整性 + 维度2字段可用性
6. **Layer 0.5 预检查** — 问题类型、分析决策、信息核查、结论

### Step 3: 验证

再次检查文件存在，确认归档完成。
