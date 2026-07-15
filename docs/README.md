# docs/

本目录用于存放 Harness 工作流运行过程中产生的**联调产出物、阶段交付物和复盘文档**。

## 顶层规范文档（位于工程根目录，不放入本目录）

| 文件 | 用途 |
|---|---|
| `SPEC.md` | 项目规格与设计总纲 |
| `CLAUDE.md` | AI 协作规范（Claude Code 启动时自动加载） |
| `AGENTS.md` | 项目地图与 10 步诊断工作流索引（通过 CLAUDE.md 引入） |

> `CLAUDE.md` 和 `AGENTS.md` 必须保留在工程根目录。`CLAUDE.md` 由 Claude Code 自动加载，其通过 `@AGENTS.md` 语法引入项目索引。
> `tasks/plan.md` 和 `tasks/todo.md` 是 `/plan` 和 `/build` 技能的约定路径，同样保留在根目录。

## 命令入口（位于 `.claude/command/`）

10 个 Harness 命令文件统一存放在 `.claude/command/`，不放入本目录。

## 本目录预期内容

随着 Harness 工作流实际运行，本目录将逐步沉淀：

- 联调阶段产出的 `problem-define.md`、`plan.md` 等结构化文档
- 跨阶段复盘或总结文档
- 其他需要归档的分析材料

产出物的具体命名与子目录结构，由当次工作流的用户在运行时决定。
