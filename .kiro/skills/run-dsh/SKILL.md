---
name: "run-dsh"
description: "Starts the dsh web service. Invoke when user asks to run dsh or start dsh web."
---

# Run DSH

When asked to run `dsh`:

1. Execute `pnpm install && pnpm run build && pnpm dsh web` via the `RunCommand` tool in the project root.
2. Set `dangerouslyDisableSandbox: true` (required for `~/.dsh/` write access).
3. Set `blocking: false` and `command_type: "web_server"`.
4. Extract the URL from the command output and call `OpenPreview` to display it to the user.