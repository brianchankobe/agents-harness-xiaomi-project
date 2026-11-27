---
name: repo-flatlink
description: 将本机代码仓库以符号链接平铺到目标根目录（如 harness 工作目录），让按目录名查找仓库的工具（code-review-editor-expert、unified-diag repo-map 等）能识别嵌套布局中的仓库。默认提供 common_widgets/MiuiAod/MiuiSystemUI/MiWallpaper/ThemeManager 五个模块名供用户多选，也支持用户自定义仓库（名称+路径）。触发场景：(1) 用户说"符号链接平铺"、"建符号链接"、"平铺仓库"、"仓库平铺"、"链接仓库到根目录"；(2) 工具按目录名找不到 MiuiAod/common_widgets 等仓库需要修复；(3) 用户要求把一个或多个仓库链接到某目录下。
---

# repo-flatlink

把实际仓库目录以符号链接平铺到目标根目录，链接名为仓库名。仓库路径一律运行时查找或由用户提供，禁止写死。

## 流程

1. **确定目标根目录 TARGET**：默认当前工作目录；用户指定时用指定目录。TARGET 须已存在，否则报错退出。

2. **确定要链接的仓库**（用 AskUserQuestion 多选）：
   - 默认选项仅列 5 个模块名：`common_widgets`、`MiuiAod`、`MiuiSystemUI`、`MiWallpaper`、`ThemeManager`。
   - 用户可通过 Other 补充其他仓库：给 `名称=路径` 或只给路径（名称取 basename）。
   - 模块名只是建议标签，不代表路径；实际路径在第 3 步确定。

3. **定位实际目录 SRC**：
   - 用户已给路径：直接使用；路径须含 `.git`，否则报错。
   - 否则在 TARGET 下递归查找 basename 等于名称且含 `.git` 的目录。跳过 TARGET 根目录下已存在的同名链接/目录（那是目标产物，不是源）。
   - 多个命中或无命中：列出候选询问用户，不猜测。

4. **创建链接** `TARGET/<名称> -> SRC`：
   - 已存在且 `名称/.git` 可解析 → 跳过。
   - 已存在但是坏链接或指向其他位置 → 询问用户后用 `ln -sfn` 替换。
   - 已存在且是实体文件/目录 → 不覆盖，报告并跳过。
   - 用相对路径创建：`ln -s "$(realpath --relative-to="$TARGET" "$SRC")" "$TARGET/<名称>"`。

5. **验证并汇报**：逐个确认 `TARGET/<名称>/.git` 可解析，输出表格：`名称 → 相对路径（分支: xxx）✅/❌`，最后一句话总结成功/跳过/失败数量。

## 约束

- 只创建符号链接：不移动、不克隆、不修改仓库内容，不覆盖实体文件/目录。
- 不写死任何仓库路径或用户主目录；默认建议只含上述 5 个模块名。
