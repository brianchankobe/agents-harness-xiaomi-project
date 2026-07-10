# /problem-define

锁屏生态 AI 诊断 Harness 的第 1 步命令。

## 触发
- 用户给出 Bug / Issue / 日志排查请求时。
- 问题定义入口。调用 `define-clear-problem` skill 执行。

## 执行

`Skill(skill="issue-workdir-init", args="<用户输入>")`

`Skill(skill="define-clear-problem", args="<用户输入>")`

## 门控
- 任何阶段流转必须由用户主动确认并触发，禁止 AI 自动跨阶段。
