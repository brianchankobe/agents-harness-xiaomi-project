---
name: sop-android-ui-path-replay
description: "Android UI 路径自动化回放：给定用户操作路径，在真机上自动走到目标界面并验证到达。实现载体唯一为 /android-cli。Use when: (1) 用户要求复现/回放一条 UI 操作路径（如去相册设置壁纸触发弹窗），(2) 要求 UI 自动化点击到某个界面，(3) 需要验证某弹窗/页面能否通过操作路径到达。"
---

# Android UI 路径回放

**硬约束**：探测/截图/定位只用 `/android-cli`（`android layout` / `android screen`），输入只用 `adb shell input`。禁止引入 uiautomator/Appium/其他轮子。
**原则**：假设 → 证据 → 验证。禁止盲点。

## 流程

```
Step 0  adb devices && android info          # 环境确认
Step 1  monkey -p <pkg> -c ...LAUNCHER 1     # 进入路径起点，sleep 2 后截图确认
Step 2  循环（路径几步转几圈）:
          ① android layout --diff            # 探测，决定怎么点
          ② input tap <x> <y>                # 只发 1 个动作
          ③ android screen capture + Read    # 亲眼确认；到达目标 → 出循环
Step 3  android screen capture -o final.png  # 终态留证
Step 4  （可选）封成 .sh 复跑脚本
```

## 定位决策树

```
android layout 有目标元素节点?
├── 是 → 用元素 center 直接 input tap（设备坐标，免换算）
└── 否（自定义渲染/Compose/WebView/动画）
    ├── screen capture → Read 视觉找目标 → 坐标换算后 tap
    └── 复杂: screen capture --annotate → screen resolve --string "#N" 免换算
```

layout 空 ≠ 界面没元素。等待 2s 重试 `--diff` 可排除时机问题；仍空则归因渲染层，切截图路径。

## 坐标换算（截图路径专用）

```
设备坐标 = 展示坐标 × (截图原始宽 ÷ 展示宽)
```

每次截图尺寸变就重算系数。layout `center` 与 `screen resolve` 已是设备坐标，**勿换算**。

## 铁律

| # | 反模式 | 正确做法 |
|---|-------|---------|
| 1 | 连发多个 input 不验证 | 一次一步，步步截图 |
| 2 | 旧坐标点新截图 | 每图重算系数 |
| 3 | 截图后不 Read 直接宣布成功 | 视觉确认终态 |
| 4 | 盲猜按钮位置 | 歧义直接问人 |
| 5 | 文本输入前不查 focused | 先 layout 确认 state |
| 6 | 绕开 /android-cli 自造轮子 | 载体唯一 |
