"""Ep 06 — Memory, sessions, resume & forking.

Usage (one step at a time):
  uv run python 09-ep06-memory-sessions/starter.py new
  uv run python 09-ep06-memory-sessions/starter.py resume
  uv run python 09-ep06-memory-sessions/starter.py fork
  uv run python 09-ep06-memory-sessions/starter.py list
"""

import asyncio
import sys
from pathlib import Path

from claude_agent_sdk import (
    AssistantMessage,
    ClaudeAgentOptions,
    ResultMessage,
    TextBlock,
    get_session_messages,
    list_sessions,
    query,
)
from dotenv import load_dotenv

load_dotenv()
HERE = Path(__file__).parent
SESSION_FILE = HERE / "session.txt"


async def ask(prompt: str, **opts) -> str:
    """Run one query, print text, return the session id."""
    session_id = ""
    async for message in query(prompt=prompt, options=ClaudeAgentOptions(cwd=str(HERE), **opts)):
        if isinstance(message, AssistantMessage):
            for block in message.content:
                if isinstance(block, TextBlock):
                    print(block.text)
        elif isinstance(message, ResultMessage):
            session_id = message.session_id
    print("session_id:", session_id)
    return session_id


async def new():
    sid = await ask("Remember this: my favourite language is Rust. Just acknowledge.")
    SESSION_FILE.write_text(sid)


async def resume():
    sid = SESSION_FILE.read_text().strip()
    await ask("What's my favourite language?", resume=sid)


async def fork():
    sid = SESSION_FILE.read_text().strip()
    # TODO: two forks with fork_session=True, each choosing a different project name;
    #       then resume the original and confirm it knows neither choice
    raise NotImplementedError


def show():
    for s in list_sessions(directory=str(HERE), limit=5):
        print(s)
    if SESSION_FILE.exists():
        for m in get_session_messages(SESSION_FILE.read_text().strip(), directory=str(HERE), limit=10):
            print(m)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "new"
    if cmd == "list":
        show()
    else:
        asyncio.run({"new": new, "resume": resume, "fork": fork}[cmd]())
