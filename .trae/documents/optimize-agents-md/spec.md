# 优化 AGENTS.md 适配规范 Spec

## Why
当前仓库根目录下的 `AGENT.md`（单数）不符合行业标准命名（标准为 `AGENTS.md` 复数），且 Claude Code 默认不会自动加载该文件。为了实现 AI 启动时自动掌握项目全景地图与 10 步诊断工作流，需要将其调整为标准格式并配置显式引入。

## What Changes
- 将 `AGENT.md` 重命名为 `AGENTS.md`。
- 在 `CLAUDE.md` 顶部添加 `@AGENTS.md` 引用。
- 修正 `docs/README.md` 中关于自动加载机制的描述。

## Impact
- 影响文件：`AGENT.md` (删除/重命名), `AGENTS.md` (新增), `CLAUDE.md` (修改), `docs/README.md` (修改)。
- 收益：Claude Code 启动后将自动加载项目索引，提升 AI 的上下文感知能力。

## ADDED Requirements
### Requirement: 自动加载机制
系统必须确保项目地图与工作流索引在 AI 会话开始时自动进入上下文。

#### Scenario: 成功加载
- **WHEN** 用户启动 Claude Code 会话
- **THEN** AI 能够识别并读取 `AGENTS.md` 中的内容，无需用户手动提供

## MODIFIED Requirements
### Requirement: 文档准确性
`docs/README.md` 必须准确描述根目录规范文件的用途及加载机制。
