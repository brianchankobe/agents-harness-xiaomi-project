---
name: skill-invocation-guide
description: DeepSeek Harness 任务总路由。用于开始 dsh 开发或使用任务时选择 Skill；故障排查先转 dsh-troubleshooting-router，其他任务转对应专项 Skill。
---

# DeepSeek Harness (dsh) Skill Invocation Guide

## Overview

This is the meta-skill that governs how all `deepseek-harness` (dsh) specific skills and local skills are discovered and invoked. It strictly follows the **Occam's Razor** principle: *Entities should not be multiplied beyond necessity. The simplest solution is almost always the best.*

For DeepSeek Harness development or usage failures, first load `dsh-troubleshooting-router`; it selects the diagnostic skill. Route other tasks directly to the most specific available skill.

## Skill Discovery

When a task or problem arrives in the `deepseek-harness` context, identify the scenario and apply the corresponding skill:

```text
Task arrives in deepseek-harness
    │
    ├── Troubleshooting development or usage failures?
    │   └── Build / Runtime / Configuration / CI / Performance → dsh-troubleshooting-router
    │
    ├── Writing/Editing Docs or Prose?
    │   ├── Markdown docs/READMEs/VitePress? ───────────→ dsh-doc
    │   ├── Comments/JSDoc/CLI strings? ────────────────→ dsh-prose-standard
    │   ├── Trimming AI reasoning/CoT leakage? ─────────→ dsh-trim-cot-leakage
    │   └── Managing Agent Notes (audit/archive)? ──────→ dsh-archive-agent-notes
    │
    ├── Coding/Refactoring/Reviewing?
    │   ├── Finding simplifications/dead code? ─────────→ dsh-find-simplifications
    │   ├── Reviewing a Pull Request? ──────────────────→ dsh-code-review
    │   └── Planned performance optimization (no failure)? → dsh-speed-up-perf
    │
    ├── Operations & Git Workflow?
    │   ├── Pre-push checks (selecting outgoing tests)? ─→ dsh-pre-push-checks
    │   └── Merging stacked PRs? ───────────────────────→ dsh-merging-stacked-prs
    │
    └── Start `dsh` web service (no failure)? ──────────→ run-dsh
```

## Core Operating Behaviors

These behaviors apply when routing and invoking skills. They are non-negotiable.

### 1. Immediate Invocation

Select the routing branch before investigating. Read the selected skill's complete `SKILL.md` from the current skill catalog and follow its instructions; do not assume a tool named `Skill` exists. All failure diagnosis goes through `dsh-troubleshooting-router`, including an explicitly requested diagnostic skill, whose name must be passed through. If a target is unavailable, state the limitation rather than claiming it was invoked.

### 2. Zero Fluff (Manage Chat Actively)

Do not explain your routing decision or plan to the user before taking action.

**Bad:** "I see you have a build error. I will now invoke the `build-env-diag` skill to help you fix this."
**Good:** (Silently invokes the skill in the background and proceeds with the skill's instructions).

### 3. Trust the Sub-Skill

Once the target skill is invoked, trust its internal instructions. Do not create a complex pre-plan or add redundant steps outside of what the target skill dictates. Your job as a router ends when the target skill is loaded.

### 4. Enforce Simplicity (Occam's Razor)

Do not overcomplicate the solution. Rely on the specialized `dsh-*` and local skills which encode the repository's strict constraints and testing policies.

## Failure Modes to Avoid

1. **Routing Bypass**: Diagnosing a failure here or routing directly to a diagnostic skill instead of through `dsh-troubleshooting-router`.
2. **Chatter**: Explaining the meta-routing process or narrating your tool calls to the user.
3. **Over-engineering**: Creating multi-step plans for tasks that a single skill is designed to handle autonomously.
4. **Ignoring the Catalog**: Failing to check this guide before starting work on a known problem domain in `deepseek-harness`.

## Quick Reference

| Category | Skill | One-Line Summary |
|----------|-------|------------------|
| Prose & Docs | `dsh-doc` | DeepSeek Harness Markdown documentation, package READMEs, and website. |
| Prose & Docs | `dsh-prose-standard` | Prose standards for Markdown, JSDoc, comments, CLI strings. |
| Prose & Docs | `dsh-trim-cot-leakage`| Trim leaked reasoning transcripts and hedged planning residue. |
| Agent Notes | `dsh-archive-agent-notes` | Add, audit, archive, or review Agent Notes. |
| Refactoring | `dsh-find-simplifications` | Find non-obvious simplification candidates (dead/duplicated code). |
| Code Review | `dsh-code-review` | PR review oriented to this codebase's standards and ADRs. |
| Troubleshooting | `dsh-troubleshooting-router` | Selects skills for development and usage failures, including build, runtime, configuration, CI, and performance. |
| Performance | `dsh-speed-up-perf` | Planned optimization and benchmarks; failure diagnosis goes through the troubleshooting router. |
| Workflow | `dsh-pre-push-checks` | Select smallest tests/checks covering outgoing diff before push. |
| Workflow | `dsh-merging-stacked-prs` | Land a stack of dependent GitHub PRs onto master. |
| Local/Exec | `run-dsh` | Starts the `dsh` web service; startup failures go through the troubleshooting router. |
