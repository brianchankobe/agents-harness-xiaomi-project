# 方法：同机 A/B 差分回放（ab-diff-replay）

目录
1. 适用与原理
2. 阶段与产出
3. 准备两个包
4. 采集、切段与 token
5. 判定（P1~P4）与归一化
6. 分诊与采样
7. 报告
8. 命令速查与目录

## 1. 适用与原理

改动要求行为不变时：同一台设备、同一套脚本、同一批素材，先跑改动前包（B），再覆盖安装改动后包（C）跑一遍，逐场景比较编辑器进程日志抽出的 token 序列。C 直接用 B 轮留下的数据，顺带验证升级。

不要拿旧排查日志当基线：基线不同、不可复现。

## 2. 阶段与产出

| 阶段 | 内容 | 产出 |
|---|---|---|
| 0 | 编 B、C 包（同日、同依赖）；全量单测 A/B 比较失败集合；生成素材 | `backup/*.apk`、`unittest-*-results/`（`scripts/ab_replay/cmp_junit.py <B结果目录> <C结果目录>`） |
| 1 | 写或改场景包（`scenarios.py`），确认 token 能抽到 | — |
| 2 | 每台设备：清残留、推素材、标定选择器、预检、试跑（dry 轮） | `selectors/<设备>.json`、`runs/<设备>/dry/` |
| 3 | B 轮 → 装 C → C 轮 → compare | `runs/<设备>/B-1`、`C-1`，`ab/<设备>/B-1_vs_C-1/` |
| 4 | 不一致的场景按第 6 节补跑、采样 | `runs/<设备>/B-n`、`C-n` |
| 5 | 其他设备（国际版、特定机型） | 同上 |
| 6 | HTML 报告 + md 摘要；恢复设备 | `verify-report.html`、`verify-report.md` |

阶段 3 后先把主力机结果给用户看，再继续。

## 3. 准备两个包

- B 用改动前提交在**另一个工作树**新编，C 用改动后工作树新编，**同一天编**（SNAPSHOT 依赖会变）。
- 编完对比两个 APK 的条目 md5：只允许改动所在 dex、BuildConfig 版本号、Manifest 不同；其他 dex 不同要查明（例：两个工作树各自生成的 AIDL 桩校验和不同，可接受）。
- `DV_MARKERS` 选改动前、改动后各自独有的日志文字；`preflight.py` 从设备拉回 base.apk 比 md5、扫特征串。

## 4. 采集、切段与 token

- 设备端 `setsid nohup logcat -v threadtime -b main,system,crash,events -f /sdcard/dv/<轮次>/c.log -r 16384 -n 30`（adbd 重启会杀掉 adb 起的后台进程）。电脑端另开一路 logcat 只用于等待和判静止，断流自动重开。
- 每个场景前 `prep()`：杀编辑器进程、清抠图缓存、亮屏解锁回桌面；写 `DepthVerify: BEGIN <场景>`，每步写 `STEP`，结束写 `END`。
- 只取编辑器进程（`am_proc_start` 和 `PID` 标记确定 pid）的行，`trace.py` 的 `tok()` 把日志映射为 token：W（写入）、D（dispatch）、SEL、O40、BTN、REC、LOAD、CHL、CB、HIER、FF、CHK、PROD、PRODUCED、PSTART、INTR、DISC、AVOID、FILTER、CLOCK、PRESET。改了日志文字的地方映射成 CHLX 这类「不比较、单独核对次数」的 token。
- 新领域换一套 `tok()` 规则即可，切段、比较、报告不用改。

## 5. 判定（P1~P4）与归一化

| 项 | 白话 | 判法 |
|---|---|---|
| P1 | 每一步的写入两个包一样 | 比较去掉 D、CHLX 后的序列 |
| P2 | 确实走到了要测的代码 | B、C 都命中场景断言（`ASSERTS`，正则子序列）；C 另需命中写入前应有的 dispatch（`C_ASSERTS`） |
| P3 | 改动后每次写入都经过统一入口 | C 中每条 W 往前同线程最近一条（跳过 REC、STEP、BTN、FILTER）必须是 D；B 中不满足的计为「直接写入」作对照 |
| P4 | 没有崩溃 | 编辑器进程无 FATAL、am_crash、am_anr |

P1 归一化只去时序噪声、不动写入：AI 进度百分比回调（PROD mode=11）不比较；连续 FF/CHK 组内按多重集比较；非主线程 token 在两个 STEP 之间按多重集比较；临时文件名里的时间戳替换；退出步骤之后视频还在循环，只保留不属于「首帧 → 校验 → 写入」循环的 W。

## 6. 分诊与采样

| 现象 | 处理 |
|---|---|
| B ≠ C | 该场景 B、C 各补跑 |
| 补跑后 B ≠ B' | 场景不稳定：看差异是否只在时序类 token；必要时只比 W |
| B = B'，C = C'，B ≠ C | 真实差异：停下、记录 diff、回到修复阶段 |
| 差异来自外部服务回调（AI 服务回不回某个通知） | 两个包各采样 ≥10 次，比较出现比例；比例相近且代码路径未改，判为外部竞态，并在报告里分开展示「都收到」「都没收到」两组对比 |

同名场景在一轮里重复跑时，`trace.py` 自动编号为 `C#2`、`C#3`；截图文件会被后一次覆盖，报告只给最后一次显示截图。

## 7. 报告

`report.py` 生成自包含 HTML：每组对比一张场景结果表，附每个场景的 B/C 截图对照和原始 token 记录（折叠）。`--meta` 提供全部说明文字，写法参考 `assets/gen_meta_example.py`：

- 开头讲清测什么、怎么测；用「改动前包 / 改动后包」「测试场景（编号 + 名字 + 具体操作）」「第几遍」，不用 B/C/会话字母。
- 结论一张表（每台设备一行），再一节「不一致的地方是怎么回事」：现象 + 为什么判定不是改动导致。
- 自动判定保留原样，人工分诊结论用 `verdict` 显示在结论列；`groups[i].only` 过滤补跑组只显示相关场景。

同时写一份 `verify-report.md` 摘要给阶段流转用。

## 8. 命令速查与目录

`dv.py`：`lay [正则]`、`tap X Y`、`taprid ID`、`taptext 文本`、`shot 名`、`editor`、`pick 分组 序号`、`prep`、`snap 文件`、`cap-start/cap-stop`、`run 轮次 场景列表`、`pull 轮次`、`extract 轮次`、`compare B轮次 C轮次`。

环境变量：`DV_WORKDIR`（工作目录）、`DV_SERIAL`、`DV_DEVICE`、`DV_PACK`（场景包模块名）、`DV_MARKERS`。

```
<DV_WORKDIR>/
  selectors/<设备>.json      标定结果
  runs/<设备>/<轮次>/        log/、shots/、steps.json、sessions.json、preflight.json、snap-*.json
  ab/<设备>/<B>_vs_<C>/      summary.json、<场景>.txt
  verify-report.html / .md
```
