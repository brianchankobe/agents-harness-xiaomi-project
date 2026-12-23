---
name: auto-verify-router
description: 设备自动化验证的路由和地图。按验证目的选方法（同机 A/B 差分回放、卡时机点击、内存泄漏抓堆复现、UI 路径回放、流畅度、录屏拆帧、截图反推等），再按领域地图找到场景包、设备选择器和 UI 路径，直接跑对应脚本。目前内置锁屏编辑器景深（hierarchyStatus / DepthController）全套 A/B 回放脚本与场景地图、EditorActivity 内存泄漏链 A/链 C 复现脚本，可继续登记新方法和新领域。触发词：自动化验证、自动验证、A/B 回放、差分回放、新旧包对比、行为不变验证、重构验证、景深验证、景深自动化、内存泄漏复现、内存泄漏抓堆、EditorActivity 泄漏、链 A、链 C、/verified 设计自动化方案、验证脚本路由、补充自动化测试方法。
---

# Auto Verify Router

先路由到方法，再查地图拿场景和设备信息，最后跑脚本。新方法、新领域按 `references/extending.md` 登记到下面两张表。

## 1. 路由：按验证目的选方法

```text
要验证什么？
├── 改动要求「行为不变」（重构、收口、迁移），有改动前/后两个包
│   └── 同机 A/B 差分回放 ─────────────→ ab-diff-replay（本 skill）
├── 偶现问题依赖操作时机（首帧、动画窗口内点击）
│   └── 日志触发 + 延迟点击 ───────────→ timed-auto-tap
├── 偶现内存泄漏（MTBF 报 EditorActivity 销毁后被持有），要复现或验证修复
│   └── 内存泄漏抓堆复现 ─────────────→ leak-repro（本 skill）
├── 按一条给定 UI 路径走到目标界面并确认到达
│   └── Android CLI 路径回放 ───────────→ sop-android-ui-path-replay
├── 掉帧、跟手、流畅度指标
│   └── Perfetto 流畅度 ──────────────→ fluency-test-perfetto
├── 只有录屏，要定位闪烁/异常帧
│   └── 录屏拆帧 ─────────────────────→ framelen-diagnose
├── 截图里一块内容来源不明（转了、缩了、混入别的图）
│   └── 截图像素反推 ─────────────────→ screenshot-reverse
├── 验证跑完，要交付带截图和日志的大白话报告
│   └── 测试报告输出 ─────────────────→ test-report-writer
└── 任何一轮设备验证开始前
    └── 前置检查（被测包、前提、注入、采集、残留、对照）→ verify-preflight
```

一个任务可以组合多个方法，例如 A/B 回放里「生成中一键清理」的时机控制借用了 timed-auto-tap 的思路。

## 2. 方法注册表

| 方法 ID | 适用 | 入口 | 详细说明 |
|---|---|---|---|
| ab-diff-replay | 行为不变类改动；同一设备先跑改动前包、再跑改动后包，逐场景比较日志 token 序列 | `scripts/ab_replay/dv.py` | `references/methods/ab-diff-replay.md` |
| timed-auto-tap | 时机敏感的偶现复现 | skill `timed-auto-tap` | 该 skill |
| leak-repro | 偶现 EditorActivity 内存泄漏：链 A（截图 5s daemon）/ 链 C（Folme 动画监听）；am start + 定时返回 + dumpheap + hprof 判定 | `scripts/leak_repro/repro.py` | `references/methods/leak-repro.md` |
| ui-path-replay | 走 UI 路径并验证到达 | skill `sop-android-ui-path-replay` | 该 skill |
| fluency-perfetto | 流畅度 M1/M2/M3 | skill `fluency-test-perfetto` | 该 skill |
| frame-diagnose | 录屏拆帧找异常帧 | skill `framelen-diagnose` | 该 skill |
| screenshot-reverse | 截图内容反推来源和变换 | skill `screenshot-reverse` | 该 skill |
| test-report | 非 A/B 的验证结果写成 HTML 报告（截图、日志、白话结论） | skill `test-report-writer` | 该 skill |

## 3. 地图：领域 → 场景包 → 设备 → UI 路径

| 领域 | 场景包（DV_PACK） | 场景地图 | 设备地图 | UI 路径地图 |
|---|---|---|---|---|
| 锁屏编辑器景深状态（hierarchyStatus、DepthController，28 处写入） | `scenarios`（默认） | `references/maps/depth-scenes.md` | `references/maps/devices.md` | `references/maps/editor-ui-paths.md` |
| 锁屏编辑器内存泄漏（EditorActivity 链 A 截图 daemon / 链 C Folme 监听） | 无（`scripts/leak_repro/repro.py`） | `references/methods/leak-repro.md` | `references/maps/devices.md` | — |

已知坑一律先看 `references/pitfalls.md`，再动手。

## 4. 跑 ab-diff-replay（景深）

前提：Python 3、Android CLI（`android layout`）、adb；设备有 su、`ro.debuggable=1`；TalkBack 关。

```powershell
$env:DV_WORKDIR = "<问题工作目录>\verify"   # runs/ ab/ selectors/ 都落在这里
$env:DV_SERIAL  = "<adb 序列号>"
$env:DV_DEVICE  = "pandora"                  # 决定 runs/<设备>/ 和 selectors/<设备>.json
$env:DV_MARKERS = "<改动后独有的日志文字>|<改动前独有的日志文字>"
$A = "<skill 目录>\scripts\ab_replay"
python $A\cal.py dump                       # 标定：列控件；把素材 desc 等写进 selectors/<设备>.json
adb -s $env:DV_SERIAL install -r -d <改动前.apk>; python $A\preflight.py B-1 <改动前.apk>
python $A\dv.py run B-1 A,B,C,D,E,F,G,H,I,J,K,L,M,N,Q; python $A\dv.py pull B-1
adb -s $env:DV_SERIAL install -r -d <改动后.apk>; python $A\preflight.py C-1 <改动后.apk>
python $A\dv.py run C-1 A,B,C,D,E,F,G,H,I,J,K,L,M,N,Q; python $A\dv.py pull C-1
python $A\dv.py compare B-1 C-1             # 逐场景结论 + ab/<设备>/B-1_vs_C-1/<场景>.txt
python $A\report.py report.html <设备>:B-1:C-1 [...] --meta meta.json   # 自包含 HTML（截图内嵌）
```

要走用户真实入口（锁屏长按 → 自定义锁屏 → 十字楼）时设 `$env:DV_ENTRY="lock"`，或直接跑场景 V8；路径见 `references/maps/editor-ui-paths.md`。

改到「景深能不能开」的判断时，加跑画报入口 `GL1,GL2,GL3,GL4`（锁屏长按「我的搭配」、十字楼其他楼层、系统个性化模板、系统个性化壁纸页）：只记录底部按钮、不点景深，画报先按 `depth-scenes.md` 打开。

长时间跑（一轮 20 个以上场景、过夜）改用 `scripts/ab_replay/run_round.ps1 -Round <轮次> -Apk <backup 里的 apk> -List <场景列表>`：测试期间保持电脑唤醒，每个场景单独限时。每轮结束先 `dv.py pull` 再装下一个包。

流程、判定、分诊和报告写法见 `references/methods/ab-diff-replay.md`。报告 meta 参考 `assets/gen_meta_example.py`（面向非开发读者的白话写法），选择器文件参考 `assets/selectors-*.example.json`。

## 5. 跑 leak-repro（内存泄漏链 A / 链 C）

适用于 MTBF 报 `EditorActivity` 销毁后被持有。前提：设备可 `adb root`（`ro.debuggable=1`）、屏幕亮着。

```bash
# 链 A：截图 5s daemon。默认动画下手机抓不到时加 --anim-off（临时关窗口/过渡动画，脚本结束自动恢复；需先征得用户同意）
python3 scripts/leak_repro/repro.py run A --serial <sn> --out <问题工作目录>/verify/leak-A --anim-off
# 链 C：TemplatePreviewView Folme 监听（默认设置即可）
python3 scripts/leak_repro/repro.py run C --serial <sn> --out <问题工作目录>/verify/leak-C
# 只解析已有 hprof
python3 scripts/leak_repro/repro.py check <hprof> [A|C|all]
```

判定看 hprof：链 A = destroyed EditorActivity + MessageQueue 里 5s daemon → CoroutineExceptionHandler → MainFragment → Activity；链 C = destroyed EditorActivity + `TemplatePreviewView$alphaHideAnimationLayer$1`（this$0→mContext）。详见 `references/methods/leak-repro.md`。

## 6. 交互规则

- 先出方案（场景、设备、设备改动、恢复方式）给用户确认，用户说开始才执行。
- 改设备设置、改当前锁屏模板、删文件前列出来并征得同意；结束按方案恢复。
- 有差异先按分诊规则补跑，B 包也复现才判为非改动导致；确认真实差异就停下，回到修复阶段。
- 报告写给不看代码的人：改动前包/改动后包、测试场景（编号 + 名字 + 操作）、第几遍，不用字母代号。
