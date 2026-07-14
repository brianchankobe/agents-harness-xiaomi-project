# Optimization Plan for AI Diagnosis Harness Command Flow

## Summary
Reorder the AI diagnosis harness stages to follow the sequence: `/problem-define` -> `/case-lookup` -> `/plan` -> `/debug`. This involves updating the step descriptions, trigger conditions, context recognition logic, and gating rules in the respective command markdown files.

## Current State Analysis
- **Current Flow**: `/problem-define` (Step 1) -> `/plan` (Step 2) -> `/case-lookup` (Step 3) -> `/debug` (Step 4).
- **Target Flow**: `/problem-define` (Step 1) -> `/case-lookup` (Step 2) -> `/plan` (Step 3) -> `/debug` (Step 4).
- **Files Affected**: 
    - [problem-define.md](file:///home/mi/chenyangye/os4-allinone/.claude/commands/problem-define.md)
    - [case-lookup.md](file:///home/mi/chenyangye/os4-allinone/.claude/commands/case-lookup.md)
    - [plan.md](file:///home/mi/chenyangye/os4-allinone/.claude/commands/plan.md)

## Proposed Changes

### 1. [problem-define.md](file:///home/mi/chenyangye/os4-allinone/.claude/commands/problem-define.md)
- **Gating**: Update the next stage command from `/plan` to `/case-lookup`.

### 2. [case-lookup.md](file:///home/mi/chenyangye/os4-allinone/.claude/commands/case-lookup.md)
- **Header**: Update description to "第 2 步命令" (Step 2).
- **Trigger**: Change the preceding stage from `/plan` to `/problem-define`.
- **Execution Flow**:
    - Update context recognition to identify the Workdir created by `/problem-define`.
    - Ensure it reads the structured problem definition artifacts.
- **Gating**:
    - Confirm the previous stage is `/problem-define`.
    - Update the next stage command from `/debug` to `/plan`.

### 3. [plan.md](file:///home/mi/chenyangye/os4-allinone/.claude/commands/plan.md)
- **Header**: Update description to "第 3 步命令" (Step 3).
- **Trigger**: Change the preceding stage from `/problem-define` to `/case-lookup`.
- **Execution Flow**:
    - Update context recognition to identify the Workdir and artifacts (like `case-match-info.md`) from `/case-lookup`.
- **Gating**:
    - Confirm the previous stage is `/case-lookup`.
    - Update the next stage command to `/debug`.

## Verification Plan
1. **Consistency Check**: Verify that each file correctly points to its logical predecessor and successor.
2. **Path Accuracy**: Ensure the context recognition logic correctly references the "Workdir" pattern established in `/problem-define`.
3. **Occam's Razor**: Review the descriptions to ensure they are concise and avoid unnecessary hardcoding or complexity.
