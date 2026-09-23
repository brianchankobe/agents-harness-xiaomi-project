---
name: android-cli-setup
description: 为 TRAE、Claude Code、Kiro、Codex 或 Antigravity 安装 Android CLI 并拉取基础官方 Skill，支持 .agents/skills 目录。用户要求初始化、安装或更新 android-cli 基础技能时使用。不用于批量同步技能、安装 SDK 或操作设备。
---

# Android CLI Setup

## Scope

- Manage only the official `android-cli` skill. Never use `--all`.
- Keep this setup skill separate from the downloaded official skill.
- Default to installing missing components, not updating existing components.
- Creating this setup skill does not authorize running its installation workflow.
- Do not install SDK packages, access devices, configure scheduled jobs, or modify other skills.
- Use official sources only:
  - Documentation: https://developer.android.google.cn/tools/agents/android-cli
  - Skill source: https://github.com/android/skills/tree/main/devtools/android-cli
- Report progress and results in the user's language.

## 1. Resolve Intent and Destination

Treat "check" as read-only. Treat "setup" or "install" as permission to install missing components.
Updating an existing skill or CLI requires an explicit update request for that component.

Use the user's explicitly requested target product first. Otherwise resolve the current product
from runtime metadata or its built-in skill paths, not directory existence.
Normalize "Claude Code" to `claude-code` and "Kiro" to `kiro`.
Do not infer that all installed clients are installation targets.

| Product | CLI agent ID | Default global skills root | Project-relative skills root |
|---|---|---|---|
| TRAE International | `trae` | `~/.trae/skills` | `.trae/skills` |
| TRAE CN | `trae-cn` | `~/.trae-cn/skills` | `.trae/skills` |
| Claude Code | `claude-code` | `~/.claude/skills` | `.claude/skills` |
| Kiro | `kiro` | `~/.kiro/skills` | `.kiro/skills` |
| Codex | Resolve from installed CLI | `~/.agents/skills` | `.agents/skills` |
| Antigravity 2.0 / IDE | Resolve from installed CLI | `~/.gemini/config/skills` | `.agents/skills` |
| Antigravity CLI | Resolve from installed CLI | `~/.gemini/antigravity-cli/skills` | `.agents/skills` |

For Codex and Antigravity, the paths above describe client discovery, not a verified Android CLI
agent ID. Resolve the supported ID from the installed CLI's help, registry, or official documentation
before staging. Do not guess an ID from a product name or pass `.agents` as an agent ID.
If no supported mapping can be verified, stop and report that limitation.
For Antigravity, identify the IDE/2.0 versus CLI surface before selecting a global directory.

`.agents/skills` (plural) and `.agent/skills` (singular) are different paths.
Use the plural path for new Codex and current Antigravity project installations.
Antigravity supports the singular path for legacy compatibility; do not create both, rename,
or migrate existing directories automatically. If the same skill already exists in a legacy
discovery path, report it and confirm the intended destination before creating a duplicate.
Treat a user-specified `.agents/skills` as a destination, not evidence of the current product.
Never switch TRAE, Claude Code, or Kiro to this directory without verified client support.
Keep this setup skill at its existing path; adding destination support does not authorize copying it.

For another product or ambiguous metadata, ask for its intended agent and destination before writing.
If a client uses a custom configuration root, verify its effective skills directory instead of
silently using the default above.
Install the official skill globally unless the user explicitly requests a project-local installation.
For project-local installation, append the selected product's project-relative root to the explicit project.
The final directory is `<skills-root>/android-cli`.
If multiple clients are explicitly requested, run staging, collision checks, and validation separately
for each client. Never add an unrequested client or treat partial success as success for every target.

Directory references:
- Claude Code: https://code.claude.com/docs/en/skills
- Kiro: https://kiro.dev/docs/cli/skills/
- Codex: https://developers.openai.com/codex/skills
- Antigravity: https://antigravity.google/docs/skills

Inspect the destination before any download. Include dangling symlinks in existence checks.
If it exists and no update was requested, preserve it and report `already-present`.
Do not rename the downloaded skill to bypass a collision.
If a target is a symlink or managed by a Skills Hub Profile, stop replacement and report its owner.

## 2. Check or Install the CLI

Locate `android` with `command -v android`; also check `~/.local/bin/android` if PATH lookup fails.
Inspect its version and command help to distinguish it from the legacy Android SDK `android` tool.
Use `--no-metrics` when supported. Require successful exit codes, not just plausible stdout.
A sandbox denial or network error is a failure; do not bypass restrictions or silently upgrade.

If a modern CLI exists, reuse it. Do not run `android update` unless CLI updating was requested.
If absent and installation is authorized, detect OS and architecture:

| OS / architecture | Official installer |
|---|---|
| Linux x86_64 | `https://dl.google.com/android/cli/latest/linux_x86_64/install.sh` |
| macOS arm64 | `https://dl.google.com/android/cli/latest/darwin_arm64/install.sh` |
| macOS x86_64 | `https://dl.google.com/android/cli/latest/darwin_x86_64/install.sh` |

For other platforms, stop and consult the official download instructions; do not guess an installer.
Download the installer into a temporary directory with HTTPS and a bounded timeout.
Read it before execution. Explain that it installs the CLI and runtime components and may modify
the user's shell profile to add `~/.local/bin` to PATH. Never use sudo or replace a legacy binary silently.
Execute the reviewed official installer only under the installation authorization.
Use its absolute binary path for subsequent commands if the current shell has not picked up PATH changes.
Verify the CLI version and `skills add --help` again after installation.

In check-only mode, report missing components and stop without downloading or executing an installer.

## 3. Stage Only the Basic Skill

Skip this step for `already-present` unless an explicit update was requested.
Do not use bare `android init` or omit `--agent`: these can write to multiple detected agents.

Read the installed CLI's `skills add --help`. Verify that it supports both `--agent` and `--project`.
Use the selected agent ID from the table or the verified CLI mapping resolved in step 1.
Never pass the table's "Resolve from installed CLI" placeholder as an argument.
If the CLI rejects the ID, stop and report the
unsupported client; do not retry without `--agent` or substitute another client's ID.
If it does not support isolated installation, stop with the missing capability; do not write directly
to a live global directory as a fallback.

Create a temporary project directory under the chosen skills root, after checking that parent.
Record the exact path so cleanup can be restricted to this operation's files.
Run the following with the resolved CLI binary and agent ID:

```bash
android --no-metrics skills add --agent="$agent" --project="$staging_project" android-cli
```

Require exit code zero. Locate the downloaded `android-cli/SKILL.md` inside this temporary project;
do not assume the CLI's project layout matches its global layout.
Reject missing or multiple skill directories, symlinks, or files resolving outside staging.
Do not execute any scripts shipped inside the downloaded skill.

## 4. Validate and Install

Read the staged `SKILL.md` and validate:

- YAML frontmatter is parseable, `name` equals `android-cli`, and `description` is present.
- The body is non-empty and referenced local files exist.
- The complete skill directory is retained, including references, assets, and scripts.
- Official content is unchanged; do not translate, normalize, or repair it during installation.

Record a manifest of relative file paths and SHA-256 hashes for the entire staged skill.
Recheck the final destination immediately before installation to detect a new collision.
For a new installation, move the validated skill directory into place without overwriting an existing path.
For an authorized update, first move the old directory to a unique backup outside the discoverable
skills root. Keep it until the new installation is verified; restore it if replacement fails.
Do not overwrite an existing backup or delete unrelated files.

Verify that the installed path-and-hash manifest exactly matches staging and `SKILL.md` exists.
Only then report `installed` or `updated`. On failure, report the failed step and preserved paths.
Clean only temporary files created by this operation; retain an update backup and report its location.
Suggest refreshing the agent's skill list or starting a new session if discovery has not refreshed.
For Kiro CLI, use `/context show` in the client to check discovery. Its default agent discovers
workspace and global skills automatically; custom agents require the appropriate `skill://` URI
in their `resources`, such as `skill://~/.kiro/skills/*/SKILL.md` for the default global root.
Report a missing resource declaration without editing custom agent configuration unless authorized.
Do not equate installation on disk with successful activation in the target client.

## Result

Report target client, CLI path/version, skill destination, status (`already-present`, `installed`, `updated`,
`check-only`, or `failed`), validation performed, and backup location if applicable.
Distinguish creating this setup skill from actually installing or updating the official skill.
Never claim a live installation was tested when only instructions or a staged download were checked.
