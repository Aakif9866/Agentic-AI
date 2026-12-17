# 05 — Ep 02: Claude Agent SDK Explained From Zero

Type: **build** · Package: `claude-agent-sdk` · Run: `uv run python 05-ep02-agent-sdk-basics/starter.py`

## Goal
Rebuild Ep 01's agent in a few lines with the Agent SDK, and understand what you get for free.

## Concepts
- **Agent SDK = Claude Code as a library.** It spawns the Claude Code runtime and gives you its loop,
  built-in tools, context management (compaction), permissions, hooks, sessions.
- **Two entry points**
  - `query(prompt, options)` — one-shot, async iterator of messages. New session each call.
  - `ClaudeSDKClient(options)` — persistent conversation: `await client.query(...)`, `async for m in client.receive_response()`.
- **Message stream:** `SystemMessage` (subtype `init`: session_id, tools, model) → `AssistantMessage`
  (`TextBlock`, `ToolUseBlock`, `ThinkingBlock`) → `UserMessage` (`ToolResultBlock`) → … → `ResultMessage`
  (`result`, `total_cost_usd`, `usage`, `num_turns`, `session_id`, `is_error`).
- **Built-in tools:** `Read`, `Write`, `Edit`, `Bash`, `Glob`, `Grep`, `WebSearch`, `WebFetch`, `Task`/`Agent`, `TodoWrite`, `Skill`…
- **`ClaudeAgentOptions` essentials:** `model`, `system_prompt`, `allowed_tools`, `disallowed_tools`,
  `permission_mode` (`default` | `acceptEdits` | `plan` | `bypassPermissions`), `cwd`, `max_turns`,
  `max_budget_usd`, `setting_sources` (e.g. `["project"]` to load `CLAUDE.md`), `effort`, `thinking`.
- **Least privilege:** start with read-only tools; add `Write`/`Bash` only when needed.

## Build steps
- [ ] 1. `query()` hello world — print every message type you receive.
- [ ] 2. Print only `TextBlock` text and the final `ResultMessage` (cost, turns).
- [ ] 3. Give it read-only tools + `cwd` = the `sandbox/` folder; ask it to summarise the files there.
- [ ] 4. Allow `Write` with `permission_mode="acceptEdits"`; ask it to create `sandbox/summary.md`.
- [ ] 5. Switch to `ClaudeSDKClient` and hold a 2-turn conversation.
- [ ] 6. Compare: lines of code vs Ep 01.

## Exercises
1. Set `max_turns=2` on a task needing more — what does the `ResultMessage` say?
2. Try `permission_mode="plan"` — what changes?
3. Set `max_budget_usd=0.05` and observe.

## Exam check
- Difference between `query()` and `ClaudeSDKClient`?
- What does `allowed_tools` do vs `disallowed_tools`?
- Which permission mode never edits files?

## My notes
