---
name: fluency-test-perfetto
description: 用 OS流畅度解析工具(perfetto_tool)抓取并计算 Android 跟手/非跟手场景的官方流畅度指标(M1/M2/M3)，给出提单等级判定。触发场景：测流畅度、测跟手、测掉帧、测拖拽卡顿、perfetto_tool、OS流畅度解析工具、编辑页拖拽时钟、锁屏编辑器流畅度、M1/M2/M3、提单标准、warning_result。
---

# 流畅度测试 (perfetto_tool)

> 工具: `/data/tool/perfetto_analysis_linux/perfetto_analysis_linux/perfetto_tool`
> 驱动脚本: `drive_perfetto.py`(同目录)
> 参考文档(操作步骤): https://mi.feishu.cn/docx/B9ZBd83Z5oM4sAxKebDcurGrn2c
>   需登录飞书; 用 `mcp__mi-feishu__fetch-doc` 读取(WebFetch 会 302 登录页)。

## 适用场景

用户要在真机上测某个交互(拖拽时钟、滑动列表、动画…)的流畅度，并要求**官方 M1/M2/M3 指标 + 提单等级判定**时使用。产出 `result_*.db` / `case_debug.log` / `.pftrace`，可直接用于提单或交接 `frame-drop-analysis` skill 下钻根因。

## perfetto_tool 是交互式 TUI

- 230MB PyInstaller 二进制，**交互式 TUI**，不能用命令行参数直接跑(会挂起等 tty)。
- 抓取用 **Ctrl+C (SIGINT) 结束**，不是 Enter。打印 `开始抓取 trace，Ctrl+C 结束`。**发 Enter 在抓取期间无效**——这是最大的坑。
- 跨多轮对话驱动：用 `drive_perfetto.py` (pexpect + 控制文件) 保活，通过 `/tmp/perfetto_cmd` 下发 `start`/`stop`/`quit`。

## 前置: 下载/更新工具

测试前先确认装的是最新版, 否则指标口径可能过时(映射表/误判修复都在迭代)。

1. 用 `mcp__mi-feishu__fetch-doc` 读取文档, 找「三、工具下载」表格。
2. 取**第一行** `Linux（框架组、手动测试，包含trace抓取）` 对应的 `perfetto_analysis_linux.zip`——表格按更新日期倒序, 第一行即最新(2026/8/10: 修复误判+监控窗口映射V2)。记下其 file token 和更新日期。
3. 对比已安装版本: `cat /data/tool/perfetto_analysis_linux/perfetto_analysis_linux/version.json` 看 `version` 字段(形如 `dev-mixin-perfetto-YYYYMMDD-...`)。
4. 若已装版本日期 ≥ 文档日期 → 已是最新, 跳过下载。工具自带**自动更新机制**(启动时拉 dev 构建), 实际装的常比文档稳定版还新。
5. 若确需手动更新: zip 约 170MB+, `mcp__mi-feishu__fetch-file` 限 ~5MB 不适用大文件, 改为**浏览器打开文档手动下载** zip, 解压覆盖 `/data/tool/perfetto_analysis_linux/`, `chmod +x perfetto_tool`。

## 核心流程

### 0. 准备驱动脚本

```bash
# 每次会话 /tmp 会被清，从 skill 目录拷出一份
cp .claude/skills/fluency-test-perfetto/drive_perfetto.py /tmp/
cd /data/tool/perfetto_analysis_linux/perfetto_analysis_linux
rm -f /tmp/perfetto_cmd /tmp/perfetto_status /tmp/perfetto_out.log /tmp/driver_stdout.log
touch /tmp/perfetto_cmd
nohup python3 /tmp/drive_perfetto.py > /tmp/driver_stdout.log 2>&1 &
sleep 16; cat /tmp/perfetto_status   # 应为 ready
```

驱动脚本顶部可改 `VENDOR/TIER/WINDOW_ID/IS_FOLLOW` 四个配置。

### 1. 选窗口 ID (最重要, 选错全废)

窗口 ID 来自在线表 **「监控窗口映射v2」**(wiki token `IEQ4wddUjiy8eck5IwCcM6Ydnhd`)，把数字 layer ID 映射到窗口名。锁屏编辑器常用映射：

| ID | 窗口 | 进程 |
|----|------|------|
| **25** | **十字楼** | (锁屏主页/十字楼场景) |
| **27** | **UI_462_EditorActivity** | com.miui.aod:keyguardeditor (编辑页) |
| 47 | UI_504_NotificationShade | (非编辑器, 别用错) |

> **先问用户测的是哪个场景**(十字楼=25 / 编辑页=27), 不要默认。用户给的字段名区分: 「编辑页」「编辑器」「EditorActivity」→ 27; 「十字楼」「锁屏主页」→ 25。
> 易错点: 用户可能凭记忆给错 ID(如 47)。**换设备/换窗口必须先用空抓取验证**：start→不操作→5s→stop，看 `case_debug.log` 里该窗口是否有帧。0 帧 = ID 错。

### 2. 选设备档位

工具菜单: `1`备注 `2`高手机 `3`中手机 `4`低手机 `5-7`pad。
- bixi/SM8750 → P1 → **高(2)**
- klee/MT6899 → P2 → **高(2)**

### 3. 抓取

1. 让用户在设备上打开目标页、手指就位。
2. Claude: `echo start > /tmp/perfetto_cmd` → status 变 `capturing`。
3. 用户执行交互(如拖拽时钟)，多拖几下。
4. 用户说「停」→ Claude: `echo stop > /tmp/perfetto_cmd`(驱动发 Ctrl+C)。
5. 等解析完成(status: stopping→done)，结果落 `test_data/<时间戳>/`。

### 4. 取官方指标

从 `test_data/<时间戳>/case_debug.log` 提取，**不要**手算 perfetto：

```bash
cd test_data/<时间戳>
# 汇总指标
grep -iE "INSERT INTO drop_frame_data_table" case_debug.log
# 各段分数(分段打分, 找低分段)
grep -iE "EditorActivity 分数" case_debug.log
```

### 5. 提单判定

| 指标 | 含义 | DB 字段 |
|------|------|---------|
| 最大连续丢帧数 | 提单主依据(S标) | 从连续掉帧序列手算, 或 `frame_drop_count2..5`(连续丢帧分布) |
| M1 | 掉帧率 | `drop_frame_count` / `draw_frame_count` |
| M2 | 客观掉帧率(perceptible) | `perceptible_drop_frame_count` |
| M3 | 严重掉帧率(serious) | `serious_drop_frame_count` |

**提单判定标准 (S标, 旗舰机型+高端机型):**

| 等级 | 条件 |
|------|------|
| **Critical** | **最大连续丢帧数 ≥ 3 帧** 或 主观卡顿 |
| **Major** | **2 ≤ 最大连续丢帧数 < 3 帧** |
| 通过 | 最大连续丢帧数 ≤ 1 帧 |

> 判定主依据是**最大连续丢帧数**(从 trace/DB 的连续掉帧序列取最长一段), 不是 M1/M2/M3 百分比。主观卡顿(用户感知)可独立判 Critical, 但提单时需注明依据是主观体验。
> S标 = 旗舰+高端机型档位 (菜单选 高手机(2) 的设备适用)。非 S 档机型阈值可能不同, 用户没说就按 S 标判。

> 非跟手场景阈值不同(更宽松), 用户没特别说就按跟手判。

## 结果字段速查

`INSERT INTO drop_frame_data_table` 各字段:

```
layer, draw_frame_count(总绘帧), drop_frame_count(M1),
perceptible_drop_frame_count(M2), serious_drop_frame_count(M3),
drop_duration, perceptible_drop_duration, serious_drop_duration,
score(百分制), frame_drop_count1..5(各级掉帧分布),
ave_fps, warning_result(True=超阈), action_num, trace_name
```

## 超阈后的根因下钻

当 `warning_result=True` 或达到提单等级(最大连续丢帧数≥2 / 主观卡顿), 把 `.pftrace` 交给 **`frame-drop-analysis`** skill 或用 MCP perfetto 工具定位:

- `mcp__perfetto-mcp__main_thread_hotspot_slices` — 找主线程最长 doFrame
- 主线程出现 `postAndWait` 长耗时 → 主线程被 RenderThread 阻塞, 根因在 RT
- 查 RT 时间窗内是否有 `CreateGraphicsPipeline` / `CreateGraphicsPipeline-CompileAfterCacheMiss`
  → 出现即 **shader cache_miss**(首帧冷编译), 见 [[feedback_render_pipeline_cache_miss]]，直接判定不再下钻

典型因果链(编辑器首帧 cache miss):
```
首帧触发新 shader → CreateGraphicsPipeline-CompileAfterCacheMiss ~47ms
  → RenderThread 单帧 ~51ms → 主线程 postAndWait ~59ms
    → doFrame 64ms(120Hz 下丢 7 帧) → M3=7 严重卡顿 → Critical
```

**定性要点**: cache miss 是**一过性冷启动开销**, 仅首段分数低, 后续段全 98+。复测若 shader 已预热则不复现 → 非稳态回归。判定是否提单时要说明这点。

## 常见坑

| 现象 | 原因 | 解决 |
|------|------|------|
| 抓取期间发 Enter 无反应 | 工具要 Ctrl+C | `c.sendcontrol("c")` / `kill -INT <pgid>` |
| 0 帧、layer 名是 NotificationShade | 窗口 ID 错(给了 47) | 查映射表用 27, 空抓验证 |
| pexpect logfile TypeError | spawn 用 utf-8 却开 `wb` | `open(LOG,"w",encoding="utf-8")` + `codec_errors="replace"` |
| status 卡在 `stopping` | 解析后工具没退出 | 已拿到结果即可 `pkill -9 -f perfetto_tool` 清掉 |
| MCP `detect_jank_frames` 严重卡顿为 0 但官方 M3>0 | MCP 用 overrun>0(敏感), 官方用整帧丢失(严格) | 取官方以 `case_debug.log` 为准, MCP 仅作根因辅助 |
| `--help` / 直接带参数运行挂起 | TUI 等 tty | 必须 pexpect / `script -qec` 包 pty 驱动 |

## 产出目录

`test_data/<时间戳>/` 下:
- `test_<时间戳>.pftrace` — 原始 trace(可交接 frame-drop-analysis)
- `result_<时间戳>.db` — 官方指标库
- `case_debug.log` — 含 INSERT SQL 和分段分数
- `result_<时间戳>.xlsx` — 官方 Excel 报告
- `test_<时间戳>.json` — 测试配置
- `*_bugreport.zip` — bugreport(可选)
