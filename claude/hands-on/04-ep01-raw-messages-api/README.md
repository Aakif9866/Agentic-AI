# 04 — Ep 01: Your First Agent on the Raw Messages API

Type: **build** · Package: `anthropic` · Run: `uv run python 04-ep01-raw-messages-api/starter.py`

## Goal
Build a working tool-using agent with **no framework** — just `client.messages.create` and a `while` loop —
so you understand everything the Agent SDK automates later.

## Concepts
- **Stateless API.** Every request carries the whole conversation in `messages`. "Memory" = the list you keep.
- **Roles:** `system` (top-level param), `user`, `assistant`. Messages alternate user/assistant.
- **Response `content` is a list of blocks** — `text`, `thinking`, `tool_use`. Always branch on `block.type`.
- **`stop_reason`** — `end_turn` (done) · `tool_use` (run tools) · `max_tokens` (truncated) · `pause_turn`
  (server tool paused, resend) · `refusal` (declined) · `stop_sequence`.
- **Tool definition:** `{"name", "description", "input_schema"}` (JSON Schema). The description is a prompt —
  say what it does, when to use it, what it returns. Add `"strict": True` + `"additionalProperties": False`
  to guarantee valid inputs.
- **The agent loop**
  ```
  messages = [user prompt]
  loop:
      resp = create(messages, tools)
      messages.append({"role": "assistant", "content": resp.content})   # append blocks as-is
      if resp.stop_reason != "tool_use": break
      results = [ {"type": "tool_result", "tool_use_id": b.id, "content": run(b)} for b in tool_use blocks ]
      messages.append({"role": "user", "content": results})             # ALL results in ONE message
  ```
- Errors in a tool → `{"type": "tool_result", "tool_use_id": ..., "content": "error msg", "is_error": True}`.
- Guard against runaway loops: cap iterations.
- `usage.input_tokens` / `usage.output_tokens` on every response → cost tracking.

## Build steps
- [ ] 1. Hello world: one `messages.create` call, print the text block.
- [ ] 2. Add a `system` prompt and a 2-turn conversation (append the assistant reply, ask a follow-up).
- [ ] 3. Define 2 tools (starter has `get_weather` + `calculator`).
- [ ] 4. Implement the loop in `run_agent()` — handle `tool_use`, append results, stop on `end_turn`.
- [ ] 5. Make a tool fail on purpose and return `is_error: True`. Watch Claude recover.
- [ ] 6. Ask a question needing both tools in one turn — observe **parallel** `tool_use` blocks.
- [ ] 7. Print total tokens used at the end.

## Exercises
1. Add a `max_iterations` guard and a clear message when it's hit.
2. Turn it into a REPL chat (keep `messages` across inputs).
3. Add a `read_file` tool restricted to this folder (path traversal check!).

## Exam check
- Why must all `tool_result` blocks go in a single user message?
- What happens if you append only `resp.content[0].text` instead of `resp.content`?
- Which stop reason means you should resend the request unchanged?

## My notes
