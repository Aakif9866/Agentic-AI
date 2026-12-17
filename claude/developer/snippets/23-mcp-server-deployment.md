# 23-mcp-server-deployment — code snippets

## 1. Architecture

```
 Host (Claude Desktop / Claude Code / your app)
   ├─ MCP client ──stdio──────────────▶ local server (subprocess)
   └─ MCP client ──Streamable HTTP────▶ remote server (OAuth + TLS)
                     JSON-RPC 2.0 messages
```

## 4. The project: a Notes MCP server

```python
from mcp.server.mcpserver import MCPServer      # mcp 1.x: from mcp.server.fastmcp import FastMCP
mcp = MCPServer("notes")

@mcp.tool()
def add_note(text: str) -> str:
    """Save a short note for later. Use when the user asks you to remember something."""
    ...

@mcp.resource("notes://all")
def all_notes() -> str:
    """Every saved note, one per line."""
    ...

@mcp.prompt()
def summarise_notes() -> str:
    return "Read the notes://all resource and summarise my notes in 3 short bullets."

mcp.run()                              # stdio (default)
# mcp.run(transport="streamable-http") # remote
```

```bash
# once per computer: install uv (Windows command in ch 06 README §9)
curl -LsSf https://astral.sh/uv/install.sh | sh

cd 23-mcp-server-deployment/notes-mcp
uv sync                                   # installs the mcp package
uv run python server.py --selftest        # free: tests tools + lists all primitives
```

```json
{
  "mcpServers": {
    "notes": {
      "command": "uv",
      "args": ["run", "--directory", "/absolute/path/to/notes-mcp", "python", "server.py"]
    }
  }
}
```

