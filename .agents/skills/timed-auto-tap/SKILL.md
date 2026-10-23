---
name: timed-auto-tap
description: 卡时机自动点击：在 Android 设备上监听 logcat，某行日志一出现就延迟指定时间自动点击某坐标，把依赖操作时机的偶现问题（首帧/入场动画/转场窗口内点击才闪）变成稳定复现，并用多档延迟扫出最敏感的时机。触发词：卡时机、卡点复现、时机复现、自动点击复现、偶现变必现、timed tap、首帧后点击。
---

# Timed Auto Tap

`scripts/timed_tap.sh` 在设备上运行：日志命中 → `sleep D` → 点击 (X,Y)。

## 步骤

1. **定触发日志**：选一条在时机窗口起点**必然打印**的日志行（TAG + 能唯一区分的 ERE）。先在 `adb logcat -s <TAG>` 里确认它确实出现，并且只在目标场景出现。
2. **定坐标**：`uiautomator dump [--display-id N]` 取目标控件 bounds 的中心。
3. **定注入方式**（先空跑一次，确认真的点到了）：
   - 应用窗口：`input:<displayId>`
   - 锁屏，或 `input` 无效的屏幕：`event:/dev/input/eventN`。需要 su；坐标 ×100 只适用于触摸设备坐标范围是屏幕像素 100 倍的情况，用 `getevent -pl` 查 `ABS_MT_POSITION_X` 的 max 核对。
4. **定延迟**：从时机窗口推算，给 3～4 档轮换。注入和日志本身约有 50～100ms 延迟，事后用日志里的实际时间差 Δ 校准。
5. **运行**：
   ```bash
   adb push scripts/timed_tap.sh /data/local/tmp/
   adb shell "su -c 'sh /data/local/tmp/timed_tap.sh <TAG> \"<ERE>\" <X> <Y> <INJECT> \"0.22 0.26 0.30\" [去抖秒数]'" &
   ```
   脚本的每次触发和点击都会打 `TIMEDTAP` 日志，和业务日志、录屏一起采集，事后按时间对齐。
6. **停止并清理**（必须做）：`adb shell "su -c 'pkill -9 -f \"logcat -v brief -T 1 -s <TAG>\"'"`，然后 `ps -A | grep timed_tap` 确认没有残留，再删除推送的脚本。

## 注意
- 换到其他场景测试前先停掉脚本：别的页面打同一行日志时会误点。
- 同一场景里有多个实例打同一行日志时（比如十字楼相邻卡片），用去抖参数保证每次进入只触发一次。
- 先确认场景前提条件成立，比如走的是目标代码路径，否则一直不触发，或者点了也不能说明问题。
