# DSH Skill 清单与更新记录

记录本项目维护及路由引用的 DeepSeek Harness 相关 Skill，不重复各 Skill 的操作步骤。外部引用不代表已安装，使用时以当前环境可用技能为准。

## 路由关系

```text
skill-invocation-guide
  故障排查 → dsh-troubleshooting-router → 专项排障 Skill
  其他任务 → 对应专项 Skill
```

## Skill 清单

| Skill | 用途 | 来源 |
|---|---|---|
| [skill-invocation-guide](SKILL.md) | DSH 任务总路由 | 本项目 |
| [dsh-troubleshooting-router](../dsh-troubleshooting-router/SKILL.md) | 开发与使用故障分流 | 本项目 |
| [dsh-plugin-runtime-diag](../dsh-plugin-runtime-diag/SKILL.md) | 插件启用后的对话及提示词异常 | 本项目 |
| [build-env-diag](../build-env-diag/SKILL.md) | 构建缺少导出、沙盒权限问题 | 本项目 |
| [run-dsh](../run-dsh/SKILL.md) | 启动 DSH Web 服务 | 本项目 |
| [debugging-and-error-recovery](../debugging-and-error-recovery/SKILL.md) | 无专项匹配时的通用排障 | 本项目通用技能 |
| [performance-optimization](../performance-optimization/SKILL.md) | 性能排查与优化候选 | 本项目通用技能 |
| `dsh-doc` | Markdown、README 与网站文档 | 外部引用 |
| `dsh-prose-standard` | 注释、JSDoc 与 CLI 文案 | 外部引用 |
| `dsh-trim-cot-leakage` | 清理输出中的推理过程泄漏 | 外部引用 |
| `dsh-archive-agent-notes` | Agent Notes 审计与归档 | 外部引用 |
| `dsh-find-simplifications` | 简化代码、查找无用代码 | 外部引用 |
| `dsh-code-review` | DSH 代码评审 | 外部引用 |
| `dsh-speed-up-perf` | 性能分析、优化与基准测试 | 外部引用 |
| `dsh-ci-test-reliability` | CI 与测试偶发失败排查 | 外部引用 |
| `dsh-pre-push-checks` | 推送前选择检查项 | 外部引用 |
| `dsh-merging-stacked-prs` | 合并堆叠 PR | 外部引用 |

## 更新记录

版本号表示这份技能清单及路由的迭代，不是 Harness 或单个 Skill 的发布版本。新增、修改或停用相关 Skill 时，同次更新清单，并在表格顶部追加一行，版本依次递增；历史记录保留。

| 版本 | 日期 | 涉及 Skill | 更新摘要 |
|---|---|---|---|
| v1 | 2026-09-30 | 清单全部条目 | 建立当前基线；收录总路由、排障中间路由、插件运行时排障及其他引用技能。 |

维护入口为本目录；涉及跨工具同步时，将对应 Skill 更新到 `.kiro/skills` 与 `.claude/skills` 并核对一致性，不把未同步内容记为已同步。
