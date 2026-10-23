---
name: verify-ui
description: "验证 Android 设备当前界面是否为目标界面，并检查是否符合代码实现预期。触发词：验证界面、截图验证、UI验证、检查界面、verify UI。"
---

# 验证 UI 界面

三步流程：加载能力 → 获取目标 → 截图验证。

## 执行流程

```
Step 1: 调用 /load-image-capability 加载图片识别能力
Step 2: 询问用户目标界面描述，等待输入
Step 3: 截图 → 识别 → 判断 → 反馈
```

## Step 1: 加载识别能力

调用 `/load-image-capability`，输出当前模型、黑名单状态、可用 API。

## Step 2: 获取目标描述

询问用户：
```
请输入目标界面的具体描述（例如："十字楼负一卡选中状态"）
```

等待用户输入后进入 Step 3。

## Step 3: 截图验证

### 3.1 截图

```bash
adb shell screencap -p /sdcard/screenshot.png && adb pull /sdcard/screenshot.png /tmp/screenshot.png
```

### 3.2 识别界面

按 load-image-capability 的策略调用识别 API，prompt 要求：
- 这是什么界面？
- 是否包含目标描述中的元素？
- 相关元素的视觉状态（颜色、透明度、效果等）

### 3.3 判断与反馈

| 识别结果 | 动作 |
|----------|------|
| 非目标界面 | 返回"非目标界面"，提示用户切换 |
| 是目标界面 | 继续检查是否符合代码实现预期 |

### 3.4 验证预期

根据代码实现检查元素是否存在、视觉状态是否符合预期（玻璃材质、颜色、动画等）。

返回结论：✅ 符合预期 / ❌ 不符合预期 + 具体差异。
