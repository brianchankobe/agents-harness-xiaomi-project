---
name: load-image-capability
description: 加载图片识别能力。当需要确认当前模型的图片识别策略时触发，如"加载图片能力"/"图片识别要求"/"我能识别图片吗"/"image capability"。自动检测模型并列出识别规则，失败则重试直到成功。
---

# Load Image Capability

## 固定动作（无需用户输入）

```
1. 读取 unified-diag/infra/image-recognizers.md
2. 检查当前模型是否命中黑名单
3. 列出适用的识别策略
```

## 固定停止条件

```
已列出: 当前模型名 + 黑名单命中状态 + 识别API列表
```

## 执行流程

```
read_file ~/.claude/skills/unified-diag/infra/image-recognizers.md
  ↓
检查模型黑名单表
  ↓
输出:
  - 当前模型: {model}
  - 黑名单: {命中/未命中}
  - 策略: {禁止Read走MCP / 默认Read后降级}
  - 可用API: {按优先级列出}
  ↓
输出完整 → 停止
输出缺失 → 10分钟后自动重试
```

## 注意

- 零参数调用：直接 `Skill(skill="load-image-capability")`
- 结果自动纳入当前问题上下文，无需手动传递
