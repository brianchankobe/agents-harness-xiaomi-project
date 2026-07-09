# Implementation Plan: 小米锁屏生态 AI 诊断 Harness 命令开发

## Overview
本计划基于 `SPEC.md` 与 `AGENT.md` 的设计，将 10 步智能诊断工作流落地为**纯 Markdown 命令集合**。每个命令是一个 `.claude/command/<stage>.md` 文件，**直接以自然语言/Prompt 形式**说明要调用哪些全局 skill（`/unified-diag`、`/guided-diag`、`/karpathy-guidelines` 等），由 Claude Code 加载并执行。

> **设计与修改原则 (2026-07-08 修订 · 奥卡姆剃刀)**:
> 1. **不写任何 Python 调度层**：不需要 harness 包、状态机、模板渲染器、单测。一切行为交给 Claude Code 直接加载全局 skill 完成。
> 2. **命令即 Markdown**：每个命令就是一个 `.claude/command/<stage>.md` 文件，正文用自然语言说明"直接调用哪个全局 skill、关注它的哪几个模块、行为与门控是什么"。
> 3. **路径严格区分**：
>    - 命令 (Commands) 统一存放在工程根目录的 `.claude/command/`
>    - 技能 (Skills) 存放在工程根目录的 `.claude/skills/`（本计划不开发项目内 skills，全部复用全局 skills）
> 4. **状态由用户推进**：Harness 的阶段流转门控由用户主动确认 + 主动调起下一阶段命令实现，不依赖任何代码层状态机。
> 5. **复用全局能力**：
>    - `/review` 命令 -> 直接调全局 `/review` skill
>    - `/commit` 命令 -> 直接调全局 `/commit-helper` skill
>    - `/learn` 命令 -> 直接调全局 `/learn` skill

## Architecture Decisions
- **零代码、零状态机、零模板引擎**：所有 10 个命令文件即全部实现。
- **命令即入口**：`.claude/command/<stage>.md` 是 Claude Code 识别命令的唯一来源。
- **用户主导流转**：阶段门控由用户在会话中显式确认并显式调起 `/<next-stage>` 完成。

## Task List

### Phase 1: 命令集合创建
- [ ] **Task 1.1**: 创建 `/problem-define` 命令 (`.claude/command/problem-define.md`)。
- [ ] **Task 1.2**: 创建 `/plan` 命令 (`.claude/command/plan.md`)。
- [ ] **Task 1.3**: 创建 `/case-lookup` 命令 (`.claude/command/case-lookup.md`)。
- [ ] **Task 1.4**: 创建 `/debug` 命令 (`.claude/command/debug.md`)。
- [ ] **Task 1.5**: 创建 `/locate` 命令 (`.claude/command/locate.md`)。
- [ ] **Task 1.6**: 创建 `/fixed` 命令 (`.claude/command/fixed.md`)。
- [ ] **Task 1.7**: 创建 `/verified` 命令 (`.claude/command/verified.md`)。
- [ ] **Task 1.8**: 创建 `/review` 命令 (`.claude/command/review.md`)。
- [ ] **Task 1.9**: 创建 `/commit` 命令 (`.claude/command/commit.md`)。
- [ ] **Task 1.10**: 创建 `/learn` 命令 (`.claude/command/learn.md`)。

### Phase 2: 全链路联调
- [ ] **Task 2.1**: 走查 10 个命令 MD，确保结构、风格、依赖描述一致。
- [ ] **Task 2.2**: 用真实/模拟锁屏 Issue 跑通 10 步工作流，验证 Claude Code 能正确识别并加载所有命令。

## Risks and Mitigations
| Risk | Impact | Mitigation |
|------|--------|------------|
| 命令 MD 风格不统一，Claude Code 识别不稳 | Med | 在 Phase 2 走查所有 10 个 MD，统一标题/触发/调用/行为/门控五段式结构。 |
| 流转门控失效（AI 自动跨阶段） | High | 每个命令 MD 中显式声明"由用户主动确认后调起下一阶段命令"。 |

## Open Questions
- 无
