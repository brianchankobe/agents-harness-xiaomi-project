---
name: "build-env-diag"
description: "诊断构建时的缺少导出错误和沙盒权限问题。当构建失败或沙盒限制文件写入时调用。"
---

# 构建与沙盒问题诊断 (Build & Sandbox Diagnostics)

遵循奥卡姆剃刀原则（如无必要，勿增实体）：优先排查最简单、最直接的根本原因，不盲目深入代码细节。

## 1. 幽灵构建错误 (Ghost Build Errors)
- **现象**：构建时报 `Missing export` 或找不到模块，尤其是发生在代码库经过重构、删除了某些包之后。
- **根本原因**：旧的编译产物（如已被删除的包的 `lib` 或 `dist` 目录）仍残留在磁盘上，导致打包工具（如 Rolldown/Webpack）错误解析了废弃文件。
- **标准动作**：**无需进行复杂的代码调用链路分析**，第一步直接执行项目的清理命令（如 `pnpm run clean`）清除残留的编译产物，然后重试构建。

## 2. 沙盒权限拦截 (Sandbox Restrictions)
- **现象**：运行脚本时报错 `EPERM: operation not permitted` 或 `TRAE Sandbox Error: hit restricted`。
- **根本原因**：AI 代理的沙盒安全机制默认拦截了向工作区外（如用户根目录 `~/.dsh/`、`/etc/` 等系统级目录）写入文件的操作。
- **标准动作**：**不要尝试使用复杂的 Shell 黑客技巧去绕过沙盒**。直接向用户说明这是沙盒限制，并提示用户在**本地原生终端**中运行该命令即可。
