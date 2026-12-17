"""Version 2: the SAME agent on the Claude Agent SDK.

No loop to write: the SDK (Claude Code's harness) runs it. We only:
  1. wrap our tools as an in-process MCP server   (@tool + create_sdk_mcp_server)
  2. pick which tools auto-run                    (allowed_tools = least privilege)
  3. gate the risky tool                          (can_use_tool callback = human approval)
  4. set caps                                     (max_turns)

Run:  uv run python agent_sdk.py "your question"
"""

import asyncio
import sys
import warnings

from claude_agent_sdk import (
    AssistantMessage,
    ClaudeAgentOptions,
    PermissionResultAllow,
    PermissionResultDeny,
    ResultMessage,
    TextBlock,
    ToolResultBlock,
    ToolUseBlock,
    UserMessage,
    create_sdk_mcp_server,
    query,
    tool,
)
from dotenv import load_dotenv

import tools

load_dotenv()
MAX_TURNS = 8
# The SDK warns that allowed_tools skip can_use_tool. That's exactly our design
# (safe tools auto-run, only the risky one asks), so silence it.
warnings.filterwarnings("ignore", message="can_use_tool will not be invoked")


def _wrap(fn, args: dict) -> dict:
    """MCP tool result format. Errors go back with is_error, same rule as the raw loop."""
    try:
        return {"content": [{"type": "text", "text": fn(**args)}]}
    except Exception as e:
        return {"content": [{"type": "text", "text": f"Error: {e}"}], "is_error": True}


# Same functions and JSON schemas as the raw loop, so the comparison is fair.
def _make(schema: dict):
    fn = tools.FUNCTIONS[schema["name"]]

    @tool(schema["name"], schema["description"], schema["input_schema"])
    async def _t(args):
        return _wrap(fn, args)

    return _t


SERVER = create_sdk_mcp_server("expenses", tools=[_make(s) for s in tools.SCHEMAS])
SAFE = [f"mcp__expenses__{s['name']}" for s in tools.SCHEMAS if s["name"] not in tools.RISKY]


def make_gate(approver):
    """can_use_tool: called for any tool NOT in allowed_tools, i.e. our risky one."""
    async def gate(name, args, _ctx):
        if await approver(name.removeprefix("mcp__expenses__"), args):
            return PermissionResultAllow()
        return PermissionResultDeny(message="The user REJECTED this action. Do not retry it; answer in chat.")
    return gate


async def run(question: str, approver=None):
    """Yield the same event shapes as loop_raw.run(). `approver(name, args) -> bool` (async)."""
    async def deny(*_):
        return False

    options = ClaudeAgentOptions(
        model="haiku",
        system_prompt=tools.SYSTEM,
        mcp_servers={"expenses": SERVER},
        tools=[],  # no built-in tools (no Bash, Read, Write...): least privilege
        allowed_tools=SAFE,  # read-only tools run without asking
        can_use_tool=make_gate(approver or deny),  # everything else asks a human
        max_turns=MAX_TURNS,
        setting_sources=[],  # ignore ~/.claude settings/hooks: clean, repeatable run
    )

    async def prompt():  # can_use_tool needs streaming input mode (an async iterable prompt)
        yield {"type": "user", "message": {"role": "user", "content": question}}

    names, turn = {}, 0
    async for msg in query(prompt=prompt(), options=options):
        if isinstance(msg, AssistantMessage):
            turn += 1
            for b in msg.content:
                if isinstance(b, ToolUseBlock):
                    names[b.id] = (b.name.removeprefix("mcp__expenses__"), b.input, turn)
                elif isinstance(b, TextBlock) and b.text.strip():
                    yield {"kind": "text", "turn": turn, "text": b.text}
        elif isinstance(msg, UserMessage) and isinstance(msg.content, list):
            for b in msg.content:
                if isinstance(b, ToolResultBlock) and b.tool_use_id in names:
                    name, args, t = names[b.tool_use_id]
                    out = b.content if isinstance(b.content, str) else " ".join(
                        c.get("text", "") for c in b.content or [] if isinstance(c, dict))
                    yield {"kind": "tool", "turn": t, "name": name, "input": args,
                           "output": out, "is_error": bool(b.is_error), "parallel": False}
        elif isinstance(msg, ResultMessage):
            u = msg.usage or {}
            yield {"kind": "done", "text": msg.result or "", "stop_reason": msg.subtype, "stats": {
                "turns": msg.num_turns, "tool_calls": len(names),
                "in": (u.get("input_tokens") or 0) + (u.get("cache_read_input_tokens") or 0)
                      + (u.get("cache_creation_input_tokens") or 0),
                "out": u.get("output_tokens") or 0,
                "cost_usd": msg.total_cost_usd or 0.0}}


async def _cli(q: str):
    async def ask(name, args):  # a real human in the loop, in the terminal
        return input(f"\nApprove {name}({str(args)[:80]}...)? [y/N] ").strip().lower() == "y"

    async for e in run(q, ask):
        if e["kind"] == "tool":
            print(f"[turn {e['turn']}] {'ERROR ' if e['is_error'] else ''}{e['name']}({e['input']}) -> {e['output'][:120]!r}")
        elif e["kind"] == "done":
            print("\n" + e["text"] + "\n", e["stats"])


if __name__ == "__main__":
    asyncio.run(_cli(" ".join(sys.argv[1:]) or tools.EXAMPLES[0]))
