"""Ep 09 — Connect an Agent SDK agent to the notes MCP server over stdio."""

import asyncio
from pathlib import Path

from claude_agent_sdk import (
    AssistantMessage,
    ClaudeAgentOptions,
    SystemMessage,
    TextBlock,
    ToolUseBlock,
    query,
)
from dotenv import load_dotenv

load_dotenv()
SERVER = Path(__file__).parent / "server.py"


async def main():
    options = ClaudeAgentOptions(
        mcp_servers={"notes": {"command": "uv", "args": ["run", "python", str(SERVER)]}},
        allowed_tools=["mcp__notes__add_note", "mcp__notes__list_notes", "mcp__notes__search_notes"],
    )
    prompt = "Save a note titled 'exam' saying I sit the Claude exam on 15 Dec, then list all my notes."
    async for message in query(prompt=prompt, options=options):
        if isinstance(message, SystemMessage) and message.subtype == "init":
            print("mcp servers:", message.data.get("mcp_servers"))
        elif isinstance(message, AssistantMessage):
            for block in message.content:
                if isinstance(block, ToolUseBlock):
                    print(f"[tool] {block.name} {block.input}")
                elif isinstance(block, TextBlock):
                    print(block.text)


if __name__ == "__main__":
    asyncio.run(main())
