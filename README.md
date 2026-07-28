# 小米锁屏生态 AI 诊断 Harness

一套面向小米锁屏生态的 AI 智能诊断工作流（Agent Harness）。通过规范化的技能调用与命令式阶段流转，把「问题定义 → 根因定位 → 修复提交」串成一条可重复、可审计的流水线。

> 元仓库（规范 + 命令 + Skills 目录），不直接存放业务源码。5 大业务模块仓库统一存放在自定义目录下。

## 1. 核心仓库

| 仓库 | 定位 | 职责 |
|---|---|---|
| `common_widgets` | 基础组件库 | 时钟组件 AAR SDK，向 AOD / 锁屏 / 主题提供通用渲染与布局 |
| `MiuiAod` | 锁屏编辑与息屏显示 | 个性化编辑（一站式 / 十字楼）、AOD 功能；依赖 `common_widgets` |
| `MiuiSystemUI` | 系统级显示与交互 | 锁屏显示、通知面板、解锁流程；依赖 `common_widgets`，消费 `MiuiAod` 的配置 |
| `MiWallpaper` | 系统壁纸引擎 | 壁纸管理、特效渲染（景深 / 模糊）；通过 API 与跨进程通信解耦 |
| `ThemeManager` | 主题与个性化数据 | 锁屏模板缩略图、主题个性化预置壁纸；高度依赖 `MiuiAod` 的数据结构 |

模块边界与依赖关系详见 [AGENT.md](./AGENT.md)。

## 2. 10 步诊断工作流

按命令式阶段流转，**每个阶段必须由用户主动确认并显式调起下一阶段命令**，禁止 AI 自行跨阶段：

| # | 命令 | 关键依赖 Skill | 阶段产出 |
|---|---|---|---|
| 1 | `/problem-define` | `/unified-diag` 或 `/guided-diag`（layer 0 / gap_check / layer 0.5） | 结构化问题文档 |
| 2 | `/plan` | `AGENT.md` + 阶段 1 产物 | 排查与修复路径规划 |
| 3 | `/case-lookup` | `/unified-diag` Layer 1 知识路由 | 命中案例 / 知识 |
| 4 | `/debug` | `/karpathy-guidelines` + `/unified-diag`（Layer 2~4、铁律）+ `/guided-diag`（Phase 3） | 运行时证据链 |
| 5 | `/locate` | 同 Debug 阶段 | 根因（模块 / 文件 / 行号） |
| 6 | `/fixed` | `/karpathy-guidelines` | 最小化代码修复 |
| 7 | `/verified` | — | 本地编译 / 整包验证通过 |
| 8 | `/review` | 全局 `/review` | 自动化评审报告 |
| 9 | `/commit` | 全局 `/commit-helper` | 合规 Commit Message + 推送 |
| 10 | `/learn` | 全局 `/learn` | 知识沉淀到统一诊断库 |

完整阶段说明与门控规则见 [AGENT.md](./AGENT.md) 第 2、3 节。

## 3. 仓库结构

```text
agents-harness--xiaomi-project/
├── SPEC.md                        # 项目规格与设计总纲
├── CLAUDE.md                      # AI 协作规范（Claude Code 启动时自动加载）
├── AGENT.md                       # 模块地图 + 10 步工作流索引
├── README.md                      # 本文件
├── .claude/
│   ├── commands/                  # 10 个阶段命令（problem-define / plan / ...）
│   └── skills/                    # 本项目内 Skills（本项目主要复用全局 skills）
├── docs/                          # 工作流运行产出的联调 / 复盘文档
└── tasks/
    ├── plan.md                    # 实现计划
    └── todo.md                    # 任务清单与验收记录
```

> **注意**：`CLAUDE.md` 与 `AGENT.md` 必须保留在工程根目录，Claude Code 启动时会自动加载。命令文件统一放在 `.claude/commands/` 下。

## 4. 快速开始

> 使用说明见 [docs/USAGE.md](./docs/USAGE.md)。

1. 在 Claude Code 中打开本仓库，会自动加载 `CLAUDE.md` 与 `AGENT.md`。
2. 从 `/problem-define` 开始，按 10 步流程依次推进。
3. 任意阶段产出物需要用户确认后才进入下一阶段。
4. 阶段产出的中间文档（结构化问题定义、计划、复盘等）建议归档到 [docs/](./docs/README.md)。

## 5. 强制约束

- **唯一核心工具**：以 Claude Code 为唯一开发调试框架，所有调度、生成、提交必须基于其能力（全局 Skills）。
- **Case-lookup 专用**：案例匹配必须统一走 `/unified-diag` 的 `Layer 1 知识路由`，禁止使用其他技能替代。
- **Review → Commit 链路**：提交流程必须先调 `/review`，再调 `/commit-helper`，不允许跳过。
- **Learn 强制询问**：提交完成后必须主动询问用户是否调用 `/learn` 进行知识沉淀。
- **领域限定**：仅授权操作 `MiuiAod` / `MiuiSystemUI` / `MiWallpaper` / `ThemeManager` / `common_widgets` 五个模块。
- **沟通语言**：必须中文回复；风格简洁直白，避免过度术语化。

完整规范见 [CLAUDE.md](./CLAUDE.md)。

## 6. 相关文档

- [SPEC.md](./SPEC.md) — 项目规格、技术栈、验收标准
- [CLAUDE.md](./CLAUDE.md) — AI 协作规范、权限边界、技能调用约束
- [AGENT.md](./AGENT.md) — 模块依赖地图、10 步工作流、命令触发机制
- [docs/README.md](./docs/README.md) — 联调产出物与复盘文档归档说明
- [tasks/plan.md](./tasks/plan.md) — 实现计划
- [tasks/todo.md](./tasks/todo.md) — 任务清单与验收记录
