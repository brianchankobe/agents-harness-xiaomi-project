# /commit

锁屏生态 AI 诊断 Harness 的第 9 步命令。

## 触发
用户已确认上一阶段（`/review`）的评审产出，并主动调起本命令。

## 直接调用
- **直接调用全局 skill：`/commit-helper`**。
- 本命令**不重复实现** commit 的核心逻辑，所有提交信息生成、Bugfix Checklist、自测结果收集等能力由全局 `/commit-helper` skill 提供。

## 行为
1. 读取上一阶段（`/review`）的评审产出与阻断项。
   - 路径与命名由用户在调起时显式提供，或从上一阶段产物的实际落盘位置推断。
2. 直接调起 `/commit-helper` skill，严格走完其 9 步工作流（含自测结果收集与 Bugfix Checklist）。
3. 落地本阶段结构化文档，必须包含：
   - **Commit Message**（由全局 `/commit-helper` 生成）。
   - **关联 Change-Id**。
4. 阶段产出确认无误后，由**用户主动**进入下一阶段 `/learn`。

## 门控
- 必须先确认上一阶段 `/review` 产出已存在且经用户审批。
- 任何阶段流转必须由用户主动确认并触发，禁止 AI 自动跨阶段。
- 提交能力只能来自全局 `/commit-helper` skill，不得在本地重写或绕过其自测结果收集等强门控。
