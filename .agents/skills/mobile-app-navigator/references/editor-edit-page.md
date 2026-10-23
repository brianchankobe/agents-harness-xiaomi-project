# 锁屏编辑器 — 编辑页

> 数据源：MiuiAod 布局 XML + BaseTemplateView/EffectsTemplateView 代码

## 进入方式

从十字楼点击 label="自定义" 进入。

## 页面结构

```
EditorActivity
└── EditFragment
    └── EffectsTemplateView (BaseTemplateView)
        ├── 壁纸层 (CombinedWallpaperView) ← label="锁屏壁纸预览图"
        ├── 景深层 (HierarchyImageView)
        ├── 视频景深前景层 (depthVideoForegroundLayer)
        ├── 时钟层 (BaseClockView / miuiClockView)
        │   ├── clock_view ← identifier="clock_view"
        │   ├── fore_clock ← identifier="fore_clock"
        │   └── kg_fore_content_layer (编辑框层)
        │       ├── kg_text_area_frame ← label="丙午年 三月廿九"
        │       ├── kg_time_area_frame ← label="时间" ← 点击打开 pick 面板
        │       └── kg_signature_area_frame ← label="个性签名"
        └── 底部按钮栏 (FunctionButtonBar)
```

## 关键元素

| 功能 | identifier | label/text | 操作 |
|------|-----------|------------|------|
| 时间编辑框 | `kg_time_area_frame` | "时间" | 点击 → 打开 pick 面板 |
| 日期编辑框 | `kg_text_area_frame` | 具体日期文本 | 点击 → 打开日期组件面板 |
| 签名编辑框 | `kg_signature_area_frame` | "个性签名" | 点击 → 弹出键盘 |
| 壁纸按钮 | `kg_function_button_wallpaper` | "壁纸，在壁纸库选择壁纸" | 点击 → 打开壁纸选择 |
| AI 生成 | `kg_function_button_ai_generate` | — | 点击 → AI 壁纸生成 |
| 景深按钮 | `kg_function_button_hierarchy` | — | 点击 → 开关景深 |
| 效果按钮 | `kg_function_button_filter` | — | 点击 → 打开效果面板 |
| 动态/静态标签 | — | "动态" | 视频壁纸时出现 |
| 取消 | `kg_btn_editor_cancel` | "取消壁纸设置" | 退出编辑 |
| 应用 | `kg_btn_editor_apply` | "应用此壁纸" | 保存应用 |

## 代码→UI 映射

| 代码类 | 对应 UI 区域 |
|--------|-------------|
| `BaseTemplateView` | 整个编辑区（壁纸+时钟+按钮） |
| `EffectsTemplateView` | BaseTemplateView 子类，增加景深/特效 |
| `FunctionButtonBar` | 底部四个按钮（壁纸/AI/景深/效果） |
| `AllInOneTemplateView` | AllInOne 时钟的编辑逻辑 |
| `ClassicTemplateView` | 经典三行时钟的编辑逻辑 |
| `miuiClockView` | 当前时钟 View（切模板时替换） |
