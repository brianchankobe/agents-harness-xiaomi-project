# Playwright MCP 设计调研 — 对 mobile-app-navigator 的借鉴

> 调研日期：2026-05-15
> 来源：[microsoft/playwright-mcp](https://github.com/microsoft/playwright-mcp) (32k+ stars)
> 目的：从 Web 端最成熟的 AI 无障碍自动化方案中提取可复用设计模式

## 1. Playwright MCP 核心设计哲学

**"Accessibility snapshot, not screenshots"**

Playwright MCP 的一句话总结：通过结构化无障碍树（而非截图）与网页交互，让 LLM 不需要视觉模型就能操作页面。

三个关键决策：
- 无障碍树是**唯一操作基础**，截图只用于人类确认（`browser_take_screenshot` 明确标注 "You can't perform actions based on the screenshot, use browser_snapshot for actions"）
- 坐标操作（vision）是 **opt-in 能力**，需要 `--caps=vision` 显式启用
- 每个操作都基于 **snapshot 中的元素引用**（`target` 参数），而非原始坐标

## 2. 七个可借鉴的设计模式

### 模式 A：Snapshot 作为唯一真相源

**Playwright 做法**：
`browser_snapshot` 返回结构化无障碍树，每个元素有稳定的 `ref` 引用。所有交互工具的 `target` 参数接受的是 "Exact target element reference from the page snapshot"，不是坐标。

**当前 skill 的差距**：
`list_elements_on_screen` 返回元素列表，但操作时直接用 `(x, y)` 坐标。坐标在滚动/动画后可能失效。

**借鉴方案**：
- 给 `list_elements` 结果中的每个元素编号（如 `ref[1]`, `ref[2]`）
- 操作时先说 "点击 ref[5]（'自定义'按钮）"，再查其坐标执行
- 如果两次 `list_elements` 之间有滚动/动画，强制刷新引用

**对导航图的影响**：
```
当前：E04 | N2 | N3 | 点击 label="自定义" (`kg_tv_custom`) | 3秒
改进：E04 | N2 | N3 | list_elements → 找 label="自定义" → 取其坐标 → 点击 | verify N3
```

### 模式 B：element + target 双参数

**Playwright 做法**：
每个交互工具有两个参数：
- `element`：人类可读描述（"Search button"）— 用于权限审计和日志
- `target`：精确引用（"ref[23]"）— 用于实际操作

```json
{
  "element": "Human-readable element description used to obtain permission",
  "target": "Exact target element reference from the page snapshot"
}
```

**借鉴方案**：
在导航图的每条边上同时记录语义描述和技术定位：

```markdown
| E04 | N2→N3 | 语义：点击"自定义"进入编辑 | 定位：label="自定义" OR id=kg_tv_custom |
```

操作日志输出格式：
```
[NAV] E04: 点击"自定义"按钮 (label="自定义", coords=540,1200, ref[3])
```

### 模式 C：Verify 替代 Sleep

**Playwright 做法**：
`browser_wait_for` 等待文本出现/消失/超时，不是固定 sleep：
```json
{ "text": "Dashboard loaded" }        // 等文本出现
{ "textGone": "Loading..." }          // 等加载消失
{ "time": 2 }                         // 兜底超时
```

验证工具：
- `browser_verify_element_visible(role, accessibleName)` — 元素可见性
- `browser_verify_text_visible(text)` — 文本可见性

**当前 skill 的差距**：
导航图中每条边的"等待"是固定时间（1秒/3秒/5秒）。

**借鉴方案**：
每条边增加 `verify` 字段，替代固定等待：

```markdown
| E04 | N2→N3 | 操作：点击"自定义" | verify: list_elements 含 kg_time_area_frame | timeout: 5s |
```

实现为 poll 循环：
```
操作 → 每 0.5s list_elements → 检查目标元素出现 → 超时则报失败
```

### 模式 D：能力分层 (Capability Layers)

**Playwright 做法**：
```
Core（默认）   → 纯无障碍交互：snapshot, click, type, navigate
Vision（opt-in）→ 坐标操作：mouse_click_xy, mouse_drag_xy, mouse_move_xy
DevTools       → 高级：trace, video, highlight, annotate
Testing        → 断言：verify_element_visible, verify_text_visible
```

坐标操作不在默认工具集里，需要 `--caps=vision` 才启用。

**借鉴方案**：
为 mobile-app-navigator 定义能力层级：

| 层级 | 方式 | 何时使用 |
|------|------|---------|
| L0 Core | label/identifier 定位 | 默认，所有操作优先 |
| L1 Text | text 内容匹配 | label 不唯一时降级 |
| L2 Position | 坐标点击 | 元素无 label/id/text 时 |
| L3 ADB | adb shell 命令 | 系统级操作（解锁/启动 Activity） |

每条边标注使用的层级，降级时必须记录原因。

### 模式 E：路径录制 → 可重放

**Playwright 做法**：
`--codegen typescript` 自动将操作过程录制为 Playwright 测试脚本：
```typescript
await page.getByRole('button', { name: 'Submit' }).click();
await page.getByLabel('Email').fill('user@example.com');
```

**借鉴方案**：
操作完成后自动沉淀"可重放路径"到 `references/nav-graph.md`：

```markdown
### P6: 切到东方美学-A（2026-05-15 录制）
E01→E02→E03→E04→E05→E06→E07(1次)→E08(label="东方美学-A")
验证：list_elements 含 text="东方美学" + kg_time_area_frame
```

下次执行 "切到东方美学" 时直接重放 P6，不需要重新推导。

### 模式 F：Snapshot 深度控制

**Playwright 做法**：
`browser_snapshot` 支持 `depth` 参数，限制无障碍树深度，减少 token 消耗。

**借鉴方案**：
`list_elements_on_screen` 返回的元素可能很多（100+），大部分与当前操作无关。

操作前先过滤：
1. 根据当前节点（N2/N3/N5...）确定**关注区域**的 identifier 列表
2. 只在输出中保留关注区域的元素
3. 减少传给 LLM 的 context 长度

例如在 N5（Pick面板:时钟tab）时，只关注：
- `clock_template_title` — 模板标题
- `drag_handle_view` — 面板手柄
- tab 相关元素

### 模式 G：CLI+SKILLS > MCP（Token 效率）

**Playwright 官方观点**：
> "CLI invocations are more token-efficient: they avoid loading large tool schemas and verbose accessibility trees into the model context, allowing agents to act through concise, purpose-built commands."

MCP 适合"探索性自动化、自愈测试、长期运行的自治工作流"。
CLI+SKILLS 适合"高吞吐 coding agent，需要在有限 context 内平衡浏览器自动化和大代码库"。

**对 mobile-app-navigator 的启示**：
当前 skill 走的是 SKILL 模式 + MCP tool 调用的混合路线，这是正确的方向。
可以进一步优化：把常用的完整路径（如"进编辑页"）封装为单条命令，
而不是每次在 context 中展开 6 条边的完整定义。

## 3. 改进优先级

| 优先级 | 改进项 | 改动量 | 预期收益 |
|--------|--------|--------|---------|
| **P0** | Verify 替代 Sleep | 修改 nav-graph.md 每条边的等待策略 | 消除等待不确定性，快 2-3x |
| **P0** | 元素引用编号 | 操作前 list→编号→引用 | 坐标失效问题消失 |
| **P1** | element+target 双参数日志 | 操作日志格式升级 | 操作可追溯可回放 |
| **P1** | 能力分层标注 | 每条边标注 L0/L1/L2/L3 | 减少错误降级 |
| **P2** | 路径录制沉淀 | 操作完成后自动追加路径 | 重复导航零推导成本 |
| **P2** | 关注区域过滤 | 按节点过滤 list_elements | 减少 40-60% token |

## 4. 实施路线图

### Phase 1（立即可做）
- [ ] nav-graph.md 每条边增加 `verify` 列
- [ ] SKILL.md 增加"操作前必须 list_elements 取引用"规则
- [ ] 操作日志格式：`[NAV] E04: "自定义" (label=自定义, ref[3], 540x1200)`

### Phase 2（下次导航操作时验证）
- [ ] 实现 poll verify 循环替代固定 sleep
- [ ] 测试 verify 对不同设备/性能的适应性
- [ ] 记录每个 verify 的实际等待时间，优化 timeout 默认值

### Phase 3（沉淀为自动化）
- [ ] 操作完成后自动沉淀路径到 nav-graph.md
- [ ] 关注区域过滤表（每个节点关注哪些 identifier）
- [ ] 常用路径封装为"单条命令"快捷方式

## 5. 关键差异总结

| 维度 | Playwright MCP (Web) | mobile-app-navigator (Android) |
|------|---------------------|-------------------------------|
| 底层 | Playwright → Chrome DevTools Protocol | mobile-mcp → ADB + UIAutomator |
| 无障碍树 | DOM ARIA → 结构化 snapshot | UIAutomator → list_elements |
| 元素引用 | `ref[N]` 稳定引用 | 无（直接用坐标） ← **待改进** |
| 等待策略 | wait_for(text/textGone/time) | 固定 sleep ← **待改进** |
| 验证 | verify_element_visible | 无 ← **待改进** |
| 能力分层 | core/vision/devtools/testing | 无 ← **待改进** |
| 录制重放 | codegen → TypeScript | 手动沉淀到 nav-graph ← **待改进** |
| 导航模型 | 无（单页面 SPA 为主） | **有**（有向图 ← 领先） |
| 代码推导 | 无（纯运行时发现） | **有**（代码先行 ← 领先） |

> mobile-app-navigator 在"导航图模型"和"代码推导 UI"两个维度是**领先**的。
> Playwright MCP 在"元素引用"、"验证机制"、"能力分层"三个维度更成熟，值得借鉴。
