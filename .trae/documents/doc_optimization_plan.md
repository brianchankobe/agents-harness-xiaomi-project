# Optimization Plan for `CLAUDE.md` and `AGENT.md` (for `/plan`)

## Summary
Update `CLAUDE.md` and `AGENT.md` to reflect the optimized `/plan` command workflow, ensuring consistency across the project's core documentation while adhering to the Occam's Razor principle.

## Current State Analysis
- **[AGENT.md](file:///home/mi/chenyangye/os4-allinone/AGENT.md)**: Describes `/plan` as relying on `AGENT.md` and `/problem-define` output but lacks mention of `unified-diag` for planning and the specific output artifacts (`problem-plan.md`, `problem-task.md`) in the `task/` subdirectory.
- **[CLAUDE.md](file:///home/mi/chenyangye/os4-allinone/CLAUDE.md)**: Defines general rules but doesn't explicitly mention the constraints for the `/plan` phase, such as work directory awareness and mandatory archiving.

## Proposed Changes

### 1. Update [AGENT.md](file:///home/mi/chenyangye/os4-allinone/AGENT.md)
- **Section 2, Step 2 (Plan)**: Update the "关联依赖" (Dependencies) and "执行步骤" (Execution Steps) to include `unified-diag` and the output of `problem-plan.md`/`problem-task.md` in the `task/` subdirectory.
- **Section 3, Phase 2 (`/plan`)**: Update the "依赖技能" (Skill dependencies) to include `unified-diag`.

### 2. Update [CLAUDE.md](file:///home/mi/chenyangye/os4-allinone/CLAUDE.md)
- **Section 2.1 (Problem Diagnosis & Analysis)**: Add a rule for the `/plan` command to ensure it operates within the context of the work directory and produces archived plan documents in the `task/` folder.

## Verification Plan
1. **Consistency Check**: Verify that `plan.md`, `AGENT.md`, and `CLAUDE.md` all describe the `/plan` command consistently.
2. **Principle Adherence**: Ensure the descriptions are concise (Occam's Razor) and non-hardcoded.
