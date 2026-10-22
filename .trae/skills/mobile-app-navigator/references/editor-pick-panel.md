# 锁屏编辑器 — Pick 面板（时钟样式选择）

> 数据源：`preset_clock_template_config.json` + `TemplateDataUtil.getClockTemplate()` + `ClockTemplatePagerView`

## 打开方式

编辑页中点击 `kg_time_area_frame`（label="时间"）。

## 面板结构

```
BottomSheetDialog
├── drag_handle_view ← label="最大化,拖动手柄,向下滑动即可关闭"
├── cancel_icon ← label="退出"
├── sliding_title (TabLayout)
│   ├── Tab "时钟" ← text="时钟"
│   └── Tab "字体" ← text="字体"
└── editor_dialog_viewpager
    ├── Page 0: 时钟样式列表 (clock_vertical_recycler_view)
    │   ├── Row 0: "经典锁屏" (水平 RecyclerView)
    │   │   ├── [0] label="经典锁屏MAX" → all_in_one(style=1)
    │   │   ├── [1] label="影像杂志C: 单行" → all_in_one(style=6)
    │   │   ├── [2] label="超大时间B" → all_in_one(style=5)
    │   │   ├── [3] label="超大时间A" → all_in_one(style=4)
    │   │   ├── [4] label="超大时间D" → all_in_one(style=8)
    │   │   ├── [5] label="超大时间C" → all_in_one(style=7)
    │   │   ├── [6] label="经典锁屏PLUS单行" → all_in_one(style=2)
    │   │   └── [7] label="经典锁屏PLUS双行" → all_in_one(style=3)
    │   ├── Row 1: "东方美学"
    │   │   ├── [0] label="菱形时间" → rhombus(style=4)
    │   │   ├── [1] label="东方美学C-宋体" → eastern_c(style=1)
    │   │   ├── [2] label="东方美学A-双排" → eastern_a(style=1)
    │   │   └── [3] label="东方美学B-横排" → eastern_b(style=2)
    │   ├── Row 2: "影像杂志"
    │   │   ├── [0] label="影像杂志A" → magazine_a(style=3)
    │   │   ├── [1] label="影像杂志B" → magazine_b(style=0)
    │   │   ├── [2] label="影像杂志C-三行" → magazine_c(style=5)
    │   │   ├── [3-5] Pad exclusive 模板
    │   │   └── [6] label="经典锁屏" → classic(style=21)
    │   └── Row 3: "涂鸦锁屏"
    │       ├── [0] label="涂鸦-多语言" → doodle(style=2)
    │       ├── [1] label="涂鸦-中文" → doodle(style=1)
    │       └── [2] label="数字涂鸦" → depth_pets(style=0)
    └── Page 1: 字体样式
        ├── 组件内容
        ├── 字体选择 (横向 RecyclerView)
        ├── 效果（纯色/混色）
        └── 主色/次色
```

## 关键代码入口

| 代码 | 作用 |
|------|------|
| `TemplateDataUtil.getClockTemplate()` | 从 JSON 加载模板列表 |
| `preset_clock_template_config.json` | 模板顺序的数据源（assets） |
| `ClockTemplatePagerView` | Pick 面板主容器 |
| `ClockTemplatePagerAdapter` | 垂直列表 Adapter（Row = ClockTemplateRow） |
| `ClockTemplateAdapter` | 每行的水平 Adapter（Item = ClockTemplateItem） |
| `ClockTemplateItemViewHolder.bindTemplateItemView()` | 绑定无障碍 contentDescription |
| `BaseClockView.onEdited(TYPE_CLOCK_SELECTED)` | 点击模板触发 switchClockTemplate |

## 导航策略

pick 面板是**垂直 RecyclerView 嵌套水平 RecyclerView**：
- 垂直滑动面板内容 → 切换 Row（经典锁屏 → 东方美学 → 影像杂志 → 涂鸦锁屏）
- 水平滑动某行 → 查看该行更多模板

**定位目标模板的步骤**：
1. 从 JSON 确认目标在哪个 Row、第几个
2. `list_elements` 检查目标 label 是否在屏幕上
3. 不在 → 垂直滑动面板到目标 Row 可见
4. Row 可见但目标项不在屏幕 → 水平滑动该行
5. 目标可见 → 点击其坐标

## 快速操作路径（已验证）

从编辑页到目标模板的完整路径，可跳过中间 list_elements 确认直接执行：

### 路径: 编辑页 → 切换到任意时钟模板

```
1. 点击 kg_time_area_frame (label="时间") → 打开 pick 面板（默认在"字体"tab）
2. 点击 text="时钟" tab (x:384, y:1456)
3. 面板初始显示 Row 0 "经典锁屏"，按目标 Row 计算滑动次数：
   - Row 0 经典锁屏: 不滑，直接点
   - Row 1 东方美学: 上滑 1 次 (distance=800)
   - Row 2 影像杂志: 上滑 1 次 (distance=800)
   - Row 3 涂鸦锁屏: 上滑 2 次 (distance=800+600)
4. list_elements 找目标 label → 点击
```

### 常用模板 label 速查

| 模板 | label | Row | 备注 |
|------|-------|-----|------|
| ALL_IN_ONE_MAX | "经典锁屏MAX" | 0 | style=1，不滑直接点 |
| 经典三行 | "经典锁屏" | 2 (影像杂志行末尾) | style=21，需右滑到末尾 |
| 涂鸦-多语言 | "涂鸦-多语言" | 3 | doodle(style=2) |
| 涂鸦-中文 | "涂鸦-中文" | 3 | doodle(style=1) |

### 路径: 启动编辑器（完整）

```
1. adb shell svc power stayon true        # 屏幕常亮
2. adb shell input keyevent KEYCODE_WAKEUP # 亮屏
3. 等用户确认亮屏
4. adb shell input keyevent 82; adb shell wm dismiss-keyguard  # 解锁
5. 等用户确认解锁
6. adb shell am start -n com.miui.aod/com.miui.keyguard.editor.EditorActivity  # 启动
7. 等 5 秒加载（不要连续发命令，编辑器加载慢会卡死）
8. list_elements 确认进入十字楼
9. 点 label="自定义" 进编辑页
10. 等 3 秒加载
```

**关键教训**：每步之间必须等用户确认，不能连续发多条命令，编辑器加载期间收到新 intent 会卡死。

## 注意事项

- 模板列表从 JSON 动态加载，版本更新可能变化
- Pad/Fold 设备可能有额外 hideFlag 隐藏项
- 操作前先读最新 `preset_clock_template_config.json` 确认
