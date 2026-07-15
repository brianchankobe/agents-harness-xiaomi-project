# Tasks
- [x] Task 1: 标准化重命名索引文件：将 `AGENT.md` 重命名为 `AGENTS.md`。
  - [x] 步骤 1.1: 检查 `AGENT.md` 是否存在
  - [x] 步骤 1.2: 执行重命名操作 `mv AGENT.md AGENTS.md`
- [x] Task 2: 配置 Claude Code 显式引入：在 `CLAUDE.md` 顶部添加 `@AGENTS.md`。
  - [x] 步骤 2.1: 读取 `CLAUDE.md` 内容
  - [x] 步骤 2.2: 在文件第一行插入 `@AGENTS.md` 并保留空行
- [x] Task 3: 修正说明文档：更新 `docs/README.md` 中的错误描述。
  - [x] 步骤 3.1: 将表格中的 `AGENT.md` 改为 `AGENTS.md`
  - [x] 步骤 3.2: 修正下方关于自动加载的注释文字，明确 Claude Code 的加载逻辑

# Task Dependencies
- [Task 2] 依赖于 [Task 1] (需要先改名才能正确引用)
