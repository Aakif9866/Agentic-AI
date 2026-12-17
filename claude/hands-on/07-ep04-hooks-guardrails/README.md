# 07 — Ep 04: Hooks, Guardrails & Security

Type: **build** · Package: `claude-agent-sdk` · Run: `uv run python 07-ep04-hooks-guardrails/starter.py`

## Goal
Wrap the agent in deterministic guardrails: block dangerous commands, protect secrets, audit every tool call,
and add a programmatic permission prompt.

## Concepts
- **Prompts are suggestions; hooks are guarantees.** Security must never depend only on the system prompt.
- **Hook events:** `PreToolUse`, `PostToolUse`, `PostToolUseFailure`, `UserPromptSubmit`, `Stop`,
  `SubagentStart`, `SubagentStop`, `PreCompact`, `Notification`, `PermissionRequest`, `SessionStart`…
- **Registering:** `hooks={"PreToolUse": [HookMatcher(matcher="Bash", hooks=[my_hook])]}`
  (`matcher` = tool-name pattern, e.g. `"Bash"`, `"Write|Edit"`, or `None` for all).
- **Hook signature:** `async def my_hook(input_data: dict, tool_use_id: str | None, context) -> dict`
  - `input_data["tool_name"]`, `input_data["tool_input"]` (PreToolUse), `input_data["tool_response"]` (PostToolUse)
  - return `{}` to allow / do nothing
  - deny: `{"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": "why"}}`
  - `permissionDecision` can be `"allow"`, `"deny"`, `"ask"`; `"updatedInput"` rewrites the tool input
  - `{"systemMessage": "..."}` injects context; `{"continue": False, "stopReason": "..."}` halts the agent
- **`can_use_tool(tool_name, input, context)`** → `PermissionResultAllow(updated_input=...)` or
  `PermissionResultDeny(message=..., interrupt=False)`. Runs for tools not pre-approved.
- **Evaluation order:** hooks → deny rules → permission mode → allow rules → `can_use_tool`.
- **Defense in depth:** least-privilege `allowed_tools`, `disallowed_tools`, `cwd` scoping, `sandbox` settings,
  secret-path protection, command blocklists, audit logs, human approval for risky actions,
  treat tool output / web content as untrusted (prompt injection).

## Build steps
- [ ] 1. `PreToolUse` on `Bash`: deny `rm -rf`, `sudo`, `curl ... | sh` (starter has the skeleton).
- [ ] 2. `PreToolUse` on `Read|Write|Edit`: deny any path containing `.env` or outside `cwd`.
- [ ] 3. `PostToolUse` (all tools): append a JSON line to `audit.log`.
- [ ] 4. `UserPromptSubmit`: block prompts containing obvious secrets (e.g. `sk-ant-`).
- [ ] 5. `can_use_tool`: ask on the terminal (`input()`) before any `Write`.
- [ ] 6. Try to break it: ask the agent to delete files / read `.env`. Confirm blocks in `audit.log`.

## Exercises
1. Rewrite (`updatedInput`) any `Bash` command to add a `timeout 30` prefix.
2. `Stop` hook that refuses to finish until a `tests passed` line appears (careful with loops).
3. Compare blocking via `disallowed_tools` vs hook vs `can_use_tool` — when to use which?

## Exam check
- What's the permission evaluation order?
- Which hook can modify tool input before execution?
- Why is a system-prompt rule ("never delete files") not a security control?

## My notes
