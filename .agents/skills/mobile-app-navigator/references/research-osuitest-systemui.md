# osuitest_systemui 测试仓库调研

> 调研日期：2026-05-18
> 来源：`git@git.n.xiaomi.com:mats/test-suites/os/ostdk.git` + `osuitest_systemui.git`
> 本地路径：`/Users/eugene/ostdk` + `/Users/eugene/osuitest_systemui`

## 1. 仓库规模

| 模块 | 测试文件数 | 说明 |
|------|-----------|------|
| lockscreen_editing | 96 | 锁屏编辑器（十字楼/模板/字体/签名/景深） |
| lockscreen_display | 101 | 锁屏显示（时钟/通知/音乐/画报） |
| lockscreen_unlock | 52 | 解锁（密码/指纹/图案） |
| lockscreen_aod | 35 | AOD 息屏显示 |
| new_aesthetix_design | 36 | 新美学设计（影像杂志 A/B/C） |
| notification_control | 大量 | 通知中心/控制中心/状态栏 |
| wallpaper | 30+ | 壁纸（通用/图片/超级/视频） |
| **合计** | **322+** | |

## 2. 框架架构

```
pytest + TDK + Screenplay Pattern (Actor/Action/Target)

ostdk/                          ← SDK 公共库
├── base/
│   ├── target.py               ← Target.the("描述").located_by(id/text/desc/xpath)
│   └── position.py             ← Position.the("描述").coordinate(x_ratio, y_ratio)
├── common/                     ← 通用 Action（Tap/Exists/Bounds/Checked/Enter/Wait/Swipe）
├── systemui/
│   ├── view/lockscreen.py      ← 🔑 锁屏 200+ 元素定义
│   ├── view/wallpaper_view.py  ← 壁纸 100+ 元素定义
│   ├── api/actions/lockscreen_editing.py ← 🔑 高级操作封装
│   ├── api/actions/lockscreen_aod.py
│   ├── api/actions/lockscreen_display.py
│   ├── api/actions/lockscreen_unlock.py
│   ├── api/actions/wallpaper.py
│   └── utils/lockscreen_utils.py ← 拖拽工具函数
```

## 3. 核心设计模式

### 3.1 Target 双描述（语义名 + 技术定位）

```python
DEPTH_BUTTON = Target.the("景深按钮开关").located_by(id="com.miui.aod:id/kg_function_button_hierarchy")
CLOCK_AREA = Target.the("时钟区域").located_by(id="com.miui.aod:id/kg_time_area_frame")
FONT_SOLID = Target.the("字体效果-纯色").located_by(text="纯色")
AUTO_COLOR_PICKER_1 = Target.the("时间/主体自动取色").located_by(xpath='...')
```

### 3.2 高级操作封装（= nav-graph 的 Path）

| Action 类 | 等价 nav-graph 路径 | 参数 |
|-----------|-------------------|------|
| `EnterCrossPageFromLocked()` | P1 前半（锁屏→十字楼） | 无 |
| `EnterCrossPageFromSetting()` | 设置→系统个性化→锁屏样式→十字楼 | 无 |
| `SwipeToFindTemplate(name, n)` | E07×N（十字楼滑到目标模板） | 模板名, 滑动次数 |
| `UseLockscreenTemplate(template, num)` | P1+P2+应用 | 模板名, 滑动次数, 壁纸/字体效果 |
| `SettingsEnterCrossBuildingTemplatePage(template, num)` | 设置进十字楼+选模板+点自定义 | 模板名, 滑动次数 |
| `ClickApplicationTemplate()` | 点应用+处理弹窗 | 无 |
| `UnlockToDesktop()` | TEARDOWN 路径 | 无 |
| `DownloadImage(num)` | 通过浏览器下载测试图片 | 1-6 对应不同图片 |
| `EnterAestheticBHorizontal()` | 设置→十字楼→东方美学B横排 | 无 |

### 3.3 设备适配（conftest.py fixture）

```python
@pytest.mark.skip_if_pad     # Pad 跳过
@pytest.mark.skip_if_fold    # Fold 跳过
@pytest.mark.only_phone      # 仅 Phone
@pytest.mark.only_pad        # 仅 Pad
@pytest.mark.only_fold       # 仅 Fold
@pytest.mark.only_flip       # 仅 Flip
```

框架中设备判断函数：`common.is_pad()`, `common.is_fold()`, `common.is_phone()`, `common.is_flip()`

### 3.4 前置/后置标准操作

```python
# SETUP
ClearAppData(["com.miui.aod", "com.android.thememanager"])
IsLongpressEditStyleEnabled(True)

# TEARDOWN
UnlockToDesktop()
清空最近任务（description="清理全部任务" 或 text="清除全部"）
go_home() → 验证 IsOnFirstScreen
```

## 4. 元素字典（lockscreen.py 提取）

### 4.1 十字楼/编辑器

| 语义名 | 定位 | 对应 nav-graph |
|--------|------|---------------|
| 我的搭配 | `id=com.miui.aod:id/kg_tv_title` | N2 识别 |
| 经典锁屏 | `text="经典锁屏"` | N2 识别 |
| 自定义锁屏 | `text="自定义锁屏"` | E(锁屏长按→十字楼) |
| 自定义 | `text="自定义"` | E04 (N2→N3) |
| 景深按钮 | `id=kg_function_button_hierarchy` | E09 |
| 模糊 | `id=kg_function_button_home_blur` | 模糊按钮 |
| 时钟区域 | `id=kg_time_area_frame` | E05 |
| 内容区 | `id=kg_text_area_frame` | 内容区操作 |
| 签名区域 | `id=kg_signature_area_frame` | 签名操作 |
| 应用 | `text="应用"` | 应用模板 |
| 放弃更改 | `text="放弃更改？"` | 取消时弹窗 |
| 放弃 | `text="放弃"` | 确认放弃 |

### 4.2 Pick 面板/字体

| 语义名 | 定位 |
|--------|------|
| 字体tab | `text="字体"` |
| 时钟tab | 无直接定义（case 中用 `text="时钟"`） |
| 纯色 | `text="纯色"` |
| 混色 | `text="混色"` |
| 叠加 | `text="叠加"` |
| 渐变模糊 | `text="渐变模糊"` |
| 字重最大 | `id=font_icon_big` |
| 字重最小 | `id=font_icon_small` |
| 退出(X) | `desc="退出"` |

### 4.3 取色

| 语义名 | 定位 |
|--------|------|
| 主体自动取色 | `xpath=color_list_first/LinearLayout[1]` |
| 点缀自动取色 | `xpath=color_list_second/LinearLayout[1]` |

### 4.4 签名区

| 语义名 | 定位 |
|--------|------|
| 签名输入 | `id=signature_editor_input` |
| 清空 | `desc="清空"` |
| 字间距文本 | `id=letter_pace_size` |
| 字间距-/+ | `id=letter_pace_subtract/add` |
| 行间距文本 | `id=line_pace` |
| 行间距-/+ | `id=line_pace_subtract/add` |
| 横排居左 | `desc="横排居左"` |
| 横排居中 | `desc="横排居中"` |
| 横排两端对齐 | `desc="横排两端对齐"` |
| 竖排居左 | `desc="竖排居左"` |

### 4.5 AOD/息屏

| 语义名 | 定位 |
|--------|------|
| 息屏显示开关 | `id=com.miui.aod:id/slide_btn` |
| 始终显示 | `text="始终显示"` |
| 智能显示 | `text="智能显示"` |
| 和锁屏样式一致 | `text="和锁屏样式一致"` |
| 大时间息屏开关 | `id=show_switcher_btn` |

### 4.6 壁纸编辑

| 语义名 | 定位 |
|--------|------|
| 壁纸效果/效果 | `textMatches="壁纸效果\|效果"` |
| 景深 | `id=kg_function_button_hierarchy` |
| 模糊效果 | `desc="模糊效果"` |
| 原图效果 | `desc="原图效果"` |
| 透镜效果 | `desc="透镜效果"` |
| 下载动态壁纸 | `text="下载动态壁纸"` |
| AI 壁纸 | `text="AI壁纸"` |
| 超级壁纸 | `text="超级壁纸"` |

### 4.7 通用弹窗

| 语义名 | 定位 |
|--------|------|
| 知道了 | `text="知道了"` |
| 同意 | `text="同意"` |
| 好的 | `text="好的"` |
| 取消 | `text="取消"` |
| 确定 | `text="确定"` |
| 下一步 | `text="下一步"` |
| 仅在使用中允许 | `text="仅在使用中允许"` |

## 5. 模板名称与滑动映射

从 `SwipeToFindTemplate` 和各 case 提取：

| 模板 | 十字楼中的 textContains | 到达需滑动次数 |
|------|----------------------|--------------|
| 经典 | "经典" | 0 |
| 影像(杂志A) | "影像" | 1 |
| 影像杂志B | "影像" | 2-3 |
| 涂鸦 | "影像" | 4 |
| 东方美学A | "东方美学" | 2 |
| 东方美学B横排 | "东方美学" | 3 |
| 东方美学A双排 | "东方美学" | 4 |

注：滑动逻辑区分 Phone vs Pad（横屏）：
- Phone: `swipe {w/2} {h*3/4} {w/2} {h*1/4} 100` (垂直)
- Pad横屏: `swipe {w*3/4} {h/2} {w*4/10} {h/2} 100` (水平)

## 6. 对 mobile-app-navigator 的借鉴价值

| 借鉴项 | 来源 | 改进点 |
|--------|------|--------|
| 元素字典 | lockscreen.py + wallpaper_view.py | nav-graph 每条边引用字典中的元素 |
| 路径参数化 | EnterTemplateEdit(name, num) | nav-graph P2 支持模板名+滑动次数参数 |
| 设备适配 | conftest skip_if_pad/only_fold | nav-graph 每条边标注 devices 字段 |
| 前置/后置 | setup/teardown 标准操作 | nav-graph 增加 SETUP/TEARDOWN 节点 |
| Pad 横屏适配 | SwipeToFindTemplate 中 is_pad+横屏判断 | 十字楼滑动方向区分设备 |
| 弹窗处理 | ClickApplicationTemplate 处理多种弹窗 | nav-graph 应用路径增加弹窗处理边 |
