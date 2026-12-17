"""Ep 05 — Subagents & multi-agent orchestration. Fill in the TODOs while watching."""

import asyncio
from pathlib import Path

from claude_agent_sdk import (
    AgentDefinition,
    AssistantMessage,
    ClaudeAgentOptions,
    ResultMessage,
    TextBlock,
    ToolUseBlock,
    query,
)
from dotenv import load_dotenv

load_dotenv()
HERE = Path(__file__).parent

AGENTS = {
    "researcher": AgentDefinition(
        description="Research specialist. Use to find and summarise facts from files in ./docs.",
        prompt="You are a meticulous researcher. Read the relevant files and return concise bullet-point facts with file references.",
        tools=["Read", "Glob", "Grep"],
        model="haiku",
    ),
    "writer": AgentDefinition(
        description="Technical writer. Use to turn research notes into a polished markdown report file.",
        prompt="You write clear, well-structured markdown reports. Save the result to report.md.",
        tools=["Write", "Read"],
        model="sonnet",
    ),
    # TODO: add "reviewer" — read-only, returns APPROVED or a list of fixes
}


async def main():
    options = ClaudeAgentOptions(
        cwd=str(HERE),
        agents=AGENTS,
        allowed_tools=["Task", "Agent", "Read", "Glob", "Write"],
        permission_mode="acceptEdits",
        system_prompt="You are an orchestrator. Delegate research to `researcher` and writing to `writer`. Do not do their work yourself.",
    )
    prompt = "Research the projects in ./docs and produce a status report."
    async for message in query(prompt=prompt, options=options):
        if isinstance(message, AssistantMessage):
            for block in message.content:
                if isinstance(block, ToolUseBlock) and block.name in ("Task", "Agent"):
                    print(f"[delegate] -> {block.input.get('subagent_type')}: {block.input.get('description')}")
                elif isinstance(block, TextBlock):
                    print(block.text)
        elif isinstance(message, ResultMessage):
            print(f"turns={message.num_turns} cost=${message.total_cost_usd}")


if __name__ == "__main__":
    asyncio.run(main())
