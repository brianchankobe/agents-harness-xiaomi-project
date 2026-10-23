# 锁屏编辑器 — 十字楼 (CrossList)

> 数据源：`crosslist` skill + `DampViewPager2` 代码

## 启动

```bash
adb shell am start -n com.miui.aod/com.miui.keyguard.editor.EditorActivity --es launched_from_package systemui
```

## 视图层级

```
CrossViewPager (FrameLayout)
└── DampViewPager2 (垂直 ViewPager2) ← 上下滑=切楼层
    ├── FloorViewHolder[0] "我的搭配"
    │   └── ViewPager2 (水平) ← 左右滑=切模板
    ├── FloorViewHolder[1] 预置楼层 1
    ├── FloorViewHolder[2] 预置楼层 2
    └── ...
```

## 导航方向

| 手势 | 切换 | ViewPager2 方向 |
|------|------|----------------|
| 上下滑 | 楼层 | 垂直 DampViewPager2 |
| 左右滑 | 同楼层模板 | 水平 ViewPager2 |

## 关键元素（无障碍）

| 元素 | identifier | label/text |
|------|-----------|------------|
| 楼层标题 | `kg_tv_title` | 楼层名（如"自然风光"） |
| 模板卡片点击区 | `kg_template_click_area` | 模板名（如"经典锁屏"） |
| 自定义按钮 | `kg_tv_custom` | text="自定义" |
| 景深视频图标 | `kg_depth_video_custom` | — |
| 退出 | `kg_btn_editor_cancel` | text="退出" |
| 应用 | `kg_btn_editor_apply` | label="应用此壁纸" |

## 楼层结构

从十字楼配置 JSON 加载，不同设备/版本可能不同。以当前设备为例：
- "我的搭配" — 用户当前模板
- 预置楼层 — 按主题分组（自然风光、人文影像、萌宠等）

确认方式：滑动后 `list_elements` 读 `kg_tv_title` 的 text。
