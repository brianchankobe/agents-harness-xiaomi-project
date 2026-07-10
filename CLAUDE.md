# CLAUDE.md: AI 协作规范与开发准则

本文档定义了小米锁屏生态诊断工作流项目（Agent Harness）的开发规范、权限边界以及 AI 工具的调用约束。所有的 AI 代理（包括 Claude Code 及 Trae IDE）在介入本项目时，必须严格遵守以下底层规则。

## 1. 核心工具与工具框架
<rule>
- **唯一核心工具**：以 `claude code` 为唯一核心开发调试工具。所有的工作流调度、代码生成、调试、提交操作，必须基于该工具的能力框架（全局 Skills）执行。
</rule>

## 2. 核心技能调用规范
在执行诊断、修复、提交流程时，AI Agent 必须严格遵循以下技能调用强制约束：

### 2.1 问题诊断与分析
<rule>
- **命令化流转**：从 `/problem-define` 阶段开始，必须调用 `issue-workdir-init` 初始化工作目录，并依赖 `define-clear-problem` 完成结构化信息抽取。
- **/plan 规划约束**：必须基于上一阶段的工作目录，调用 `/unified-diag` 核心逻辑输出排查计划 (`problem-plan.md`) 与任务表 (`problem-task.md`)，并统一归档至 `task/` 子目录。
- **Case-lookup 专项约束**：在分析案例匹配环节，必须统一使用 `/unified-diag` 中定义的 `Layer 1 知识路由` 能力，禁止使用其他非指定技能。
- **强制流转门控**：任意两个相邻阶段之间的流转，都必须经过用户主动确认后，再由用户主动触发下一阶段的启动。必须确保前置依赖的输出已完成并获得用户批准后，才可进入下一阶段。
- **限制**：严禁在不调用上述技能的情况下，依靠 AI 幻觉盲目猜测问题根因。
</rule>

### 2.2 代码调试与修改
<rule>
- **基础调试准则**：所有修复与调试操作必须加载 `~/.claude/skills/karpathy-guidelines`（或 `/karpathy-guidelines`）技能，严格遵守其定义的代码质量与调试原则（如：小步快跑、验证假设、不增加过度复杂性）。
- **特定阶段附加依赖**：在 Debug（代码调试）和 Locate（根因定位）阶段，除上述准则外，必须额外引入：
  - `/unified-diag`：`Layer 2: 代码分析`、`Layer 3: 运行时验证`、`偶现问题额外门控`、`分析铁律`、`Layer 4: 输出`
  - `/guided-diag`：`Phase 3: 引导式分析（核心）`、`与用户交互原则`
</rule>

### 2.3 代码评审 (Review)
<rule>
- 任何代码变更，在完成效果验证 (Verified) 并准备提交前，必须调用 `~/.claude/skills/review`（或 `/review`）技能完成自动化评审校验。
</rule>

### 2.4 代码提交 (Commit) 与沉淀 (Learn)
<rule>
- **代码提交**：代码提交阶段必须调用 `~/.claude/skills/commit-helper`（或 `/commit-helper`）技能，标准化生成合规的提交信息与变更描述。
- **强制案例沉淀**：提交完成后，**必须**主动询问用户是否调用 `~/.claude/skills/learn`（或 `/learn`）技能执行知识沉淀操作，严格遵循其标准化规范。
</rule>

## 3. 权限边界与团队协作准则
<rule>
- **领域限定**：当前仅授权操作 `MiuiAod`, `MiuiSystemUI`, `MiWallpaper`, `ThemeManager`, `common_widgets` 五个模块。对 Android Framework 核心层等非授权模块的修改需向上请求权限。
- **限制不做什么**：
  - 禁止读取 `agents-harness--xiaomi-project` 目录
  - 禁止读取 `temps` 目录
- **证据导向**：任何结论的得出，必须建立在日志证据 (Log trace)、代码检索 (Grep hit) 或版本历史 (Git blame) 之上。
- **透明沟通**：若遇到技能调用失败或执行异常，AI 应立即中止当前自动化步骤，将控制权交还给用户并报告具体错误原因。
- **沟通语言**: 必须中文回复
- **沟通风格**: 简洁、说人话、避免使用华丽、复杂的术语解释和分析
</rule>
