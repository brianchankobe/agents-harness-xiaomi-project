# Spec: 小米锁屏生态项目 AI 诊断 Harness (Xiaomi Lockscreen Ecosystem AI Diagnostic Harness)

## Objective
打造一套适配小米锁屏生态模块的 AI 智能诊断工作流项目。基于 Agent Harness 工程理念，串联 MiuiAod、MiuiSystemUI、MiWallpaper、ThemeManager 和 common_widgets 五大核心仓库。通过规范化的 AI Agent 技能调用，实现从问题定义、根因定位到修复提交的全流程自动化。目标受众为参与小米锁屏生态开发的工程师，旨在通过 AI 辅助大幅提升排障和研发效率。

## Tech Stack
- **AI 驱动核心**：Claude Code (主 AI 框架) / Trae IDE
- **Harness 架构**：基于文件系统的 Markdown 文档 (CLAUDE.md, AGENT.md)、Skill 机制。
- **目标代码栈**：Android (Java/Kotlin/C++), Android.bp, Gradle。

## Commands
由于本项目核心为 AI 诊断工作流，其命令主要体现为 Claude Code 内的全局 Skill 调用，采用命令行式全流程设计：
- `/problem-define`: 提取信息并利用 `gap_check` 补齐，输出结构化问题文档。
- `/plan`: 基于问题文档规划排查与修复路径。
- `/case-lookup`: 必须统一使用 `/unified-diag` 的 `Layer 1 知识路由` 完成知识库检索和案例匹配。
- `/debug` & `/locate`: 结合 `/karpathy-guidelines`、`/unified-diag` (Layer 2~4 及铁律) 与 `/guided-diag` (Phase 3 及交互原则) 定位根因。
- `/fixed` & `/verified`: 实施代码修复与编译/整包验证。
- `/review`: 自动化输出改动评审报告。
- `/commit`: 调用 `/commit-helper` 标准化生成合规的提交信息与变更描述。
- `/learn`: 提取特征、根因及提交记录，完成结构化知识沉淀。

## Project Structure
```text
/home/mi/chenyangye/os4-allinone/
├── MiuiAod/         # 锁屏编辑与AOD功能源码
├── MiuiSystemUI/    # 锁屏显示与系统解锁源码
├── MiWallpaper/     # 系统壁纸管理与渲染源码
├── ThemeManager/    # 主题个性化锁屏及缩略图源码
├── common_widgets/  # 通用时钟组件AAR源码
├── SPEC.md          # 本文档，项目规格定义
├── CLAUDE.md        # 项目级与个人开发原则、工具调用约束
└── AGENT.md         # 模块依赖地图、职责边界与工作流触发规范
```

## Code Style
本项目涉及 Harness Engineering，AI Agent 行为规范的编写风格需遵循：
- 严格遵循上下文隔离，要求精确定义系统状态。
- 使用清晰的逻辑约束，例如：
```markdown
<constraint>
- MUST load `/karpathy-guidelines` before any code modification.
- NEVER skip `/review` before `/commit-helper`.
</constraint>
```

## Testing Strategy
- **诊断有效性验证**：针对已知的 Issue/Bugreport，通过触发 `/unified-diag` 验证 AI 是否能精确定位到对应的源文件及行号。
- **代码修复验证**：修复后的代码必须能在相应子仓库内编译通过，并按小米测试规范完成本地效果验证 (Verified)。

## Boundaries
- **Always do (必须执行)**:
  - 诊断流程强制依赖 `/unified-diag` 或 `/guided-diag`。
  - 涉及代码修改与调试必须加载 `/karpathy-guidelines` 技能。
  - 提交流程必须先后调用 `/review` 和 `/commit-helper`。
- **Ask first (需先询问)**:
  - 当问题根因涉及跨模块（如 `common_widgets` 与 `MiuiAod`）的接口变更时。
  - 发现不在 AGENT.md 记录中的未知依赖仓库时。
- **Never do (绝对禁止)**:
  - 脱离 Claude Code 核心框架使用未经授权的自动化工具。
  - 绕过 Checklist 和 Review 流程直接推送代码。

## Success Criteria
- `CLAUDE.md` 明确规范权限边界与工具约束。
- `AGENT.md` 清晰描绘 5 大模块边界及 10 步标准工作流。
- 诊断流程能完全依据制定的规范顺畅调用对应的全局指定技能。

## Open Questions
- 未来扩展新增仓库时，是否需要统一的注册机制脚本，还是仅更新 `AGENT.md` 即可？
