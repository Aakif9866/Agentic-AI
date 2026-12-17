"""A tiny MCP server with all three primitives. No Claude API calls: free.

  Tool      add_note / search_notes  (the MODEL decides when to call)
  Resource  notes://all               (the APP decides when to read)
  Prompt    summarise_notes           (the USER picks it, like a slash command)

Run (stdio, for Claude Code / Desktop):   uv run python server.py
Run (remote, Streamable HTTP):            uv run python server.py --http
Free check:                               uv run python server.py --selftest
"""

import sys
from pathlib import Path

from mcp.server.mcpserver import MCPServer  # mcp 2.x (was FastMCP in 1.x)

NOTES = Path(__file__).parent / "notes.txt"
mcp = MCPServer("notes")


# Docstrings become the descriptions the model reads, so write them like tool descriptions.
@mcp.tool()
def add_note(text: str) -> str:
    """Save a short note for later. Use when the user asks you to remember something.
    Returns a confirmation with the note number."""
    text = text.strip()
    if not text:
        raise ValueError("Note text is empty.")  # becomes an MCP error result, the model can retry
    if len(text) > 500:
        raise ValueError("Note too long (max 500 characters). Summarise it first.")
    with NOTES.open("a") as f:
        f.write(text.replace("\n", " ") + "\n")
    return f"Saved note #{len(NOTES.read_text().splitlines())}."


@mcp.tool()
def search_notes(query: str) -> str:
    """Find saved notes containing the query text (case-insensitive).
    Use when the user asks what they told you before. Returns up to 10 matching notes."""
    lines = NOTES.read_text().splitlines() if NOTES.exists() else []
    hits = [f"#{i}: {l}" for i, l in enumerate(lines, 1) if query.lower() in l.lower()]
    return "\n".join(hits[:10]) or f"No notes match '{query}'."


@mcp.resource("notes://all")
def all_notes() -> str:
    """Every saved note, one per line."""
    return NOTES.read_text() if NOTES.exists() else "(no notes yet)"


@mcp.prompt()
def summarise_notes() -> str:
    """Summarise all saved notes."""
    return "Read the notes://all resource and summarise my notes in 3 short bullets."


def _selftest():
    import asyncio

    global NOTES
    NOTES = Path(__file__).parent / ".selftest-notes.txt"
    NOTES.unlink(missing_ok=True)
    try:
        assert add_note("Buy milk") == "Saved note #1."
        assert add_note("Exam on Friday") == "Saved note #2."
        assert "Exam on Friday" in search_notes("exam")
        assert "No notes" in search_notes("dentist")
        try:
            add_note("   ")
            raise AssertionError("empty note should fail")
        except ValueError:
            pass
        tools = asyncio.run(mcp.list_tools())
        assert {t.name for t in tools} == {"add_note", "search_notes"}
        assert [p.name for p in asyncio.run(mcp.list_prompts())] == ["summarise_notes"]
        assert [str(r.uri) for r in asyncio.run(mcp.list_resources())] == ["notes://all"]
        print("selftest ok:", ", ".join(t.name for t in tools), "+ notes://all + summarise_notes")
    finally:
        NOTES.unlink(missing_ok=True)


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        _selftest()
    elif "--http" in sys.argv:
        mcp.run(transport="streamable-http")  # http://127.0.0.1:8000/mcp
    else:
        mcp.run()  # stdio. Never print() to stdout here: it would corrupt the protocol
