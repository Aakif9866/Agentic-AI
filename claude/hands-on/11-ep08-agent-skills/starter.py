"""Ep 08 — Agent Skills: build & chain two skills. Fill in the TODOs while watching."""

import asyncio
from pathlib import Path

from claude_agent_sdk import (
    AssistantMessage,
    ClaudeAgentOptions,
    ResultMessage,
    SystemMessage,
    TextBlock,
    ToolUseBlock,
    query,
)
from dotenv import load_dotenv

load_dotenv()
HERE = Path(__file__).parent


async def main():
    options = ClaudeAgentOptions(
        cwd=str(HERE),
        setting_sources=["project"],  # loads .claude/skills from cwd
        allowed_tools=["Skill", "Read", "Write"],
        permission_mode="acceptEdits",
    )
    prompt = "Here are my meeting notes in meeting.txt. Extract the action items, then write a status report."
    async for message in query(prompt=prompt, options=options):
        if isinstance(message, SystemMessage) and message.subtype == "init":
            print("skills loaded:", message.data.get("skills"))
        elif isinstance(message, AssistantMessage):
            for block in message.content:
                if isinstance(block, ToolUseBlock):
                    print(f"[tool] {block.name} {block.input}")
                elif isinstance(block, TextBlock):
                    print(block.text)
        elif isinstance(message, ResultMessage):
            print(f"cost=${message.total_cost_usd}")
    # TODO: verify actions.json and report.md exist and look right


if __name__ == "__main__":
    asyncio.run(main())
