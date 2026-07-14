# Optimization Plan for Late-Stage AI Diagnosis Harness Commands

## Summary
Optimize and refactor the command definitions for `/debug`, `/locate`, `/fixed`, and `/verified` to align with the refined 10-step workflow, ensure context-awareness of the problem Workdir, and apply the "Occam's Razor" principle for better readability and maintainability.

## Current State Analysis
- **Current Flow**: These commands represent Steps 4 through 7 in the diagnosis harness.
- **Redundancy**: The current structure separates "Direct Calls" (often in complex tables) from "Behavior," leading to fragmented logic.
- **Context Gap**: While they mention reading from the previous stage, the "Workdir" pattern established in earlier stages (Steps 1-3) is not yet fully integrated into these files.
- **Hardcoding**: Some descriptions are slightly more "hardcoded" than ideal, making them less adaptable to varied debugging scenarios.

## Proposed Changes (Global Optimization)

### 1. Unified Structure
- Replace `直接调用` (Direct Calls) and `行为` (Behavior) with a single, streamlined **`执行流程`** (Execution Flow).
- Use clear, numbered steps that integrate the necessary skills and guidelines naturally.

### 2. Context & Archiving
- Explicitly mention identifying and working within the **Workdir** established in `/problem-define`.
- Define standard artifact names and ensure they are archived in appropriate subdirectories (e.g., `evidence/`, `fix/`) or the main Workdir.

### 3. Gating Refinement
- Update all gating rules to strictly require user input for the next stage (e.g., `由**用户主动**输入 /locate 进入下一阶段`).
- Ensure each step confirms the existence and approval of the previous step's output.

## Specific Command Optimizations

### [/debug.md](file:///home/mi/chenyangye/os4-allinone/.claude/commands/debug.md) (Step 4)
- **Flow**: Read `task/problem-plan.md` -> Execute debugging via `unified-diag` (Layers 2 & 3) -> Collect evidence (Logs/Traces) -> Output `debug-evidence.md`.
- **Note**: Remove the complex table and describe the skill usage in the flow.

### [/locate.md](file:///home/mi/chenyangye/os4-allinone/.claude/commands/locate.md) (Step 5)
- **Flow**: Analyze artifacts from `debug/` -> Apply "Analysis Law" (证据链闭环) -> Confirm root cause (Module/File/Line) -> Output `root-cause.md`.

### [/fixed.md](file:///home/mi/chenyangye/os4-allinone/.claude/commands/fixed.md) (Step 6)
- **Flow**: Read `root-cause.md` -> Apply minimal fix per `karpathy-guidelines` -> Verify boundaries per `AGENT.md` -> Output `fix-summary.md`.

### [/verified.md](file:///home/mi/chenyangye/os4-allinone/.claude/commands/verified.md) (Step 7)
- **Flow**: Identify modified files -> Perform local build/test -> Check side effects (OTA, Rotate, etc.) -> Output `verify-report.md`.

## Verification Plan
1. **Consistency**: Check that the sequence Step 4 -> 5 -> 6 -> 7 is logically consistent across all files.
2. **Occam's Razor Check**: Ensure no redundant guidelines or skills are mentioned that don't add value to the specific phase.
3. **Workflow Integrity**: Confirm that a user following these commands would have a complete trail of artifacts in the Workdir.
