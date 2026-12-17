"""Ep 09 — A tiny notes MCP server (mcp v2 SDK). Fill in the TODOs while watching.

Inspect: uv run mcp dev 12-ep09-agents-and-mcp/server.py
NEVER print() to stdout in a stdio server — it breaks the protocol. Use sys.stderr.
"""

import json
from pathlib import Path

from mcp.server.mcpserver import MCPServer

NOTES_FILE = Path(__file__).parent / "notes.json"
mcp = MCPServer("notes")


def load() -> list[dict]:
    return json.loads(NOTES_FILE.read_text()) if NOTES_FILE.exists() else []


def save(notes: list[dict]) -> None:
    NOTES_FILE.write_text(json.dumps(notes, indent=2))


@mcp.tool()
def add_note(title: str, body: str) -> str:
    """Save a new note. Use when the user wants to remember something."""
    notes = load()
    notes.append({"id": len(notes) + 1, "title": title, "body": body})
    save(notes)
    return f"Saved note #{len(notes)}"


@mcp.tool()
def list_notes() -> list[dict]:
    """List all notes (id + title)."""
    # TODO: return [{"id": ..., "title": ...}, ...]
    raise NotImplementedError


@mcp.tool()
def search_notes(query: str) -> list[dict]:
    """Case-insensitive search across note titles and bodies."""
    # TODO
    raise NotImplementedError


# TODO: @mcp.resource("notes://all") returning all notes as JSON text
# TODO: @mcp.prompt() summarise_notes() returning a prompt string that asks to summarise notes


if __name__ == "__main__":
    mcp.run()  # stdio by default; mcp.run(transport="streamable-http") for remote
