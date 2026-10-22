# 锁屏编辑器 — 导航图

> 像高德地图一样：节点=页面，边=操作，路径=边的组合。
> 已在某节点则从该节点开始导航，自动跳过已完成的边。

## 节点（页面）

| ID | 页面 | 识别方式（list_elements） | 日志就绪标志（logcat） |
|----|------|--------------------------|----------------------|
| N0 | 锁屏 | `com.android.systemui:id/scrim_behind` 可见 | — |
| N1 | 桌面 | 无 `com.miui.aod` 元素，无 SystemUI scrim | — |
| N2 | 十字楼(MainFragment) | `kg_tv_title` + `kg_tv_custom` 可见 | `loadTemplate.*CommonConfig` |
| N3 | 编辑页(EditFragment) | `kg_time_area_frame` + `kg_func_button_label` 可见 | `reloadTemplateConfig.*fromInit=true` |
| N4 | Pick面板:字体 | `drag_handle_view` + text="字体" tab 选中 | — |
| N5 | Pick面板:时钟 | `drag_handle_view` + `clock_template_title` 可见 | — |
| N6 | 编辑页(新模板) | 同 N3，但时钟已切换 | `switchClockTemplate:.*→` |
| N7 | 壁纸选择面板 | `com.android.thememanager` 包名元素可见 | — |
| N8 | 历史搭配(HistoryFragment) | `HistoryActivity` 或 history 列表可见 | — |
| N9 | 系统个性化(ThemeManager) | `com.android.thememanager:id/settings_template_view` | — |
| N10 | AI壁纸生成 | AI生成相关 UI 元素 | — |

### 代码→节点映射

| 节点 | Activity | Fragment | 入口代码 |
|------|----------|----------|---------|
| N2 | `EditorActivity` | `MainFragment` | `navigateToFirstFragment()` |
| N3 | `EditorActivity` | `EditFragment` | 点"自定义" → `TransitionPerformer` 动画过渡 |
| N8 | `HistoryActivity` | `HistoryFragment` | 设置页"锁屏样式" → 历史记录 |
| N9 | `ThemeManager` | — | `EditorActivityForSettings` 或系统设置入口 |

### 用日志代替 sleep 等待

**核心原则**：不用固定 sleep 等页面加载，用 `adb logcat` 监听关键日志判断就绪。

```bash
# 等编辑页加载完成（代替 sleep 5）
adb logcat -c && adb shell am start ... && \
  adb logcat -s "Keyguard-Editor-BaseTemplateView" | grep -m1 "loadTemplate"

# 等模板切换完成（代替 sleep 2）  
adb logcat -s "Keyguard-Editor-BaseTemplateView" | grep -m1 "switchClockTemplate"
```

| 等待场景 | 日志 TAG | 关键词 | 代替的 sleep |
|---------|---------|--------|-------------|
| 编辑器启动 | `Keyguard-Editor-BaseTemplateView` | `loadTemplate` | sleep 5 |
| 模板切换 | `Keyguard-Editor-BaseTemplateView` | `switchClockTemplate:` | sleep 2 |
| Pick面板打开 | `Keyguard-Editor-EffectsTemplateView` | `startCheckDepthVideoAvoid` | sleep 1 |
| 景深状态变化 | `HierarchyImageAvoidCutController` | `hierarchyEnable changed` | sleep 1 |
| 视频播放就绪 | `AIWallPaperManager` | `Video check result` | sleep 3 |

## 边（操作）

| ID | 从 | 到 | 操作 | 就绪判断 | 备注 |
|----|----|----|------|---------|------|
| E01 | N0 | N0+ | `adb shell input keyevent KEYCODE_WAKEUP` | `list_elements` 有内容 | 先 `svc power stayon true` |
| E02 | N0+ | N1 | `adb shell input keyevent 82; adb shell wm dismiss-keyguard` | 无 scrim_behind | 有密码需用户手动 |
| E03 | N1 | N2 | `adb shell am start -n com.miui.aod/...EditorActivity` | logcat: `HomeFragment.*onResume` | **必须解锁后** |
| E04 | N2 | N3 | 点击 label="自定义" | logcat: `loadTemplate.*CommonConfig` | 3-5秒加载 |
| E05 | N3 | N4 | 点击 label="时间" | `list_elements` 有 `drag_handle_view` | |
| E06 | N4 | N5 | 点击 text="时钟" | `list_elements` 有 `clock_template_title` | |
| E07 | N5 | N5 | 上滑面板 (distance=800) | `list_elements` 检查目标 Row title | |
| E08 | N5 | N6 | 点击目标模板 label | logcat: `switchClockTemplate:` | |
| E09 | N3 | N3 | 点击景深按钮 | logcat: `hierarchyEnable changed` | |
| E10 | N3 | N2 | 点击 "取消壁纸设置" | `list_elements` 有 `kg_tv_title` | |
| E02 | N0+ | N1 | `adb shell input keyevent 82; adb shell wm dismiss-keyguard` | 等用户确认解锁 | 有密码需用户手动 |
| E03 | N1 | N2 | `adb shell am start -n com.miui.aod/com.miui.keyguard.editor.EditorActivity` | 5秒 | **必须解锁后再执行，否则卡死** |
| E04 | N2 | N3 | 点击 label="自定义" (`kg_tv_custom`) | 3秒 | |
| E05 | N3 | N4 | 点击 label="时间" (`kg_time_area_frame`) | 1秒 | 默认打开字体 tab |
| E06 | N4 | N5 | 点击 text="时钟" (x:384, y:1456) | 1秒 | |
| E07 | N5 | N5 | 上滑面板内容 (distance=800) | 0.5秒 | 向下翻 Row |
| E08 | N5 | N6 | 点击目标模板 label | 2秒 | 触发 switchClockTemplate |
| E09 | N3 | N3 | 点击 `kg_function_button_hierarchy` | 1秒 | 开/关景深 |
| E10 | N3 | N2 | 点击 label="取消壁纸设置" | 1秒 | 退回十字楼 |

## 路径（边的组合）

### P1: 冷启动 → 编辑页

```
E01 → E02 → E03 → E04
锁屏 → 亮屏 → 解锁 → 启动编辑器 → 点自定义
```

### P2: 编辑页 → 切到目标模板

```
E05 → E06 → E07×N → E08
点时间 → 时钟tab → 滑N次 → 点模板
```

N 的计算：
| 目标 Row | 需要滑动次数 | 滑动参数 |
|---------|-------------|---------|
| Row 0 经典锁屏 | 0 | 不滑 |
| Row 1 东方美学 | 1 | up 800px |
| Row 2 影像杂志 | 1 | up 800px（与 Row1 同屏） |
| Row 3 涂鸦锁屏 | 2 | up 800px + up 600px |

### P3: 冷启动 → 切到涂鸦

```
P1 + P2(Row3) = E01→E02→E03→E04→E05→E06→E07→E07→E08
```

### P4: 编辑页 → 开景深

```
E09
点景深按钮
```

### P5: 全流程复现（景深+切模板）

```
P1 + E09 + P2
进编辑页 → 开景深 → 切模板
```

## 运行时路径规划

```python
def navigate(current_node, target_node):
    # 1. list_elements 判断当前节点
    # 2. 在图中查 current → target 的最短路径
    # 3. 逐边执行，每边执行后等待确认
    # 4. 如果中间节点识别失败，list_elements 重新定位
```

## 沉淀新边

操作过程中发现新的页面跳转，自动追加：
1. 记录 从/到 节点
2. 记录操作命令
3. 记录等待时间和验证方式
4. 更新此文件
