# 06 — Ep 03: Custom Tools & MCP

Type: **build** · Package: `claude-agent-sdk` · Run: `uv run python 06-ep03-custom-tools-mcp/starter.py`

## Goal
Extend an Agent SDK agent with your own Python functions (in-process MCP server) and with an external MCP server.

## Concepts
- **MCP (Model Context Protocol):** open standard for connecting agents to tools/data. Servers expose
  **tools** (actions), **resources** (read-only data), **prompts** (templates).
- **In-process ("SDK") MCP server** — no subprocess, runs in your Python process:
  ```python
  @tool("add", "Add two numbers", {"a": float, "b": float})
  async def add(args): return {"content": [{"type": "text", "text": str(args["a"] + args["b"])}]}
  server = create_sdk_mcp_server(name="calc", version="1.0.0", tools=[add])
  ClaudeAgentOptions(mcp_servers={"calc": server}, allowed_tools=["mcp__calc__add"])
  ```
- **Tool naming:** `mcp__<server_name>__<tool_name>`. Must be in `allowed_tools` to auto-run.
- **Error result:** return `{"content": [...], "is_error": True}`.
- **External servers:**
  - stdio: `{"command": "uv", "args": ["run", "python", "server.py"]}`
  - HTTP: `{"type": "http", "url": "https://.../mcp", "headers": {...}}`
- `input_schema` can be a simple `{name: type}` dict or full JSON Schema.
- Good tool design: clear names, precise descriptions, small focused tools, helpful error messages.

## Build steps
- [ ] 1. Write `get_weather` and `convert_currency` as `@tool` functions (starter has one done).
- [ ] 2. Bundle them in `create_sdk_mcp_server` and run a query that uses both.
- [ ] 3. Watch the `ToolUseBlock` names — confirm the `mcp__` prefix.
- [ ] 4. Make a tool return `is_error: True`; observe recovery.
- [ ] 5. Connect an external stdio MCP server (you'll build your own in folder 12 — or use any public one).

## Exercises
1. Add a `todo` tool set (add/list/complete) backed by a JSON file.
2. Remove a tool from `allowed_tools` — what happens when the agent wants it?
3. Use full JSON Schema with an `enum` for currency codes.

## Exam check
- Name format of an MCP tool inside the SDK?
- In-process SDK server vs stdio server — trade-offs?
- Tools vs resources vs prompts?

## My notes
