"""tool() decorator: the three input_schema forms + ToolAnnotations, served as an in-process MCP server."""
import asyncio
from typing import Annotated, Any

from typing_extensions import NotRequired, TypedDict  # Python 3.10; on 3.11+ import from typing

from claude_agent_sdk import (
    query, tool, create_sdk_mcp_server, ToolAnnotations,
    ClaudeAgentOptions, AssistantMessage, ResultMessage,
)


# 1. Simple type mapping (recommended)
@tool("greet", "Greet a user", {"name": str}, annotations=ToolAnnotations(readOnlyHint=True))
async def greet(args: dict[str, Any]) -> dict[str, Any]:
    return {"content": [{"type": "text", "text": f"Hello, {args['name']}!"}]}


# 2. TypedDict: NotRequired keys are left out of "required"; Annotated sets descriptions
class ForecastArgs(TypedDict):
    latitude: Annotated[float, "Latitude coordinate"]
    hours: NotRequired[Annotated[int, "How many hours of forecast to return"]]


@tool("get_forecast", "Get the hourly forecast for a location", ForecastArgs,
      annotations=ToolAnnotations(read_only_hint=True))  # snake_case works too (SDK >= 0.2.140)
async def get_forecast(args: dict[str, Any]) -> dict[str, Any]:
    hours = args.get("hours", 12)
    return {"content": [{"type": "text", "text": f"{hours}-hour forecast for {args['latitude']}: sunny"}]}


# 3. JSON Schema (for complex validation)
@tool("add", "Add two non-negative integers", {
    "type": "object",
    "properties": {
        "a": {"type": "integer", "minimum": 0},
        "b": {"type": "integer", "minimum": 0},
    },
    "required": ["a", "b"],
})
async def add(args: dict[str, Any]) -> dict[str, Any]:
    return {"content": [{"type": "text", "text": str(args["a"] + args["b"])}]}


async def main():
    server = create_sdk_mcp_server(name="demo", tools=[greet, get_forecast, add])
    options = ClaudeAgentOptions(
        model="claude-sonnet-5-5",
        mcp_servers={"demo": server},
        # MCP tool names are mcp__<server>__<tool>
        allowed_tools=["mcp__demo__greet", "mcp__demo__get_forecast", "mcp__demo__add"],
    )

    async for message in query(
        prompt="Greet Ada, get the forecast for latitude 51.5, and add 19 and 23. Use the tools.",
        options=options,
    ):
        if isinstance(message, AssistantMessage):
            for block in message.content:
                if hasattr(block, "text"):
                    print(block.text)
                elif hasattr(block, "name"):
                    print(f"Tool: {block.name}")
        elif isinstance(message, ResultMessage):
            print(f"Done: {message.subtype}")


asyncio.run(main())
