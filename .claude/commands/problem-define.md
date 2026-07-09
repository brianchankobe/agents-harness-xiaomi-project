# /problem-define

锁屏生态 AI 诊断 Harness 的第 1 步命令。

## 触发
用户给出 Bug / Issue / 日志排查请求时。

## 直接调用
1. 加载并执行 `/unified-diag`（若需要与用户多轮确认则加载 `/guided-diag`）。
2. 重点使用其内部模块：`layer 0` 意图识别 → `gap_check` 信息防漏门控 → `layer 0.5` 初始推演。
3. 加载 `/karpathy-guidelines` 保持证据导向、不臆测。

## 行为
1. 抽取 issue / 日志关键信息。
2. 与用户多轮确认补齐 `title / reporter / issue_id / reproduce_steps / expected / actual / env`。
3. 输出 `layer 0.5` 推演（意图 + 假设列表）。
4. 落地结构化文档。
   - 命名与存放路径**由用户在调起时显式指定**（例：`problem-define.md`、`<issue_id>.md` 等均可）。
   - 若用户未指明，沿用本工作目录或当次会话的默认约定。
5. 阶段产出确认无误后，由**用户主动**进入下一阶段 `/plan`。

## 门控
- 任何阶段流转必须由用户主动确认并触发，禁止 AI 自动跨阶段。
