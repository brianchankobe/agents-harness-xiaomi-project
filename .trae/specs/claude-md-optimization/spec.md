# CLAUDE.md 协作规范与开发准则优化 Spec

## Why
当前 `CLAUDE.md` 的核心技能调用规范与 `AGENT.md` 存在内容冗余，且未充分整合 `guided-diag` 和 `karpathy-guidelines` 的核心原则。为了提升诊断流程的严谨性、可控性及人机协作效率，需要基于“奥卡姆剃刀”原则对 `CLAUDE.md` 进行精简与强化。

## What Changes
- **精简第二部分（核心技能调用规范）**：将原有的详细步骤精简为 5 个重点执行阶段：`问题定义`、`案例匹配`、`问题分析规划`、`问题诊断与分析`、`代码调试与修改`。
- **强化 `karpathy-guidelines` 准则**：在 `代码调试与修改` 阶段新增强调其核心原则。
- **整合 `guided-diag` 深度规则**：
    - Phase 2：增加“忽略评论区中非用户本人的 AI 分析”的要求。
    - Phase 3：增加强制规则（论证必有证据）、执行模式（逐步推进论证链）及根因定位标准。
- **完善第三部分（权限边界与团队协作准则）**：增加“与用户交互原则”，明确在日志获取、复现步骤、不确定性处理及节点总结方面的规范。

## Impact
- **Affected specs**: 影响 AI Agent 在执行诊断任务时的底层行为准则。
- **Affected code**: [CLAUDE.md](file:///home/mi/chenyangye/os4-allinone/agents-harness--xiaomi-project/CLAUDE.md)

## ADDED Requirements
### Requirement: 核心技能调用规范精简与强化
系统必须遵循精简后的 5 阶段工作流，并在各阶段嵌入特定的严谨性要求。

#### Scenario: 问题诊断与分析阶段
- **WHEN** AI 进入 `问题诊断与分析` 阶段
- **THEN** 必须遵循：每步分析必须论证，论证必须有日志证据；遵循“假设 -> 证据 -> 结论”的逐步推进模式。

### Requirement: 团队协作交互规范
系统在与用户交互时必须遵循明确的原则，减少猜测，确保信息透明。

#### Scenario: 需要额外信息时
- **WHEN** AI 需要日志或用户复现
- **THEN** 必须提供具体的 adb 命令或清晰的操作步骤，并询问是否继续。

## MODIFIED Requirements
### Requirement: 代码调试与修改准则
- **OLD**: 简单提及加载 `karpathy-guidelines`。
- **NEW**: 明确要求遵循“先思考再编码”、“简单优先”、“手术式修改”及“目标驱动执行”四项原则。
