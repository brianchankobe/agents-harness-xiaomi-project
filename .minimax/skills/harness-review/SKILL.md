---
name: harness-review
description: "锁屏生态 AI 诊断 Harness 评审阶段：派发 code-review-editor-expert 子 Agent 调用全局 /review，产出 review-report.md。触发词：harness-review、代码评审。"
---

# /harness-review

锁屏生态 AI 诊断 Harness 的评审阶段命令。

## 触发
- 用户完成代码修复并验证后，主动调起本命令对改动进行质量核查。

## 执行流程
1. **调起评审**：转交子 Agent **`code-review-editor-expert`**（定义见 `AGENTS.md` §4），以不继承当前对话的方式启动，只传仓库路径、审查范围、报告路径和问题单号；由它调用全局 **`/review`**。主会话不得自行读 diff 评审。返回后核对 `Review invocation` 回执，`invoked=no` 或缺少回执即判定评审未完成。
2. **风险识别**：根据评审产出，识别代码质量风险及可能存在的逻辑漏洞。
3. **产出生成**：输出评审摘要文档 (`review-report.md`)，记录评审结论与建议的优化项。

## 门控
- 本阶段产出由用户确认无误后，由**用户主动**输入 `/commit` 进入下一阶段。
- 评审能力必须来自全局 `/review` 技能，严禁在本地绕过或重写评审逻辑。
