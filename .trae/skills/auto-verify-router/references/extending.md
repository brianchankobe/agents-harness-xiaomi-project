# 扩展：登记新方法、新领域、新设备

## 新方法

1. 方法本身有独立 skill：在 SKILL.md「方法注册表」加一行（方法 ID、适用、入口 skill、说明），并在路由树里加一个分支。
2. 方法的脚本放在本 skill：建 `scripts/<方法>/`，写 `references/methods/<方法>.md`（适用、阶段、判定、命令速查），在注册表登记入口。
3. 路由分支按「验证目的」写（要证明什么），不要按工具名写。

## 新领域（A/B 回放换一个业务）

1. 复制 `scripts/ab_replay/scenarios.py` 为 `scripts/ab_replay/<领域>_scenarios.py`，改：
   - `s_<ID>` 场景函数（复用 `Run` 的 `enter_edit`、`pick_album`、`exit_edit` 等动作，或加新动作）；
   - `ASSERTS` / `C_ASSERTS`；
   - 如果日志不同，在 `trace.py` 的 `tok()` 里加该领域的 token 规则（不要删景深规则）。
2. 运行时 `DV_PACK=<领域>_scenarios`。
3. 写 `references/maps/<领域>-scenes.md`（同 depth-scenes.md 的列），必要时补 UI 路径地图。
4. 在 SKILL.md「地图」表加一行。

## 新设备

`references/maps/devices.md` 加一行；`dv.py` 的 `SHOT_DISPLAY` 加 display id；在工作目录写 `selectors/<设备>.json`（参考 `assets/selectors-*.example.json`）。

## 新坑

追加到 `references/pitfalls.md`：现象、原因、处理三列。
