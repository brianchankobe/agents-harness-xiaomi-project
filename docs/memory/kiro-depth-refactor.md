# 景深重构项目记忆（Kiro 对话导入）

> 导入时间：2026-12-23。来源：本机 Kiro 会话（`~/.kiro/sessions/`）与导出包 `kiro-77506275-景深重构会话.tar.gz`。
> 用途：MiniMax Code 项目记忆（topic file）；做景深重构（S0/切片 A/B/C/S3 及后续）相关任务前先读本文。

## 1. 任务背景

- 仓库：MiuiAod（锁屏编辑 keyguardeditor）；开发 worktree `platform/packages/apps/MiuiAod-depth-slice-a`，分支 `refactor/depth-slice-a`；代码与模块边界见 `AGENTS.md`。
- 重构目标（SR_S_84015）：统一锁屏编辑景深状态 `hierarchyStatus` 的更新（原 4 个文件约 47 处直接写）和「能否开启」的判断（约 45 处，口径不一）；按钮由状态决定，不再点击时先自翻转。
- 历史问题：开关状态不同步 45 条 + 判断错误 34 条；景深人工问题单 161 条（57 未关）。
- 景深 7 个状态值：不支持、用户开、用户关、避让开、避让关、视频开、视频关。
- 原则：主线行为不变；15 处守卫行为保持；不改 `magicType` 持久化格式与对外接口；历史修复补上的条件一个都不能丢；只改 MiuiAod 编辑器内部。

## 2. 路线、范围与已定决策

- **S0 基线单测**：完成（Gerrit 11209926）。
- **切片 A**（受控按钮 + DepthController 收口）：完成（11496462）；**切片 A characterization 单测**（11496461）。
- **切片 B**（滤镜/画报守卫收口）：完成（11562327）。
- **切片 C**（剩余 28 处写入收口）：完成（11603119）。
- 以上 + S3 同 topic `depth-state-refactor`。
- **S1**（读取方改读 DepthState、`magicType` 写入收口）：用户决定本期不做。
- **S2b**（视频景深生成会话）：用户决定本期不做。
- **S4/S5**（容器/时钟层接口、前景背景时钟对）：后续，未开始。
- **S3（景深可用性统一）**：用户 2026-12-21 决定采用**乙方案 v2**：「先搭建事实 → 一处派发 → 统一判断 → 更新状态 → 按返回结果调整渲染」，两段式 decide/commit：
  - 新增 `DepthFacts`（14 个现读属性接口）、`DepthAvailability`（纯函数规则）、`DepthDecision`（决策结果 + `DepthStep`）、`DepthGateway`（View 侧入口）；
  - `DepthController` 新增 `decide` / `commit` / `decideDetached`；删除 `avoidOutcome` / `templateOutcome` 与 `DepthDemoConfig.kt`；
  - 事件只带事实/结论；`Load.DepthNotEnabled` → `Load.EnableCheck`；新增 `FactEvent`、`Segmented(verdict)`、`MaskApplied(depthEnabled)`、`SegmentVerdict`；
  - `DepthState` 不单独存，按 `hierarchyStatus` + 壁纸信息现算（on / pending / block）。
- **统一口径版取消**（2026-12-21 修订）：差异 #1/#2/#4/#8 按原逻辑统一（看不看国际版画报保持原样：不看就继续不看；差异 8 保持国内置灰/国际不显示的现状），以后再加看画报。
- **拿不到时钟层**：保留原兜底（选播放器两处 `?: false` 是「桌面不放景深视频」，不能合并成 true；锁屏模板实测拿不到时钟层 0 次；其余按原写法保留）。
- **单事实不再包一层**：`DeviceUtil.isSupportHierarchyDevices` / `FileUtil.isSupportVideoDepth` 保持原函数；只收「≥2 事实组合 + 置灰提示」进 `DepthAvailability`。
- **判断时机/线程不变**：View 在原调用点、原时刻读事实传给纯函数；不提前收集对象（避免多读/改时序）；抠图设置、Taiyi 等按需读取。
- **评审遗留小清理并入 S3 同一 change**（P1）：删 `DEPTH_CONTROLLER_DEMO`、handler 单槽位注释、场景单测参数改名与 glass 分支对齐 `bitmap != null`。

## 3. Kiro 阶段关键结论与实测

- **拿不到时钟层**：pandora 锁屏模板两轮共 137 次判断 0 次；仅桌面模板（HOME_WALLPAPER）会发生，所以选播放器 `:1598/:4150` 的 `?: false` 必须保留。
- **国际版画报**：进入编辑页时画报已开 → klee 12 个入口都没有景深按钮（只剩「壁纸」）；国内只有当前模板（轮播模板）整排按钮不显示，其余 12 处入口与画报关时一样（pandora 实测）。
- 「编辑中途打开画报再切时钟」klee 上走不到（系统设置与画报 app 返回值不一致）。
- 时钟层为空的 3 种默认写法（`?: true`、`?: false`、`== true`）保留原逻辑。
- 34 条「判断错」问题单分类：口径不一致（S3 能解）/ 时序 / 不在编辑页 / 产品设计。
- 涂鸦模板抠图判断（DoodleTemplateView）单独一个函数；`HierarchyImageView.isSupportHierarchy`（会话外，PadB 口径不同）不在本次范围。
- 其他已知坑：`EffectsTemplateView:1615/1642` 加载框 show/hide 两次求 `shouldEnableHierarchy()` 有卡住风险；`KgVisualCheckBox` 只存一个监听器导致置灰提示旧副本失效；`EffectsTemplateView:1115` 滤镜支持条件；`BaseTemplateView:2170` 国际版画报不建景深按钮；`EditFragment.kt:1383-1386` 先 dispatch 后 `setGalleryOpened`。
**切片 C / 整链评审遗留**（Kiro `sess_9b1dfd26`/`sess_de9f0e2d`，2026-12-16；P1 已处理 MN-6 `DEPTH_CONTROLLER_DEMO` 删除、MN-4 注释、场景单测参数改名/glass 分支对齐；MN-5 手抄 View 分支仍在，文件头注释基线 `dfc148a9b` 不是当前 HEAD 祖先（NT-1 残留）；MJ-1/MN-2/MN-3/N4 未见后续关闭记录）：
  - MJ-1（点景深方向改按状态算，待真机确认，切片 A 引入）；
  - M1/MN-1/NT-2（`SourceChecked` 每次回首帧打 `Log.i`）；
  - MN-2（视频切时钟/视频有景深资源时点击新增 `VIDEO_*` onlySet 写入）；
  - MN-3（避让结果写入提前到若干调用之前）；
  - MN-4（effect handler 单槽位，S3 已补注释）；
  - M2/MN-5（`DepthSceneCharacterizationTest` 的 View 分支是手抄，未跑真实 View 代码）；
  - MN-6（`DepthDemoConfig.kt` 无引用，S3 已删）；
  - NT-1/NT-3、N4（TODO-4 出处待确认）、N5。
- **架构方向评估**（Kiro `sess_2be59122`，2026-12-17）：否定原专项 B、推荐 D；指出 `shouldEnableHierarchy()` 只决定按钮隐藏与 `USER_OPEN/USER_CLOSE`，置灰规则早已在 `DepthController`；置灰提示是点击时现场条件，不能用静态 reason。后续用户选改良版 B → v1 参数式 → 12-21 重做为乙方案 v2。
- **Kiro 验证结果**（2026-12-21~22）：两包（改动前 `after-chain-d23aee4f2.apk` md5 `12D7734B…` vs 改动后 `after-s3v2-gateway.apk` md5 `627B6C1F…`）26 场景对比：18 完全一致、3 未走到（模板带模糊/景深关）、1 日志线程顺序差异（场景 33）、场景 03/04 差异为 AI 服务回调随机（10 遍 6/10 vs 7/10、3/10 vs 4/10）；场景 16 一致、17 未走到；场景 01/11/12/17 的补跑决策未做（Kiro 于 12-22 17:07 断线）。
- 设备：pandora（序列号 `3f33bdd5`）；klee（国际版，画报测完已恢复关闭）。pandora 模板/设置备份在 `debug/backup/`。
- 产出：`proposal-explained-v2.html`、差异文档飞书 `KBCKdDMZqowDNYxo6oZcNk2MnDd`、SOP 飞书 `BNQtdaDdjoMKSMxCaHIchxhynRc`、`test-report-writer` skill、auto-verify-router 场景 30~33。

## 4. MiniMax 接手后的进展（2026-12-22 ~ 12-23）

- 补跑场景 01/11/12/17：`verify/verify-report.md` / `verify-report.html`（28 场景、25 个两包一致、3 个与改动无关）。
- rebase 到 `origin/master-x` `6b59912a0`；单测 13 类 176 例通过（评审强制重跑：深度相关 10 类 153 过；11 个 Exif 失败为 Windows 环境原因）。
- S3 提交：HEAD `956591749`（经 93dc919e4 → f1fd13187 amend，仅 message 变化），Gerrit 11633597 PS3，topic `depth-state-refactor`；`[AI-CR]` 指向 CR 飞书文档 `https://www.feishu.cn/docx/L0hBdvnaSos5J5xror1cjnNanEb`；Gerrit 评论已回填（`[AI CR] 审查报告 + 代码审查 PASS / 测试验证 待测试`）。
- 评审 `review/review-report-s3.md`：Approve with comments；代码审查 PASS / 测试验证 待测试；Blocker/Major 0，Minor 4（F1 日志字段顺序与 EnableCheck 文案变化与“业务日志不变”不符；F3 onDepthAvoidResult detach 后迟到回调不再写状态（待确认是否预期）；F4 KDoc/过期注释；F7 提交说明测试统计口径不可复现）；Nit 3（F5 depthWallpaper 读两次；F6 可空强转 + else；F8 DepthControllerTest 缺尾换行）。均未处理。
- CI（2026-12-23 02:12 查询）：topic 下已 rebase 的 change 都带 `Commit-MSG-Check: -1` 与 `Commit-MSG-Check-V2: -1`（不止 S3；原因未查）；S3 11633597 PS3 还有 `CI-Checks: -1`，`AI-Code-Review: +1`、`CI-Build-Check: +1`。
- 6 个 Gerrit change 全部 NEW 未合并：11209926(S0)、11496461(A 单测)、11496462(A)、11562327(B)、11603119(C)、11633597(S3)。
- 用户 2026-12-17 决定：合并为一笔前做全量用户场景 + 边界场景测试；learn 统一做。

## 5. 源 Kiro 会话清单

| 会话 ID | 标题 | 最后更新 | 大小 | 位置 |
|---|---|---|---|---|
| `cli_77506275-6abd-4e04-9e9e-51c41bb9b77d_XGHopmgF` | 主流程（# /problem-define … /verified） | 2026-12-22 17:09 CST | 69.8 MB | `~/.kiro/sessions/8233e7dce1591087/.../messages.jsonl` |
| `sess_0842fbc0-166d-4e10-8d14-849b8bd75bf2` | TR3系统UI景深状态架构重构 | 2026-11-14 | 5.9 MB | `~/.kiro/sessions/585a2b37b2ed34b2/...` |
| `sess_5bb277b1-707a-4897-889a-62d2ba507931` | 重构锁屏景深状态读写架构设计 | 2026-11-20 | 190 KB | 同上 |
| `sess_ebd0c346-6eac-4d5f-b91d-d80f09bb5c17` | 景深状态管理系统需求文档生成 | 2026-12-09 | 3.1 MB | `~/.kiro/sessions/8233e7dce1591087/...` |
| `sess_ff10a571-7097-4101-a06d-042766cd9225` | 景深状态统一管理讲稿 | 2026-12-10 | 81 KB | 同上 |
| `sess_9b1dfd26-dd51-42d1-827d-a28d5946ab47` | Subagent · code-review-editor-expert（切片 C 评审） | 2026-12-16 | 485 KB | 同上 |
| `sess_de9f0e2d-9213-4231-b98d-5a0c325e561e` | Subagent · code-review-editor-expert（整链评审） | 2026-12-16 | 545 KB | 同上 |
| `sess_2be59122-affd-4abe-be7a-31de548b7d7f` | S3 重构方向独立评估（subagent） | 2026-12-17 | 302 KB | 同上 |
| `sess_258f7746-c365-47c3-ae0a-640db0671e62` | goal：方案 HTML + openspec apply | 2026-12-21 | 1.2 MB | 同上 |

- 导出包：`kiro-77506275-景深重构会话.tar.gz`（1480 条、2026-11-27 ~ 2026-12-04 早段导出，cwd 为 `/home/mi/chenyangye/agent-harness-xiaomi-project-refactor`；105 条 Prompt 全部能在本地主会话中命中；导出包事件结构与本地 `messages.jsonl` 不同，非 Prompt 条目未能逐条对应；本地主会话覆盖到 12-22，更完整）。
- 逐条摘录（用户消息 + 助手 Say）归档在本目录 `kiro-extracts/`：`kiro_cli_extract.txt`、`kiro_goal_extract.txt`、`kiro_rev1_extract.txt`、`kiro_rev2_extract.txt`、`kiro_sub17_extract.txt`。
- 补充：`~/.kiro/memories/memories.db` 为空（Kiro 本地记忆库无内容，本次从会话 `messages.jsonl` 提取）；与景深重构无关的 Kiro 会话（TR4/述职/绩效/其他工作区等）未纳入。
