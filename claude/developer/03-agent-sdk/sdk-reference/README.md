# Agent SDK reference examples

These are runnable examples of the Python Agent SDK reference (`claude-agent-sdk`). Every script uses `claude-sonnet-5-5` to keep costs down.

The Agent SDK is the Claude Code harness packaged as a library. It runs on your machine and comes with built-in tools (Read, Edit, Bash, Grep and others). For the version where Anthropic hosts the agent, see `../../2-managed-agents`.

## Files

```
sdk-reference/
├── pyproject.toml     # uv project; the only dependency is claude-agent-sdk
├── query_options.py   # query() with ClaudeAgentOptions
├── custom_tools.py    # @tool, the three input schema styles, ToolAnnotations, in-process MCP server
└── client_chat.py     # ClaudeSDKClient: several turns in one session
```

Each script has the same shape:

```
async def main():
    options = ClaudeAgentOptions(model=..., ...)   # configuration
    async for message in <query or client>:        # agent loop streams messages
        AssistantMessage -> print text / tool name
        ResultMessage    -> print "Done: <subtype>"
asyncio.run(main())
```

### `query_options.py`: one-off task

- `query()` starts a **new session on every call**, with no memory of earlier calls.
- `system_prompt` sets the agent's role, and `permission_mode="acceptEdits"` approves file edits automatically.
- Use this for single tasks.

### `custom_tools.py`: your own tools

`@tool(name, description, input_schema, annotations=...)` turns an async function into a tool. The input schema can be written three ways:

| Tool | Schema style | When to use it |
|---|---|---|
| `greet` | Simple mapping `{"name": str}` | Most cases (recommended) |
| `get_forecast` | `TypedDict`, where `NotRequired` makes a field optional and `Annotated` adds a description | Typed arguments, some optional |
| `add` | Full JSON Schema | Validation rules such as `minimum` and `required` |

- `ToolAnnotations(readOnlyHint=True)` gives clients a hint about how the tool behaves. The snake_case spelling `read_only_hint` also works.
- `create_sdk_mcp_server(name="demo", tools=[...])` serves the tools **in-process**, so you don't run a separate server.
- In `allowed_tools`, tool names follow the pattern `mcp__<server>__<tool>`, for example `mcp__demo__greet`.
- Each tool returns `{"content": [{"type": "text", "text": ...}]}`.

### `client_chat.py`: multi-turn chat

- `async with ClaudeSDKClient(options) as client:` keeps **one session** open.
- Each turn calls `client.query(prompt)`, then reads `client.receive_response()` until the `ResultMessage` arrives.
- Turn 2 remembers turn 1: 7, doubled, is 14.

## `query()` vs `ClaudeSDKClient`

| | `query()` | `ClaudeSDKClient` |
|---|---|---|
| Session | New one on every call | Same one reused |
| Interrupts | No | Yes |
| Use case | One-off tasks | Chat, or when the next step depends on the reply |

## Run

```bash
uv run python query_options.py
uv run python custom_tools.py
uv run python client_chat.py
```

Auth comes from your Claude Code CLI login.
