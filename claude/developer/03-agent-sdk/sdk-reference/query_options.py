"""query() with options: one-off task, new session each call."""
import asyncio
from claude_agent_sdk import query, ClaudeAgentOptions, AssistantMessage, ResultMessage


async def main():
    options = ClaudeAgentOptions(
        model="claude-sonnet-5-5",
        system_prompt="You are an expert Python developer",
        permission_mode="acceptEdits",
    )

    # Text-only prompt so the run doesn't write files (doc used "Create a Python web server")
    async for message in query(
        prompt="In 5 lines, show a minimal Python web server using only the stdlib. Don't create files.",
        options=options,
    ):
        if isinstance(message, AssistantMessage):
            for block in message.content:
                if hasattr(block, "text"):
                    print(block.text)
        elif isinstance(message, ResultMessage):
            print(f"Done: {message.subtype}")


asyncio.run(main())
