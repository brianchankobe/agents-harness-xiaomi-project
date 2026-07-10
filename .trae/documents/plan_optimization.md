# Optimization Plan for `/plan` Command

## Summary
Refactor the `.claude/commands/plan.md` file to align with the refined Agent Harness workflow. The new version will focus on reading structured output from `/problem-define`, utilizing `unified-diag` for analysis planning, and generating simplified, archived plan and task documents.

## Current State Analysis
- **File**: [plan.md](file:///home/mi/chenyangye/os4-allinone/.claude/commands/plan.md)
- **Current logic**: Somewhat hardcoded, mentions generic `AGENT.md` reading and a list of assumptions/steps without clear archiving logic or explicit `unified-diag` workflow integration for planning.
- **Missing**: Explicit integration with the work directory from the previous stage, specific output filenames (`problem-plan.md`, `problem-task.md`), and the `task` subdirectory requirement.

## Proposed Changes

### 1. Structure Preservation
- Keep the header description: `锁屏生态 AI 诊断 Harness 的第 2 步命令。`
- Keep the `触发` (Trigger) section.
- Keep the `门控` (Gating) section at the end.

### 2. Refactor `直接调用` (Direct Calls) and `行为` (Behavior)
- **Goal**: Transition from a generic planning prompt to a structured, directory-aware workflow.
- **Workflow**:
    1. **Identify Work Context**: Locate the work directory created in the previous stage.
    2. **Read Problem Definition**: Load the structured document from the previous stage.
    3. **Consult `unified-diag`**: Use `unified-diag` (specifically its internal layers/logic) to map out the investigation path based on the problem type.
    4. **Generate Artifacts**:
        - `problem-plan.md`: High-level investigation strategy.
        - `problem-task.md`: Concrete execution steps.
    5. **Archive**: Save these files in `<work_dir>/task/`.
- **Occam's Razor**: Keep descriptions concise and avoid over-engineering.

### 3. Implementation Details
- **Non-hardcoded descriptions**: Use placeholders like `<work_dir>` or descriptive terms instead of fixed paths where possible (while maintaining the required output filenames).
- **Stage Transition**: Explicitly state that the next stage (`/case-lookup`) is manually triggered by the user.

## Verification Plan
1. **Content Review**: Verify the new `plan.md` contains all required sections and follows the "Occam's Razor" principle.
2. **Path Verification**: Ensure the instructions correctly describe the creation of the `task` subdirectory and the specific filenames.
3. **Logic Flow**: Confirm that the dependency on `/problem-define` is clearly articulated.

## Files to be modified
- [plan.md](file:///home/mi/chenyangye/os4-allinone/.claude/commands/plan.md)
