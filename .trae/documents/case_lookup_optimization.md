# Optimization Plan for `/case-lookup` Command

## Summary
Refactor the `.claude/commands/case-lookup.md` file to align with the refined Agent Harness workflow. The new version will focus on reading the task plan from `/plan`, utilizing `unified-diag`'s `Layer 1 知识路由` for case matching, and archiving the results in a dedicated directory within the work context.

## Current State Analysis
- **File**: [case-lookup.md](file:///home/mi/chenyangye/os4-allinone/.claude/commands/case-lookup.md)
- **Current logic**: Mentions `karpathy-guidelines` which is not required for this phase. The archiving logic and directory structure need to be more explicit and aligned with the work directory pattern.
- **Redundancy**: The gating section contains a constraint about `Layer 1 知识路由` that is better placed in the execution section.

## Proposed Changes

### 1. Structure Preservation
- Keep the header description: `锁屏生态 AI 诊断 Harness 的第 3 步命令。`
- Keep the `触发` (Trigger) section.
- Keep the general `门控` (Gating) section structure.

### 2. Refactor `直接调用` (Direct Calls) and `行为` (Behavior) into `执行流程` (Execution Flow)
- **Goal**: Consolidate calling logic and behavior into a single, clear execution flow.
- **Workflow**:
    1. **Context Identification**: Recognize the work directory (Workdir) and the task plan from the `/plan` stage.
    2. **Directory Creation**: Create a `case/` subdirectory within the work directory for case-related artifacts.
    3. **Knowledge Retrieval**:
        - Call `unified-diag` and force the use of its `Layer 1 知识路由` module.
        - Perform automated retrieval and matching against the knowledge base.
    4. **Artifact Generation**:
        - Output `case-match-info.md`: Should include matching results (hit cases, key excerpts) and the proposed next steps for debugging.
    5. **Archiving**: Save `case-match-info.md` in the work directory (or specifically within the newly created `case/` directory if preferred, but user specified "归档于工作目录").

### 3. Removal of Unnecessary Elements
- Remove the dependency on `/karpathy-guidelines` for this stage.
- Remove the redundant `Layer 1 知识路由` constraint from the gating section.

### 4. Update Gating Section
- Add explicit instruction: `本阶段产出由用户确认无误后，由**用户主动**输入 /debug 进入下一阶段`.

## Verification Plan
1. **Content Review**: Verify the new `case-lookup.md` follows the "Occam's Razor" principle and avoids hardcoding.
2. **Path Verification**: Ensure the instructions correctly describe the creation of the `case/` subdirectory and the `case-match-info.md` filename.
3. **Logic Flow**: Confirm the dependency on the `/plan` stage task list is clear.
