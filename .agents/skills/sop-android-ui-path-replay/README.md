# sop-android-ui-path-replay

Android UI 路径自动化回放 Skill。给定一条用户操作路径（如"相册 → 选图 → 更多 → 设置壁纸 → 弹窗"），在真机上自动走到目标界面并验证到达。

## 触发

直接调用 `/sop-android-ui-path-replay <路径描述>`，或说"复现/回放某条 UI 操作路径"、"UI 自动化点击到某个界面"、"验证某弹窗能否通过操作到达"。

## 核心

```
环境确认 → 进入起点 → (探测 → 单步执行 → 截图验证) 循环 → 终态留证 → (可选)封脚本
```

- **硬约束**：探测/截图/定位只用 `/android-cli`，输入只用 `adb shell input`
- **原则**：假设 → 证据 → 验证，一次一步，步步截图
- **定位三级**：layout `center`（免换算）→ 截图换算（×原始宽/展示宽）→ `annotate`+`resolve`
- 详细决策树与铁律见 [SKILL.md](SKILL.md)

## 实战记录

| 日期 | 路径 | 结果 | 发现 |
|-----|------|------|------|
| 2026-09-23 | 相册 → 选图 → 更多 → 设置壁纸 → 锁屏/桌面弹窗 | ✅ 两轮均到达 | 首轮暴露 3 盲区：Dozing 黑帧查 `mWakefulness`（POWER 唤醒，WAKEUP 无效）；开跑前清残留 UI；沉浸模式单击图片唤工具栏。次轮预防后 0 失效 |

## 同步说明

本 skill 有 4 处副本，**改源文件后需手动同步其余 3 处**（均为实体副本，非软链）：

| 路径 | 角色 |
|-----|------|
| `~/.claude/shared-skills/skills/sop-android-ui-path-replay/` | 源文件（shared-skills 仓库，git 管理） |
| `os4-allinone/.claude/skills/sop-android-ui-path-replay/` | Claude Code 项目级 |
| `os4-allinone/.trae/skills/sop-android-ui-path-replay/` | Trae IDE |
| `os4-allinone/.kiro/skills/sop-android-ui-path-replay/` | Kiro |
