# Agent Harness 通用模板提炼 Spec

## Why
目前的小米锁屏生态 AI 诊断 Harness 包含大量特定业务逻辑和硬编码路径。为了提高复用性，需要提炼一套通用的 Agent Harness 模板，使其能够通过简单的参数配置快速适配任何项目仓库，实现标准化、可审计的 AI 协作流程。

## What Changes
- **新建模板目录结构**：创建 `harness-template/` 目录，存放通用的基础配置文件。
- **提炼通用准则 (CLAUDE.md)**：将具体的模块名、路径替换为模板占位符（如 `{{PROJECT_NAME}}`, `{{TARGET_REPOS}}`）。
- **提炼项目地图 (AGENT.md)**：定义通用的模块映射和 10 步工作流框架。
- **提炼关键命令 (commands/)**：标准化 `/problem-define`, `/plan`, `/debug` 等核心命令。
- **开发自动化 Skill**：实现一个 `harness-generator` 技能，通过用户提供的参数（关联仓库、基座技能等）自动生成适配后的 Harness 配置文件。

## Impact
- 影响范围：本项目根目录及 `.claude/` 目录。
- 适用对象：任何需要引入 AI 智能诊断工作流的项目仓库。

## ADDED Requirements
### Requirement: 模板变量化
系统必须支持在模板中使用 `{{VAR}}` 形式的占位符。

#### Scenario: 成功替换
- **WHEN** 用户提供 `PROJECT_NAME="AwesomeProject"` 和 `TARGET_REPOS=["RepoA", "RepoB"]`
- **THEN** 生成的 `CLAUDE.md` 和 `AGENT.md` 中对应的占位符被正确替换。

### Requirement: 通用工作流框架
模板必须内置 10 步标准诊断工作流，并允许通过配置开启或关闭特定阶段。

## MODIFIED Requirements
### Requirement: 核心指令解耦
原有的 `/problem-define` 等指令必须从具体的 `unified-diag` 逻辑中解耦，改为调用可配置的基座技能。

## REMOVED Requirements
### Requirement: 硬编码路径
**Reason**: 违反通用性原则。
**Migration**: 统一使用工作目录 (Workdir) 相对路径。
