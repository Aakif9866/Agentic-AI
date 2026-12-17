"""ClaudeSDKClient: multiple exchanges in the same session (query() would forget between calls)."""
import asyncio
from claude_agent_sdk import ClaudeSDKClient, ClaudeAgentOptions, AssistantMessage, ResultMessage


async def main():
    options = ClaudeAgentOptions(model="claude-sonnet-5-5")

    async with ClaudeSDKClient(options) as client:
        for prompt in ["My favourite number is 7. Just acknowledge.", "What is my favourite number doubled?"]:
            print(f"> {prompt}")
            await client.query(prompt)
            async for message in client.receive_response():  # stops after the ResultMessage
                if isinstance(message, AssistantMessage):
                    for block in message.content:
                        if hasattr(block, "text"):
                            print(block.text)
                elif isinstance(message, ResultMessage):
                    print(f"Done: {message.subtype}\n")


asyncio.run(main())
