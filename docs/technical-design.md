# 小米锁屏生态 AI 诊断 Harness — 完整技术设计文档

> 一句话说明：本项目是为 AI Agent 打造的锁屏诊断「缰绳」，通过 10 步标准工作流约束 AI 的排障行为，确保其在证据闭环下执行诊断与修复。

## 阅读须知

> **这份文档讲的是「AI 怎么帮你修锁屏 Bug」，不是「锁屏怎么实现的」。**
> 本仓库是一个 **AI 诊断工作流项目**（Agent Harness），**核心交付物是 10 个 Markdown 命令文件**。它不直接产出运行代码，而是定义 AI Agent 在小米锁屏生态里**怎么排障、怎么修复、怎么提交**的标准流程。
> 读者画像：刚接触这个 Harness 体系的**初级工程师**。读完后你应该能回答：
> 1. 这个项目"做"什么？
> 2. 10 步诊断流程分别做什么、为什么这样排？
> 3. 我自己写诊断命令时应该遵循什么模板？

## 1. 项目本质与设计哲学

### 1.1 它解决什么问题
锁屏生态涉及 5 个代码仓库（`common_widgets` / `MiuiAod` / `MiuiSystemUI` / `MiWallpaper` / `ThemeManager`），每个仓库几十万行代码。一次 Bug 排查可能跨 3-4 个仓库，传统人工排查有 3 个痛点：
- **慢**：跨仓库 grep、看日志、查 git blame，半天起步
- **易漏**：经验丰富的工程师记得某类 Bug 修法，新人完全摸不着头脑
- **不规范**：每个工程师排障路径不同，沉淀成本高

**Harness 的目标**：把"资深工程师的排障直觉"固化成 AI 可执行的 10 步标准流程。

### 1.2 为什么叫 "Harness"（马具/约束框架）
Harness = 给马套上的缰绳和挽具。**它的核心价值不是"赋予 AI 自由"，而是"约束 AI 不犯蠢"**。
体现为三个"绝不允许"：
- 不允许 AI 跳过阶段自动流转（必须等用户确认）
- 不允许 AI 在没有日志证据时给出根因结论
- 不允许 AI 提交未经过 `/review` 的代码

> **奥卡姆剃刀原则**：Harness 不发明新机制。它把已存在的全局 Skill（`/unified-diag` / `/guided-diag` / `/karpathy-guidelines` 等）按正确顺序"串起来"，加上"用户主导的门控"。**少一个 Skill 不能工作，多一个 Skill 反而是负担**。

## 2. 架构总览

```mermaid
graph TD
    subgraph "规范层 (Root MDs)"
        C["CLAUDE.md"]
        S["SPEC.md"]
        A["AGENTS.md"]
    end

    subgraph "命令层 (.claude/commands/)"
        D1[/"/problem-define"/]
        D2[/"/case-lookup"/]
        D3[/"/plan"/]
        D4[/"/debug"/]
        D5["..."]
    end

    subgraph "执行层 (Global Skills)"
        S1[/"/unified-diag"/]
        S2[/"/guided-diag"/]
        S3[/"/karpathy-guidelines"/]
    end

    C --> D1
    C --> D2
    C --> D3
    A --> D1
    A --> D2
    A --> D3
    D1 --> S1
    D1 --> S2
    D1 --> S3
    D2 --> S1
    D2 --> S2
    D2 --> S3
    D3 --> S1
    D3 --> S2
    D3 --> S3
```

**三层职责划分**：
- **规范层**：定义约束、边界、工作流索引。Claude Code 启动时自动加载 `CLAUDE.md` 和 `AGENTS.md`。
- **命令层**：用户输入指令 → 路由到对应 Skill。每个命令独立可审计，失败可独立重试。
- **执行层**：实际干活的 AI 能力。诊断、评审、提交、沉淀。跨项目共享。

## 3. 5 个被诊断模块地图

这 5 个模块是 Harness 的**诊断目标**，本项目**不修改它们**。

| 模块 | 定位 | 职责 | 边界 |
| :--- | :--- | :--- | :--- |
| `common_widgets` | 基础组件库 | 提供时钟组件 AAR SDK | **禁止**引入上层业务耦合 |
| `MiuiAod` | 锁屏编辑+AOD | 锁屏个性化编辑 + 息屏显示 | 强依赖 common_widgets |
| `MiuiSystemUI` | 系统级显示 | 锁屏显示 + 通知 + 解锁 | 依赖 common_widgets |
| `MiWallpaper` | 壁纸引擎 | 壁纸管理 + 特效渲染 | **独立**渲染管线 |
| `ThemeManager` | 主题管理 | 锁屏模板缩略图 + 主题数据 | 依赖 MiuiAod 数据结构 |

> **「禁止读取」清单**：
> - `agents-harness--xiaomi-project/` — 源项目参考
> - `temps/` — 临时文件
> 这 2 个目录的细节对 AI 隐藏，避免信息污染。

## 4. Harness 三层设计详解

### 4.1 规范层（项目根 Markdown）

| 文件 | 自动加载时机 | 核心内容 |
| :--- | :--- | :--- |
| `CLAUDE.md` | Claude Code 启动时 | 工具约束、权限边界、Karpathy 原则 |
| `SPEC.md` | 人工阅读 | 项目规格、命令清单、验收标准 |
| `AGENTS.md` | Claude Code 启动时 (通过 @ 引入) | 5 个模块依赖图 + 10 步工作流索引 |

> **Harness 自动加载规范 (2026-07 更新)**：已将 `AGENT.md` 重命名为行业标准名 **AGENTS.md** (复数)。通过在 `CLAUDE.md` 顶部添加 `@AGENTS.md` 显式引用，确保了 AI 在启动会话时能自动掌握项目地图与工作流索引。

### 4.2 命令层（10 个 Markdown 命令）
**位置**：`.claude/commands/`

> **为什么是 Markdown 而不是 Python 脚本**？
> 本项目**不写任何代码层调度逻辑**。命令就是一个 `.md` 文件，正文用自然语言告诉 Claude Code 触发时机、调用哪个 Skill、产出归档路径以及门控规则。

### 4.3 执行层（全局 Skills）
命令层只做"路由"，不实现具体诊断逻辑。诊断能力完全来自 Claude Code 全局注册的 Skills，如 `/unified-diag`、`/guided-diag`、`/karpathy-guidelines`、`/review`、`/commit-helper`、`/learn` 等。

## 5. 10 步诊断工作流（核心）

```mermaid
flowchart LR
    A["1. Define"] --> B["2. Lookup"]
    B --> C["3. Plan"]
    C --> D["4. Debug"]
    D --> E["5. Locate"]
    E --> F["6. Fixed"]
    F --> G["7. Verified"]
    G --> H["8. Review"]
    H --> I["9. Commit"]
    I --> J["10. Learn"]
```

> **流转铁律**：每个阶段产出必须**经用户确认**，阶段间流转**必须由用户主动输入下一阶段命令**。**AI 严禁自动跨阶段**。

### 5.1 阶段 A：问题理解（步骤 1-2）
- **步骤 1: `/problem-define`**：落盘附件并抽取结构化信息。
- **步骤 2: `/case-lookup`**：基于 `Layer 1 知识路由` 匹配历史案例，禁止依靠幻觉。

### 5.2 阶段 B：规划（步骤 3: `/plan`）
- **目标**：进入 **plan mode** 输出 `problem-plan.md` 和 `problem-task.md`。

### 5.3 阶段 C：诊断（步骤 4-5）
- **步骤 4: `/debug`**：假设 → 证据 → 验证循环。
- **步骤 5: `/locate`**：证据闭环。严禁在无证据支撑下强行给出根因结论。

### 5.4 阶段 D：修复与验证（步骤 6-7）
- **步骤 6: `/fixed`**：最小化修改。
- **步骤 7: `/verified`**：本地编译验证。

### 5.5 阶段 E：收尾（步骤 8-10）
- **步骤 8: `/review`**：自动化代码评审。
- **步骤 9: `/commit`**：Gerrit 提交规范。
- **步骤 10: `/learn`**：案例沉淀到全局知识库。

## 6. 命令文件五段式模板

所有 10 个命令文件都遵循同一结构：
1. **标题**：`# /command-name`
2. **定义**：一句话说明命令作用
3. **触发**：列出触发时机
4. **执行**：详细步骤清单
5. **门控**：前置依赖、质量门、流转规则

## 7. Trae 通用开发层（平行层）

本项目同时包含 `.trae/` 目录，包含通用开发命令（`/spec`、`/plan`、`/build` 等）和 4 个专业 subagent（`code-reviewer`、`security-auditor` 等）。

## 8. 权限边界与团队协作

- **Always do**：强制依赖诊断 Skill，代码修改遵循 Karpathy 原则，提交流程必须经过 Review。
- **Ask first**：跨模块接口变更，发现未记录的依赖仓库。
- **Never do**：脱离框架使用未授权工具，绕过 Checklist 直接 push 代码。

## 9. 设计权衡

- **命令 = Markdown**：利用 Claude Code 原生能力，零依赖，虽然失去代码层门控，但足够灵活且可审计。
- **10 步流程**：保证每阶段独立可审计，虽然流程较长但大幅提升准确率。
- **用户主导流转**：通过人工把关防止 AI 幻觉，符合"先思考再行动"哲学。

## 10. 相关文件索引

### 10.1 规范层
- `CLAUDE.md`: AI 协作规范
- `SPEC.md`: 项目规格
- `AGENTS.md`: 模块地图 + 工作流索引

### 10.2 命令层
- `.claude/commands/problem-define.md` (第 1 步)
- ... (以此类推)

### 10.3 任务管理
- `tasks/plan.md`: 实施计划
- `tasks/todo.md`: 任务清单 (已全部完成)
