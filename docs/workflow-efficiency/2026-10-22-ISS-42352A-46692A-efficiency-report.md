# 工作流效率诊断报告：ISS-202610-00042352A / ISS-202610-00046692A

> 时间范围：2026-10-20 17:42 ～ 2026-10-22 15:19（约 46 小时，含两个夜间；AI 实际执行时间远小于此，主要是阶段门控等待）
> 执行环境：kiro-cli，Harness 10 步工作流，两单并行
> 问题工作目录：`issue-mgmt/issues/ISS-202610-00042352A/`、`issue-mgmt/issues/ISS-202610-00046692A/`

**总体结论**：两单都在流程内收口。最主要的低效来自 4 次本可以提前避免的方向偏差，以及 1 次说明不清导致的 3 轮来回解释。

## 1. 结果概览

| 项 | 42352A | 46692A |
|---|---|---|
| 走到的阶段 | /problem-define → /locate（第 5 步） | 完整 10 步 |
| 结论 | By Design（需求「AI壁纸视频风格化」10.31 补充：景深壁纸置灰） | 跳转机制已定位到 `CommonDialogActivity.showDialog()`；用户命中条件待新日志（BLOCKED_NEED_REPRO） |
| 对外产出 | IPD 评论 3644568 | IPD 评论 3643423、Gerrit 10774476（+12/−3，仅加诊断日志） |
| 用户纠偏 | 3 次（分析方向、分析的判断点、提供需求文档） | 2 次（不能做运行时验证、自测描述太技术） |
| AI 自我更正 | 1 次（IPD 评论写了未验证的内容） | 1 次（把画报 provider 的默认值当成了证据） |

沉淀：全局 learn 共 23 个文件（shared-skills `50ba413b`）；两单各有本地 `case-deposition.md`。

## 2. 阶段时间线

| 阶段 | 时间 | 备注 |
|---|---|---|
| /problem-define | 10-20 17:42 → 19:47 | 两单附件下载、拆帧、gap_check、Layer 0.5；用户澄清 1 轮 |
| /case-lookup | 10-20 20:35 | 46692A 直接命中 CASE-681；42352A 命中同构 CASE-418 |
| /plan | 10-20 20:43 | 查问题 ROM 源码版本 |
| /debug | 10-20 20:54 → 10-21 14:17 | 读码 + 日志取证；中途用户纠偏、两单上传 IPD |
| /locate | 10-21 14:47 → 14:59 | 读需求文档后 42352A 定为 By Design |
| /fixed | 10-21 15:03 → 20:12 | 代码改动很快，注释说明来回 3 轮 |
| /verified | 10-21 20:14 → 20:18 | 编译 25s，设备 3 场景通过 |
| /review | 10-22 10:34 → 11:08 | 子 Agent 评审，Approve with comments |
| /commit | 10-22 11:08 → 11:34 | 一次 push 成功 |
| /learn | 10-22 14:25 → 14:43 | 沉淀 + 推送 |

## 3. 做得好的地方

- **两单并行**：问题定义、案例匹配、排查计划都是两单一起推进，没有重复劳动。
- **版本对得准**：用 `queryAppSourceByRom` 查到问题版本对应的准确 revision，在独立 worktree 读码，没有拿最新代码分析老问题。
- **证据可复核**：IPD 评论里的日志全部从 bugreport 原文复制，上传后回读核对。
- **关键判别靠日志**：用「`Video check result` 这行有没有打」区分了两种 40013，一行日志就分清了。
- **验证快**：编译 25 秒，三个场景在设备上验证一次通过；评审没有阻塞项，push 一次成功。

## 4. 低效点（按浪费程度排序）

| # | 发生了什么 | 浪费 | 本可以怎样 |
|---|---|---|---|
| 1 | 46692A 的 /plan 里排了设备运行时验证（T7），到 /debug 结束用户才指出用户反馈的问题做不了 | 一个计划分支作废，多 1 轮交互 | 在 /problem-define 阶段就判断「能不能做运行时验证」 |
| 2 | 42352A 以「景深开关」作为分析方向 | 1 轮纠偏 | 先看日志里的 `isUserOpen` 字段，区分是用户开的还是自动开的 |
| 3 | 42352A 的分析停在 40013 的错误码映射，用户指出差异在 `isSupportType` | 1 轮纠偏 | 直接比较正常、异常两条路径上判定函数的返回值 |
| 4 | 已经 blame 到 Change ef1b196046，它带着需求链接，没有去读 | /locate 多 1 轮 | 判定是不是 By Design 之前，先读引入 Change 里的需求文档 |
| 5 | 修复代码里那条「短路求值」注释写得不清楚 | 3 轮问答（16:30 → 19:56 → 20:12） | 注释直接写成「与原逻辑一致：前面条件已命中时不调用，日志记 null 表示未查询」 |
| 6 | 「要不要 cherry-pick 到 release 分支」连续问了 3 次用户都没回 | 噪音 | 问一次给出默认做法，之后不再重复 |
| 7 | commit 的自测描述写成了 `am start` | 1 轮 | 对外文案一开始就用业务语言描述操作 |

## 5. 环境和工具上的阻碍

| 阻碍 | 影响 | 当时怎么处理 |
|---|---|---|
| IPD 查附件链接接口返回 429（请求太频繁） | 46692A 附件下载一度卡住 | 按附件编号拼出 CDN 地址直接下载 |
| GitNexus 不可用：MiuiAod 缺登录 token（AUTH_REQUIRED），ThemeManager 没配索引（NOT_FOUND） | 没法查调用关系图 | 改为直接搜源码加 git blame |
| bugreport 的 main 缓冲从 14:53:07 才开始，问题发生在 14:52:25 | 46692A 无法定位用户命中的条件 | 补一行定位日志，等下次反馈 |
| 建读码 worktree 时第一次用了相对路径，建到了 miuiAod 里面 | 返工 1 次 | 改用绝对路径重建 |
| IPD 评论里英文双引号被多层转义；「@产品」只是文字 | 显示效果差，产品不会收到通知 | 提醒用户人工 @ 并检查显示 |

## 6. 改进建议

1. 在 /problem-define 的 Layer 0.5 里加一项：「问题来源是测试还是用户反馈，能不能做运行时验证」。
2. 在 /debug 开头加一步：先 grep `beginning of main`，确认应用日志有没有覆盖到问题发生的时刻。
3. 把「blame 到的提交里有需求链接就先读」写进 /locate 的检查清单（已沉淀为 `CHECK-20261022-143000-diag-conclusion-and-log-change`）。
4. 修复代码里的注释、commit 的 Test 字段、IPD 评论统一用别人一读就懂的说法。
5. 需要用户拍板的事一次列全并给出默认选项；用户没回复就按默认做，不重复追问。
6. 环境侧：配好 GitNexus token，确认 ThemeManager 是否要建索引；IPD 接口限流时默认直接走 CDN 下载。

## 7. 相关产物索引

- 阶段文档：两个问题工作目录下的 `问题结构化定义.md`、`case/`、`task/`、`debug/`、`root-cause.md`；46692A 另有 `fix-summary.md`、`verify-report.md`、`review-report.md`、`commit-info.md`
- 沉淀：`~/.claude/repositories/shared-skills/skills/unified-diag/contrib/chenyangye/`（CASE / PATCH / DETECT / INSIGHT / CHECK / DEBUG / review-history / reports）
- 纠偏反思详表：`contrib/chenyangye/insights/INSIGHT-20261022-143000-fix-iteration.md`
