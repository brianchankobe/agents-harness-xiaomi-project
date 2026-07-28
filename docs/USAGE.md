# 使用说明

> 适用对象：组内首次接触本 Harness 框架的同学，以及已经熟悉 Claude Code 但首次使用本工作流的同学。
>
> 阅读建议：第一次接入按顺序看"环境准备 → 核心规则 → 10 步流程"；日常使用直接查"阶段命令速查"与"常见错误"。

---

## 1. 这是什么

本仓库是基于 `common_widgets`、`MiuiAod`、`MiuiSystemUI`、`MiWallpaper`、`ThemeManager` **五个**模块代码设计的 AI 诊断工作流约束框架（Agent Harness）。

- **它不存业务代码**，而是一份"诊断规范 + 阶段命令 + 入口配置"的元仓库。
- **它把"问题定义 → 根因定位 → 修复提交"串成 10 个阶段**，由你显式调起，AI 不能自动跨阶段。
- **当前实现工具是 Claude Code**：所有调度、生成、提交都基于其全局 Skills（详见 §3.2 工具可替换说明）。

诊断的目标范围限定在 5 个模块：

| 模块 | 职责 |
|---|---|
| `common_widgets` | 时钟组件 AAR SDK |
| `MiuiAod` | 锁屏编辑 + AOD |
| `MiuiSystemUI` | 锁屏显示 + 系统解锁 |
| `MiWallpaper` | 壁纸管理与特效 |
| `ThemeManager` | 主题个性化与模板缩略图 |

> 模块依赖关系与边界定义见 [AGENTS.md](../AGENTS.md)。

---

## 2. 环境准备

第一次接入只需要做两件事：**解压项目 + 拉取 5 个模块仓库（放在 meta 仓库目录内）**。完成后在 `agents-harness--xiaomi-project/` 目录下启动 Claude Code 即可。

### 2.1 解压项目压缩包

1. 把本仓库的压缩包（zip/tar.gz）放到目标工作目录，例如 `/home/mi/work/agents-harness`。
2. 解压后确保当前目录直接是 `agents-harness--xiaomi-project/` 的内容（`CLAUDE.md`、`AGENTS.md`、`.claude/` 等在根目录可见）。

> **关键**：不要把目录再嵌套一层。Claude Code 启动时会自动加载根目录的 `CLAUDE.md`，目录结构错位会导致规范失效。

### 2.2 下载 5 个关联代码仓库

在 `agents-harness--xiaomi-project/` **目录内**依次拉取 5 个业务模块仓库。**目录名必须与下表完全一致**（后续命令中的相对路径均以 `agents-harness--xiaomi-project/` 为锚点）：

| 目录名 | 仓库 | 用途 |
|---|---|---|
| `common_widgets/` | 时钟组件 AAR SDK | 通用渲染与布局 |
| `MiuiAod/` | 锁屏编辑 + AOD | 个性化编辑、AOD 功能 |
| `MiuiSystemUI/` | 锁屏显示 | 锁屏显示、通知、解锁 |
| `MiWallpaper/` | 壁纸引擎 | 壁纸管理与特效 |
| `ThemeManager/` | 主题 | 模板缩略图、主题壁纸 |

完成后目录长这样（仅示例）：

```text
/mnt/work/agents-harness--xiaomi-project/   ← 本仓库（meta，根目录）
├── CLAUDE.md
├── AGENTS.md
├── .claude/
├── docs/
├── common_widgets/                          ← 业务模块 1（位于 meta 仓库内）
├── MiuiAod/                                  ← 业务模块 2
├── MiuiSystemUI/                            ← 业务模块 3
├── MiWallpaper/                             ← 业务模块 4
└── ThemeManager/                            ← 业务模块 5
```

### 2.3 启动 Claude Code 并验证

1. 进入 `agents-harness--xiaomi-project/` 目录，在该目录下启动 Claude Code（**不要在父目录或子目录里启动**，否则根目录的 `CLAUDE.md` 不会被自动加载）。
2. 启动时 Claude Code 会自动加载根目录下的 `CLAUDE.md`（规范）和 `AGENTS.md`（模块地图）。
3. 验证方式：在对话中让 AI 复述"本仓库的 5 个模块名"和"诊断流程共几步"，回答正确即表示环境就绪。

### 2.4 环境准备 Checklist

- [ ] 本仓库已解压，根目录可见 `CLAUDE.md` / `AGENTS.md` / `.claude/`
- [ ] 5 个业务模块仓库已克隆到 `agents-harness--xiaomi-project/` 目录内，目录名与 §2.2 表中完全一致
- [ ] Claude Code 能自动加载 `CLAUDE.md`
- [ ] AI 能正确复述模块列表与工作流阶段数

> 环境就绪后，下一步阅读"核心规则"。

---

## 3. 核心规则（必读）

使用本框架前，**把这一节的规则刻进脑子**。它们决定了 AI 在每个阶段会怎么做事、你能怎么干预。

### 3.1 阶段门控：禁止 AI 自动跨阶段

10 步诊断流程必须由你**逐阶段显式调起**。AI 不能自动跨阶段、不能合并阶段、不能跳步。

- **为什么**：每阶段产出都是下一阶段的输入。中间任何一步没经你确认，下游就会基于错误前提继续推。
- **你的动作**：
  - 看到阶段产出后，**先读、再判断**。OK 才主动调起下一条命令。
  - 不 OK 就让 AI 改/补，不要凑合通过。
  - 想让 AI "接着干"？**必须显式打下一条命令**，不能说一句"继续"就当跨阶段。

### 3.2 现在用什么工具跑

- **现在**：主要是在终端该目录下启动claude code, 通过项目中claude 命令和skill去调度和执行
- **不变**：下面 §3.7 表格里那几条规则，是框架层面的硬要求，不管换什么工具都得遵守。

### 3.3 领域限定

只有 5 个模块是授权范围：`common_widgets` / `MiuiAod` / `MiuiSystemUI` / `MiWallpaper` / `ThemeManager`。

- 跨模块接口改动（比如 `common_widgets` 与 `MiuiAod` 同时改）→ **先停下来问 AI 是否要继续**。
- 出现 `AGENTS.md` 没列出的仓库 → **停下来问**，不要默认 AI 可以改。

### 3.4 证据导向：你的素材决定诊断质量

AI 的所有结论都必须建立在"日志 / 代码检索 / git 历史"之上，**禁止凭空猜测**。作为使用者你要做：

- 复现 bug 时：**说清楚操作步骤、设备/版本、出现条件**。
- AI 要日志时：会给你具体的 `adb logcat` / `dumpsys` / `grep` 命令，**你跑完把输出贴回来**。
- 偶现问题：除了日志，**提供出现的时间窗、设备状态、能复现的最小步骤**。
- 你自己也不确定时：**直接说不确定**，让 AI 帮你拆问题；不要给 AI 喂错误前提。

### 3.5 修改最小化

进入 `/fixed` 阶段后，AI 的改动必须：

- 只改必须改的部分（"手术式修改"）。
- 不顺手"清理"邻居代码、不加投机性配置。
- 风格与现有代码保持一致。

**你 review 时**：如果发现改动范围超出问题本身，让 AI 退回重做或拆 commit。

### 3.6 沟通规范

- 全程**中文回复**，简洁、说人话、避免堆术语。
- AI 自己不确定 → **它必须问你**，不要让它猜。
- 你对 AI 行为有疑问 → 直接在对话里质疑。

### 3.7 强制约束一览

| 规则 | 触发场景 | 违反后果 |
|---|---|---|
| 阶段必须由你显式调起 | 每个命令 | AI 跨阶段自动执行 → 拒绝，继续等你下一条命令 |
| `/case-lookup` 必须走 `/unified-diag` Layer 1 | 阶段 2 | 案例匹配可能幻觉 |
| 提交前必须先 `/review` | `/commit` 前 | 跳过 review 直接 commit 会被拒 |
| 提交后必须主动询问 `/learn` | `/commit` 后 | 知识不沉淀，案例库不增长 |
| 改动只在 5 个授权模块内 | `/fixed` 阶段 | 跨模块改动要先获得你确认 |

---

## 4. 10 步诊断流程总览

**一句话**：你给一个 bug，AI 带着你按 10 步把它修掉并提交。

每步是一个独立阶段，AI 做完就停下等你确认。**OK 才走下一步**。

### 4.1 流程图

```mermaid
flowchart LR
    A[1. 问题定义] --> B[2. 案例匹配] --> C[3. 分析规划] --> D[4. 代码调试] --> E[5. 根因定位] --> F[6. 修复实施] --> G[7. 效果验证] --> H[8. 代码评审] --> I[9. 提交] --> J[10. 沉淀]
```

> 严格 1→2→3→…→10 顺序，**不能跳、不能并、不能跳过你的确认**。

### 4.2 阶段总表

| # | 命令 | 一句话 | 阶段产出 | 你的主要动作 |
|---|---|---|---|---|
| 1 | `/problem-define` | 把模糊问题变结构化 | `problem-define.md` | 给原始材料（日志/IPD/截图/复现步骤） |
| 2 | `/case-lookup` | 查历史相似案例 | `case-match-info.md` | 补历史背景、确认问题定义 |
| 3 | `/plan` | 规划排查与修复路径 | `problem-plan.md` + `problem-task.md` | 看路径 OK 不 OK |
| 4 | `/debug` | 收集运行时证据 | 证据链（假设+日志） | 跑 AI 给的命令、贴日志回来 |
| 5 | `/locate` | 锁定根因 | 根因定位（模块+文件+行号） | 确认根因说得通 |
| 6 | `/fixed` | 最小化代码修复 | 代码 diff | 看 diff 范围是否最小 |
| 7 | `/verified` | 验证修复有效 | 编译/真机验证记录 | 跑回归、看效果 |
| 8 | `/review` | 自动化评审 | review 报告 | 看 review、决定能否 commit |
| 9 | `/commit` | Gerrit 提交 | Gerrit change 链接 | 确认 commit 信息合规 |
| 10 | `/learn` | 沉淀到知识库 | `case-deposition.md` | 看沉淀内容对不对 |

### 4.3 流转规则

- **顺序强约束**：1→2→3→…→10 严格顺序，**不能跳、不能并、不能回退到任意阶段**。
- **每阶段你必须确认**：AI 给出产出后，**你看完说"OK"或指出问题**，才能调起下一条命令。
- **AI 不会自动"接着干"**：你说"继续"AI 不会自己走下一步；**必须显式打 `/xxx`**。
- **允许暂停/退回**：任何阶段你觉得 AI 在瞎搞，立刻打断让它重新论证；可以退回上一阶段重做。

### 4.4 你和 AI 的分工

- **你提供**：原始材料（截图/日志/IPD）、业务上下文、确认/驳回/补充。
- **AI 提供**：结构化输出、代码检索、日志分析、命令生成、commit 起草。
- **双方共担**：每一步"OK / 不 OK"判断，必须由**你**显式做。

> 详细命令用法见 §5 阶段命令详解。

---

## 5. 阶段命令详解

> 这一节是**速查手册**：每个命令的"触发 / 输入 / AI 行为 / 产出 / 常见坑"。
> 第一次用按顺序读；日常使用直接按命令名查。

### 5.1 `/problem-define` — 把模糊问题变结构化

- **触发场景**：拿到一个 bug 报告/IM 截图/IPD 链接，准备开始诊断。
- **你要给 AI 什么**：
  - 原始材料：截图、IPD 链接、日志片段、复现步骤、设备/版本号。
  - 越具体越好。**只说"AOD 闪屏有问题"几乎等于没说**。
- **AI 做什么**：
  1. 调用 `issue-workdir-init` 初始化一个工作目录。
  2. 调用 `define-clear-problem` 抽取结构化信息。
  3. 通过多轮 `gap_check` 追问（你必须回应，不许敷衍）。
- **阶段产出**：工作目录下的 `problem-define.md`（结构化问题定义文档）。
- **常见坑**：
  - 嫌麻烦不给日志 → 后面所有阶段都没基础。
  - AI 追问时不耐烦 → 跳过追问会让 AI 基于错误前提继续推。
  - 不等 AI 输出 `problem-define.md` 就急着调下一步 → 违反阶段门控。

### 5.2 `/case-lookup` — 查历史相似案例

- **触发场景**：`/problem-define` 产出已经过你确认。
- **你要给 AI 什么**：说一句"问题定义 OK，进入案例匹配"即可。
- **AI 做什么**：
  - 强制走 `/unified-diag` 的 `Layer 1 知识路由`（**这是硬约束，不能换**）。
  - 在工作目录下创建 `case/`，输出 `case-match-info.md`。
- **阶段产出**：`case/case-match-info.md`（命中的历史案例/知识条目）。
- **常见坑**：
  - 跳过这一步直接 `/debug` → 浪费排查时间，可能重复踩坑。
  - 让 AI 用"经验"代替案例匹配 → 容易幻觉，不准。

### 5.3 `/plan` — 规划排查与修复路径

- **触发场景**：`/case-lookup` 命中案例已读，确认能借鉴。
- **你要给 AI 什么**：确认案例匹配结果可接受。
- **AI 做什么**：
  - **进入 plan mode**，不能直接动手。
  - 输出 `problem-plan.md`（分析假设 + 排查方向）。
  - 输出 `problem-task.md`（具体执行步骤清单）。
  - 两份文件归档到工作目录的 `task/` 子目录。
- **阶段产出**：`task/problem-plan.md` + `task/problem-task.md`。
- **常见坑**：
  - 不看 plan 就说 OK → 方向错了后面跑偏。
  - AI 没进 plan mode 就开始调代码 → 违反规范，必须打断。

### 5.4 `/debug` — 收集运行时证据

- **触发场景**：`/plan` 路径已确认 OK。
- **你要给 AI 什么**：
  - 确认计划 OK。
  - AI 在过程中会给你具体的命令（`adb logcat` / `dumpsys` / `grep` 等），**你跑完贴回来**。
- **AI 做什么**：
  - 加载 `/karpathy-guidelines` + `/unified-diag`（Layer 2 代码分析、Layer 3 运行时验证、Layer 4 输出）+ `/guided-diag` Phase 3。
  - 按"假设 → 证据 → 验证结论"逐步推进，**禁止跳步**。
  - 输出证据链（哪些假设成立/不成立，对应日志）。
- **阶段产出**：诊断过程记录（落在工作目录某份 md 里）。
- **常见坑**：
  - AI 跳步直接给结论（没日志支撑）→ 立刻打断，让它补证据。
  - 你只贴日志不解释上下文 → AI 不知道背景，没法关联。
  - 偶现问题只贴一次日志 → 不够，需要"时间窗 + 多次复现"的样本。

### 5.5 `/locate` — 锁定根因

- **触发场景**：`/debug` 的证据链已 OK。
- **你要给 AI 什么**：确认证据链可以支撑结论。
- **AI 做什么**：
  - 基于证据链定位根因，**必须给出模块 + 文件 + 行号**。
  - 必须解释"为什么"和"怎么触发"。
  - 定位后与你确认，再进入 `/fixed`。
- **阶段产出**：根因定位说明（与用户确认的对话记录 + 文档归档）。
- **常见坑**：
  - AI 给了定位但没解释机制 → 不能接受，让它补"为什么"。
  - 定位指向"可能"而不是"确认" → 证据不够，回 `/debug` 再补。
  - 你不假思索就接受 → 出错成本在 `/fixed` 阶段才暴露，太晚。

### 5.6 `/fixed` — 最小化代码修复

- **触发场景**：`/locate` 根因已与你确认。
- **你要给 AI 什么**：确认根因 OK。
- **AI 做什么**：
  - 加载 `/karpathy-guidelines`（最小化修改 + 手术式风格）。
  - 只改根因指向的那几行/那个文件，**不**顺手"清理"邻居代码。
  - 输出代码 diff（一般在工作目录的 patch 或 PR diff）。
- **阶段产出**：代码改动（diff）。
- **常见坑**：
  - AI 改多了（顺手重构/加新功能）→ 必须打回，让它退回。
  - AI 改了非授权模块的代码 → 违反 §3.3 领域限定。
  - 你不读 diff 就说 OK → 出错成本到 `/verified` 才暴露。

### 5.7 `/verified` — 验证修复有效

- **触发场景**：`/fixed` 改动已确认。
- **你要给 AI 什么**：确认 diff OK。
- **AI 做什么**：
  - 本地编译验证。
  - 或整包验证（推到真机跑回归）。
  - 输出验证结果（编译日志/真机截图/回归测试结论）。
- **阶段产出**：验证记录。
- **常见坑**：
  - 只跑了编译没跑真机 → UI 类问题编译过但实际仍错。
  - 没跑回归 → 修了 A 坏了 B。
  - 急着 commit 没真机验证 → `/review` 阶段会被打回。

### 5.8 `/review` — 自动化评审

- **触发场景**：`/verified` 验证通过。
- **你要给 AI 什么**：确认验证 OK。
- **AI 做什么**：
  - 调用全局 `/review` 技能。
  - 输出多维度评审报告（正确性、可读性、架构、安全、性能）。
  - 报告里会列具体问题与建议。
- **阶段产出**：review 报告。
- **常见坑**：
  - 跳过 `/review` 直接 `/commit` → 违反 §3.7 强制约束，被拒。
  - review 报告有红线问题不处理 → 必须先解决再 commit。
  - 误把"建议"当"必须" → 区分严重级别，自己判断要不要改。

### 5.9 `/commit` — Gerrit 提交

- **触发场景**：`/review` 报告已读，问题已处理或确认可接受。
- **你要给 AI 什么**：确认 review 通过。
- **AI 做什么**：
  - 调用全局 `/commit-helper` 生成合规 commit message。
  - 执行 Bugfix Checklist 自检。
  - 推送到 Gerrit，输出 change 链接。
- **阶段产出**：Gerrit change 链接 + commit message。
- **常见坑**：
  - 跳过 review 直接 commit → 必被拒（见 §3.7）。
  - commit message 写得很笼统 → 必须包含 bugfix 方法论 7 项 checklist。
  - 不知道改了几个文件 / 改动范围混乱 → 提前 `git status` 自己过一遍。

### 5.10 `/learn` — 沉淀到知识库

- **触发场景**：`/commit` 已完成，change 链接已拿到。
- **你要给 AI 什么**：确认 commit OK。
- **AI 做什么**：
  - 调用全局 `/learn` 技能。
  - 抽取症状、根因、修复方案、教训。
  - 输出 `case-deposition.md`（本地）+ 全局知识库更新。
- **阶段产出**：`case-deposition.md` + 全局案例库新增条目。
- **常见坑**：
  - 跳过 `/learn` → 案例不沉淀，下次类似问题重新踩坑。
  - 沉淀内容敷衍（只贴 commit 链接）→ 别人看不懂，必须含"症状 / 根因 / 方案 / 教训"四要素。
  - 写完不读就归档 → 你要 review 一下沉淀内容是否准确。

---

## 6. 产物归档约定

每个阶段都会在**问题工作目录**留下产物。了解产物位置和命名，你才能快速 review、回头追溯。

> 本节内容全部对齐 `.claude/commands/*.md` 与 `.claude/skills/issue-workdir-init/SKILL.md` 的实际定义。

### 6.1 问题工作目录

`/problem-define` 阶段会先调 `issue-workdir-init` skill 创建**唯一**的工作目录，路径在工程根目录下：

```text
issue-mgmt/issues/<name>/
├── attachments/                  ← 阶段 1 落盘的原始材料（只读）
│   ├── bugreport/
│   ├── screenshot/
│   └── video/
├── case/                         ← 阶段 2 目录
│   └── case-match-info.md
├── task/                         ← 阶段 3 目录
│   ├── problem-plan.md
│   └── problem-task.md
├── debug/                        ← 阶段 4 目录
│   └── debug-evidence.md
├── root-cause.md                 ← 阶段 5
├── fix-summary.md                ← 阶段 6
├── verify-report.md              ← 阶段 7
├── review-report.md              ← 阶段 8
└── case-deposition.md            ← 阶段 10
```

**`<name>` 怎么定**（由 `issue-workdir-init` 自动判定）：

- 优先从你输入里提取 `ISS-xxx` / `BUGOS2-xxx` 形式的 IssueKey。
- 找不到就用 `LOCAL-YYYYMMDD-HHMMSS`（本地时间戳）兜底。

### 6.2 阶段 ↔ 真实产物对照

| 阶段 | 命令 | 产物文件 | 位置 | 怎么看 |
|---|---|---|---|---|
| 1 | `/problem-define` | 问题结构化文档（AI 命名）+ 原始材料 | 工作目录根 + `attachments/*/` | 看信息是否齐全、方向是否对 |
| 2 | `/case-lookup` | `case-match-info.md` | `case/` | 看命中的历史案例是否相关 |
| 3 | `/plan` | `problem-plan.md` + `problem-task.md` | `task/` | 看排查路径是否合理 |
| 4 | `/debug` | `debug-evidence.md` | `debug/` | 看证据链是否完整（每个假设有日志对应） |
| 5 | `/locate` | `root-cause.md` | 工作目录根 | 看根因是否含"模块 + 文件 + 行号 + 为什么" |
| 6 | `/fixed` | `fix-summary.md` | 工作目录根 | 看 diff 范围是否最小、是否只动根因相关代码 |
| 7 | `/verified` | `verify-report.md` | 工作目录根 | 看验证方式 / 环境 / Pass-Fail / 副作用观察 |
| 8 | `/review` | `review-report.md` | 工作目录根 | 看评审结论与建议优化项 |
| 9 | `/commit` | Gerrit change 链接 + Change-Id | （不落工作目录） | 看 commit message 是否合规 |
| 10 | `/learn` | `case-deposition.md` | 工作目录根 | 看沉淀内容是否含"症状 / 根因 / 方案 / 教训"四要素 |

### 6.3 归档原则

- **不要手动改工作目录里的 md**——除非你明确知道在改什么；这些是 AI 内部产物，改了 AI 可能误判。
- **attachments 是只读**：`bugreport / screenshot / video` 落盘后不要再动；补充材料走新的 attachments 路径。
- **完结的 bug 想给同事看**：把整个工作目录 `cp -r` 丢到 `docs/case/<date>-<name>/`。
- **不要把工作目录 commit 进仓库**：`issue-mgmt/issues/` 通常在 `.gitignore` 里，不要手动 `git add`。
- **每个 bug 独立目录**：别把两个 bug 塞同一个工作目录，产物会串。

---

> 文档结束。后续如需扩展，按本结构追加新章节。
