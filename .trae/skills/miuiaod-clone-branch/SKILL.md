---
name: miuiaod-clone-branch
description: 下载 MiuiAod（小米AOD锁屏）仓库并切换到指定调试分支。当用户要求 clone/下载 MiuiAod 仓库、切换 MiuiAod 分支、准备 MiuiAod 调试代码目录时使用。
---

# miuiaod-clone-branch

下载 MiuiAod 仓库并切换到调试分支。

## 1. 克隆仓库

```bash
git clone "ssh://chenyangye@git.mioffice.cn:29418/platform/packages/apps/MiuiAod" miuiAod
```

- 目标目录固定为 `miuiAod`（当前工作目录下）。
- 若目录已存在，跳过克隆，直接进入第 2 步。

## 2. 切换分支

```bash
git -C miuiAod fetch origin <远程分支>
git -C miuiAod checkout -b <本地分支> origin/<远程分支>
```

已存在本地分支时直接切换：`git -C miuiAod checkout <本地分支>`。

## 分支对照表

| 本地调试分支 | 跟踪远程分支 | 用途 |
|---|---|---|
| master-x-debug | master-x | X(OS4) 主线调试 |

新增分支时在此表追加一行。

## 验证

```bash
git -C miuiAod branch -vv
```

确认当前分支（`*`）及其跟踪的远程分支符合对照表。
