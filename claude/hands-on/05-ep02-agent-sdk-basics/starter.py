"""Ep 02 — Claude Agent SDK from zero. Fill in the TODOs while watching."""

import asyncio
from pathlib import Path

from claude_agent_sdk import (
    AssistantMessage,
    ClaudeAgentOptions,
    ClaudeSDKClient,
    ResultMessage,
    SystemMessage,
    TextBlock,
    ToolUseBlock,
    query,
)
from dotenv import load_dotenv

load_dotenv()
SANDBOX = Path(__file__).parent / "sandbox"


async def step1_hello():
    async for message in query(prompt="What is 2 + 2? One line."):
        print(type(message).__name__, "->", message)


async def step3_read_only():
    options = ClaudeAgentOptions(
        model="claude-opus-5-5",
        system_prompt="You are a concise file analyst.",
        allowed_tools=["Read", "Glob", "Grep"],
        cwd=str(SANDBOX),
        max_turns=10,
    )
    async for message in query(prompt="Summarise every file in this folder.", options=options):
        if isinstance(message, SystemMessage) and message.subtype == "init":
            print("session:", message.data.get("session_id"))
        elif isinstance(message, AssistantMessage):
            for block in message.content:
                if isinstance(block, TextBlock):
                    print(block.text)
                elif isinstance(block, ToolUseBlock):
                    print(f"[tool] {block.name} {block.input}")
        elif isinstance(message, ResultMessage):
            print(f"done: turns={message.num_turns} cost=${message.total_cost_usd}")


async def step4_write():
    # TODO: add "Write" to allowed_tools, permission_mode="acceptEdits",
    #       ask it to create summary.md in the sandbox
    raise NotImplementedError


async def step5_conversation():
    options = ClaudeAgentOptions(allowed_tools=["Read", "Glob"], cwd=str(SANDBOX))
    async with ClaudeSDKClient(options=options) as client:
        # TODO: await client.query("..."); async for m in client.receive_response(): print
        # TODO: send a follow-up that relies on the first answer
        raise NotImplementedError


if __name__ == "__main__":
    asyncio.run(step1_hello())
