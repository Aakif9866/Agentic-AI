"""Ep 03 — Custom tools & MCP with the Agent SDK. Fill in the TODOs while watching."""

import asyncio

from claude_agent_sdk import (
    AssistantMessage,
    ClaudeAgentOptions,
    ResultMessage,
    TextBlock,
    ToolUseBlock,
    create_sdk_mcp_server,
    query,
    tool,
)
from dotenv import load_dotenv

load_dotenv()

RATES = {"USD": 1.0, "EUR": 0.92, "INR": 84.0}  # stub data


@tool("get_weather", "Get current weather for a city (Celsius + conditions).", {"city": str})
async def get_weather(args):
    return {"content": [{"type": "text", "text": f"{args['city']}: 22C, sunny"}]}


@tool(
    "convert_currency",
    "Convert an amount between USD, EUR and INR.",
    {"amount": float, "from_currency": str, "to_currency": str},
)
async def convert_currency(args):
    # TODO: convert via RATES; on unknown currency return {"content": [...], "is_error": True}
    raise NotImplementedError


server = create_sdk_mcp_server(name="utils", version="1.0.0", tools=[get_weather, convert_currency])


async def main():
    options = ClaudeAgentOptions(
        mcp_servers={"utils": server},
        allowed_tools=["mcp__utils__get_weather", "mcp__utils__convert_currency"],
        # External stdio server example (folder 12):
        # mcp_servers={"utils": server, "notes": {"command": "uv", "args": ["run", "python", "12-ep09-agents-and-mcp/server.py"]}},
    )
    prompt = "What's the weather in Paris, and how much is 100 USD in INR?"
    async for message in query(prompt=prompt, options=options):
        if isinstance(message, AssistantMessage):
            for block in message.content:
                if isinstance(block, TextBlock):
                    print(block.text)
                elif isinstance(block, ToolUseBlock):
                    print(f"[tool] {block.name} {block.input}")
        elif isinstance(message, ResultMessage):
            print(f"cost=${message.total_cost_usd}")


if __name__ == "__main__":
    asyncio.run(main())
