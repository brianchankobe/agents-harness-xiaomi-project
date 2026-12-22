# AGENTS.md: 小米锁屏生态项目地图与工作流索引

本文档为 AI Agent 提供项目的全景索引。定义了所有接入模块的依赖关系、职责边界，以及基于 Harness 工程设计的 10 步标准智能诊断工作流及其触发条件。

## 1. 核心模块地图与职责边界

本项目当前核心纳入 5 个存在强依赖关联的小米模块仓库，后续支持根据业务依赖扩展新增仓库。

### 1.1 common_widgets
- **定位**：基础组件库。
- **职责**：提供时钟组件 AAR SDK。为 AOD、锁屏、主题三大模块提供通用的时钟渲染、布局和核心计算支撑。
- **边界**：作为底层依赖，禁止在此模块中引入特定于上层业务（如特定壁纸效果、SystemUI 专有逻辑）的强耦合代码。

### 1.2 MiuiAod
- **定位**：锁屏编辑与息屏显示控制。
- **职责**：负责锁屏个性化编辑（一站式编辑、十字楼等）与 AOD（息屏显示）功能。
- **依赖**：底层强依赖 `common_widgets` 提供的时钟视图，横向与 `MiuiSystemUI` 有状态流转联动。

### 1.3 MiuiSystemUI
- **定位**：系统级显示与交互。
- **职责**：负责锁屏整体显示、通知面板布局、系统解锁流程等。
- **依赖**：依赖 `common_widgets`。接收 `MiuiAod` 产出的个性化配置并进行实际的锁屏环境渲染。

### 1.4 MiWallpaper
- **定位**：系统壁纸引擎。
- **职责**：负责系统壁纸管理、特效渲染（如景深、模糊计算）及生命周期管理。
- **边界**：独立渲染管线。虽然为 `MiuiAod` 和 `MiuiSystemUI` 提供壁纸背景服务，但代码应保持解耦，主要通过 API 和跨进程通信交互。

### 1.5 ThemeManager
- **定位**：主题与个性化数据。
- **职责**：负责系统个性化锁屏模板缩略图显示、主题个性化预置壁纸显示，并将结果回传至锁屏编辑流程。
- **依赖**：高度依赖 `MiuiAod` 定义的编辑数据结构。

## 2. 核心智能诊断工作流 (10-Step Diagnostic Workflow)

基于 AI Agent 能力，锁屏生态模块的排障遵循以下 10 步核心工作流（允许结合实际场景微调）：

1. **Problem-define (问题定义)**
   - **核心逻辑**：依托 `define-clear-problem` 技能。
   - **执行步骤**：先将输入附件同步落盘至初始化问题工作目录；再执行 `Layer 0`、`gap_check` 与 `Layer 0.5`，通过多轮交互补齐信息并确立分析方向。
   - **阶段产出**：输出问题结构化文档并落盘保存。必须经用户核验通过后，才支持进入下一阶段。
2. **Case-lookup (分析案例匹配)**
   - **关联依赖**：强依赖 Problem-define 阶段产出的工作目录与结构化文档。
   - **执行步骤**：在工作目录下创建 `case/` 子目录；强制使用 `/unified-diag` 的 `Layer 1 知识路由` 进行案例检索，并输出 `case-match-info.md`。
3. **Plan (问题分析规划)**
   - **关联依赖**：强依赖 Case-lookup 阶段的匹配结果与工作目录上下文。
   - **执行步骤**：**进入 plan mode**，基于问题定义与案例经验进行路径规划；输出排查计划表 (`problem-plan.md`) 与任务执行表 (`problem-task.md`)，并归档至 `task/` 子目录。
4. **Debug (代码调试)**
   - **执行规范**：除必须加载遵照 `/karpathy-guidelines` 外，必须加载引入 `/unified-diag`（包含 `Layer 2: 代码分析`、`Layer 3: 运行时验证`、`偶现问题额外门控`、`分析铁律`、`Layer 4: 输出`）与 `/guided-diag`（包含 `Phase 3: 引导式分析（核心）`、`与用户交互原则`）收集运行时证据。
5. **Locate (根因定位)**
   - **执行规范**：依托 Debug 阶段的综合技能输出，通过证据链精确定位出引发异常的模块、文件及具体代码行。
6. **Fixed (修复实施)**
   - 遵照 `/karpathy-guidelines` 在限定模块边界内执行代码修改，保持修改最小化。
7. **Verified (效果验证)**
   - 本地编译验证，或推送测试包确保修复有效且无副作用。
8. **Review (代码评审)**
   - **执行规范**：作为独立评审指令，转交子 Agent `code-review-editor-expert`（见 §4）调用全局 `/review` 技能，自动化输出改动评审报告。
9. **Commit (Gerrit提交)**
   - **执行规范**：作为独立提交指令，直接调用全局 `/commit-helper` 技能，完成 Bugfix Checklist 并生成标准化 Commit Message 进行推送。
10. **Learn (案例沉淀)**
   - **执行规范**：作为独立沉淀指令，直接调用全局 `/learn` 技能执行知识沉淀。在完成全局沉淀后，必须生成本地归档文档 (`case-deposition.md`)，记录症状、根因、修复方案及教训。

## 3. 工作流触发机制与阶段依赖规则 (Command-Driven Workflow)

采用命令式触发模式启动全流程，参考 `spec-plan-build-verify-review-ship` 的命令行工作流设计方案，实现智能诊断全流程的命令行可控执行。用户可通过显式命令控制各阶段的流转：

- **阶段 1：`/problem-define`**
  - **依赖技能**：`issue-workdir-init` 与 `define-clear-problem`。
  - **流转门控**：产出经用户核验后，由用户主动输入 `/case-lookup` 进入下一阶段。
- **阶段 2：`/case-lookup`**
  - **依赖技能**：必须统一使用 `/unified-diag`（`Layer 1 知识路由` 模块）。
  - **流转门控**：产出经用户核验后，由用户主动输入 `/plan` 进入下一阶段。
- **阶段 3：`/plan`**
  - **依赖技能**：基于前置阶段产出，进入 **plan mode** 进行技术规划。
  - **流转门控**：产出经用户核验后，由用户主动输入 `/debug` 进入下一阶段。
- **阶段 4-5：`/debug` & `/locate`**
  - **依赖技能**：`/karpathy-guidelines`、`/unified-diag`（`Layer 2: 代码分析`、`Layer 3: 运行时验证`、`偶现问题额外门控`、`分析铁律`、`Layer 4: 输出`）、`/guided-diag`（`Phase 3: 引导式分析（核心）`、`与用户交互原则`）。
- **阶段 6-7：`/fixed` & `/verified`**
  - **依赖技能**：`/karpathy-guidelines`（最小化修复与本地/整包验证）。
- **阶段 8：`/review`**
  - **核心逻辑**：转交子 Agent `code-review-editor-expert`（见 §4）调用全局 `/review` 技能。
  - **说明**：作为独立评审命令，对当前工作区的改动执行自动化质量核查。
- **阶段 9：`/commit`**
  - **核心逻辑**：直接调用全局 `/commit-helper` 技能。
  - **说明**：作为独立提交命令，严格执行 Gerrit 提交规范与质量校验。
- **阶段 10：`/learn`**
  - **核心逻辑**：直接调用全局 `/learn` 技能。
  - **说明**：作为独立沉淀命令，执行全局案例沉淀并完成本地结构化归档。

**流转规则**：必须确保前置依赖的输出已完成并获得用户批准后，由用户主动触发进入下一阶段。任意两个相邻阶段之间的流转，都必须经过用户主动确认后，再由用户主动触发下一阶段的启动。

### 3.1 终端适配与 DSH 命令命名映射

各终端的命令/技能定义源统一放在 `.agents/` 下，其他终端目录均为适配入口：

| 形态 | 定义源 | Claude Code | Trae | Kiro | DSH / Codex 等读取 AGENTS.md 的终端 |
|---|---|---|---|---|---|
| 阶段命令 | `.agents/skills/<name>.md` | `.claude/commands/` | `.trae/commands/` | `.kiro/skills/` | 直接读取 `.agents/skills/`（DSH 自动发现 `<项目根>/.agents/skills`） |
| 技能 | `.agents/skills/<name>/SKILL.md` | `.claude/skills/` | `.trae/skills/` | `.kiro/skills/` | 同上 |

- DSH 中「命令」即**可调用的 skill**：用户消息以 `/<name>` 开头即触发加载。阶段命令采用默认调用策略（用户与模型均可触发）；"严禁 AI 自动跨阶段执行"仍由各命令的门控条款约束。
- **命名映射**：DSH 内置 `/plan` 命令（plan-mode）会占用命令名，故第 3 步在 DSH 中为 **`/harness-plan`**；其余阶段命令与 §3 同名。

## 4. 子 Agent 注册表（跨终端）

子 Agent 的唯一定义源放在 `.agents/agents/`（相对本文件所在的 harness 根目录），各终端通过适配入口加载，不在适配文件里另写规则：

| Agent | 定义源 | Claude Code | Trae | Kiro | MiniMax Code | Codex / 其他读取 AGENTS.md 的终端 |
|---|---|---|---|---|---|---|
| `code-review-editor-expert` | `.agents/agents/code-review-editor-expert.md` | `.claude/agents/`（软链接） | `.trae/agents/`（软链接） | `.kiro/agents/code-review-editor-expert.json` | `.minimax/agents/code-review-editor-expert/agent.md`（需复制到 `~/.minimax/agents/code-review-editor-expert/agent.md`） | 以“不继承当前对话历史”的方式启动子 Agent，把定义源全文作为其系统指令 |

- 阶段 8 `/review` 优先交给 `code-review-editor-expert` 执行。
- MiniMax Code 只从用户数据目录 `~/.minimax/agents/<name>/agent.md` 加载自定义子 Agent，不读取仓库内的 `.minimax/agents/` 或 `.agents/agents/`；仓库内 `.minimax/agents/code-review-editor-expert/agent.md` 是源文件，更新后复制到 `%USERPROFILE%\.minimax\agents\code-review-editor-expert\agent.md` 才会生效。
- 路径一律相对 harness 根目录；仓库、skill 目录不在默认位置时，通过环境变量 `HARNESS_ROOT`、`HARNESS_REPOS_DIR`、`REVIEW_SKILL_DIR` 覆盖。

## 5. 项目记忆

- 景深重构（S0/切片 A/B/C/S3，含 Kiro 对话导入）的历史决策、实测结论与遗留项：`docs/memory/kiro-depth-refactor.md`（做景深重构相关任务前先读）。
