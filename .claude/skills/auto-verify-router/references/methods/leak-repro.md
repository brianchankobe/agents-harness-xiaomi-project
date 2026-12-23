# 方法：内存泄漏复现（leak-repro）

目录
1. 适用与原理
2. 前提与设备改动
3. 阶段与产出
4. 链 A：截图 5 秒 daemon
5. 链 C：TemplatePreviewView Folme 监听
6. 判定与退出码
7. 命令速查与目录

## 1. 适用与原理

MTBF 报锁屏编辑器 `com.miui.keyguard.editor.EditorActivity` 销毁后被持有，需要用真机复现，或者验证修复前后不再持有。当前覆盖 ISS-202612-00001267A 的两条链：

- **链 A**：`DeviceScreenshotHelper.takeCaptureForMultiScreenMode` 用 `getCoroutineScope(context).launch(h + Job())` 启动截图协程，显式 `Job()` 使其脱离 Activity lifecycleScope；协程里的 5 秒 `daemon`（`delay(SCREENSHOT_TIMEOUT_MS)`）在主线程 MessageQueue 挂延时消息，经 `CoroutineExceptionHandler` 持有 `MainFragment` 传入的 `captureFailedCallback`，从而持有 `EditorActivity`。
- **链 C**：`TemplatePreviewView.alphaHideAnimationLayer()` 用 `Folme.useAt(animationLayer).state().to(... addListeners(object : TransitionListener(){...}))`，匿名内部类强引用 `TemplatePreviewView`（this$0）→ mContext → `EditorActivity`。`onDetachedFromWindow()` 没有 `Folme.clean(animationLayer)`。模板列表绑“+ 号”负一卡时触发（`AdapterAndHolderImpl.onBindNegativeCardTemplate` → `setNavigateImage(..., true)`）。

和原单（MTBF）一致的环节：shell `am start` 直接拉 `EditorActivity`（LAUNCH_MULTIPLE，带 `is_adb=adb`、`launched_from_package=thememanager` extras，不带会触发 `isTrustedCaller` 立即 finish）→ 定时 `input keyevent 4`（onBackPressed → finish app-request）→ destroy 后立刻抓堆。原单用进程内 LeakCanary 自动 dump，本方法用 root `am dumpheap` 主动打。

## 2. 前提与设备改动

- 设备：`ro.debuggable=1` 或可 `adb root`（脚本会先试 `adb root`，仍非 root 报错）；被测包为带缺陷的 `com.miui.aod`（22466101 上实测命中）。
- 进程：`EditorActivity` 跑在 **`com.miui.aod:keyguardeditor`**，dumpheap 必须指定这个进程名。
- 设备改动：**仅链 A 需要**在设备上把 `window_animation_scale` / `transition_animation_scale` 临时设为 0，让 destroy 抢在截图保存完成前发生；脚本 `--anim-off` 自动备份原值，并在 `finally` 恢复（输出 `restore ...` 行）。按交互规则，执行前需把这项改动和恢复方式告诉用户并征得同意。
- 链 C 默认设置即可复现，不改设备设置。

## 3. 阶段与产出

| 阶段 | 内容 | 产出 |
|---|---|---|
| 0 | 确认设备/版本、`adb root`、屏幕亮着；需要 `--anim-off` 时先征得用户同意 | — |
| 1 | 跑 `repro.py run A/C`（默认最多 3 次，命中即停） | `<out>/chain{A,C}_<n>.hprof`、`chain{A,C}_<n>.logcat.txt` |
| 2 | 看脚本 verdict + logcat 时序（链 A 5s 后 `TimeoutException: screenshot timed out`） | — |
| 3 | 装修复包复跑同命令，判定从 HIT 变 miss（修复有效） | 同上（另建 out 目录或改名） |
| 4 | 需要时把 hprof 和结论复制到问题工作目录的 `debug/repro-<日期>/`；设备端脚本已自动清理临时 hprof | — |

## 4. 链 A：截图 5 秒 daemon

命令：

```bash
python3 scripts/leak_repro/repro.py run A --serial <sn> --out <问题工作目录>/verify/leak-A --anim-off
```

默认：`--timing 0.30`（拉起后 0.30s 返回）、`--wait 0.15`（返回后 0.15s dumpheap）、不 force-stop（热启动，进程存活时截图起点更稳）。

实测时序（taian / 22466101，12-23）：`onCreate` → +309ms `begin takeMultiScreenshots` → +292~330ms 之间 back → 创建后 +328ms `onBackPressed` → +14ms `phone screenshot finish` → +22ms `editor onDestroy`（保存阶段没走完）→ 5s 后 `TimeoutException: screenshot timed out`。

为什么关动画：默认动画下截图约 120ms 就 `complete`（`daemon.cancel()`），destroy 要等退场动画约 0.4s，抓不到；关动画只是把竞态窗口放大，代码路径不变（这也是原单低频偶现的原因）。

判定（hprof）：
- `EditorActivity` 有 `mDestroyed=True` 实例；
- `MessageQueue.mMessages` 里 `HandlerContext$scheduleResumeAfterDelay$$inlined$Runnable$1`（`when` 晚约 5s）→ CCI → `DeviceScreenshotHelper$takeCaptureForMultiScreenMode$2$daemon$1`；
- daemon 的 `_context` 链上 `...$inlined$CoroutineExceptionHandler$1` 的 `$captureFailedCallback$inlined` = `MainFragment$$ExternalSyntheticLambda7` → `f$0` = `MainFragment`；
- `MainFragment.lastSelectedHolder`（或 `containerForScreenshot`）→ Holder.`context` → 该 destroyed `EditorActivity`。

脚本会逐条打印上面这些，最后 `verdict: A=HIT` / `-`。

## 5. 链 C：TemplatePreviewView Folme 监听

命令：

```bash
python3 scripts/leak_repro/repro.py run C --serial <sn> --out <问题工作目录>/verify/leak-C
```

默认：先 `am force-stop com.miui.aod`（冷启动，保证负一卡重新绑定触发动画），`--timing 0.21`、`--wait 0.50`。

注意 `--wait` 必须等 onDestroy 完成（默认动画下约 0.4s）。`am dumpheap` 会冻住主线程：返回后 0.15s 就 dump 会看到 `mDestroyed=False`，不算泄漏。

判定（hprof，必须 GC Root 强可达，hprof 里也有未回收垃圾对象）：
- `EditorActivity` 有 `mDestroyed=True` 实例且从 GC Root 可达；
- `TemplatePreviewView$alphaHideAnimationLayer$1` 的 `this$0` → `TemplatePreviewView`，其 `mContext` 是该 destroyed `EditorActivity`；
- 同类：`MyTemplateViewHolder$switchHomeLayer$animConfig$1` 的 `this$0` → `MyTemplateViewHolder` → context 为 destroyed `EditorActivity`（原单 steppe hprof 里也可达，修链 C 时要一起改）；
- `animationLayer.mTransformationInfo.mAlpha` 接近 0（动画快结束），对应 `miuix.animation.ViewTarget.animManager.mRunningAnimCount > 0`。

实测：0.18 / 0.21 / 0.24s 返回 + wait 0.50s，3/3 命中（3 个 listener，alpha≈0.005）。动画结束 Folme 会释放 listener，是有界滞留（隔 98s 的第二份 hprof 已 NO APPLICATION LEAK），但在 MTBF“destroy 后 0.1~0.2s 抓堆”的口径下会被报。

## 6. 判定与退出码

```bash
python3 scripts/leak_repro/repro.py check <hprof> [A|C|all]
```

`check` 会先做 GC Root 可达性 BFS（跳过 Android 弱根），只把可达的 destroyed EditorActivity / 监听器算命中。输出 `verdict: A=HIT` / `C=HIT`，命中退出码 0，否则 1。`run` 命中返回 0，未命中返回 1。脚本不依赖问题工作目录，`hprof_lite.py` 同目录自带。

## 7. 命令速查与目录

| 命令 | 说明 |
|---|---|
| `repro.py run A --anim-off` | 链 A 复现（会临时关窗口/过渡动画，结束自动恢复） |
| `repro.py run C` | 链 C 复现（默认设置） |
| `repro.py check f.hprof A` / `C` / `all` | 只解析已有 hprof |
| `--timing / --wait / --tries / --force-stop / --no-force-stop / --serial` | 调时序、次数、是否冷启动、设备 |

目录：`scripts/leak_repro/repro.py`、`scripts/leak_repro/hprof_lite.py`（最小 hprof 解析器）。默认输出目录 `./leak-repro`（或 `LEAK_WORKDIR` / `--out`），每个 hprof 42~57 MB；设备端 `/data/local/tmp/leak_repro_*.hprof` 脚本已自动删除。
