# Tasks

- [x] Task 1: 创建通用模板基础结构：建立 `harness-template` 目录并准备占位符文件。
  - [x] SubTask 1.1: 创建 `harness-template/.claude/commands/` 目录。
  - [x] SubTask 1.2: 编写通用 `CLAUDE.md.template`。
  - [x] SubTask 1.3: 编写通用 `AGENT.md.template`。
  - [x] SubTask 1.4: 编写通用 `SPEC.md.template`。

- [x] Task 2: 提炼核心命令模板：将现有的 10 步命令抽象为通用模板。
  - [x] SubTask 2.1: 提炼 `/problem-define` 模板。
  - [x] SubTask 2.2: 提炼 `/plan` 和 `/case-lookup` 模板。
  - [x] SubTask 2.3: 提炼 `/debug`, `/locate`, `/fixed`, `/verified` 模板。

- [x] Task 3: 开发 `harness-generator` 技能：实现参数化替换逻辑。
  - [x] SubTask 3.1: 需要调用`/skill-creator` 在 `.claude/skills/` 下创建 `harness-generator` 技能定义。
  - [x] SubTask 3.2: 实现对占位符 `{{PROJECT_NAME}}`, `{{TARGET_REPOS}}`, `{{BASE_SKILLS}}` 的替换逻辑。

- [x] Task 4: 验证与文档说明：提供使用指南并进行自我测试。
  - [x] SubTask 4.1: 编写 `harness-template/README.md`。
  - [x] SubTask 4.2: 验证生成逻辑是否符合“奥卡姆剃刀”原则。

# Task Dependencies
- [Task 2] depends on [Task 1]
- [Task 3] depends on [Task 2]
- [Task 4] depends on [Task 3]
