# Checklist

- [x] 模板目录 `harness-template/` 结构清晰且包含所有必要文件。
- [x] `CLAUDE.md.template` 成功提取了通用准则并使用了占位符。
- [x] `AGENT.md.template` 能够适配不同的模块依赖地图。
- [x] 10 步工作流命令模板已移除硬编码的小米内部工具名，改为配置项。
- [x] `harness-generator` 技能能够根据输入参数正确生成目标 Harness 文件。
- [x] 生成的文件符合“奥卡姆剃刀”原则，无冗余配置。
- [x] 提供了明确的相对路径处理，不再包含 `/home/mi/` 等绝对路径。
