# 12 — Ep 09: How AI Agents Actually Use MCP

Type: **build** · Packages: `mcp` (v2), `claude-agent-sdk`, `anthropic`
Run server inspector: `uv run mcp dev 12-ep09-agents-and-mcp/server.py` · Agent: `uv run python 12-ep09-agents-and-mcp/agent.py`

## Goal
Build your own MCP server (tools + resource + prompt), inspect the protocol, then connect it to an agent.

## Concepts
- **Roles:** **Host** (the AI app / agent) contains one **client** per **server**. Server exposes capabilities.
- **Primitives:**
  | Primitive | Controlled by | Example |
  |---|---|---|
  | Tools | model | `add_note(title, body)` |
  | Resources | application | `notes://all` (read-only data) |
  | Prompts | user | `summarise_notes` template |
- **Lifecycle:** `initialize` (version + capability negotiation) → `notifications/initialized` → `tools/list`
  → model picks a tool → `tools/call` → result → back into the model's context. JSON-RPC 2.0 messages.
- **Transports:** **stdio** (local subprocess, stdin/stdout) · **Streamable HTTP** (remote, auth via headers/OAuth).
- **Python SDK v2:** `from mcp.server.mcpserver import MCPServer` (v1 `FastMCP` was renamed).
  Decorators `@mcp.tool()`, `@mcp.resource("uri")`, `@mcp.prompt()`; type hints + docstring → schema + description.
  ⚠️ stdio servers must never `print()` to stdout (it corrupts the protocol) — log to stderr.
- **Connecting:**
  - Agent SDK: `mcp_servers={"notes": {"command": "uv", "args": ["run", "python", "server.py"]}}`, tools appear as `mcp__notes__add_note`.
  - Claude Code: `claude mcp add notes -- uv run python server.py`.
  - Messages API MCP connector (remote HTTP servers only): `mcp_servers=[{"type": "url", "url": ..., "name": ...}]`
    **plus** `tools=[{"type": "mcp_toolset", "mcp_server_name": ...}]`, beta `mcp-client-2025-11-20`.
- **Scaling tools:** every tool definition costs context tokens; many tools degrade selection → tool search /
  `defer_loading`, or fewer, better-described tools. Treat tool results as untrusted input.

## Build steps
- [ ] 1. Complete `server.py` (notes stored in `notes.json`): tools `add_note`, `list_notes`, `search_notes`.
- [ ] 2. Add resource `notes://all` and prompt `summarise_notes`.
- [ ] 3. `uv run mcp dev 12-ep09-agents-and-mcp/server.py` → use the Inspector to list & call tools; read the JSON-RPC traffic.
- [ ] 4. Run `agent.py` — Agent SDK connects over stdio and uses your tools.
- [ ] 5. Register it in Claude Code with `claude mcp add` and use it from the CLI.
- [ ] 6. (Stretch) run with `transport="streamable-http"` and connect via `{"type": "http", "url": ...}`.

## Exercises
1. Return a helpful error for empty search results vs throwing.
2. Rewrite a vague tool description and see if the agent's tool choice improves.
3. Count tokens of your tool list with `client.messages.count_tokens(tools=...)`.

## Exam check
- Host vs client vs server?
- Tools vs resources vs prompts — who controls each?
- stdio vs Streamable HTTP — when each?
- What two pieces does the Messages API MCP connector require?

## My notes
