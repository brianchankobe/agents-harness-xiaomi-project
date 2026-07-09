# /problem-define

锁屏生态 AI 诊断 Harness 的第 1 步命令。

## 触发
用户给出 Bug / Issue / 日志排查请求时。

## 直接调用
1. **直接调用 `/guided-diag` 技能**,进入引导式诊断环节(强制引导模式,每步需论证+日志证据)。
2. 重点使用其内部模块:`layer 0` 意图识别 → `gap_check` 信息防漏门控 → `layer 0.5` 初始推演。

## 用户提示
当前流程已调整:跳过中间过渡,`/problem-define` 将直接进入 `/guided-diag` 引导诊断环节,底层通过 `unified-diag` 完成统一诊断处理。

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